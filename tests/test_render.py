import csv
import io
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from combtrail.model import (
    BoxSpec,
    History,
    InitialFrame,
    InspectEvent,
    LocationSpec,
    Position,
)
from combtrail.render import ARTIFACT_NAMES, ArtifactError, render_artifacts, write_artifacts
from combtrail.replay import ReplayResult, replay


def clean_result() -> ReplayResult:
    position = Position("H-1", "B-1", 1)
    history = History(
        schema_version="1.0",
        apiary="North <Yard>",
        inspection_due_days=1,
        locations=(
            LocationSpec(
                id="H-1",
                name="Hive & One",
                kind="hive",
                boxes=(BoxSpec(id="B-1", name="Brood <Box>", slots=2),),
            ),
        ),
        initial_frames=(InitialFrame("F-001", "=SUM(A1:A2)", position),),
        events=(
            InspectEvent(
                id="E-001",
                at=datetime(2026, 1, 1, tzinfo=UTC),
                frame_id="F-001",
                at_location=position,
                note="<script>alert(1)</script>",
            ),
        ),
    )
    return replay(history, as_of=datetime(2026, 1, 3, tzinfo=UTC))


def contradictory_result() -> ReplayResult:
    position = Position("H-1", "B-1", 1)
    history = History(
        schema_version="1.0",
        apiary="North Yard",
        inspection_due_days=1,
        locations=(
            LocationSpec(
                id="H-1",
                name="Hive One",
                kind="hive",
                boxes=(BoxSpec(id="B-1", name="Brood", slots=1),),
            ),
        ),
        initial_frames=(InitialFrame("F-001", None, position),),
        events=(),
    )
    invalid = History(
        schema_version=history.schema_version,
        apiary=history.apiary,
        inspection_due_days=history.inspection_due_days,
        locations=history.locations,
        initial_frames=(InitialFrame("F-001", None, Position("H-1", "B-1", 2)),),
        events=(),
    )
    return replay(invalid, as_of=datetime(2026, 1, 3, tzinfo=UTC))


def test_render_is_deterministic_and_has_exact_artifacts() -> None:
    result = clean_result()

    first = render_artifacts(result)
    second = render_artifacts(result)

    assert tuple(first) == ARTIFACT_NAMES
    assert first == second


def test_state_and_csv_outputs_are_machine_safe() -> None:
    artifacts = render_artifacts(clean_result())

    state = json.loads(artifacts["state.json"])
    assert state["as_of"] == "2026-01-03T00:00:00Z"
    assert state["frames"][0]["due"] is True
    assert state["frames"][0]["position"] == {"box": "B-1", "location": "H-1", "slot": 1}
    lineage = list(csv.DictReader(io.StringIO(artifacts["lineage.csv"])))
    checklist = list(csv.DictReader(io.StringIO(artifacts["checklist.csv"])))
    assert lineage[0]["label"] == "'=SUM(A1:A2)"
    assert lineage[1]["note"] == "<script>alert(1)</script>"
    assert checklist[0]["label"] == "'=SUM(A1:A2)"


def test_html_and_svg_escape_user_text_and_are_accessible() -> None:
    artifacts = render_artifacts(clean_result())
    report = artifacts["report.html"]
    layout = artifacts["layout.svg"]

    assert "<script>alert(1)</script>" not in report
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in report
    assert "North &lt;Yard&gt;" in report
    assert "Hive &amp; One" in layout
    assert "Brood &lt;Box&gt;" in layout
    assert 'role="img"' in layout
    assert 'aria-labelledby="layout-title layout-description"' in layout


def test_write_is_transactional_and_preserves_existing_files(tmp_path: Path) -> None:
    output = tmp_path / "evidence"
    output.mkdir()
    keep = output / "keep.txt"
    keep.write_text("owner data", encoding="utf-8")

    with pytest.raises(ArtifactError, match="must be absent or empty"):
        write_artifacts(clean_result(), output)

    assert keep.read_text(encoding="utf-8") == "owner data"
    assert list(output.iterdir()) == [keep]


def test_write_blocks_contradictions_without_creating_output(tmp_path: Path) -> None:
    output = tmp_path / "evidence"

    with pytest.raises(ArtifactError, match="replay has contradictions"):
        write_artifacts(contradictory_result(), output)

    assert not output.exists()


def test_write_creates_only_promised_files(tmp_path: Path) -> None:
    output = tmp_path / "evidence"

    written = write_artifacts(clean_result(), output)

    assert tuple(path.name for path in written) == ARTIFACT_NAMES
    assert tuple(path.name for path in sorted(output.iterdir())) == tuple(sorted(ARTIFACT_NAMES))
    assert all(path.read_bytes() for path in written)
