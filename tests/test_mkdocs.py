"""MkDocs builds of the shared collections, served from a local copy of the API."""

from __future__ import annotations

import subprocess
import sys
from html import unescape
from pathlib import Path

import pytest
from shared import COLLECTIONS, assert_reads_like, load_expected, page_data


def build(tmp_path: Path, api, body: str, options: str = "") -> Path:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "index.md").write_text(f"# Demo\n\n{body}\n", encoding="utf-8")
    (tmp_path / "mkdocs.yml").write_text(
        f"site_name: Demo\nplugins:\n  - ookcite:\n      api_base: {api.url}\n"
        f"      cache_dir: {tmp_path / 'cache'}\n{options}",
        encoding="utf-8",
    )
    subprocess.run(
        [sys.executable, "-m", "mkdocs", "build", "-q", "--strict", "-f", str(tmp_path / "mkdocs.yml")],
        check=True,
    )
    return tmp_path / "site"


@pytest.mark.parametrize("name", COLLECTIONS)
def test_collection(tmp_path: Path, api, name: str) -> None:
    site = build(tmp_path, api, f"```ookcite-collection\ntoken: {api.token(name)}\n```")
    html = (site / "index.html").read_text(encoding="utf-8")
    assert_reads_like(html, page_data(html), load_expected(name))


def test_card_links_quote_the_doi(tmp_path: Path, api) -> None:
    doi = "10.1002/(SICI)1097-4636(199823)43:3<338::AID-JBM16>3.0.CO;2-B"
    site = build(tmp_path, api, f"```ookcite-cite\ntitle: T\ndoi: {doi}\n```")
    html = (site / "index.html").read_text(encoding="utf-8")
    assert 'href="https://doi.org/10.1002/(SICI)1097-4636(199823)43:3%3C338::AID-JBM16%3E' in html
    assert "/app?q=10.1002%2F%28SICI%29" in html


def test_card_bibtex_has_no_commands(tmp_path: Path, api) -> None:
    site = build(
        tmp_path,
        api,
        "```ookcite-cite\ntitle: T}} ^^5cinput @preamble{{\\write18{id}}}\n"
        "authors: Ada Lovelace; Smith and Sons\nyear: 2026\ndoi: 10.1000/a_b\n```",
    )
    html = (site / "index.html").read_text(encoding="utf-8")
    bib = unescape(html.split("<pre><code>")[1].split("</code>")[0])
    assert "^^" not in bib
    assert "@preamble{" not in bib
    assert "\\write" not in bib
    assert "doi = {10.1000/a\\_b}," in bib
    assert "author = {Ada Lovelace and Smith and Sons}," in bib
