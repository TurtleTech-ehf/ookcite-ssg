"""BibTeX and LaTeX output, read by the real programs."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from shared import SHARED, load_payload
from sphinx_ookcite.client import parse_shared_payload
from test_sphinx import build

BIB_COLLECTIONS = ("mixed", "shapes", "tex")


def run_latex(directory: Path, document: str) -> str:
    """Compile and return the list of files TeX opened, and what it printed."""
    command = ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "-recorder", document]
    subprocess.run(command, cwd=directory, check=True, stdout=subprocess.DEVNULL)
    return (directory / document).with_suffix(".fls").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", BIB_COLLECTIONS)
def test_generated_bibtex(name: str) -> None:
    generated = parse_shared_payload("Tok123456", load_payload(name)).to_bibtex()
    assert generated == (SHARED / "expected" / f"{name}.bib").read_text(encoding="utf-8")


def test_generated_bibtex_compiles_and_opens_no_file(tmp_path: Path) -> None:
    for name in BIB_COLLECTIONS:
        collection = parse_shared_payload("Tok123456", load_payload(name))
        (tmp_path / f"{name}.bib").write_text(collection.to_bibtex(), encoding="utf-8")
    (tmp_path / "paper.tex").write_text(
        "\\documentclass{article}\\usepackage[T1]{fontenc}\\usepackage{hyperref}\n"
        "\\begin{document}\\nocite{*}\\bibliographystyle{plainurl}\n"
        f"\\bibliography{{{','.join(BIB_COLLECTIONS)}}}\\end{{document}}\n",
        encoding="utf-8",
    )
    run_latex(tmp_path, "paper.tex")
    subprocess.run(["bibtex", "paper"], cwd=tmp_path, check=True, stdout=subprocess.DEVNULL)
    assert "/etc/passwd" not in run_latex(tmp_path, "paper.tex").replace("//", "/")


@pytest.mark.parametrize("name", ["tex", "hostile", "antics"])
def test_sphinx_latex_compiles_and_opens_no_file(tmp_path: Path, api, name: str) -> None:
    keys = [entry["metadata"]["citation_key"] for entry in load_payload("tex")["entries"][:2]]
    cites = " ".join(f":ookcite:`{key}`" for key in keys) if name == "tex" else ""
    out = build(
        tmp_path,
        api,
        f".. ookcite-collection:: {api.token(name)}\n\n{cites}\n\n"
        ":ookcite:`Label } \\\\input x <10.1000/a_b%20c#d~e>`\n\n"
        f".. ookcite-bib:: {api.token(name)}\n\n"
        ".. ookcite-cite::\n   :title: $x$ ^^5cinput^^7b/etc/passwd^^7d α Λ ς 漢 ∞\n   :doi: 10.1000/a_b\n\n"
        ".. ookcite-bibliography::\n",
        builder="latex",
    )
    opened = run_latex(out, "demo.tex")
    assert "/etc/passwd" not in opened
    run_latex(out, "demo.tex")
    log = (out / "demo.log").read_text(encoding="utf-8", errors="replace")
    assert "undefined" not in log.lower()
