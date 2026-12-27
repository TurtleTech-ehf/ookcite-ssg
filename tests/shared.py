"""The records every generator has to read the same way.

``shared/collections`` holds answers of the public API as they came
(``antics``), a selection of entries from three more collections that covers
every record shape seen there (``mixed``), shapes that only older caches or
other sources have (``shapes``), text that tries to leave the place it is put
in (``hostile``) and a collection without entries (``empty``).
``shared/expected`` holds what a plugin has to make of them.
"""

from __future__ import annotations

import json
import re
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
SHARED = REPO / "tests" / "shared"
COLLECTIONS = ("antics", "mixed", "shapes", "hostile", "reading", "empty")


def load_payload(name: str) -> dict[str, Any]:
    return json.loads((SHARED / "collections" / f"{name}.json").read_text(encoding="utf-8"))


def load_expected(name: str) -> list[dict[str, Any]]:
    return json.loads((SHARED / "expected" / f"{name}.json").read_text(encoding="utf-8"))


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.stack: list[str] = []
        self.data: list[str] = []
        self.titles: list[str] = []
        self.authors: list[str] = []
        self.scripts: list[str] = []
        self.reading: list[str] = []
        self._sink: list[str] | None = None
        self._script = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        classes = (values.get("class") or "").split()
        if tag == "a" and "ook-read" in classes:
            assert "noreferrer" in (values.get("rel") or "").split()
            self.reading.append(values.get("href") or "")
        assert tag not in {"b", "em", "img", "svg"}, f"markup from a record: <{tag}>"
        assert not any(name.startswith("on") for name in values), values
        for name in ("href", "src"):
            assert not (values.get(name) or "").lower().startswith(("javascript:", "data:")), values
        if tag == "script" and "json" in (values.get("type") or ""):
            self.scripts.append("")
            self._script = True
        if "data-ook-data" in values:
            self._sink = self.data
        elif "ook-entry-title" in classes:
            self._sink = self.titles
        elif "ook-authors" in classes:
            self._sink = self.authors
        else:
            return
        self._sink.append("")

    def handle_endtag(self, tag: str) -> None:
        self._sink = None
        self._script = False

    def handle_data(self, data: str) -> None:
        if self._script:
            self.scripts[-1] += data
        if self._sink is not None:
            self._sink[-1] += data


def parse_page(html: str) -> _Page:
    page = _Page()
    page.feed(html)
    page.close()
    return page


def page_data(html: str) -> list[dict[str, Any]]:
    """Records in the ``<script data-ook-data>`` element of a page."""
    (raw,) = parse_page(html).data
    return json.loads(raw)


def assert_reads_like(
    html: str, records: list[dict[str, Any]], expected: list[dict[str, Any]]
) -> None:
    """Compare the script data and the prerendered list with the expected records."""
    assert len(records) == len(expected)
    for record, wanted in zip(records, expected, strict=True):
        assert {key: record.get(key) for key in wanted} == wanted
    for hook in ("ookcite-shell", "ook-controls", "ook-body"):
        assert f'class="{hook}"' in html, "the browser script looks for this"
    assert 'data-ook-custom-title=""' in html, "a name that nobody chose is not a chosen title"
    page = parse_page(html)
    assert sorted(page.reading) == sorted(
        entry["reading_copy"]["url"] for entry in expected if "reading_copy" in entry
    )
    assert "private-fixture" not in html
    assert "not-in-the-record" not in html
    assert "source=untrusted" not in html
    # "<!--<script>" inside a script element hides everything up to the next
    # "-->", so a "<" may not appear there at all.
    assert page.scripts
    assert not [script for script in page.scripts if "<" in script]
    assert sorted(page.titles) == sorted(entry["title"] for entry in expected)
    wanted_authors = [", ".join(entry["authors"][:6]) for entry in expected if entry["authors"]]
    shown = [line.removesuffix(" et al.") for line in page.authors if line]
    assert sorted(shown) == sorted(wanted_authors)


def assert_shows_bibtex(html: str, name: str) -> None:
    """The page shows the export, without the control characters HTML forbids."""
    exported = (SHARED / "collections" / f"{name}.bib").read_text(encoding="utf-8")
    assert not re.search(r"[\x1e\x1f]", html)
    text = unescape(html.split("<code>")[1].split("</code>")[0])
    assert text.strip() == re.sub(r"[\x1e\x1f]", " ", exported).strip()
