"""Comprehensive SOTA tests for sphinx-ookcite."""

from __future__ import annotations

import json
import urllib.error
from pathlib import Path
from unittest.mock import patch

import pytest
from sphinx.application import Sphinx

from sphinx_ookcite.cff import load_citation_cff
from sphinx_ookcite.client import parse_shared_payload, resolve_token, validate_token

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
    with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("offline")):
        _build(src2, tmp_path / "out2", tmp_path / "dt2", builder="html")
    assert "UnknownTok99" in (tmp_path / "out2" / "index.html").read_text(encoding="utf-8")
