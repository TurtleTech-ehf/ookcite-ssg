"""Links between pages, later builds and other formats of the Sphinx extension."""

from __future__ import annotations

import json
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import pytest
from shared import parse_page

KEY = "goswami2026"
ENTRY = {"citation_key": KEY, "title": "First title", "authors": [{"given": "R.", "family": "Goswami"}]}


class Site:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.src = root / "src"
        (self.src / "snapshots").mkdir(parents=True)
        self.write_collection(ENTRY)
        self.conf()

    def conf(self, extra: str = "") -> None:
        (self.src / "conf.py").write_text(
            'project = "Demo"\nauthor = "Demo"\nextensions = ["sphinx_ookcite"]\n'
            'ookcite_collections = {"refs": "DemoTok123"}\nookcite_snapshot_dir = "snapshots"\n'
            f"ookcite_offline = True\nookcite_strict = True\n{extra}\n",
            encoding="utf-8",
        )

    def write_collection(self, *entries: dict[str, object]) -> None:
        payload = {"name": "Refs", "entries": [{"metadata": entry} for entry in entries]}
        for token in ("DemoTok123", "OtherTok123"):
            (self.src / "snapshots" / f"{token}.json").write_text(json.dumps(payload), encoding="utf-8")
            (self.src / "snapshots" / f"{token}.bib").write_text("@misc{x,\n  refs = {1\x1f2},\n}\n", encoding="utf-8")

    def page(self, name: str, body: str) -> None:
        path = self.src / f"{name}.rst"
        path.parent.mkdir(exist_ok=True)
        path.write_text(f"{name}\n{'=' * len(name)}\n\n{body}\n", encoding="utf-8")

    def build(self, builder: str = "html") -> Path:
        out = self.root / builder
        command = [sys.executable, "-m", "sphinx", "-q", "-W", "-b", builder]
        doctrees = str(self.root / "doctrees")
        subprocess.run([*command, "-d", doctrees, str(self.src), str(out)], check=True)
        return out


@pytest.fixture
def site(tmp_path: Path) -> Site:
    return Site(tmp_path)


TOC = ".. toctree::\n\n   sub/cites\n   list\n"


def test_a_citation_leads_to_the_page_that_lists_it(site: Site) -> None:
    site.page("index", TOC)
    site.page("sub/cites", f"See :ookcite:`{KEY}`.")
    site.page("list", ".. ookcite-bibliography::\n   :all:\n")
    out = site.build()
    cites = (out / "sub" / "cites.html").read_text(encoding="utf-8")
    listing = (out / "list.html").read_text(encoding="utf-8")
    assert f'href="../list.html#ookcite-ref-{KEY}"' in cites
    assert f'id="ookcite-ref-{KEY}"' in listing
    # The way back, in the page and in the data the browser draws the list from.
    back = f"sub/cites.html#ookcite-cite-{KEY}-1"
    assert f'href="{back}"' in listing
    assert json.loads(parse_page(listing).data[0])[0]["backlinks"] == [back]
    assert f'id="ookcite-cite-{KEY}-1"' in cites


def test_a_citation_that_no_page_lists_leads_to_the_source(site: Site) -> None:
    site.write_collection({**ENTRY, "doi": "10.1000/xyz"}, {"citation_key": "nolink", "title": "T"})
    site.page("index", f"See :ookcite:`{KEY}` and :ookcite:`nolink`.")
    html = (site.build() / "index.html").read_text(encoding="utf-8")
    assert "#ookcite-ref-" not in html
    assert 'href="https://doi.org/10.1000/xyz"' in html
    assert 'href="https://ookcite.turtletech.us/shared/DemoTok123"' in html


def test_a_collection_on_the_page_is_a_list_too(site: Site) -> None:
    site.page("index", f"See :ookcite:`{KEY}`.\n\n.. ookcite-collection:: refs\n")
    html = (site.build() / "index.html").read_text(encoding="utf-8")
    assert f'href="#ookcite-ref-{KEY}"' in html


