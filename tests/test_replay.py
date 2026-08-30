from datetime import UTC, datetime

from combtrail.model import (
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
from combtrail.replay import replay


def moment(day: int, hour: int = 0) -> datetime:
    return datetime(2026, 1, day, hour, tzinfo=UTC)


def position(location: str, box: str, slot: int) -> Position:
    return Position(location=location, box=box, slot=slot)


def history_with(*events: Event, initial_frames: tuple[InitialFrame, ...] | None = None) -> History:
    return History(
        schema_version="1.0",
        apiary="North Yard",
        inspection_due_days=3,
        locations=(
            LocationSpec(
                id="H-1",
                name="Hive One",
                kind="hive",
                boxes=(BoxSpec(id="B-1", name="Brood", slots=3),),
            ),
            LocationSpec(
                id="S-1",
                name="Frame Store",
                kind="storage",
                boxes=(BoxSpec(id="SB-1", name="Rack", slots=2),),
            ),
        ),
        initial_frames=initial_frames
        if initial_frames is not None
        else (InitialFrame("F-001", "Blue", position("H-1", "B-1", 1)),),
        events=events,
    )


def test_replays_full_lifecycle_and_calculates_due_review() -> None:
    source = position("H-1", "B-1", 1)
    storage = position("S-1", "SB-1", 1)
    history = history_with(
        InspectEvent("E-001", moment(1), "F-001", source, "Egg pattern reviewed"),
        MoveEvent("E-002", moment(2), "F-001", source, storage),
        IntroduceEvent("E-003", moment(3), "F-002", "Green", position("H-1", "B-1", 2)),
        IntroduceEvent("E-004", moment(4), "F-003", None, position("H-1", "B-1", 3)),
        RetireEvent("E-005", moment(5), "F-003", position("H-1", "B-1", 3), "Damaged"),
    )

    result = replay(history, as_of=moment(5))

    frames = {frame.id: frame for frame in result.frames}
    assert result.diagnostics == ()
    assert result.events_considered == 5
    assert result.events_applied == 5
    assert frames["F-001"].position == storage
    assert frames["F-001"].last_inspected == moment(1)
    assert frames["F-002"].position == position("H-1", "B-1", 2)
    assert frames["F-003"].status == "retired"
    assert frames["F-003"].position is None
    assert result.due_frame_ids == ("F-001", "F-002")
    assert [entry.action for entry in result.lineage] == [
        "initial",
        "inspect",
        "move",
        "introduce",
        "introduce",
        "retire",
    ]


def test_as_of_cutoff_excludes_later_events() -> None:
    source = position("H-1", "B-1", 1)
    destination = position("S-1", "SB-1", 1)
    history = history_with(
        InspectEvent("E-001", moment(1), "F-001", source, None),
        MoveEvent("E-002", moment(2), "F-001", source, destination),
    )

    result = replay(history, as_of=moment(1, 12))

    assert result.events_considered == 1
    assert result.events_applied == 1
    assert result.frames[0].position == source
    assert [entry.event_id for entry in result.lineage] == ["initial:F-001", "E-001"]


def test_contradictions_preserve_last_proven_state() -> None:
    source = position("H-1", "B-1", 1)
    storage = position("S-1", "SB-1", 1)
    history = history_with(
        MoveEvent("E-001", moment(1), "F-001", position("H-1", "B-1", 2), storage),
        IntroduceEvent("E-002", moment(2), "F-002", None, source),
        InspectEvent("E-003", moment(3), "F-999", source, None),
        MoveEvent("E-004", moment(4), "F-001", source, source),
        MoveEvent("E-005", moment(5), "F-001", source, position("H-1", "B-1", 9)),
        InspectEvent("E-006", moment(6), "F-001", source, "Still here"),
        RetireEvent("E-007", moment(7), "F-001", source, None),
        MoveEvent("E-008", moment(8), "F-001", source, storage),
    )

    result = replay(history, as_of=moment(8))

    assert [diagnostic.code for diagnostic in result.diagnostics] == [
        "SOURCE_MISMATCH",
        "SLOT_OCCUPIED",
        "UNKNOWN_FRAME",
        "SAME_POSITION",
        "UNKNOWN_POSITION",
        "RETIRED_FRAME",
    ]
    assert result.events_considered == 8
    assert result.events_applied == 2
    assert [frame.id for frame in result.frames] == ["F-001"]
    assert result.frames[0].status == "retired"
    assert result.frames[0].position is None
    assert result.frames[0].last_inspected == moment(6)
    assert [entry.event_id for entry in result.lineage] == [
        "initial:F-001",
        "E-006",
        "E-007",
    ]


def test_initial_contradictions_are_deterministic() -> None:
    slot_one = position("H-1", "B-1", 1)
    history = history_with(
        initial_frames=(
            InitialFrame("F-001", None, position("H-1", "B-1", 9)),
            InitialFrame("F-002", None, slot_one),
            InitialFrame("F-003", None, slot_one),
        )
    )

    result = replay(history, as_of=moment(1))

    assert [diagnostic.code for diagnostic in result.diagnostics] == [
        "UNKNOWN_POSITION",
        "SLOT_OCCUPIED",
    ]
    assert [frame.id for frame in result.frames] == ["F-002"]
    assert [entry.event_id for entry in result.lineage] == ["initial:F-002"]


def test_introducing_an_existing_frame_is_rejected() -> None:
    history = history_with(
        IntroduceEvent("E-001", moment(1), "F-001", None, position("H-1", "B-1", 2))
    )

    result = replay(history, as_of=moment(1))

    assert [diagnostic.code for diagnostic in result.diagnostics] == ["FRAME_EXISTS"]
    assert result.events_applied == 0
