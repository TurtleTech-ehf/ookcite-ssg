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


def test_replace_stale_widget_assets(tmp_path: Path) -> None:
    from sphinx_ookcite import STATIC_DIR

    src, out = tmp_path / "source", tmp_path / "html"
    src.mkdir()
    (src / "conf.py").write_text(
        'project = "Refresh"\nextensions = ["sphinx_ookcite"]\nookcite_offline = True\n',
        encoding="utf-8",
    )
    (src / "index.rst").write_text("Refresh\n=======\n", encoding="utf-8")
    assets = out / "_static"
    assets.mkdir(parents=True)
    names = ("ookcite-ssg.css", "ookcite-ssg.js")
    for name in (*names, "site-local.css"):
        (assets / name).write_bytes(b"old")
    _build(src, out, tmp_path / "tree")
    for name in names:
        assert (assets / name).read_bytes() == (STATIC_DIR / name).read_bytes()
    assert (assets / "site-local.css").read_bytes() == b"old"
