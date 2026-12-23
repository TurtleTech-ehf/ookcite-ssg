"""Comprehensive SOTA tests for sphinx-ookcite."""

from __future__ import annotations

import io
import json
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

import pytest
from docutils import nodes
from sphinx.application import Sphinx

from sphinx_ookcite import __version__
from sphinx_ookcite.cff import load_citation_cff
from sphinx_ookcite.client import (
    CollectionEntry,
    _fetch_text,
    _SameOriginRedirect,
    _urlopen,
    parse_shared_payload,
    resolve_token,
    validate_token,
)
from sphinx_ookcite.directives import _lock_base, resolve_citation_cff
from sphinx_ookcite.nodes import (
    OokCiteBibNode,
    OokCiteCollectionNode,
    OokCiteInlineNode,
    _http_url,
    _render_entry_html,
    _render_rich_shell,
    visit_bib_latex,
    visit_collection_html,
    visit_collection_latex,
    visit_inline_latex,
)

SAMPLE_COLLECTION = {
    "name": "FemtoLab Sample",
    "description": "Ultrafast spectroscopy references",
    "entries": [
        {
            "cite_key": "goswami2026thermal",
            "title": "Ultrafast Thermal Lens Spectroscopy",
            "authors": ["Debabrata Goswami", "Rohit Goswami"],
            "year": 2026,
            "venue": "Journal of Molecular Liquids",
            "doi": "10.1016/j.molliq.2026.129516",
            "oa_pdf_url": "https://example.org/paper.pdf",
            "abstract": "Measurement of ultrafast thermal lensing.",
            "tags": ["ultrafast", "thermal-lens"],
        },
        {
            "cite_key": "researcher2024study",
            "title": "Earlier Study",
            "authors": ["A. Researcher"],
            "year": 2024,
            "venue": "Phys. Rev. A",
            "tags": ["theory"],
        },
    ],
}

SAMPLE_BIB = (
    "@article{goswami2026thermal,\n"
    "  title = {{Ultrafast Thermal Lens Spectroscopy}},\n"
    "  author = {Debabrata Goswami and Rohit Goswami},\n"
    "  journal = {Journal of Molecular Liquids},\n"
    "  year = {2026},\n"
    "  doi = {10.1016/j.molliq.2026.129516},\n"
    "}\n"
)


def _seed_snapshot(snap_dir: Path, token: str) -> None:
    snap_dir.mkdir(parents=True, exist_ok=True)
    (snap_dir / f"{token}.json").write_text(json.dumps(SAMPLE_COLLECTION), encoding="utf-8")
    (snap_dir / f"{token}.bib").write_text(SAMPLE_BIB, encoding="utf-8")


def _build(srcdir: Path, outdir: Path, doctreedir: Path, builder: str = "html") -> Sphinx:
    app = Sphinx(
        srcdir=str(srcdir),
        confdir=str(srcdir),
        outdir=str(outdir),
        doctreedir=str(doctreedir),
        buildername=builder,
        status=None,
        warning=None,
    )
    app.build()
    return app


def test_token_and_alias_resolution() -> None:
    assert validate_token("https://ookcite.turtletech.us/shared/Jtd6OVj5WL6W") == "Jtd6OVj5WL6W"
    alias, tok = resolve_token("femto", {"femto": "MIBWB7dXfZki"})
    assert alias == "femto"
    assert tok == "MIBWB7dXfZki"
    with pytest.raises(ValueError):
        validate_token("../bad")


def test_payload_exports_bibtex_csl_jsonld() -> None:
    col = parse_shared_payload("Tok123456", SAMPLE_COLLECTION, bibtex_export=SAMPLE_BIB)
    assert col.count == 2
    assert "@article{goswami2026thermal," in col.to_bibtex()
    csl = json.loads(col.to_csl_json())
    assert csl[0]["DOI"] == "10.1016/j.molliq.2026.129516"
    ld = col.to_jsonld()
    assert ld["@type"] == "ItemList"
    assert ld["numberOfItems"] == 2
    assert col.find_entry("goswami2026thermal") is not None
    assert col.find_entry("10.1016/j.molliq.2026.129516") is not None


