"""Sphinx builds of the shared collections, served from a local copy of the API."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from shared import COLLECTIONS, assert_reads_like, load_expected, page_data


def build(tmp_path: Path, api, body: str, builder: str = "html", conf: str = "") -> Path:
    src = tmp_path / "src"
    src.mkdir()
    (src / "conf.py").write_text(
        'project = "Demo"\nauthor = "Demo"\nextensions = ["sphinx_ookcite"]\n'
        f'ookcite_api_base = "{api.url}"\nookcite_strict = True\n{conf}\n',
        encoding="utf-8",
    )
    (src / "index.rst").write_text(f"Demo\n====\n\n{body}\n", encoding="utf-8")
    out = tmp_path / builder
    subprocess.run(
        [sys.executable, "-m", "sphinx", "-q", "-W", "-b", builder, str(src), str(out)], check=True
    )
    return out


@pytest.mark.parametrize("name", COLLECTIONS)
def test_collection(tmp_path: Path, api, name: str) -> None:
    out = build(tmp_path, api, f".. ookcite-collection:: {api.token(name)}")
    html = (out / "index.html").read_text(encoding="utf-8")
    # Sphinx fills in the citation key, because its pages link to it.
    records = page_data(html)
    expected = load_expected(name)
    for record, wanted in zip(records, expected, strict=True):
        wanted["cite_key"] = wanted["cite_key"] or record["cite_key"]
    assert_reads_like(html, records, expected)
