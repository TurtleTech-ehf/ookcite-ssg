"""Read entries of the public OokCite API and write them into HTML and BibTeX safely.

This file is shared: edit ``packages/core/python/records.py`` and run
``scripts/sync_assets.py``. The browser script, the Ruby, PHP and Lua plugins
and the Hugo templates follow the same rules, and ``tests/shared`` holds the
records that every one of them has to read the same way.
"""

from __future__ import annotations

import html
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


READ_LABELS = {
    "submittedVersion": "Read (preprint)",
    "acceptedVersion": "Read (accepted manuscript)",
    "publishedVersion": "Read",
}


def reading_copy(raw: Any) -> dict[str, str] | None:
    """Keep just the public address and version of an explicit offer."""
    if not isinstance(raw, dict):
        return None
    url, version = raw.get("url"), raw.get("version")
    if not isinstance(version, str) or version not in READ_LABELS:
        return None
    if not isinstance(url, str) or not re.fullmatch(
        r"https://read\.turtletech\.us/read/[0-9a-f]{16}", url
    ):
        return None
    return {"url": url, "version": version}


def reading_link(raw: Any, title: str) -> str:
    copy = reading_copy(raw)
    if not copy:
        return ""
    label = READ_LABELS[copy["version"]]
    title = html.escape(title).replace("\r", "&#13;").replace("\n", "&#10;")
    return (
        f'<a class="ook-badge ook-read" href="{copy["url"]}" rel="noreferrer noopener" '
        f'aria-label="{label} - {title}">{label}</a>'
    )


def public_field(value: Any) -> str:
    url = _text(value)
    return "" if "/read/" in url and re.search(r"[?#&]for=", url, re.IGNORECASE) else url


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
    copy = reading_copy(item.get("reading_copy"))
    return {
        **({"reading_copy": copy} if copy else {}),
        "cite_key": _text(pick("cite_key", "citation_key", "key")),
        "title": _text(pick("title")) or "Untitled",
        "authors": [name for name, _parts in authors],
        "names": [parts for _name, parts in authors],
        "year": next((year for year in map(_year, years) if year), None),
        "venue": _text(pick(*VENUE_KEYS)),
        "doi": _DOI_PREFIX_RE.sub("", _text(pick("doi"))),
        "url": public_field(pick("url")),
        "oa_pdf_url": public_field(pick("oa_pdf_url", "pdf_url", "open_access_url")),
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


# Entry types of the API that BibTeX has another name for.
_BIB_ALIASES = {"thesis": "phdthesis", "report": "techreport"}
# Field that holds the venue, for each BibTeX entry type.
_BIB_VENUES = {
    "article": "journal",
    "book": "publisher",
    "booklet": "howpublished",
    "conference": "booktitle",
    "inbook": "booktitle",
    "incollection": "booktitle",
    "inproceedings": "booktitle",
    "manual": "organization",
    "mastersthesis": "school",
    "misc": "howpublished",
    "phdthesis": "school",
    "proceedings": "publisher",
    "software": "publisher",
    "techreport": "institution",
    "unpublished": "note",
}


def bib_text(value: Any) -> str:
    """Write plain text as a BibTeX value that TeX prints and does not obey.

    Backslashes, braces and percent signs could end the value or start a
    command, so they are dropped. "^" has to go too: TeX reads "^^5c" as a
    backslash.
    """
    text = "" if value is None else str(value)
    text = re.sub(r"[\r\n\u2028\u2029]+", " ", text)
    text = re.sub(r"[\\{}%\x00-\x08\x0b-\x1f\x7f]", "", text)
    text = re.sub(r"[&#$_]", lambda match: "\\" + match.group(0), text)
    return text.replace("^", "\\textasciicircum{}").replace("~", "\\textasciitilde{}").strip()


def bib_url(value: Any) -> str:
    """Write a URL or DOI as a BibTeX value; it stays usable after TeX read it."""
    text = re.sub(r"[\\{}\s\x00-\x1f\x7f]", "", "" if value is None else str(value))
    text = re.sub(r"%(?![0-9A-Fa-f]{2})", "", text)
    text = text.replace("^", "%5E").replace("~", "%7E").replace("$", "%24")
    return re.sub(r"[&#_%]", lambda match: "\\" + match.group(0), text)


def bib_name(parts: dict[str, str]) -> str:
    """Write one author. Braces keep a name together that BibTeX would split."""
    family, given = bib_text(parts.get("family")), bib_text(parts.get("given"))
    if family and given:
        name = f"{family}, {given}"
        return f"{{{name}}}" if re.search(r"\sand\s", name, flags=re.IGNORECASE) else name
    name = bib_text(parts.get("literal")) or family or given
    return f"{{{name}}}" if re.search(r"[\s,]", name) else name


def bib_type(value: str) -> str:
    etype = value.strip().lower()
    etype = _BIB_ALIASES.get(etype, etype)
    return etype if etype in _BIB_VENUES else "misc"


def bib_key(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_:-]", "", value)


def bib_entry(key: str, record: dict[str, Any], names: list[str] | None = None) -> str:
    """Write a record as one BibTeX entry.

    BibTeX that came with a record is never copied: it can carry "@preamble"
    and commands that the visible reference does not show.
    """
    etype = bib_type(str(record.get("entry_type") or "article"))
    if names is None:
        names = [bib_name(parts) for parts in record.get("names") or ()]
    pages = str(record.get("pages") or "")
    pages = re.sub(r"(?<=[^\s\u2013-])\s*[-\u2013]+\s*(?=[^\s\u2013-])", "--", pages)
    fields = [
        ("title", f"{{{title}}}" if (title := bib_text(record.get("title"))) else ""),
        ("author", " and ".join(name for name in names if name)),
        (_BIB_VENUES[etype], bib_text(record.get("venue"))),
        ("version", bib_text(record.get("version"))),
        ("year", bib_text(record.get("year"))),
        ("volume", bib_text(record.get("volume"))),
        ("number", bib_text(record.get("issue"))),
        ("pages", bib_text(pages)),
        ("doi", bib_url(record.get("doi"))),
        ("url", bib_url(record.get("url"))),
    ]
    lines = [f"  {name} = {{{value}}}," for name, value in fields if value]
    return "\n".join([f"@{etype}{{{bib_key(key) or 'ref'},", *lines, "}"])
