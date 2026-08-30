"""Run the complete local and CI release gate."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENERATED_DIRECTORIES = (ROOT / "dist", ROOT / "build")


def run(*command: str) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True, env=os.environ.copy())


def main() -> int:
    for directory in GENERATED_DIRECTORIES:
        if directory.exists():
            shutil.rmtree(directory)

    run("uv", "sync", "--frozen", "--extra", "dev")
    run("uv", "run", "ruff", "check", ".")
    run("uv", "run", "ruff", "format", "--check", ".")
    run("uv", "run", "mypy", "src", "tests", "examples/run_examples.py", "scripts")
    with tempfile.TemporaryDirectory(prefix="combtrail-release-gate-") as temporary:
        run(
            "uv",
            "run",
            "pytest",
            "--cov=combtrail",
            "--cov-branch",
            "--cov-report=term-missing",
            "--cov-fail-under=90",
            "--basetemp",
            str(Path(temporary) / "pytest"),
            "-p",
            "no:cacheprovider",
        )
        run(
            "uv",
            "run",
            "pip-audit",
            "--skip-editable",
            "--progress-spinner",
            "off",
            "--cache-dir",
            str(Path(temporary) / "pip-audit-cache"),
        )
    run("uv", "run", "python", "examples/run_examples.py")
    run("uv", "run", "python", "-m", "build", "--outdir", "dist")
    run("uv", "run", "python", "scripts/prepare_release_assets.py")
    run("uv", "run", "python", "scripts/inspect_archives.py")
    run("uv", "run", "python", "scripts/smoke_artifacts.py")
    print("RELEASE_GATE_PASS", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
