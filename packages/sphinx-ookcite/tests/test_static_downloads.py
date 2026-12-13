"""The HTML bibliography links must lead to the emitted static file."""

from pathlib import Path

import pytest
from test_sphinx_ookcite import SAMPLE_BIB, _build, _seed_snapshot


@pytest.mark.parametrize("builder", ["html", "dirhtml"])
def test_nested_downloads(tmp_path: Path, builder: str) -> None:
    src, out = tmp_path / "source", tmp_path / "html"
    (src / "examples").mkdir(parents=True)
    _seed_snapshot(src / "_snapshots", "SampleTok123")
    (src / "conf.py").write_text(
        'project = "Paths"\n'
        'extensions = ["sphinx_ookcite"]\n'
        'ookcite_collections = {"band": "SampleTok123"}\n'
        'ookcite_snapshot_dir = "_snapshots"\n'
        'ookcite_offline = True\n',
        encoding="utf-8",
    )
    (src / "index.rst").write_text(
        "Paths\n=====\n\n.. toctree::\n\n   examples/band\n", encoding="utf-8"
    )
    (src / "examples/band.rst").write_text(
        "Band\n====\n\n.. ookcite-collection:: band\n\n.. ookcite-bib:: band\n",
        encoding="utf-8",
    )
    _build(src, out, tmp_path / "tree", builder=builder)
    page = out / ("examples/band.html" if builder == "html" else "examples/band/index.html")
    prefix = "../" if builder == "html" else "../../"
    target = prefix + "_static/ookcite/band.bib"
    assert page.read_text(encoding="utf-8").count(f'href="{target}"') == 2
    assert (page.parent / target).read_text(encoding="utf-8").strip() == SAMPLE_BIB.strip()
