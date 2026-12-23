"""MkDocs builds of the shared collections, served from a local copy of the API."""

from __future__ import annotations

import subprocess
import sys
from html import unescape
from pathlib import Path

import pytest
from shared import (
    COLLECTIONS,
    assert_reads_like,
    assert_shows_bibtex,
    load_expected,
    page_data,
)


def build(tmp_path: Path, api, body: str, options: str = "", *, strict: bool = True) -> Path:
    (tmp_path / "docs").mkdir(parents=True)
    (tmp_path / "docs" / "index.md").write_text(f"# Demo\n\n{body}\n", encoding="utf-8")
    (tmp_path / "mkdocs.yml").write_text(
        f"site_name: Demo\nplugins:\n  - ookcite:\n      api_base: {api.url}\n"
        f"      cache_dir: {tmp_path / 'cache'}\n{options}",
        encoding="utf-8",
    )
    subprocess.run(
        [
            *(sys.executable, "-m", "mkdocs", "build"),
            *(["--strict"] if strict else []),
            *("-f", str(tmp_path / "mkdocs.yml")),
        ],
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


def test_a_longer_fence_shows_the_block_as_text(tmp_path: Path, api) -> None:
    block = f"```ookcite-collection\ntoken: {api.token('antics')}\n```"
    site = build(tmp_path, api, f"````markdown\n{block}\n````\n\n~~~\n{block}\n~~~\n\n!!! note\n\n    text")
    html = (site / "index.html").read_text(encoding="utf-8")
    assert "ookcite-shell" not in html
    assert html.count("token: shared-antics") == 2
    site = build(tmp_path / "again", api, f"{block}\n\n- item\n\n  ```ookcite-cite\n  title: In a list\n  ```")
    html = (site / "index.html").read_text(encoding="utf-8")
    assert "ookcite-shell" in html
    assert "ookcite-card" in html


def test_jsonld_can_be_turned_off(tmp_path: Path, api) -> None:
    block = f"```ookcite-collection\ntoken: {api.token('antics')}\n```"
    for flag in ("true", "false"):
        site = build(tmp_path / flag, api, block, options=f"      emit_jsonld: {flag}\n")
        html = (site / "index.html").read_text(encoding="utf-8")
        assert ('"@type": "ScholarlyArticle"' in html) == (flag == "true")


def test_missing_collection_is_reported_and_links_to_the_api(tmp_path: Path, api) -> None:
    block = f"```ookcite-collection\ntoken: {api.token('missing')}\n```"
    with pytest.raises(subprocess.CalledProcessError):
        build(tmp_path / "strict", api, block)
    site = build(tmp_path / "lax", api, block, strict=False)
    html = (site / "index.html").read_text(encoding="utf-8")
    assert f'href="{api.url}/api/v1/shared/shared-missing/export.bib"' in html


def test_damaged_cache_is_read_again(tmp_path: Path, api) -> None:
    (tmp_path / "cache").mkdir()
    (tmp_path / "cache" / "shared-antics.json").write_text('{"name": "cut o', encoding="utf-8")
    site = build(tmp_path, api, f"```ookcite-collection\ntoken: {api.token('antics')}\n```")
    assert "HyperLogLog" in (site / "index.html").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ["antics", "hostile"])
def test_bibtex_block(tmp_path: Path, api, name: str) -> None:
    site = build(tmp_path, api, f"```ookcite-bib\ntoken: {api.token(name)}\n```")
    assert_shows_bibtex((site / "index.html").read_text(encoding="utf-8"), name)
