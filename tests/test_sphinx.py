"""Sphinx builds of the shared collections, served from a local copy of the API."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from shared import (
    COLLECTIONS,
    assert_reads_like,
    assert_shows_bibtex,
    load_expected,
    page_data,
)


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


SICI = "10.1002/(SICI)1097-4636(199823)43:3<338::AID-JBM16>3.0.CO;2-B"
SICI_PATH = "10.1002/(SICI)1097-4636(199823)43:3%3C338::AID-JBM16%3E3.0.CO;2-B"


def test_links_quote_dois_and_query_values(tmp_path: Path, api) -> None:
    out = build(
        tmp_path,
        api,
        f":ookcite:`10.1000/a?b#c&d` :ookcite:`two words & more`\n\n"
        f".. ookcite-cite::\n   :title: T\n   :doi: {SICI}\n\n"
        f".. ookcite-collection:: {api.token('hostile')}\n   :mode: iframe\n   :accent: #0d9488\n\n"
        f".. ookcite-collection:: {api.token('hostile')}\n",
    )
    html = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="https://doi.org/10.1000/a%3Fb%23c&amp;d"' in html
    assert "/app?q=two%20words%20%26%20more" in html
    # The card, the title and the badge of the entry.
    assert html.count(f'href="https://doi.org/{SICI_PATH}"') == 3
    assert "accent=%230d9488" in html


def test_accent_cannot_add_declarations(tmp_path: Path, api) -> None:
    with pytest.raises(subprocess.CalledProcessError):
        build(tmp_path, api, ".. ookcite-collection:: Tok123456\n   :accent: red;position:fixed")


def test_filter_without_hits_stays_empty(tmp_path: Path, api) -> None:
    out = build(
        tmp_path, api, f".. ookcite-collection:: {api.token('antics')}\n   :year: 1901\n   :theme: dark"
    )
    html = (out / "index.html").read_text(encoding="utf-8")
    assert page_data(html) == []
    assert "No references." in html
    assert 'data-ook-theme="dark"' in html


@pytest.mark.parametrize("name", ["antics", "hostile"])
def test_bibtex_block(tmp_path: Path, api, name: str) -> None:
    site = build(tmp_path, api, f".. ookcite-bib:: {api.token(name)}")
    assert_shows_bibtex((site / "index.html").read_text(encoding="utf-8"), name)
