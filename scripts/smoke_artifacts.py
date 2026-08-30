"""Install and execute release artifacts in an isolated environment."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import venv
from pathlib import Path

from combtrail import __version__
from combtrail.render import ARTIFACT_NAMES

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
HEALTHY = ROOT / "examples" / "healthy-history.json"
CONTRADICTORY = ROOT / "examples" / "contradictory-history.json"


def run(*command: str) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["PYTHONUTF8"] = "1"
    return subprocess.run(
        command,
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=environment,
    )


def require_success(result: subprocess.CompletedProcess[str], job: str) -> None:
    if result.returncode != 0:
        raise RuntimeError(f"{job} failed ({result.returncode}): {result.stderr}")


def main() -> int:
    wheel = next(DIST.glob(f"combtrail-{__version__}-*.whl"))
    zipapp_path = DIST / f"combtrail-{__version__}.pyz"
    with tempfile.TemporaryDirectory(prefix="combtrail-smoke-") as temporary:
        root = Path(temporary)
        environment = root / "venv"
        venv.EnvBuilder(with_pip=True).create(environment)
        if sys.platform == "win32":
            python = environment / "Scripts" / "python.exe"
        else:
            python = environment / "bin" / "python"

        installed = run(
            str(python),
            "-m",
            "pip",
            "install",
            "--no-index",
            "--no-deps",
            str(wheel),
        )
        require_success(installed, "clean wheel install")
        version = run(str(python), "-m", "combtrail", "--version")
        require_success(version, "installed version")
        if version.stdout.strip() != f"combtrail {__version__}":
            raise RuntimeError("installed wheel reported the wrong version")

        evidence = root / "wheel-evidence"
        built = run(
            str(python),
            "-m",
            "combtrail",
            "build",
            str(HEALTHY),
            "--out",
            str(evidence),
        )
        require_success(built, "installed wheel build")
        if tuple(path.name for path in sorted(evidence.iterdir())) != tuple(sorted(ARTIFACT_NAMES)):
            raise RuntimeError("installed wheel did not create the exact artifact set")

        zip_version = run(sys.executable, str(zipapp_path), "--version")
        require_success(zip_version, "zipapp version")
        contradiction = run(sys.executable, str(zipapp_path), "check", str(CONTRADICTORY))
        if contradiction.returncode != 1 or "SOURCE_MISMATCH" not in contradiction.stdout:
            raise RuntimeError("zipapp contradiction behavior changed")

    print("ARTIFACT_SMOKE_PASS wheel=clean zipapp=standalone")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
