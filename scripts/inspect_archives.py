"""Check release archives and their declared checksums."""

from __future__ import annotations

import hashlib
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

from combtrail import __version__

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def safe_names(names: list[str]) -> None:
    for name in names:
        path = PurePosixPath(name)
        require(not path.is_absolute(), f"archive has absolute path: {name}")
        require(".." not in path.parts, f"archive has traversal path: {name}")
        require("\\" not in name, f"archive has non-portable path: {name}")


def main() -> int:
    wheel = next(DIST.glob(f"combtrail-{__version__}-*.whl"))
    source = DIST / f"combtrail-{__version__}.tar.gz"
    zipapp_path = DIST / f"combtrail-{__version__}.pyz"
    checksum_path = DIST / "SHA256SUMS"

    with zipfile.ZipFile(wheel) as archive:
        wheel_names = archive.namelist()
    safe_names(wheel_names)
    require("combtrail/cli.py" in wheel_names, "wheel is missing the CLI")
    require("combtrail/py.typed" in wheel_names, "wheel is missing the typing marker")
    require(not any("tests/" in name for name in wheel_names), "wheel contains tests")

    with tarfile.open(source, "r:gz") as archive:
        source_names = archive.getnames()
    safe_names(source_names)
    prefix = f"combtrail-{__version__}/"
    require(prefix + "README.md" in source_names, "sdist is missing README.md")
    require(prefix + "LICENSE" in source_names, "sdist is missing LICENSE")
    require(prefix + "src/combtrail/cli.py" in source_names, "sdist is missing the CLI")

    with zipfile.ZipFile(zipapp_path) as archive:
        zipapp_names = archive.namelist()
    safe_names(zipapp_names)
    require("__main__.py" in zipapp_names, "zipapp is missing its entry point")
    require("combtrail/cli.py" in zipapp_names, "zipapp is missing the CLI")

    checksum_lines = checksum_path.read_text(encoding="ascii").splitlines()
    require(len(checksum_lines) == 3, "SHA256SUMS must contain three assets")
    for line in checksum_lines:
        digest, name = line.split("  ", maxsplit=1)
        asset = DIST / name
        require(asset.is_file(), f"checksum names missing asset: {name}")
        require(hashlib.sha256(asset.read_bytes()).hexdigest() == digest, f"bad checksum: {name}")

    print("ARCHIVES_PASS wheel=1 sdist=1 zipapp=1 checksums=3")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
