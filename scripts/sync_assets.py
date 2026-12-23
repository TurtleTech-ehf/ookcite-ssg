#!/usr/bin/env python3
"""Synchronize the shared packages/core files into every SSG adapter package."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE_SRC = ROOT / "packages" / "core" / "src"
CORE_PY = ROOT / "packages" / "core" / "python" / "records.py"

TARGETS = [
    ROOT / "packages" / "sphinx-ookcite" / "src" / "sphinx_ookcite" / "_static",
    ROOT / "packages" / "mkdocs-ookcite" / "src" / "mkdocs_ookcite" / "_static",
    ROOT / "packages" / "hugo-ookcite" / "assets" / "ookcite",
    ROOT / "packages" / "jekyll-ookcite" / "assets",
    ROOT / "packages" / "js-ssg" / "assets",
    ROOT / "packages" / "quarto-ookcite" / "_extensions" / "ookcite" / "assets",
    ROOT / "packages" / "wordpress-ookcite" / "assets",
]

PY_TARGETS = [
    ROOT / "packages" / "sphinx-ookcite" / "src" / "sphinx_ookcite" / "_records.py",
    ROOT / "packages" / "mkdocs-ookcite" / "src" / "mkdocs_ookcite" / "_records.py",
]


def main() -> None:
    files = [CORE_SRC / "ookcite-ssg.css", CORE_SRC / "ookcite-ssg.js"]
    for src in [*files, CORE_PY]:
        if not src.is_file():
            raise SystemExit(f"Missing core asset: {src}")
    for dest_dir in TARGETS:
        dest_dir.mkdir(parents=True, exist_ok=True)
        for src in files:
            shutil.copy2(src, dest_dir / src.name)
            print(f"synced {src.name} -> {dest_dir.relative_to(ROOT)}")
    for dest in PY_TARGETS:
        shutil.copy2(CORE_PY, dest)
        print(f"synced {CORE_PY.name} -> {dest.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