def test_the_pdf_keeps_the_references_of_every_page(site: Site) -> None:
    site.page("index", TOC)
    site.page("sub/cites", f"See :ookcite:`{KEY}`.\n\n.. ookcite-bibliography::\n")
    site.page("list", f"Not listed here: :ookcite:`{KEY}`.")
    tex = (site.build("latex") / "demo.tex").read_text(encoding="utf-8")
    assert f"\\bibitem{{{KEY}}}" in tex
    assert tex.count(f"\\cite{{{KEY}}}") == 1


@pytest.mark.parametrize("token", ["refs", "OtherTok123"])
def test_a_later_build_shows_the_changed_collection(site: Site, token: str) -> None:
    site.page("index", f".. ookcite-collection:: {token}\n")
    assert "First title" in (site.build() / "index.html").read_text(encoding="utf-8")
    site.write_collection({**ENTRY, "title": "Second title"})
    assert "Second title" in (site.build() / "index.html").read_text(encoding="utf-8")


def test_prerendering_can_be_turned_off(site: Site) -> None:
    site.page("index", ".. ookcite-collection:: refs\n   :prerender: false\n")
    html = (site.build() / "index.html").read_text(encoding="utf-8")
    assert "First title" not in html
    assert 'data-ook-token="DemoTok123"' in html


def test_epub_pages_are_well_formed(site: Site) -> None:
    site.conf('version = "1"\ncopyright = "2026"\nepub_show_urls = "no"')
    site.write_collection({**ENTRY, "title": "A <!--<script> & B", "doi": "10.1000/x", "journal": "J", "date": {"year": 2020}})
    site.page(
        "index",
        f"See :ookcite:`{KEY}`.\n\n.. ookcite-collection:: refs\n\n"
        ".. ookcite-collection:: refs\n   :prerender: false\n\n"
        ".. ookcite-bib:: refs\n\n.. ookcite-cite::\n   :title: T\n   :doi: 10.1000/x\n\n"
        ".. ookcite-bibliography::\n",
    )
    (book,) = site.build("epub").glob("*.epub")
    with zipfile.ZipFile(book) as archive:
        page = ElementTree.fromstring(archive.read("index.xhtml"))
    assert "First" not in "".join(page.itertext())
    assert "A <!--<script> & B" in "".join(page.itertext())


def test_a_broken_citation_file_is_reported_where_it_is_used(site: Site) -> None:
    pytest.importorskip("yaml")
    (site.src / "CITATION.cff").write_text("title: [\n", encoding="utf-8")
    site.page("index", ".. ookcite-cite::\n   :cff: CITATION.cff\n")
    command = [sys.executable, "-m", "sphinx", "-q", "-b", "html", str(site.src), str(site.root / "o")]
    done = subprocess.run(command, check=True, capture_output=True, text=True)
    assert "index.rst:4: ERROR: CITATION.cff is not valid YAML" in done.stderr


@pytest.mark.parametrize(("builder", "name"), [("man", "demo.1"), ("texinfo", "demo.texi"), ("text", "index.txt")])
def test_other_formats_name_the_references(site: Site, builder: str, name: str) -> None:
    site.conf('man_pages = [("index", "demo", "Demo", ["Demo"], 1)]')
    site.page(
        "index",
        f"See :ookcite:`{KEY}` and :ookcite:`10.1000/xyz`.\n\n.. ookcite-collection:: refs\n\n"
        ".. ookcite-bib:: refs\n\n.. ookcite-cite::\n   :title: Card title\n\n.. ookcite-bibliography::\n",
    )
    text = (site.build(builder) / name).read_text(encoding="utf-8")
    assert text.count("First title") == 2
    assert "Card title" in text
    assert "R. Goswami" in text
    assert "10.1000/xyz" in text
    assert "ookcite-ref-" not in text


def test_search_engines_get_what_the_page_shows(site: Site) -> None:
    site.write_collection({**ENTRY, "year": 2020}, {**ENTRY, "citation_key": "b", "title": "Hidden", "year": 2021})
    site.page("index", ".. ookcite-collection:: refs\n   :year: 2020\n")
    html = (site.build() / "index.html").read_text(encoding="utf-8")
    assert "First title" in html
    assert "Hidden" not in html
