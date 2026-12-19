"""CitationMeta.to_bibtex must not emit a second TeX record."""

from __future__ import annotations

from pathlib import Path

from sphinx_ookcite.cff import CitationMeta, load_citation_cff


def _one_record(bib: str, first: str) -> None:
    assert bib.splitlines()[0].startswith(first)
    assert "\\" not in bib
    assert "%" not in bib
    assert "\n@" not in bib
    assert bib.count("{") == bib.count("}")
    assert bib.endswith("}")


def test_verbatim_bibtex_and_field_breakout_stay_inside_one_record() -> None:
    payload = "@preamble{{\\immediate\\write18{id}}}"
    meta = CitationMeta(
        title="T}}\n}\n" + payload + "\n@misc{a, title={{Z",
        authors=("Ann\n}\n@preamble{{\\input{/etc/passwd}}}",),
        year=2024,
        venue="J}\n@preamble{{x}}",
        version="1\n@string{a = b}",
        doi="10.1000/xyz}\n@preamble{{y}}",
        url="https://example.org/a}\n@preamble{{z}}",
        entry_type="article",
        cite_key="x\n}\n" + payload + "\n@article{y",
        bibtex=payload,
    )
    bib = meta.to_bibtex()
    assert bib != payload
    assert not bib.startswith("@preamble")
    _one_record(bib, "@article{xpreambleimmediatewrite18idarticley,")
    assert "\\input" not in bib
    assert "write18{" not in bib


def test_preamble_entry_type_and_key_cannot_open_a_command() -> None:
    meta = CitationMeta(
        title="Benign paper",
        entry_type="@preamble",
        cite_key="bad key!",
        bibtex="@preamble{{\\immediate\\write18{id}}}",
    )
    bib = meta.to_bibtex()
    _one_record(bib, "@misc{badkey,")
    assert "title = {{Benign paper}}," in bib
    assert "write18" not in bib


def test_percent_cannot_comment_out_the_closing_braces() -> None:
    meta = CitationMeta(
        title="100% done\n}\n@preamble{{\\immediate\\write18{id}}}",
        entry_type="misc",
        cite_key="k",
        year=2020,
    )
    bib = meta.to_bibtex()
    _one_record(bib, "@misc{k,")
    assert "title = {{100 done  @preambleimmediatewrite18id}}," in bib
    assert "year = {2020}," in bib


def test_loaded_cff_bibtex_is_generated(tmp_path: Path) -> None:
    cff = tmp_path / "CITATION.cff"
    cff.write_text(
        "cff-version: 1.2.0\n"
        'title: "DemoPkg"\n'
        'version: "1.0.0"\n'
        "date-released: 2026-01-01\n"
        'doi: "10.5281/zenodo.999999"\n'
        "authors:\n"
        "  - family-names: Goswami\n"
        "    given-names: Rohit\n",
        encoding="utf-8",
    )
    bib = load_citation_cff(cff).to_bibtex()
    assert bib.startswith("@software{")
    assert "title = {{DemoPkg}}," in bib
    assert "author = {Rohit Goswami}," in bib
    assert "year = {2026}," in bib
    assert "version = {1.0.0}," in bib
    assert "doi = {10.5281/zenodo.999999}," in bib
    _one_record(bib, "@software{")