def test_citation_cff_parsing(tmp_path: Path) -> None:
    cff = tmp_path / "CITATION.cff"
    cff.write_text(
        'cff-version: 1.2.0\ntitle: "DemoPkg"\nversion: "1.0.0"\n'
        'date-released: 2026-01-01\ndoi: "10.5281/zenodo.999999"\n'
        "authors:\n  - family-names: Goswami\n    given-names: Rohit\n",
        encoding="utf-8",
    )
    meta = load_citation_cff(cff)
    assert meta.title == "DemoPkg"
    assert meta.doi == "10.5281/zenodo.999999"
    assert meta.to_jsonld()["@type"] == "SoftwareSourceCode"


def test_sota_full_sphinx_html_build_with_bib_sync_citations_and_facets(tmp_path: Path) -> None:
    src = tmp_path / "src"
    out = tmp_path / "out"
    doctree = tmp_path / "doctree"
    src.mkdir()
    _seed_snapshot(src / "_snapshots", "SampleTok123")

    (src / "CITATION.cff").write_text(
        'cff-version: 1.2.0\ntitle: "DemoPkg"\nversion: "0.2.0"\n'
        'date-released: 2026-01-15\ndoi: "10.5281/zenodo.123456"\n'
        "authors:\n  - family-names: Goswami\n    given-names: Rohit\n",
        encoding="utf-8",
    )
    (src / "conf.py").write_text(
        'project = "Demo"\n'
        'extensions = ["sphinx_ookcite"]\n'
        'html_theme = "alabaster"\n'
        'ookcite_collections = {"femto": "SampleTok123"}\n'
        'ookcite_snapshot_dir = "_snapshots"\n'
        "ookcite_offline = True\n"
        "ookcite_sync_bibtex = True\n"
        'ookcite_bib_dir = "_synced_bibs"\n',
        encoding="utf-8",
    )
    (src / "index.rst").write_text(
        "Demo\n====\n\n.. toctree::\n\n   refs\n   plain\n",
        encoding="utf-8",
    )
    (src / "plain.rst").write_text("Plain\n=====\n\nNo citations here.\n", encoding="utf-8")
    (src / "refs.rst").write_text(
        "References\n==========\n\n"
        "As shown in :ookcite:`femto:goswami2026thermal` and "
        ":ookcite:`10.1016/j.molliq.2026.129516`.\n\n"
        ".. ookcite-collection:: femto\n"
        "   :group: year\n"
        "   :facets: true\n\n"
        ".. ookcite-collection:: femto\n"
        "   :oa-only: true\n"
        "   :mode: component\n\n"
        ".. ookcite-collection:: femto\n"
        "   :mode: iframe\n\n"
        ".. ookcite-bib:: femto\n"
        "   :collapsed: true\n\n"
        ".. ookcite-bibliography::\n"
        "   :title: Cited on This Page\n\n"
        ".. ookcite-cite::\n"
        "   :cff: CITATION.cff\n"
        "   :collection: femto\n",
        encoding="utf-8",
    )

    _build(src, out, doctree, builder="html")

    refs_html = (out / "refs.html").read_text(encoding="utf-8")
    plain_html = (out / "plain.html").read_text(encoding="utf-8")

    # Synced .bib written in srcdir + emitted into _static/ookcite/
    assert (src / "_synced_bibs" / "femto.bib").is_file()
    assert "@article{goswami2026thermal," in (out / "_static" / "ookcite" / "femto.bib").read_text()
    assert (out / "_static" / "ookcite" / "femto.csl.json").is_file()

    # Inline citation resolved with popover + anchor jump + backlink in bibliography
    assert "Goswami &amp; Goswami, 2026" in refs_html
    assert 'data-ook-title="Ultrafast Thermal Lens Spectroscopy"' in refs_html
    assert 'href="#ookcite-ref-goswami2026thermal"' in refs_html
    assert "Cited on This Page" in refs_html
    assert "&#8617;" in refs_html

    # Rich faceted JSON payload, component mode, iframe mode, bib block, card, JSON-LD
    assert 'data-ook-data="1"' in refs_html
    assert '<ookcite-collection token="SampleTok123"' in refs_html
    assert "/api/v1/shared/SampleTok123/embed" in refs_html
    assert "ookcite-bib-block" in refs_html
    assert "ookcite-card" in refs_html
    assert '"@type": "ItemList"' in refs_html
    assert '"@type": "SoftwareSourceCode"' in refs_html

    # Lazy per-page asset injection
    assert "ookcite-ssg.js" in refs_html
    assert "ookcite-ssg.css" in refs_html
    assert "ookcite-ssg.js" not in plain_html
    assert "ookcite-ssg.css" not in plain_html


