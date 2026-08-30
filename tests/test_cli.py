import json
from collections.abc import Callable
from pathlib import Path

import pytest

import combtrail.cli
from combtrail.cli import main
from combtrail.render import ARTIFACT_NAMES, ArtifactInvariantError


def document() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "apiary": "North Yard",
        "inspection_due_days": 14,
        "locations": [
            {
                "id": "H-1",
                "name": "Hive One",
                "kind": "hive",
                "boxes": [{"id": "B-1", "name": "Brood", "slots": 2}],
            },
            {
                "id": "S-1",
                "name": "Store",
                "kind": "storage",
                "boxes": [{"id": "SB-1", "name": "Rack", "slots": 2}],
            },
        ],
        "initial_frames": [
            {
                "id": "F-001",
                "label": "Blue",
                "position": {"location": "H-1", "box": "B-1", "slot": 1},
            }
        ],
        "events": [
            {
                "id": "E-001",
                "at": "2026-01-01T00:00:00Z",
                "type": "inspect",
                "frame_id": "F-001",
                "at_location": {"location": "H-1", "box": "B-1", "slot": 1},
                "note": "Reviewed",
            }
        ],
    }


def write_document(tmp_path: Path, value: dict[str, object]) -> Path:
    path = tmp_path / "history.json"
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--version"]) == 0
    assert capsys.readouterr().out == "combtrail 0.1.0\n"


def test_check_text_uses_last_event_as_deterministic_default(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = write_document(tmp_path, document())

    code = main(["check", str(path)])

    captured = capsys.readouterr()
    assert code == 0
    assert "OK North Yard" in captured.out
    assert "as-of=2026-01-01T00:00:00Z" in captured.out
    assert captured.err == ""


def test_check_json_returns_one_for_contradictions(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    value = document()
    events = value["events"]
    assert isinstance(events, list)
    event = events[0]
    assert isinstance(event, dict)
    event["at_location"] = {"location": "H-1", "box": "B-1", "slot": 2}
    path = write_document(tmp_path, value)

    code = main(["check", str(path), "--format", "json"])

    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert code == 1
    assert payload["status"] == "contradictions"
    assert payload["diagnostics"][0]["code"] == "SOURCE_MISMATCH"
    assert captured.err == ""


def test_invalid_input_returns_two_without_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "bad.json"
    path.write_text("not json", encoding="utf-8")

    code = main(["check", str(path)])

    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert captured.err.startswith("error: input is not valid JSON")
    assert "Traceback" not in captured.err


def test_invalid_as_of_returns_two(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = write_document(tmp_path, document())

    code = main(["check", str(path), "--at", "2026-01-01"])

    assert code == 2
    assert "--at must be an RFC 3339 UTC timestamp" in capsys.readouterr().err


def test_build_writes_exact_bundle(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = write_document(tmp_path, document())
    output = tmp_path / "evidence"

    code = main(["build", str(path), "--out", str(output)])

    captured = capsys.readouterr()
    assert code == 0
    assert tuple(item.name for item in sorted(output.iterdir())) == tuple(sorted(ARTIFACT_NAMES))
    assert "WROTE 5 artifacts" in captured.out
    assert captured.err == ""


def test_build_contradiction_creates_no_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    value = document()
    frames = value["initial_frames"]
    assert isinstance(frames, list)
    frame = frames[0]
    assert isinstance(frame, dict)
    frame["position"] = {"location": "H-1", "box": "B-1", "slot": 9}
    path = write_document(tmp_path, value)
    output = tmp_path / "evidence"

    code = main(["build", str(path), "--out", str(output)])

    captured = capsys.readouterr()
    assert code == 1
    assert not output.exists()
    assert "UNKNOWN_POSITION" in captured.err


def test_build_preserves_nonempty_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = write_document(tmp_path, document())
    output = tmp_path / "evidence"
    output.mkdir()
    keep = output / "keep.txt"
    keep.write_text("keep", encoding="utf-8")

    code = main(["build", str(path), "--out", str(output)])

    assert code == 2
    assert keep.read_text(encoding="utf-8") == "keep"
    assert "must be absent or empty" in capsys.readouterr().err


def test_internal_artifact_invariant_returns_three(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = write_document(tmp_path, document())

    def fail_invariant(*_args: object, **_kwargs: object) -> None:
        raise ArtifactInvariantError("generated artifact invariant failed")

    replacement: Callable[..., None] = fail_invariant
    monkeypatch.setattr(combtrail.cli, "write_artifacts", replacement)

    code = main(["build", str(path), "--out", str(tmp_path / "evidence")])

    assert code == 3
    assert "internal error: generated artifact invariant failed" in capsys.readouterr().err
