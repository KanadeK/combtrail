from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from combtrail.loader import MAX_INPUT_BYTES, InputError, load_history
from combtrail.model import InspectEvent, IntroduceEvent, MoveEvent, RetireEvent


def valid_document() -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "apiary": "Lantern Yard",
        "inspection_due_days": 14,
        "locations": [
            {
                "id": "hive-a",
                "name": "Hive A",
                "kind": "hive",
                "boxes": [{"id": "brood", "name": "Brood", "slots": 10}],
            },
            {
                "id": "store",
                "name": "Dry store",
                "kind": "storage",
                "boxes": [{"id": "rack", "name": "Rack", "slots": 6}],
            },
        ],
        "initial_frames": [
            {
                "id": "F-001",
                "label": "Blue 1",
                "position": {"location": "hive-a", "box": "brood", "slot": 1},
            }
        ],
        "events": [
            {
                "id": "E-001",
                "at": "2026-08-01T09:00:00Z",
                "type": "inspect",
                "frame_id": "F-001",
                "at_location": {"location": "hive-a", "box": "brood", "slot": 1},
                "note": "Even coverage <script>alert(1)</script>",
            },
            {
                "id": "E-002",
                "at": "2026-08-02T09:00:00Z",
                "type": "move",
                "frame_id": "F-001",
                "from": {"location": "hive-a", "box": "brood", "slot": 1},
                "to": {"location": "store", "box": "rack", "slot": 2},
            },
            {
                "id": "E-003",
                "at": "2026-08-03T09:00:00Z",
                "type": "introduce",
                "frame_id": "F-002",
                "label": "Green 2",
                "to": {"location": "hive-a", "box": "brood", "slot": 2},
            },
            {
                "id": "E-004",
                "at": "2026-08-04T09:00:00Z",
                "type": "retire",
                "frame_id": "F-002",
                "from": {"location": "hive-a", "box": "brood", "slot": 2},
                "reason": "Removed from service",
            },
        ],
    }


def write_document(tmp_path: Path, document: dict[str, Any]) -> Path:
    path = tmp_path / "history.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def test_load_history_returns_typed_events(tmp_path: Path) -> None:
    history = load_history(write_document(tmp_path, valid_document()))

    assert history.apiary == "Lantern Yard"
    assert history.inspection_due_days == 14
    assert history.locations[0].boxes[0].slots == 10
    assert history.initial_frames[0].position.slot == 1
    assert isinstance(history.events[0], InspectEvent)
    assert isinstance(history.events[1], MoveEvent)
    assert isinstance(history.events[2], IntroduceEvent)
    assert isinstance(history.events[3], RetireEvent)
    assert history.events[0].at.isoformat() == "2026-08-01T09:00:00+00:00"


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda doc: doc.update({"mystery": True}), "root has unknown field: mystery"),
        (
            lambda doc: doc["locations"][0]["boxes"][0].update({"slots": True}),
            "locations[0].boxes[0].slots must be an integer",
        ),
        (
            lambda doc: doc["initial_frames"][0].update({"id": "../F-001"}),
            "initial_frames[0].id must match",
        ),
        (
            lambda doc: doc["events"][0].update({"at": "2026-08-01T09:00:00+01:00"}),
            "events[0].at must be an RFC 3339 UTC timestamp ending in Z",
        ),
        (
            lambda doc: doc["events"][0].update({"surprise": "x"}),
            "events[0] has unknown field: surprise",
        ),
        (
            lambda doc: doc.update({"schema_version": "2.0"}),
            "schema_version must be 1.0",
        ),
        (
            lambda doc: doc.update({"apiary": ""}),
            "apiary must contain between 1 and 120 characters",
        ),
        (
            lambda doc: doc["locations"][0].update({"kind": "garage"}),
            "locations[0].kind must be hive or storage",
        ),
        (
            lambda doc: doc["events"][0].update({"note": 7}),
            "events[0].note must be a string",
        ),
        (
            lambda doc: doc["events"][0].update({"type": "unknown"}),
            "events[0].type must be introduce, move, inspect, or retire",
        ),
    ],
)
def test_load_history_rejects_invalid_boundary_data(
    tmp_path: Path, mutate: Any, message: str
) -> None:
    document = valid_document()
    mutate(document)

    with pytest.raises(InputError, match=message.replace("[", r"\[").replace("]", r"\]")):
        load_history(write_document(tmp_path, document))


def test_load_history_requires_strict_event_order(tmp_path: Path) -> None:
    document = valid_document()
    document["events"].reverse()

    with pytest.raises(InputError, match="events must be strictly ordered by timestamp then id"):
        load_history(write_document(tmp_path, document))


def test_load_history_rejects_oversized_files(tmp_path: Path) -> None:
    path = tmp_path / "large.json"
    path.write_bytes(b" " * (MAX_INPUT_BYTES + 1))

    with pytest.raises(InputError, match="input exceeds 2097152 bytes"):
        load_history(path)


def test_load_history_reports_malformed_json_and_missing_file(tmp_path: Path) -> None:
    malformed = tmp_path / "malformed.json"
    malformed.write_text("{", encoding="utf-8")

    with pytest.raises(InputError, match="input is not valid JSON"):
        load_history(malformed)
    with pytest.raises(InputError, match="cannot read input"):
        load_history(tmp_path / "missing.json")


def test_load_history_rejects_non_utf8_input(tmp_path: Path) -> None:
    path = tmp_path / "non-utf8.json"
    path.write_bytes(b"\xff")

    with pytest.raises(InputError, match="input must be UTF-8"):
        load_history(path)
