"""Create the standalone zipapp and checksums for a built release."""

from __future__ import annotations

import hashlib
import shutil
import tempfile
import zipapp
from pathlib import Path

from combtrail import __version__

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def one(pattern: str) -> Path:
    matches = tuple(DIST.glob(pattern))
    if len(matches) != 1:
        raise RuntimeError(f"expected one {pattern} artifact, found {len(matches)}")
    return matches[0]


def main() -> int:
    wheel = one(f"combtrail-{__version__}-*.whl")
    source = one(f"combtrail-{__version__}.tar.gz")
    zipapp_path = DIST / f"combtrail-{__version__}.pyz"
    checksums = DIST / "SHA256SUMS"
    if zipapp_path.exists() or checksums.exists():
        raise RuntimeError("release assets already exist; start from a clean dist directory")

    with tempfile.TemporaryDirectory(prefix="combtrail-zipapp-") as temporary:
        staging = Path(temporary)
        shutil.copytree(
            ROOT / "src" / "combtrail",
            staging / "combtrail",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        (staging / "__main__.py").write_text(
            "from combtrail.cli import main\n\nraise SystemExit(main())\n",
            encoding="utf-8",
            newline="\n",
        )
        zipapp.create_archive(staging, target=zipapp_path, compressed=True)

    assets = (wheel, source, zipapp_path)
    content = "".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n" for path in assets
    )
    checksums.write_text(content, encoding="ascii", newline="\n")
    print(f"ASSETS_READY version={__version__} files=4")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
