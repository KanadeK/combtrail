"""Run CombTrail's three public example paths in fresh processes."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from combtrail.render import ARTIFACT_NAMES

EXAMPLES = Path(__file__).resolve().parent


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def run(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "combtrail", *arguments],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def main() -> int:
    healthy = EXAMPLES / "healthy-history.json"
    contradictory = EXAMPLES / "contradictory-history.json"
    invalid = EXAMPLES / "invalid-history.json"

    checked = run("check", str(healthy), "--at", "2026-01-20T09:00:00Z")
    require(checked.returncode == 0, f"healthy check failed: {checked.stderr}")

    with tempfile.TemporaryDirectory(prefix="combtrail-acceptance-") as temporary:
        root = Path(temporary)
        evidence = root / "evidence"
        built = run(
            "build",
            str(healthy),
            "--at",
            "2026-01-20T09:00:00Z",
            "--out",
            str(evidence),
        )
        require(built.returncode == 0, f"healthy build failed: {built.stderr}")
        require(
            tuple(path.name for path in sorted(evidence.iterdir()))
            == tuple(sorted(ARTIFACT_NAMES)),
            "healthy build did not create the exact artifact set",
        )
        state = json.loads((evidence / "state.json").read_text(encoding="utf-8"))
        require(state["counts"]["events_applied"] == 5, "healthy replay count changed")
        require(state["counts"]["diagnostics"] == 0, "healthy example has diagnostics")

        blocked_output = root / "blocked"
        blocked = run("build", str(contradictory), "--out", str(blocked_output))
        require(blocked.returncode == 1, "contradictory build did not return 1")
        require("SOURCE_MISMATCH" in blocked.stderr, "contradiction was not actionable")
        require(not blocked_output.exists(), "contradictory build left output behind")

    invalid_result = run("check", str(invalid))
    require(invalid_result.returncode == 2, "invalid input did not return 2")
    require("unknown field: apiary_name" in invalid_result.stderr, "invalid field was not named")
    print("EXAMPLES_PASS healthy=0 contradiction=1 invalid=2 artifacts=5")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
