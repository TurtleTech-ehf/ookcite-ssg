"""The expected records have to agree with the BibTeX export of the same API."""

from __future__ import annotations

import re
import subprocess
import sys

import pytest
from shared import REPO, SHARED, load_expected

TEX = {r"\&{}": "&", r"\_{}": "_", r"\textbackslash{}": "\\"}


def read_bib(text: str) -> dict[str, dict[str, str]]:
    entries = {}
    for block in re.split(r"\n\n(?=@)", text.strip()):
        head = re.match(r"@(\w+)\{([^,]+),\n", block)
        assert head
        fields = dict(re.findall(r"^  (\w+) = \{(.*)\},$", block, flags=re.MULTILINE))
        for name, value in fields.items():
            for tex, plain in TEX.items():
                value = value.replace(tex, plain)
            fields[name] = value
        entries[head.group(2)] = {"type": head.group(1), **fields}
    return entries


@pytest.mark.parametrize("name", ["antics", "mixed"])
def test_expected_records_match_the_bibtex_export(name: str) -> None:
    exported = read_bib((SHARED / "collections" / f"{name}.bib").read_text(encoding="utf-8"))
    records = load_expected(name)
    assert [record["cite_key"] for record in records] == list(exported)
    for record in records:
        fields = exported[record["cite_key"]]
        assert record["title"] == fields["title"]
        assert str(record["year"]) == fields["year"]
        assert record["doi"] == fields.get("doi", "")
        assert record["volume"] == fields.get("volume", "")
        assert re.sub("-+", "-", record["pages"]) == re.sub("-+", "-", fields.get("pages", ""))
        names = [
            f"{part['family']}, {part['given']}" if "family" in part else part["literal"]
            for part in record["names"]
        ]
        assert names == [author for author in fields.get("author", "").split(" and ") if author]


def test_copies_of_the_shared_files_are_current() -> None:
    def tracked() -> dict[str, bytes]:
        paths = [
            *REPO.glob("packages/*/**/ookcite-ssg.css"),
            *REPO.glob("packages/*/**/ookcite-ssg.js"),
            *REPO.glob("packages/*/src/*/_records.py"),
        ]
        return {str(path): path.read_bytes() for path in paths if "node_modules" not in path.parts}

    before = tracked()
    subprocess.run([sys.executable, str(REPO / "scripts" / "sync_assets.py")], check=True)
    assert tracked() == before
