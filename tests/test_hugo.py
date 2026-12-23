"""Hugo builds of the shared collections, served from a local copy of the API."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from html import unescape
from pathlib import Path

import pytest
from shared import (
    COLLECTIONS,
    REPO,
    assert_reads_like,
    assert_shows_bibtex,
    load_expected,
    page_data,
)

MODULE = REPO / "packages" / "hugo-ookcite"
# Hugo does not fetch from this machine unless it is told to.
ENV = {**os.environ, "HUGO_SECURITY_HTTP_URLS": ".*"}


def build(tmp_path: Path, content: str, params: str = "") -> Path:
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
        f'---\ntitle: "Demo"\ndate: 2026-12-13\n{params}---\n\n{content}\n', encoding="utf-8"
    )
    subprocess.run(
        ["hugo", "--source", str(site), "--cacheDir", str(tmp_path / "cache"), "--panicOnWarning"],
        check=True,
        env=ENV,
    )
    return site / "public"


@pytest.mark.parametrize("name", COLLECTIONS)
def test_collection(tmp_path: Path, api, name: str) -> None:
    content = f'{{{{< ookcite-collection token="{api.token(name)}" api_base="{api.url}" >}}}}'
    html = (build(tmp_path, content) / "index.html").read_text(encoding="utf-8")
    assert_reads_like(html, page_data(html), load_expected(name))


COLLECTION = '{{< ookcite-collection token="TOKEN" api_base="API" mode="MODE" >}}'
RICH, COMPONENT, IFRAME = (
    COLLECTION.replace("MODE", mode) for mode in ("rich", "component", "iframe")
)


@pytest.mark.parametrize(
    ("content", "params", "loaded"),
    [
        pytest.param(RICH.replace(' mode="rich"', ""), "", False, id="default"),
        pytest.param(RICH, "", False, id="rich"),
        pytest.param('{{< ookcite-bib token="TOKEN" api_base="API" >}}', "", False, id="bib"),
        pytest.param('{{< ookcite-cite title="T" >}}', "", False, id="cite"),
        pytest.param(COMPONENT, "", True, id="component"),
        pytest.param(IFRAME, "", True, id="iframe"),
        pytest.param(f"{COMPONENT}\n\n{IFRAME}\n\n{RICH}", "", True, id="several"),
        pytest.param(COMPONENT, "ookcite_web_component: false\n", False, id="switched-off"),
        pytest.param(f"{COMPONENT}\n\n{RICH}", "ookcite_web_component: true\n", True, id="on"),
    ],
)
def test_script_of_the_api_is_loaded_only_where_it_is_needed(
    tmp_path: Path, api, content: str, params: str, loaded: bool
) -> None:
    content = content.replace("TOKEN", api.token("antics")).replace("API", api.url)
    html = (build(tmp_path, content, params) / "index.html").read_text(encoding="utf-8")
    local, *others = re.findall(r'<script defer src="([^"]*)"', html)
    assert local.startswith("/ookcite/ookcite-ssg.min.")
    assert others == [f"{api.url}/api/v1/embed/collection.js"] * loaded


def test_script_of_the_api_can_be_loaded_without_a_collection(tmp_path: Path) -> None:
    params = "ookcite_assets: true\nookcite_web_component: true\n"
    html = (build(tmp_path, "No shortcode.", params) / "index.html").read_text(encoding="utf-8")
    assert 'src="https://ookcite-api.turtletech.us/api/v1/embed/collection.js"' in html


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


def test_missing_collection_is_reported(tmp_path: Path, api) -> None:
    token = api.token("missing")
    with pytest.raises(subprocess.CalledProcessError):
        build(tmp_path, f'{{{{< ookcite-collection token="{token}" api_base="{api.url}" >}}}}')


def test_example_site_builds(tmp_path: Path, api) -> None:
    packages = tmp_path / "packages"
    shutil.copytree(MODULE, packages / "hugo-ookcite")
    site = packages / "hugo-ookcite" / "exampleSite"
    page = site / "content" / "_index.md"
    text = page.read_text(encoding="utf-8")
    page.write_text(
        text.replace('token="y5LhzzlOEYdo"', f'token="y5LhzzlOEYdo" api_base="{api.url}"'),
        encoding="utf-8",
    )
    subprocess.run(
        ["hugo", "--source", str(site), "--cacheDir", str(tmp_path / "cache")], check=True, env=ENV
    )
    html = (site / "public" / "index.html").read_text(encoding="utf-8")
    assert "HyperLogLog" in html
    assert "ookcite-card" in html
    assert (site / "public" / "ookcite" / "y5LhzzlOEYdo.bib").is_file()


@pytest.mark.parametrize("name", ["antics", "hostile"])
def test_bibtex_block(tmp_path: Path, api, name: str) -> None:
    site = build(
        tmp_path, f'{{{{< ookcite-bib token="{api.token(name)}" api_base="{api.url}" >}}}}'
    )
    assert_shows_bibtex((site / "index.html").read_text(encoding="utf-8"), name)
