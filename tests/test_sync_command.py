"""``sphinx-ookcite sync`` writes complete snapshots or says what is wrong."""

from __future__ import annotations

from pathlib import Path

import pytest
from shared import SHARED
from sphinx_ookcite.cli import main


@pytest.mark.parametrize("token", ["y5LhzzlOEYdo", "-ncrROvWhZuA"])
def test_snapshot(tmp_path: Path, api, token: str) -> None:
    assert main(["sync", token, "-o", str(tmp_path), "--api-base", api.url]) == 0
    name = "antics" if token == "y5LhzzlOEYdo" else "mixed"
    exported = (SHARED / "collections" / f"{name}.bib").read_text(encoding="utf-8")
    assert (tmp_path / f"{token}.bib").read_text(encoding="utf-8").strip() == exported.strip()
    assert (tmp_path / f"{token}.json").is_file()
    assert (tmp_path / f"{token}.csl.json").is_file()


def test_a_failed_sync_is_an_error_and_keeps_the_snapshot(tmp_path: Path, api, capsys) -> None:
    old = tmp_path / "shared-missing.json"
    old.write_text('{"name": "Old"}', encoding="utf-8")
    assert main(["sync", "shared-missing", "-o", str(tmp_path), "--api-base", api.url]) == 1
    assert "404" in capsys.readouterr().err
    assert old.read_text(encoding="utf-8") == '{"name": "Old"}'
