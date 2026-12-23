"""Hugo builds of the shared collections, served from a local copy of the API."""

from __future__ import annotations

import shutil
import subprocess
from html import unescape
from pathlib import Path

import pytest
from shared import COLLECTIONS, REPO, assert_reads_like, load_expected, page_data

MODULE = REPO / "packages" / "hugo-ookcite"


def build(tmp_path: Path, content: str) -> Path:
    site = tmp_path / "site"
    (site / "content").mkdir(parents=True)
    (site / "layouts").mkdir()
    (site / "themes").mkdir()
    shutil.copytree(MODULE, site / "themes" / "hugo-ookcite")
    shutil.copy(MODULE / "exampleSite" / "layouts" / "index.html", site / "layouts" / "index.html")
    (site / "hugo.toml").write_text(
        'baseURL = "https://example.org/"\ntheme = "hugo-ookcite"\n'
        'disableKinds = ["taxonomy", "term", "RSS", "sitemap", "404"]\n'
        '[caches.getresource]\ndir = ":cacheDir/ookcite"\nmaxAge = 0\n',
        encoding="utf-8",
    )
    (site / "content" / "_index.md").write_text(
        f'---\ntitle: "Demo"\ndate: 2026-12-13\n---\n\n{content}\n', encoding="utf-8"
    )
    subprocess.run(
        ["hugo", "--source", str(site), "--cacheDir", str(tmp_path / "cache"), "--panicOnWarning"],
        check=True,
    )
    return site / "public"


@pytest.mark.parametrize("name", COLLECTIONS)
def test_collection(tmp_path: Path, api, name: str) -> None:
    content = f'{{{{< ookcite-collection token="{api.token(name)}" api_base="{api.url}" >}}}}'
    html = (build(tmp_path, content) / "index.html").read_text(encoding="utf-8")
    assert_reads_like(html, page_data(html), load_expected(name))


def test_card_links_quote_the_doi(tmp_path: Path) -> None:
    html = (
        build(tmp_path, '{{< ookcite-cite title="T" doi="10.1000/a?b#c<d>" >}}') / "index.html"
    ).read_text(encoding="utf-8")
    assert 'href="https://doi.org/10.1000/a%3Fb%23c%3Cd%3E"' in html
    assert "app?q=10.1000%2fa%3fb%23c%3cd%3e" in html.lower().replace("%2F", "%2f")


def test_card_bibtex_has_no_commands(tmp_path: Path) -> None:
    card = (
        '{{< ookcite-cite title="100% of $x_1$ & {DNA} ^^5cinput \\\\input{x}" authors="A # B" '
        'year="2026" url="https://example.org/~a%20b?c=1&d#e" >}}'
    )
    html = (build(tmp_path, card) / "index.html").read_text(encoding="utf-8")
    bib = unescape(html.split("<pre><code>")[1].split("</code>")[0])
    assert bib == (
        "@misc{ref2026,\n"
        "  title = {{100 of \\$x\\_1\\$ \\& DNA "
        "\\textasciicircum{}\\textasciicircum{}5cinput inputx}},\n"
        "  author = {A \\# B},\n"
        "  year = {2026},\n"
        "  url = {https://example.org/\\%7Ea\\%20b?c=1\\&d\\#e},\n}"
    )
