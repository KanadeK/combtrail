"""Command-line interface for CombTrail."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from . import __version__
from .loader import InputError, load_history, parse_timestamp
from .model import History
from .render import ArtifactError, ArtifactInvariantError, write_artifacts
from .replay import ReplayResult, replay


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="combtrail",
        description="Audit beekeeping frame lineage and location consistency offline.",
    )
    parser.add_argument("--version", action="store_true", help="show the installed version")
    commands = parser.add_subparsers(dest="command")

    check = commands.add_parser("check", help="replay a history and print its audit result")
    check.add_argument("input", type=Path, help="UTF-8 JSON history")
    check.add_argument("--format", choices=("text", "json"), default="text")
    check.add_argument("--at", dest="as_of", help="RFC 3339 UTC replay cutoff")

    build = commands.add_parser("build", help="build an evidence bundle for a clean history")
    build.add_argument("input", type=Path, help="UTF-8 JSON history")
    build.add_argument("--out", type=Path, required=True, help="absent or empty output directory")
    build.add_argument("--at", dest="as_of", help="RFC 3339 UTC replay cutoff")
    return parser


def _default_as_of(history: History) -> datetime:
    if history.events:
        return history.events[-1].at
    return datetime(1970, 1, 1, tzinfo=UTC)


def _timestamp(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def _result(history: History, as_of_argument: str | None) -> ReplayResult:
    as_of = (
        parse_timestamp(as_of_argument, "--at")
        if as_of_argument is not None
        else _default_as_of(history)
    )
    return replay(history, as_of)


def _diagnostic_text(result: ReplayResult) -> str:
    return "\n".join(
        f"{item.event_id} [{item.code}] frame={item.frame_id}: {item.message}"
        for item in result.diagnostics
    )


def _check_json(result: ReplayResult) -> str:
    document = {
        "apiary": result.history.apiary,
        "as_of": _timestamp(result.as_of),
        "counts": {
            "diagnostics": len(result.diagnostics),
            "due_frames": len(result.due_frame_ids),
            "events_applied": result.events_applied,
            "events_considered": result.events_considered,
            "frames": len(result.frames),
        },
        "diagnostics": [
            {
                "code": item.code,
                "event_id": item.event_id,
                "frame_id": item.frame_id,
                "message": item.message,
            }
            for item in result.diagnostics
        ],
        "due_frame_ids": list(result.due_frame_ids),
        "status": "contradictions" if result.diagnostics else "clean",
    }
    return json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True)


def _run_check(input_path: Path, output_format: str, as_of: str | None) -> int:
    result = _result(load_history(input_path), as_of)
    if output_format == "json":
        print(_check_json(result))
    elif result.diagnostics:
        print(f"CONTRADICTIONS {len(result.diagnostics)}")
        print(_diagnostic_text(result))
    else:
        print(
            f"OK {result.history.apiary} as-of={_timestamp(result.as_of)} "
            f"frames={len(result.frames)} applied={result.events_applied} "
            f"due={len(result.due_frame_ids)}"
        )
    return 1 if result.diagnostics else 0


def _run_build(input_path: Path, output: Path, as_of: str | None) -> int:
    result = _result(load_history(input_path), as_of)
    if result.diagnostics:
        print(f"CONTRADICTIONS {len(result.diagnostics)}", file=sys.stderr)
        print(_diagnostic_text(result), file=sys.stderr)
        return 1
    written = write_artifacts(result, output)
    print(f"WROTE {len(written)} artifacts to {output}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run CombTrail and return its stable process exit code."""

    parser = _parser()
    arguments = parser.parse_args(argv)
    if cast(bool, arguments.version):
        print(f"combtrail {__version__}")
        return 0
    command = cast(str | None, arguments.command)
    if command is None:
        parser.error("a command is required")
    try:
        if command == "check":
            return _run_check(
                cast(Path, arguments.input),
                cast(str, arguments.format),
                cast(str | None, arguments.as_of),
            )
        return _run_build(
            cast(Path, arguments.input),
            cast(Path, arguments.out),
            cast(str | None, arguments.as_of),
        )
    except ArtifactInvariantError as error:
        print(f"internal error: {error}", file=sys.stderr)
        return 3
    except (InputError, ArtifactError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
