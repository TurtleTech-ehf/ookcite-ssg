"""Jekyll builds of the shared collections, served from a local copy of the API."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest
from shared import (
    COLLECTIONS,
    REPO,
    SHARED,
    assert_reads_like,
    assert_shows_bibtex,
    load_expected,
    page_data,
)

PLUGIN = REPO / "packages" / "jekyll-ookcite" / "lib"


def build(tmp_path: Path, api, body: str, env: dict[str, str] | None = None) -> Path:
    (tmp_path / "_plugins").mkdir()
    (tmp_path / "_plugins" / "ookcite.rb").write_text(
        f'$LOAD_PATH.unshift("{PLUGIN}")\nrequire "jekyll-ookcite"\n', encoding="utf-8"
    )
    (tmp_path / "_config.yml").write_text(
        f"baseurl: /project\nookcite:\n  api_base: {api.url}\n"
        f"  collections:\n    lab: {api.token('antics')}\n",
        encoding="utf-8",
    )
    (tmp_path / "index.md").write_text(f"---\n---\n\n# Demo\n\n{body}\n", encoding="utf-8")
    subprocess.run(
        ["jekyll", "build", "--quiet"], cwd=tmp_path, check=True, env={**os.environ, **(env or {})}
    )
    return tmp_path / "_site"


@pytest.mark.parametrize("name", COLLECTIONS)
def test_collection(tmp_path: Path, api, name: str) -> None:
    site = build(tmp_path, api, f"{{% ookcite_collection {api.token(name)} %}}")
    html = (site / "index.html").read_text(encoding="utf-8")
    assert_reads_like(html, page_data(html), load_expected(name))


@pytest.mark.parametrize("tag", ["ookcite_collection", "ookcite_bib"])
def test_bib_download_is_where_the_page_says(tmp_path: Path, api, tag: str) -> None:
    site = build(tmp_path, api, f"{{% {tag} lab %}}")
    html = (site / "index.html").read_text(encoding="utf-8")
    (href,) = re.findall(r'href="([^"]+\.bib)"', html)
    assert href.startswith("/project/")
    exported = (SHARED / "collections" / "antics.bib").read_text(encoding="utf-8")
    assert (site / href.removeprefix("/project/")).read_text(encoding="utf-8") == exported


def test_second_build_works_in_the_c_locale(tmp_path: Path, api) -> None:
    body = "{% ookcite_collection lab %}\n\n{% ookcite_bib lab %}"
    build(tmp_path, api, body)
    subprocess.run(
        ["jekyll", "build", "--quiet"],
        cwd=tmp_path,
        check=True,
        env={**os.environ, "LC_ALL": "C", "LANG": "C"},
    )
    assert "Frédéric Meunier" in (tmp_path / "_site" / "index.html").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ["antics", "hostile"])
def test_bibtex_block(tmp_path: Path, api, name: str) -> None:
    site = build(tmp_path, api, f"{{% ookcite_bib {api.token(name)} %}}")
    assert_shows_bibtex((site / "index.html").read_text(encoding="utf-8"), name)
