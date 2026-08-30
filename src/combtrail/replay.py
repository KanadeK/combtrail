"""Deterministic replay engine for a validated CombTrail history."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
from typing import Literal, TypeAlias

from .model import (
    Event,
    History,
    InspectEvent,
    IntroduceEvent,
    MoveEvent,
    Position,
    RetireEvent,
)

FrameStatus: TypeAlias = Literal["active", "retired"]
LineageAction: TypeAlias = Literal["initial", "introduce", "move", "inspect", "retire"]


@dataclass(frozen=True, slots=True)
class Diagnostic:
    code: str
    event_id: str
    frame_id: str
    message: str


@dataclass(frozen=True, slots=True)
class FrameState:
    id: str
    label: str | None
    status: FrameStatus
    position: Position | None
    last_inspected: datetime | None = None
    last_note: str | None = None
    retired_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class LineageEntry:
    frame_id: str
    event_id: str
    at: datetime | None
    action: LineageAction
    from_position: Position | None
    to_position: Position | None
    note: str | None


@dataclass(frozen=True, slots=True)
class ReplayResult:
    history: History
    as_of: datetime
    frames: tuple[FrameState, ...]
    lineage: tuple[LineageEntry, ...]
    diagnostics: tuple[Diagnostic, ...]
    due_frame_ids: tuple[str, ...]
    events_considered: int
    events_applied: int


class ReplayState:
    def __init__(self, history: History) -> None:
        self.history = history
        self.valid_positions = {
            Position(location.id, box.id, slot)
            for location in history.locations
            for box in location.boxes
            for slot in range(1, box.slots + 1)
        }
        self.known_ids: set[str] = set()
        self.frames: dict[str, FrameState] = {}
        self.occupied: dict[Position, str] = {}
        self.lineage: list[LineageEntry] = []
        self.diagnostics: list[Diagnostic] = []
        self.events_considered = 0
        self.events_applied = 0
        self._load_initial_frames()

    def _load_initial_frames(self) -> None:
        for frame in self.history.initial_frames:
            self.known_ids.add(frame.id)
            event_id = f"initial:{frame.id}"
            if frame.position not in self.valid_positions:
                self._diagnose(
                    "UNKNOWN_POSITION",
                    event_id,
                    frame.id,
                    f"initial position {format_position(frame.position)} is not declared",
                )
                continue
            occupant = self.occupied.get(frame.position)
            if occupant is not None:
                self._diagnose(
                    "SLOT_OCCUPIED",
                    event_id,
                    frame.id,
                    f"initial position {format_position(frame.position)} is occupied by {occupant}",
                )
                continue
            self.frames[frame.id] = FrameState(
                id=frame.id,
                label=frame.label,
                status="active",
                position=frame.position,
            )
            self.occupied[frame.position] = frame.id
            self.lineage.append(
                LineageEntry(
                    frame_id=frame.id,
                    event_id=event_id,
                    at=None,
                    action="initial",
                    from_position=None,
                    to_position=frame.position,
                    note=None,
                )
            )

    def apply(self, event: Event) -> None:
        self.events_considered += 1
        if isinstance(event, IntroduceEvent):
            self._introduce(event)
        elif isinstance(event, MoveEvent):
            self._move(event)
        elif isinstance(event, InspectEvent):
            self._inspect(event)
        else:
            self._retire(event)

    def _introduce(self, event: IntroduceEvent) -> None:
        if event.frame_id in self.known_ids:
            self._diagnose(
                "FRAME_EXISTS",
                event.id,
                event.frame_id,
                "frame id was already introduced",
            )
            return
        if not self._destination_available(event.to, event):
            return
        self.known_ids.add(event.frame_id)
        self.frames[event.frame_id] = FrameState(
            id=event.frame_id,
            label=event.label,
            status="active",
            position=event.to,
        )
        self.occupied[event.to] = event.frame_id
        self.lineage.append(
            LineageEntry(
                frame_id=event.frame_id,
                event_id=event.id,
                at=event.at,
                action="introduce",
                from_position=None,
                to_position=event.to,
                note=None,
            )
        )
        self.events_applied += 1

    def _move(self, event: MoveEvent) -> None:
        frame = self._active_frame(event)
        if frame is None or not self._source_matches(frame, event.from_, event):
            return
        if event.from_ == event.to:
            self._diagnose(
                "SAME_POSITION",
                event.id,
                event.frame_id,
                "move source and destination are identical",
            )
            return
        if not self._destination_available(event.to, event):
            return
        del self.occupied[event.from_]
        self.occupied[event.to] = event.frame_id
        self.frames[event.frame_id] = replace(frame, position=event.to)
        self.lineage.append(
            LineageEntry(
                frame_id=event.frame_id,
                event_id=event.id,
                at=event.at,
                action="move",
                from_position=event.from_,
                to_position=event.to,
                note=None,
            )
        )
        self.events_applied += 1

    def _inspect(self, event: InspectEvent) -> None:
        frame = self._active_frame(event)
        if frame is None or not self._source_matches(frame, event.at_location, event):
            return
        self.frames[event.frame_id] = replace(
            frame,
            last_inspected=event.at,
            last_note=event.note,
        )
        self.lineage.append(
            LineageEntry(
                frame_id=event.frame_id,
                event_id=event.id,
                at=event.at,
                action="inspect",
                from_position=event.at_location,
                to_position=event.at_location,
                note=event.note,
            )
        )
        self.events_applied += 1

    def _retire(self, event: RetireEvent) -> None:
        frame = self._active_frame(event)
        if frame is None or not self._source_matches(frame, event.from_, event):
            return
        del self.occupied[event.from_]
        self.frames[event.frame_id] = replace(
            frame,
            status="retired",
            position=None,
            retired_at=event.at,
        )
        self.lineage.append(
            LineageEntry(
                frame_id=event.frame_id,
                event_id=event.id,
                at=event.at,
                action="retire",
                from_position=event.from_,
                to_position=None,
                note=event.reason,
            )
        )
        self.events_applied += 1

    def _active_frame(self, event: Event) -> FrameState | None:
        if event.frame_id not in self.known_ids:
            self._diagnose("UNKNOWN_FRAME", event.id, event.frame_id, "frame id is not known")
            return None
        frame = self.frames.get(event.frame_id)
        if frame is None:
            self._diagnose(
                "UNPLACED_FRAME",
                event.id,
                event.frame_id,
                "frame has no proven initial position",
            )
            return None
        if frame.status == "retired":
            self._diagnose(
                "RETIRED_FRAME",
                event.id,
                event.frame_id,
                "frame was already retired",
            )
            return None
        return frame

    def _source_matches(self, frame: FrameState, claimed: Position, event: Event) -> bool:
        if claimed not in self.valid_positions:
            self._diagnose(
                "UNKNOWN_POSITION",
                event.id,
                event.frame_id,
                f"position {format_position(claimed)} is not declared",
            )
            return False
        if frame.position != claimed:
            proven = "unplaced" if frame.position is None else format_position(frame.position)
            self._diagnose(
                "SOURCE_MISMATCH",
                event.id,
                event.frame_id,
                f"claimed {format_position(claimed)} but last proven position is {proven}",
            )
            return False
        return True

    def _destination_available(self, destination: Position, event: Event) -> bool:
        if destination not in self.valid_positions:
            self._diagnose(
                "UNKNOWN_POSITION",
                event.id,
                event.frame_id,
                f"destination {format_position(destination)} is not declared",
            )
            return False
        occupant = self.occupied.get(destination)
        if occupant is not None:
            self._diagnose(
                "SLOT_OCCUPIED",
                event.id,
                event.frame_id,
                f"destination {format_position(destination)} is occupied by {occupant}",
            )
            return False
        return True

    def _diagnose(self, code: str, event_id: str, frame_id: str, message: str) -> None:
        self.diagnostics.append(Diagnostic(code, event_id, frame_id, message))

    def finish(self, as_of: datetime) -> ReplayResult:
        frames = tuple(sorted(self.frames.values(), key=lambda frame: frame.id))
        due_frame_ids = tuple(
            frame.id
            for frame in frames
            if frame.status == "active"
            and (
                frame.last_inspected is None
                or (as_of.date() - frame.last_inspected.date()).days
                >= self.history.inspection_due_days
            )
        )
        return ReplayResult(
            history=self.history,
            as_of=as_of,
            frames=frames,
            lineage=tuple(self.lineage),
            diagnostics=tuple(self.diagnostics),
            due_frame_ids=due_frame_ids,
            events_considered=self.events_considered,
            events_applied=self.events_applied,
        )


def format_position(position: Position) -> str:
    return f"{position.location}/{position.box}/{position.slot}"


def replay(history: History, as_of: datetime) -> ReplayResult:
    """Replay all events through ``as_of`` without mutating past contradictions."""

    state = ReplayState(history)
    for event in history.events:
        if event.at > as_of:
            break
        state.apply(event)
    return state.finish(as_of)
