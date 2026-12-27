"""Every package names the version of the latest release."""

from __future__ import annotations

import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

import pytest
from shared import REPO

PLACES = [
    ("CITATION.cff", r'^version: "(.+)"$'),
    ("docs/source/conf.py", r'^release = "(.+)"$'),
    ("packages/core/package.json", r'^  "version": "(.+)",$'),
    ("packages/core/package-lock.json", r'^  "version": "(.+)",$'),
    ("packages/core/package-lock.json", r'^      "name": "@ookcite/core",\n      "version": "(.+)",$'),
    ("packages/jekyll-ookcite/lib/jekyll/ookcite/version.rb", r'VERSION = "(.+)"$'),
    ("packages/js-ssg/package.json", r'^  "version": "(.+)",$'),
    ("packages/js-ssg/src/client.mjs", r'"User-Agent": "@ookcite/ssg/([^"]+)"'),
    ("packages/mkdocs-ookcite/pyproject.toml", r'^version = "(.+)"$'),
    ("packages/mkdocs-ookcite/src/mkdocs_ookcite/renderer.py", r'"mkdocs-ookcite/([^"]+)"'),
    ("packages/quarto-ookcite/_extensions/ookcite/_extension.yml", r"^version: (.+)$"),
    ("packages/quarto-ookcite/_extensions/ookcite/ookcite.lua", r'version = "(.+)",$'),
    ("packages/sphinx-ookcite/CITATION.cff", r'^version: "(.+)"$'),
    ("packages/sphinx-ookcite/pyproject.toml", r'^fallback-version = "(.+)"$'),
    ("packages/sphinx-ookcite/src/sphinx_ookcite/__init__.py", r'__version__ = "(.+)"$'),
    ("packages/wordpress-ookcite/blocks/collection/block.json", r'^  "version": "(.+)",$'),
    ("packages/wordpress-ookcite/blocks/collection/editor.asset.php", r"'version'\s+=> '(.+)',$"),
    ("packages/wordpress-ookcite/ookcite-wordpress.php", r"^ \* Version: (.+)$"),
    ("packages/wordpress-ookcite/ookcite-wordpress.php", r"'OOKCITE_WP_VERSION', '(.+)'"),
    ("packages/wordpress-ookcite/readme.txt", r"^Stable tag: (.+)$"),
]


def read(root: Path, rel: str, pattern: str) -> str:
    found = re.findall(pattern, (root / rel).read_text(encoding="utf-8"), re.MULTILINE)
    assert len(found) == 1, f"{rel} does not name its version once: {found}"
    return found[0]


def latest_release(changelog: str) -> str:
    heading = next(line for line in changelog.splitlines() if line.startswith("## "))
    match = re.match(r"^## (?:Release )?\[v([^\]]+)\]", heading)
    assert match, f"Invalid first release heading {heading}"
    return match[1]


@pytest.mark.parametrize("label", ["", "Release "])
def test_first_release_wins_for_both_changelog_formats(label: str) -> None:
    changelog = f"# Changelog\n\n## {label}[v2.0.1](compare)\n\n## [v1.0.0](compare)"
    assert latest_release(changelog) == "2.0.1"


def test_invalid_first_release_cannot_hide_behind_a_valid_older_one() -> None:
    with pytest.raises(AssertionError, match="Invalid first release heading"):
        latest_release("## Release 2.0.1\n\n## [v1.0.0](compare)")


@pytest.mark.parametrize(("rel", "pattern"), PLACES)
def test_every_package_names_the_latest_release(rel: str, pattern: str) -> None:
    changelog = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    released = latest_release(changelog)
    assert read(REPO, rel, pattern) == released


def test_no_package_is_left_out() -> None:
    named = {rel.split("/")[1] for rel, _ in PLACES if rel.startswith("packages/")}
    packages = {path.name for path in (REPO / "packages").iterdir() if path.is_dir()}
    # Go takes the version of the Hugo module from Git.
    assert packages - named == {"hugo-ookcite"}


def test_a_release_moves_every_version(tmp_path: Path) -> None:
    for rel, _ in PLACES:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / rel, tmp_path / rel)
    script = REPO / "scripts" / "set-version.sh"
    days = {date.today().isoformat()}
    subprocess.run(["bash", str(script), "v98.7.6-rc.1"], cwd=tmp_path, check=True)
    days.add(date.today().isoformat())
    assert {read(tmp_path, *place) for place in PLACES} == {"98.7.6-rc.1"}
    for rel in ("CITATION.cff", "packages/sphinx-ookcite/CITATION.cff"):
        assert read(tmp_path, rel, r'^date-released: "(.+)"$') in days
    assert "bash scripts/set-version.sh {{version}}" in (REPO / "cog.toml").read_text(encoding="utf-8")