def test_script_of_the_api_is_loaded_only_where_it_is_needed(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    _seed_snapshot(src / "_snapshots", "SampleTok123")
    (src / "conf.py").write_text(
        'project = "Demo"\n'
        'extensions = ["sphinx_ookcite"]\n'
        'ookcite_collections = {"femto": "SampleTok123"}\n'
        'ookcite_snapshot_dir = "_snapshots"\n'
        "ookcite_offline = True\n",
        encoding="utf-8",
    )
    modes = ("component", "iframe", "rich", "static")
    toctree = "".join(f"   {mode}\n" for mode in (*modes, "bib"))
    (src / "index.rst").write_text(f"Demo\n====\n\n.. toctree::\n\n{toctree}", encoding="utf-8")
    (src / "bib.rst").write_text("Refs\n====\n\n.. ookcite-bib:: femto\n", encoding="utf-8")
    for mode in modes:
        (src / f"{mode}.rst").write_text(
            f"Refs\n====\n\n.. ookcite-collection:: femto\n   :mode: {mode}\n", encoding="utf-8"
        )
    out = tmp_path / "out"
    _build(src, out, tmp_path / "doctree", builder="html")
    pages = {page.stem: page.read_text(encoding="utf-8") for page in out.glob("*.html")}
    assert {name for name, html in pages.items() if "embed/collection.js" in html} == {
        "component",
        "iframe",
    }
    assert {name for name, html in pages.items() if "ookcite-ssg.js" in html} == {*modes, "bib"}


def test_latex_and_text_builders_and_offline_graceful_fallback(tmp_path: Path) -> None:
    src = tmp_path / "src"
    doctree = tmp_path / "doctree"
    src.mkdir()
    _seed_snapshot(src / "_snapshots", "SampleTok123")

    (src / "conf.py").write_text(
        'project = "Demo"\n'
        'extensions = ["sphinx_ookcite"]\n'
        'ookcite_collections = {"femto": "SampleTok123"}\n'
        'ookcite_snapshot_dir = "_snapshots"\n'
        "ookcite_offline = True\n",
        encoding="utf-8",
    )
    (src / "index.rst").write_text(
        "Refs\n====\n\n"
        "See :ookcite:`goswami2026thermal`.\n\n"
        ".. ookcite-bibliography::\n\n"
        ".. ookcite-bib:: femto\n",
        encoding="utf-8",
    )

    out_tex = tmp_path / "out_tex"
    _build(src, out_tex, doctree, builder="latex")
    tex = next(out_tex.glob("*.tex")).read_text(encoding="utf-8")
    assert r"\cite{goswami2026thermal}" in tex
    assert r"\begin{thebibliography}" in tex

    # Graceful offline fallback for unknown token when strict=False
    src2 = tmp_path / "src2"
    src2.mkdir()
    (src2 / "conf.py").write_text(
        'project = "Demo2"\nextensions = ["sphinx_ookcite"]\nookcite_strict = False\n',
        encoding="utf-8",
    )
    (src2 / "index.rst").write_text(
        "Offline\n=======\n\n.. ookcite-collection:: UnknownTok99\n",
        encoding="utf-8",
    )
    with patch("sphinx_ookcite.client._urlopen", side_effect=urllib.error.URLError("offline")):
        _build(src2, tmp_path / "out2", tmp_path / "dt2", builder="html")
    assert "UnknownTok99" in (tmp_path / "out2" / "index.html").read_text(encoding="utf-8")


class _Encoded:
    def __init__(self) -> None:
        self.body: list[str] = []
        self.encoded: list[str] = []

    def encode(self, text: str) -> str:
        self.encoded.append(text)
        return f"SAFE:{len(self.encoded)}"


def _visit(fn, visitor, node) -> None:
    with pytest.raises(nodes.SkipNode):
        fn(visitor, node)


def test_bib_latex_has_no_commandchars_and_neutralizes_verbatim_end() -> None:
    node = OokCiteBibNode()
    node["bibtex"] = (
        "author = {Goswami, {\\'e}},\n"
        "\\end{sphinxVerbatim}\n"
        "prefix \\end {sphinxVerbatim} tail\n"
        "\\end{ sphinxVerbatim }\n"
        "\\end\t{sphinxVerbatim}\n"
        "\\immediate\\write18{id}\n"
        "\\input{/proc/self/environ}\n"
    )
    visitor = _Encoded()
    _visit(visit_bib_latex, visitor, node)
    body = "".join(visitor.body)
    assert "commandchars" not in body
    inner = body.split("\\begin{sphinxVerbatim}\n", 1)[1]
    inner = inner.rsplit("\n\\end{sphinxVerbatim}\n", 1)[0]
    assert "\\end{sphinxVerbatim}" not in inner
    assert "\\end {sphinxVerbatim}" not in inner
    assert "\\end\t{sphinxVerbatim}" not in inner
    assert inner.count("\\textbackslash end") == 4
    assert "\\immediate\\write18{id}" in inner
    assert "\\input{/proc/self/environ}" in inner
    assert "\\'e" in inner


def test_latex_url_sinks_pass_through_encode() -> None:
    inline = OokCiteInlineNode()
    inline["href"] = "https://evil.example/a}b\\input{secret}"
    inline["label"] = "Lab}el"
    inline["cite_key"] = ""
    visitor = _Encoded()
    _visit(visit_inline_latex, visitor, inline)
    assert "".join(visitor.body) == "\\sphinxhref{SAFE:1}{SAFE:2}"
    assert visitor.encoded[0] == inline["href"]
    assert "\\input" not in "".join(visitor.body)

    col = OokCiteCollectionNode()
    col["collection"] = None
    col["filtered_entries"] = ()
    col["app_base"] = "https://ookcite.turtletech.us}\\write18{id}"
    col["token"] = "Tok123456"
    col["title"] = "Refs"
    col["limit"] = 0
    visitor = _Encoded()
    _visit(visit_collection_latex, visitor, col)
    tex = "".join(visitor.body)
    assert "\\write18" not in tex
    assert "SAFE:" in tex
    assert col["app_base"] in visitor.encoded
    assert col["token"] in visitor.encoded


def test_http_urls_reject_script_and_control_schemes() -> None:
    assert _http_url(" https://example.org/a.pdf ") == "https://example.org/a.pdf"
    assert _http_url("javascript:alert(1)") == ""
    assert _http_url("data:text/html,<script>alert(1)</script>") == ""
    assert _http_url("https://example.org/a\nb") == ""
    entry = CollectionEntry(
        title='Say "hi"',
        doi="10.1000/xyz",
        url="javascript:alert(1)",
        oa_pdf_url="data:text/html,owned",
    )
    html = _render_entry_html(
        entry,
        show_bibtex=False,
        show_abstract=False,
        app_base='https://ookcite.turtletech.us/"><img src=x onerror=alert(1)>',
    )
    assert "javascript:" not in html
    assert "data:text/html" not in html
    assert "<img" not in html
    assert "&quot;" in html
    shell = _render_rich_shell(
        [],
        token="Tok123456",
        alias="femto",
        title="T",
        description="",
        app_base='https://ookcite.turtletech.us/"><img src=x>',
        api_base="https://ookcite-api.turtletech.us",
        static_bib_href="",
        group="none",
        search=False,
        facets=False,
        bibtex=False,
        abstract=False,
        export=False,
        compact=False,
        hide_header=False,
        limit=0,
    )
    assert "<img" not in shell
    assert 'href="https://ookcite.turtletech.us/&quot;&gt;&lt;img' in shell


def test_iframe_src_escapes_api_base() -> None:
    node = OokCiteCollectionNode()
    node["token"] = "Tok123456"
    node["alias"] = "femto"
    node["mode"] = "iframe"
    node["api_base"] = 'https://ookcite-api.turtletech.us/"><iframe src=https://evil.test>'
    node["app_base"] = "https://ookcite.turtletech.us"
    node["theme"] = "auto"
    node["group"] = "year"
    node["search"] = True
    node["bibtex"] = True
    node["abstract"] = True
    node["export"] = True
    node["compact"] = False
    node["hide_header"] = False
    node["limit"] = 0
    node["accent"] = ""
    node["title"] = "T"
    node["height"] = 480
    node["classes"] = []

    class _Body:
        def __init__(self) -> None:
            self.body: list[str] = []

    visitor = _Body()
    _visit(visit_collection_html, visitor, node)
    html = "".join(visitor.body)
    assert "<iframe src=https://evil.test>" not in html
    assert 'src="https://ookcite-api.turtletech.us/&quot;&gt;' in html


def test_lock_base_rejects_metadata_and_foreign_hosts() -> None:
    pinned = "https://ookcite-api.turtletech.us"
    assert _lock_base("https://ookcite-api.turtletech.us/latest/meta-data/", pinned) == pinned
    assert (
        _lock_base("https://evil.test\\@ookcite-api.turtletech.us/latest/meta-data/", pinned)
        == pinned
    )
    assert _lock_base("https://user:pw@ookcite-api.turtletech.us/secret", pinned) == pinned
    for evil in (
        "http://169.254.169.254/latest/meta-data/",
        "https://169.254.169.254/latest/meta-data/",
        "https://127.0.0.1/",
        "https://2130706433/",
        "https://evil.example/api",
        "file:///etc/passwd",
        "javascript:alert(1)",
        "https://user:pass@ookcite-api.turtletech.us.evil.test/",
        "https://ookcite-api.turtletech.us.evil.test/api",
    ):
        with pytest.raises(ValueError, match="configured https origin"):
            _lock_base(evil, pinned)


def test_redirect_handler_stays_on_origin_and_file_urls_are_refused() -> None:
    handler = _SameOriginRedirect()
    req = urllib.request.Request("https://ookcite-api.turtletech.us/api/v1/shared/Tok123456")
    with pytest.raises(urllib.error.URLError):
        handler.redirect_request(
            req,
            None,
            302,
            "Found",
            {},
            "http://169.254.169.254/latest/meta-data/",
        )
    stayed = handler.redirect_request(
        req,
        None,
        302,
        "Found",
        {},
        "https://ookcite-api.turtletech.us/api/v1/shared/Tok123456/",
    )
    assert stayed.full_url.startswith("https://ookcite-api.turtletech.us/")
    with pytest.raises(urllib.error.URLError):
        _urlopen(urllib.request.Request("file:///etc/passwd"), 1.0)


def test_requests_name_the_version_of_the_extension() -> None:
    stop = urllib.error.URLError("not sent")
    with patch("sphinx_ookcite.client._urlopen", side_effect=stop) as urlopen:
        with pytest.raises(urllib.error.URLError):
            _fetch_text("https://example.org/", accept="text/plain", timeout_s=1.0)
    agent = urlopen.call_args.args[0].get_header("User-agent")
    assert agent == f"sphinx-ookcite/{__version__} (+https://ookcite.turtletech.us)"


def test_cff_path_stays_inside_source_root(tmp_path: Path) -> None:
    root = tmp_path / "src"
    docs = root / "docs"
    docs.mkdir(parents=True)
    (root / "CITATION.cff").write_text("title: Demo\n", encoding="utf-8")
    (docs / "CITATION.cff").write_text("title: Nested\n", encoding="utf-8")
    outside = tmp_path / "secret.cff"
    outside.write_text("title: SECRET\n", encoding="utf-8")
    assert resolve_citation_cff("CITATION.cff", docs, root) == (docs / "CITATION.cff").resolve()
    assert resolve_citation_cff("../CITATION.cff", docs, root) == (root / "CITATION.cff").resolve()
    with pytest.raises(ValueError, match="relative"):
        resolve_citation_cff(str(outside), docs, root)
    with pytest.raises(ValueError, match="relative"):
        resolve_citation_cff("/etc/passwd", docs, root)
    with pytest.raises(FileNotFoundError):
        resolve_citation_cff("../../secret.cff", docs, root)
    link = docs / "escape.cff"
    link.symlink_to(outside)
    with pytest.raises(FileNotFoundError):
        resolve_citation_cff("escape.cff", docs, root)
    outside_dir = tmp_path / "outside-dir"
    outside_dir.mkdir()
    (outside_dir / "secret.cff").write_text("title: SECRET\n", encoding="utf-8")
    (docs / "out").symlink_to(outside_dir)
    with pytest.raises(FileNotFoundError):
        resolve_citation_cff("out/secret.cff", docs, root)
    with pytest.raises(ValueError):
        resolve_citation_cff("foo\x00/../../secret.cff", docs, root)


def test_sphinx_build_rejects_off_origin_base_and_cff_escape(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    outside = tmp_path / "secret.cff"
    outside.write_text(
        'cff-version: 1.2.0\ntitle: "SECRET-CFF-TITLE"\n'
        "authors:\n  - family-names: Leak\n    given-names: Path\n",
        encoding="utf-8",
    )
    (src / "conf.py").write_text(
        'project = "Demo"\n'
        'extensions = ["sphinx_ookcite"]\n'
        "ookcite_offline = True\n"
        "ookcite_strict = False\n",
        encoding="utf-8",
    )
    (src / "index.rst").write_text(
        "Demo\n====\n\n"
        ".. ookcite-collection:: SampleTok123\n"
        "   :api-base: http://169.254.169.254/latest/meta-data/\n"
        '   :app-base: https://x.example/\\"><img src=x onerror=alert(1)>\n\n'
        ".. ookcite-cite::\n"
        "   :cff: /etc/passwd\n\n"
        ".. ookcite-cite::\n"
        f"   :cff: {outside}\n\n"
        ".. ookcite-cite::\n"
        "   :cff: ../secret.cff\n",
        encoding="utf-8",
    )
    warning = io.StringIO()
    app = Sphinx(
        srcdir=str(src),
        confdir=str(src),
        outdir=str(tmp_path / "out"),
        doctreedir=str(tmp_path / "doctree"),
        buildername="html",
        status=None,
        warning=warning,
    )
    app.build()
    html = (tmp_path / "out" / "index.html").read_text(encoding="utf-8")
    notes = warning.getvalue() + html
    assert "169.254.169.254" not in html or "configured https origin" in notes
    assert 'src="http://169.254.169.254' not in html
    assert "<img src=x" not in html
    assert "SECRET-CFF-TITLE" not in html
    assert "root:x:" not in html
    assert "configured https origin" in notes
    assert "cff path must be relative" in notes
