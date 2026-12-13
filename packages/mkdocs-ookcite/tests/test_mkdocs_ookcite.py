"""End-to-end MkDocs build test for mkdocs-ookcite."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_mkdocs_build_renders_collection_bib_and_card(tmp_path: Path) -> None:
    cache_dir = tmp_path / ".ookcite_cache"
    cache_dir.mkdir()
    (cache_dir / "DemoTok123.json").write_text(
        json.dumps(
            {
                "name": "MkDocs Demo Refs",
                "entries": [
                    {
                        "title": "Fast Citations in MkDocs",
                        "authors": ["Rohit Goswami"],
                        "year": 2026,
                        "venue": "JOSS",
                        "doi": "10.21105/joss.00001",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (cache_dir / "DemoTok123.bib").write_text(
        "@article{goswami2026fast,\n  title = {{Fast Citations in MkDocs}},\n  year = {2026},\n}\n",
        encoding="utf-8",
    )

    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "index.md").write_text(
        "# Home\n\n"
        "```ookcite-collection\n"
        "token: refs\n"
        "group: year\n"
        "```\n\n"
        "```ookcite-bib\n"
        "token: refs\n"
        "```\n\n"
        "```ookcite-cite\n"
        "title: Demo Tool\n"
        "authors: Rohit Goswami\n"
        "year: 2026\n"
        "doi: 10.5281/zenodo.123456\n"
        "```\n",
        encoding="utf-8",
    )
    (tmp_path / "mkdocs.yml").write_text(
        "site_name: Demo\n"
        "plugins:\n"
        "  - ookcite:\n"
        "      collections:\n"
        "        refs: DemoTok123\n"
        f"      cache_dir: {cache_dir}\n"
        "      offline: true\n",
        encoding="utf-8",
    )

    subprocess.run(
        [sys.executable, "-m", "mkdocs", "build", "-f", str(tmp_path / "mkdocs.yml"), "-d", str(tmp_path / "site")],
        check=True,
    )

    html = (tmp_path / "site" / "index.html").read_text(encoding="utf-8")
    assert "MkDocs Demo Refs" in html
    assert "Fast Citations in MkDocs" in html
    assert "ookcite-bib-block" in html
    assert "ookcite-card" in html
    assert (tmp_path / "site" / "assets" / "ookcite" / "refs.bib").is_file()
    assert (tmp_path / "site" / "assets" / "ookcite" / "ookcite-ssg.js").is_file()
