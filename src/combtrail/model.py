"""Typed public data model for a validated CombTrail history."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, TypeAlias


@dataclass(frozen=True, slots=True, order=True)
class Position:
    location: str
    box: str
    slot: int


@dataclass(frozen=True, slots=True)
class BoxSpec:
    id: str
    name: str
    slots: int


@dataclass(frozen=True, slots=True)
class LocationSpec:
    id: str
    name: str
    kind: Literal["hive", "storage"]
    boxes: tuple[BoxSpec, ...]


@dataclass(frozen=True, slots=True)
class InitialFrame:
    id: str
    label: str | None
    position: Position


@dataclass(frozen=True, slots=True)
class IntroduceEvent:
    id: str
    at: datetime
    frame_id: str
    label: str | None
    to: Position
    type: Literal["introduce"] = "introduce"


@dataclass(frozen=True, slots=True)
class MoveEvent:
    id: str
    at: datetime
    frame_id: str
    from_: Position
    to: Position
    type: Literal["move"] = "move"


@dataclass(frozen=True, slots=True)
class InspectEvent:
    id: str
    at: datetime
    frame_id: str
    at_location: Position
    note: str | None
    type: Literal["inspect"] = "inspect"


@dataclass(frozen=True, slots=True)
class RetireEvent:
    id: str
    at: datetime
    frame_id: str
    from_: Position
    reason: str | None
    type: Literal["retire"] = "retire"


Event: TypeAlias = IntroduceEvent | MoveEvent | InspectEvent | RetireEvent


@dataclass(frozen=True, slots=True)
class History:
    schema_version: Literal["1.0"]
    apiary: str
    inspection_due_days: int
    locations: tuple[LocationSpec, ...]
    initial_frames: tuple[InitialFrame, ...]
    events: tuple[Event, ...]
