"""CITATION.cff reads the same with and without PyYAML."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from sphinx_ookcite.cff import load_citation_cff

PLAIN = """\
# Written by hand
cff-version: 1.2.0
title: "It's: a tool"  # with a comment
message: >-
  If you use this software,
  please cite it.
type: software
authors:
- family-names: Garcia Lopez
  given-names: Maria
  orcid: https://orcid.org/0000-0000-0000-0001
- name: 'OokCite''s Consortium'
keywords:
- a
- "b: c"
abstract: A long text
  on two lines.
identifiers:
- type: doi
  value: 10.5281/zenodo.1
date-released: '2026-01-02'
version: 1.10
repository-code: https://example.org/code#readme
"""

PREFERRED = PLAIN + """\
preferred-citation:
    type: article
    title: |
        The paper
    authors:
        - family-names: Goswami
          given-names: Rohit
        -
          given-names: J.
          name-particle: van der
          family-names: Berg
    journal: JOSS
    year: 2025
    doi: 10.21105/joss.1
"""


@pytest.mark.parametrize(
    ("text", "title", "authors", "doi"),
    [
        (PLAIN, "It's: a tool", ("Maria Garcia Lopez", "OokCite's Consortium"), "10.5281/zenodo.1"),
        (PREFERRED, "The paper", ("Rohit Goswami", "J. van der Berg"), "10.21105/joss.1"),
    ],
)
def test_the_small_reader(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str, title: str, authors: tuple, doi: str
) -> None:
    cff = tmp_path / "CITATION.cff"
    cff.write_text(text, encoding="utf-8")
    monkeypatch.setitem(sys.modules, "yaml", None)
    meta = load_citation_cff(cff)
    assert (meta.title, meta.authors, meta.doi) == (title, authors, doi)
    assert meta.message == "If you use this software, please cite it."
    assert meta.version == "1.10"
    assert meta.url == "https://example.org/code#readme"
    if title == "The paper":
        assert (meta.venue, meta.year) == ("JOSS", 2025)
    assert "@" + ("article" if title == "The paper" else "software") in meta.to_bibtex()


@pytest.mark.parametrize("text", [PLAIN, PREFERRED])
def test_it_agrees_with_pyyaml(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    pytest.importorskip("yaml")
    cff = tmp_path / "CITATION.cff"
    cff.write_text(text, encoding="utf-8")
    with_yaml = load_citation_cff(cff)
    monkeypatch.setitem(sys.modules, "yaml", None)
    assert load_citation_cff(cff) == with_yaml


@pytest.mark.parametrize(
    "text", ["", "- a\n- b\n", "a\n  b: c\n:\n- x: [\n", "x: |\n", "authors:\n  -\n", "\tx: 1\n"]
)
def test_odd_input_ends(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    cff = tmp_path / "CITATION.cff"
    cff.write_text(text, encoding="utf-8")
    monkeypatch.setitem(sys.modules, "yaml", None)
    assert load_citation_cff(cff).title
