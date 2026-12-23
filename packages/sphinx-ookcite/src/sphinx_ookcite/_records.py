"""Read entries of the public OokCite API and write them into HTML safely.

This file is shared: edit ``packages/core/python/records.py`` and run
``scripts/sync_assets.py``. The browser script, the Ruby, PHP and Lua plugins
and the Hugo templates follow the same rules, and ``tests/shared`` holds the
records that every one of them has to read the same way.
"""

from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import quote

_YEAR_RE = re.compile(r"(?<!\d)[12]\d{3}(?!\d)")
_DOI_PREFIX_RE = re.compile(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", re.IGNORECASE)

VENUE_KEYS = (
    "venue",
    "journal",
    "container_title",
    "container-title",
    "booktitle",
    "institution",
    "school",
    "publisher",
)


def _text(value: Any) -> str:
    if value is None or isinstance(value, (bool, dict, list)):
        return ""
    return str(value).strip()


def split_name(name: str) -> dict[str, str]:
    """Split a name written as "Given Family" or "Family, Given"."""
    name = name.strip()
    if "," in name:
        family, given = (part.strip() for part in name.split(",", 1))
        if family and given:
            return {"family": family, "given": given}
    words = name.split()
    if len(words) > 1 and "," not in name:
        return {"family": words[-1], "given": " ".join(words[:-1])}
    return {"literal": name}


def _author(raw: Any) -> tuple[str, dict[str, str]] | None:
    """Return the name to display and its parts."""
    if isinstance(raw, dict):
        family = _text(raw.get("family") or raw.get("last"))
        given = _text(raw.get("given") or raw.get("first"))
        if family and given:
            return f"{given} {family}", {"family": family, "given": given}
        whole = family or given or _text(raw.get("literal"))
        if whole:
            return whole, {"literal": whole}
        raw = raw.get("name") or raw.get("full_name")
    name = _text(raw)
    return (name, split_name(name)) if name else None


def _authors(raw: Any) -> list[tuple[str, dict[str, str]]]:
    if isinstance(raw, str):
        raw = re.split(r"\s+and\s+|;", raw)
    elif isinstance(raw, dict):
        raw = [raw]
    elif not isinstance(raw, list):
        return []
    return [author for author in map(_author, raw) if author]


def _year(value: Any) -> int | None:
    if isinstance(value, dict):
        parts = value.get("date-parts")
        if isinstance(parts, list) and parts and isinstance(parts[0], list) and parts[0]:
            return _year(parts[0][0])
        return _year(value.get("year"))
    match = _YEAR_RE.search(_text(value))
    return int(match.group(0)) if match else None


def _entry_type(value: Any) -> str:
    # The API writes types outside its own list as {"Other": "Misc"}.
    if isinstance(value, dict):
        value = next(iter(value.values()), "")
    return _text(value).lower() or "article"


def _tags(raw: Any) -> list[str]:
    if isinstance(raw, str):
        raw = raw.split(",")
    return [tag for tag in map(_text, raw) if tag] if isinstance(raw, list) else []


def normalize_record(item: dict[str, Any]) -> dict[str, Any]:
    """Flatten one API entry; ``metadata`` wins over the fields around it."""
    meta = item.get("metadata")
    meta = meta if isinstance(meta, dict) else {}

    def pick(*keys: str) -> Any:
        for source in (meta, item):
            for key in keys:
                if source.get(key) not in (None, "", [], {}):
                    return source[key]
        return None

    authors = _authors(pick("authors", "author"))
    years = (pick(key) for key in ("year", "published_year", "publication_year", "date", "issued"))
    return {
        "cite_key": _text(pick("cite_key", "citation_key", "key")),
        "title": _text(pick("title")) or "Untitled",
        "authors": [name for name, _parts in authors],
        "names": [parts for _name, parts in authors],
        "year": next((year for year in map(_year, years) if year), None),
        "venue": _text(pick(*VENUE_KEYS)),
        "doi": _DOI_PREFIX_RE.sub("", _text(pick("doi"))),
        "url": _text(pick("url")),
        "oa_pdf_url": _text(pick("oa_pdf_url", "pdf_url", "open_access_url")),
        "abstract": _text(pick("abstract", "abstract_text")),
        "entry_type": _entry_type(pick("entry_type", "type")),
        "volume": _text(pick("volume")),
        "issue": _text(pick("issue", "number")),
        "pages": _text(pick("pages")),
        "tags": _tags(item.get("tags") or pick("tags", "keywords")),
    }


def normalize_records(payload: Any) -> list[dict[str, Any]]:
    """Normalize every entry of a shared collection payload."""
    if not isinstance(payload, dict):
        return []
    raw = payload.get("entries") or payload.get("items")
    return [normalize_record(item) for item in raw or [] if isinstance(item, dict)]


def script_json(data: Any) -> str:
    """Write JSON for a ``<script>`` element.

    The text of a script element ends at ``</script`` and, after ``<!--<script``,
    not even there. Without a "<" neither can happen. The escapes also keep the
    JSON valid in XHTML, which EPUB uses.
    """
    text = json.dumps(data, ensure_ascii=False)
    for char in "<>&\u2028\u2029":
        text = text.replace(char, f"\\u{ord(char):04x}")
    return text


def doi_url(doi: str) -> str:
    """Link to a DOI. Older DOIs contain characters such as "<", "#" and "?"."""
    path = quote(doi, safe=";,/:@&=+$-_.!~*'()%")
    return "https://doi.org/" + re.sub(r"%(?![0-9A-Fa-f]{2})", "%25", path)


def query_value(value: str) -> str:
    """Quote a value for the query part of a URL."""
    return quote(value, safe="")
