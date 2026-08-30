"""Strict JSON boundary for CombTrail histories."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from datetime import datetime
from itertools import pairwise
from pathlib import Path
from typing import Any, Literal, NoReturn, cast

from .model import (
    BoxSpec,
    Event,
    History,
    InitialFrame,
    InspectEvent,
    IntroduceEvent,
    LocationSpec,
    MoveEvent,
    Position,
    RetireEvent,
)

MAX_INPUT_BYTES = 2 * 1024 * 1024
MAX_LOCATIONS = 100
MAX_INITIAL_FRAMES = 5_000
MAX_EVENTS = 50_000
ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
UTC_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")


class InputError(ValueError):
    """Raised when external history data does not satisfy the input contract."""


def _fail(message: str) -> NoReturn:
    raise InputError(message)


def _object(value: Any, path: str) -> Mapping[str, Any]:
    if not isinstance(value, dict):
        _fail(f"{path} must be an object")
    return cast(Mapping[str, Any], value)


def _array(value: Any, path: str, *, minimum: int, maximum: int) -> Sequence[Any]:
    if not isinstance(value, list):
        _fail(f"{path} must be an array")
    if not minimum <= len(value) <= maximum:
        _fail(f"{path} must contain between {minimum} and {maximum} items")
    return cast(Sequence[Any], value)


def _exact_fields(
    value: Mapping[str, Any],
    path: str,
    *,
    required: set[str],
    optional: set[str] | None = None,
) -> None:
    optional = optional or set()
    unknown = sorted(set(value) - required - optional)
    missing = sorted(required - set(value))
    if unknown:
        _fail(f"{path} has unknown field: {unknown[0]}")
    if missing:
        _fail(f"{path} is missing required field: {missing[0]}")


def _string(value: Any, path: str, *, maximum: int, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        _fail(f"{path} must be a string")
    if (not allow_empty and not value) or len(value) > maximum:
        lower = 0 if allow_empty else 1
        _fail(f"{path} must contain between {lower} and {maximum} characters")
    return value


def _optional_string(value: Any, path: str, *, maximum: int) -> str | None:
    if value is None:
        return None
    return _string(value, path, maximum=maximum)


def _identifier(value: Any, path: str) -> str:
    identifier = _string(value, path, maximum=64)
    if ID_PATTERN.fullmatch(identifier) is None:
        _fail(f"{path} must match {ID_PATTERN.pattern}")
    return identifier


def _integer(value: Any, path: str, *, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        _fail(f"{path} must be an integer")
    if not minimum <= value <= maximum:
        _fail(f"{path} must be between {minimum} and {maximum}")
    return cast(int, value)


def _timestamp(value: Any, path: str) -> datetime:
    timestamp = _string(value, path, maximum=40)
    if UTC_PATTERN.fullmatch(timestamp) is None:
        _fail(f"{path} must be an RFC 3339 UTC timestamp ending in Z")
    try:
        return datetime.fromisoformat(timestamp[:-1] + "+00:00")
    except ValueError:
        _fail(f"{path} must be a valid calendar timestamp")


def _position(value: Any, path: str) -> Position:
    data = _object(value, path)
    _exact_fields(data, path, required={"location", "box", "slot"})
    return Position(
        location=_identifier(data["location"], f"{path}.location"),
        box=_identifier(data["box"], f"{path}.box"),
        slot=_integer(data["slot"], f"{path}.slot", minimum=1, maximum=20),
    )


def _box(value: Any, path: str) -> BoxSpec:
    data = _object(value, path)
    _exact_fields(data, path, required={"id", "name", "slots"})
    return BoxSpec(
        id=_identifier(data["id"], f"{path}.id"),
        name=_string(data["name"], f"{path}.name", maximum=120),
        slots=_integer(data["slots"], f"{path}.slots", minimum=1, maximum=20),
    )


def _location(value: Any, path: str) -> LocationSpec:
    data = _object(value, path)
    _exact_fields(data, path, required={"id", "name", "kind", "boxes"})
    kind = _string(data["kind"], f"{path}.kind", maximum=7)
    if kind not in {"hive", "storage"}:
        _fail(f"{path}.kind must be hive or storage")
    boxes = tuple(
        _box(box, f"{path}.boxes[{index}]")
        for index, box in enumerate(_array(data["boxes"], f"{path}.boxes", minimum=1, maximum=20))
    )
    box_ids = [box.id for box in boxes]
    if len(box_ids) != len(set(box_ids)):
        _fail(f"{path}.boxes contains duplicate box ids")
    return LocationSpec(
        id=_identifier(data["id"], f"{path}.id"),
        name=_string(data["name"], f"{path}.name", maximum=120),
        kind=cast(Literal["hive", "storage"], kind),
        boxes=boxes,
    )


def _initial_frame(value: Any, path: str) -> InitialFrame:
    data = _object(value, path)
    _exact_fields(data, path, required={"id", "position"}, optional={"label"})
    return InitialFrame(
        id=_identifier(data["id"], f"{path}.id"),
        label=_optional_string(data.get("label"), f"{path}.label", maximum=120),
        position=_position(data["position"], f"{path}.position"),
    )


def _event(value: Any, path: str) -> Event:
    data = _object(value, path)
    event_type = _string(data.get("type"), f"{path}.type", maximum=9)
    event_id = _identifier(data.get("id"), f"{path}.id")
    at = _timestamp(data.get("at"), f"{path}.at")
    frame_id = _identifier(data.get("frame_id"), f"{path}.frame_id")
    if event_type == "introduce":
        _exact_fields(
            data,
            path,
            required={"id", "at", "type", "frame_id", "to"},
            optional={"label"},
        )
        return IntroduceEvent(
            id=event_id,
            at=at,
            frame_id=frame_id,
            label=_optional_string(data.get("label"), f"{path}.label", maximum=120),
            to=_position(data["to"], f"{path}.to"),
        )
    if event_type == "move":
        _exact_fields(data, path, required={"id", "at", "type", "frame_id", "from", "to"})
        return MoveEvent(
            id=event_id,
            at=at,
            frame_id=frame_id,
            from_=_position(data["from"], f"{path}.from"),
            to=_position(data["to"], f"{path}.to"),
        )
    if event_type == "inspect":
        _exact_fields(
            data,
            path,
            required={"id", "at", "type", "frame_id", "at_location"},
            optional={"note"},
        )
        return InspectEvent(
            id=event_id,
            at=at,
            frame_id=frame_id,
            at_location=_position(data["at_location"], f"{path}.at_location"),
            note=_optional_string(data.get("note"), f"{path}.note", maximum=500),
        )
    if event_type == "retire":
        _exact_fields(
            data,
            path,
            required={"id", "at", "type", "frame_id", "from"},
            optional={"reason"},
        )
        return RetireEvent(
            id=event_id,
            at=at,
            frame_id=frame_id,
            from_=_position(data["from"], f"{path}.from"),
            reason=_optional_string(data.get("reason"), f"{path}.reason", maximum=200),
        )
    _fail(f"{path}.type must be introduce, move, inspect, or retire")


def _parse(document: Any) -> History:
    root = _object(document, "root")
    _exact_fields(
        root,
        "root",
        required={
            "schema_version",
            "apiary",
            "inspection_due_days",
            "locations",
            "initial_frames",
            "events",
        },
    )
    version = _string(root["schema_version"], "schema_version", maximum=3)
    if version != "1.0":
        _fail("schema_version must be 1.0")
    locations = tuple(
        _location(value, f"locations[{index}]")
        for index, value in enumerate(
            _array(root["locations"], "locations", minimum=1, maximum=MAX_LOCATIONS)
        )
    )
    location_ids = [location.id for location in locations]
    if len(location_ids) != len(set(location_ids)):
        _fail("locations contains duplicate location ids")
    initial_frames = tuple(
        _initial_frame(value, f"initial_frames[{index}]")
        for index, value in enumerate(
            _array(
                root["initial_frames"],
                "initial_frames",
                minimum=0,
                maximum=MAX_INITIAL_FRAMES,
            )
        )
    )
    frame_ids = [frame.id for frame in initial_frames]
    if len(frame_ids) != len(set(frame_ids)):
        _fail("initial_frames contains duplicate frame ids")
    events = tuple(
        _event(value, f"events[{index}]")
        for index, value in enumerate(
            _array(root["events"], "events", minimum=0, maximum=MAX_EVENTS)
        )
    )
    event_ids = [event.id for event in events]
    if len(event_ids) != len(set(event_ids)):
        _fail("events contains duplicate event ids")
    event_order = [(event.at, event.id) for event in events]
    if any(current >= following for current, following in pairwise(event_order)):
        _fail("events must be strictly ordered by timestamp then id")
    return History(
        schema_version="1.0",
        apiary=_string(root["apiary"], "apiary", maximum=120),
        inspection_due_days=_integer(
            root["inspection_due_days"], "inspection_due_days", minimum=1, maximum=3650
        ),
        locations=locations,
        initial_frames=initial_frames,
        events=events,
    )


def load_history(path: Path) -> History:
    """Load and strictly validate one bounded UTF-8 JSON history."""

    try:
        payload = path.read_bytes()
    except OSError as error:
        raise InputError(f"cannot read input: {error}") from error
    if len(payload) > MAX_INPUT_BYTES:
        raise InputError(f"input exceeds {MAX_INPUT_BYTES} bytes")
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as error:
        raise InputError("input must be UTF-8") from error
    try:
        document: Any = json.loads(text)
    except json.JSONDecodeError as error:
        raise InputError(
            f"input is not valid JSON: line {error.lineno}, column {error.colno}"
        ) from error
    return _parse(document)


def parse_timestamp(value: str, path: str = "timestamp") -> datetime:
    """Validate one public RFC 3339 UTC timestamp argument."""

    return _timestamp(value, path)
