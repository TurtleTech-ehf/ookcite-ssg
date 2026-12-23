"""Lightweight CITATION.cff parser with optional PyYAML and zero-dependency fallback."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ._records import doi_url


@dataclass(frozen=True)
class CitationMeta:
    """Normalized metadata for a ``.. ookcite-cite::`` card."""

    title: str
    authors: tuple[str, ...] = ()
    year: int | None = None
    venue: str = ""
    version: str = ""
    doi: str = ""
    url: str = ""
    entry_type: str = "software"
    cite_key: str = ""
    bibtex: str = ""
    message: str = ""

    def formatted_authors(self) -> str:
        return ", ".join(self.authors)

    def formatted_citation(self) -> str:
        parts: list[str] = []
        if self.authors:
            parts.append(self.formatted_authors())
        if self.year is not None:
            parts.append(f"({self.year})")
        title_str = self.title
        if self.version and self.entry_type == "software":
            title_str = f"{title_str} (v{self.version.lstrip('v')})"
        parts.append(f"{title_str}.")
        if self.venue:
            parts.append(f"{self.venue}.")
        if self.doi:
            parts.append(f"doi:{self.doi}")
        elif self.url:
            parts.append(self.url)
        return " ".join(parts)

    def to_jsonld(self) -> dict[str, Any]:
        schema_type = "SoftwareSourceCode" if self.entry_type == "software" else "ScholarlyArticle"
        obj: dict[str, Any] = {
            "@context": "https://schema.org",
            "@type": schema_type,
            "name": self.title,
        }
        if self.authors:
            obj["author"] = [{"@type": "Person", "name": a} for a in self.authors]
        if self.year is not None:
            obj["datePublished"] = str(self.year)
        if self.version:
            obj["version"] = self.version
        if self.doi:
            obj["identifier"] = doi_url(self.doi)
        if self.url:
            obj["url"] = self.url
        return obj

    def to_bibtex(self) -> str:
        # Never emit ``bibtex`` verbatim: that field is a second channel for
        # ``@preamble`` / ``\\write18`` that the visible card does not show.
        etype = _bib_type(self.entry_type)
        key = _bib_key(self.cite_key) or _bib_key(
            _default_key(self.authors, self.year, self.title)
        )
        key = key or "ref"
        lines = [f"@{etype}{{{key},"]
        title = _bib_atom(self.title)
        if title:
            lines.append(f"  title = {{{{{title}}}}},")
        authors = [atom for atom in (_bib_atom(author) for author in self.authors) if atom]
        if authors:
            lines.append(f"  author = {{{' and '.join(authors)}}},")
        venue = _bib_atom(self.venue)
        if venue:
            field = "journal" if etype == "article" else "booktitle"
            lines.append(f"  {field} = {{{venue}}},")
        version = _bib_atom(self.version)
        if version:
            lines.append(f"  version = {{{version}}},")
        if self.year is not None:
            year = _bib_atom(self.year)
            if year:
                lines.append(f"  year = {{{year}}},")
        doi = _bib_atom(self.doi)
        if doi:
            lines.append(f"  doi = {{{doi}}},")
        url = _bib_atom(self.url)
        if url:
            lines.append(f"  url = {{{url}}},")
        lines.append("}")
        return "\n".join(lines)


_BIB_TYPES = frozenset(
    {
        "article",
        "book",
        "booklet",
        "conference",
        "inbook",
        "incollection",
        "inproceedings",
        "manual",
        "mastersthesis",
        "misc",
        "phdthesis",
        "proceedings",
        "software",
        "techreport",
        "unpublished",
    }
)


def _bib_atom(value: object) -> str:
    """Drop characters that close a BibTeX value or start a TeX comment."""
    text = "" if value is None else str(value)
    text = re.sub(r"[\r\n\u2028\u2029]+", " ", text)
    return re.sub(r"[\\{}%]", "", text).strip()


def _bib_key(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_:-]", "", value)


def _bib_type(value: str) -> str:
    etype = value.strip().lower()
    return etype if etype in _BIB_TYPES else "misc"


def _default_key(authors: tuple[str, ...], year: int | None, title: str) -> str:
    surname = "project"
    if authors:
        first = authors[0].strip()
        surname = first.split(",", 1)[0] if "," in first else first.split()[-1]
    clean_surname = re.sub(r"[^A-Za-z0-9]", "", surname).lower() or "project"
    clean_title = re.sub(r"[^A-Za-z0-9]", "", title.split()[0] if title.split() else "").lower()
    year_s = str(year) if year is not None else "nd"
    return f"{clean_surname}{year_s}{clean_title}"


def _extract_cff_authors(raw_authors: Any) -> tuple[str, ...]:
    if not isinstance(raw_authors, list):
        return ()
    out: list[str] = []
    for entry in raw_authors:
        if isinstance(entry, str) and entry.strip():
            out.append(entry.strip())
        elif isinstance(entry, dict):
            if entry.get("name"):
                out.append(str(entry["name"]).strip())
                continue
            given = str(entry.get("given-names") or "").strip()
            particle = str(entry.get("name-particle") or "").strip()
            family = str(entry.get("family-names") or "").strip()
            parts = [p for p in (given, particle, family) if p]
            if parts:
                out.append(" ".join(parts))
    return tuple(out)


def _extract_year(data: dict[str, Any]) -> int | None:
    if isinstance(data.get("year"), int):
        return data["year"]
    for key in ("year", "date-released"):
        val = data.get(key)
        if val is not None:
            m = re.search(r"\b(1[89]\d{2}|20\d{2}|21\d{2})\b", str(val))
            if m:
                return int(m.group(1))
    return None


def _extract_doi(data: dict[str, Any]) -> str:
    if data.get("doi"):
        return re.sub(
            r"^https?://(?:dx\.)?doi\.org/", "", str(data["doi"]).strip(), flags=re.I
        )
    identifiers = data.get("identifiers")
    if isinstance(identifiers, list):
        for ident in identifiers:
            if isinstance(ident, dict) and str(ident.get("type", "")).lower() == "doi":
                val = str(ident.get("value") or "").strip()
                if val:
                    return re.sub(r"^https?://(?:dx\.)?doi\.org/", "", val, flags=re.I)
    return ""


def _parse_yaml_fallback(text: str) -> dict[str, Any]:
    """Minimal CITATION.cff parser when PyYAML is not installed."""
    root: dict[str, Any] = {}
    current_section: str | None = None
    current_list_key: str | None = None
    current_item: dict[str, Any] | None = None

    def _strip_quotes(s: str) -> str:
        s = s.strip()
        if len(s) >= 2 and s[0] == s[-1] and s[0] in {"'", '"'}:
            return s[1:-1]
        return s

    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))

        if indent == 0:
            current_section = None
            current_list_key = None
            current_item = None
            if ":" not in stripped:
                continue
            key, val = stripped.split(":", 1)
            key = key.strip()
            val = val.strip()
            if not val:
                if key == "preferred-citation":
                    root[key] = {}
                    current_section = key
                else:
                    root[key] = []
                    current_list_key = key
            else:
                root[key] = _strip_quotes(val)
            continue

        if current_section == "preferred-citation":
            pc = root["preferred-citation"]
            if stripped.startswith("- "):
                if current_list_key and isinstance(pc.get(current_list_key), list):
                    item_text = stripped[2:].strip()
                    current_item = {}
                    if ":" in item_text:
                        k, v = item_text.split(":", 1)
                        current_item[k.strip()] = _strip_quotes(v)
                    pc[current_list_key].append(current_item)
                continue
            if ":" in stripped:
                k, v = stripped.split(":", 1)
                k = k.strip()
                v = v.strip()
                if current_item is not None and indent >= 4:
                    current_item[k] = _strip_quotes(v)
                elif not v:
                    pc[k] = []
                    current_list_key = k
                    current_item = None
                else:
                    pc[k] = _strip_quotes(v)
                    current_list_key = None
                    current_item = None
        elif current_list_key is not None and isinstance(root.get(current_list_key), list):
            if stripped.startswith("- "):
                item_text = stripped[2:].strip()
                current_item = {}
                if ":" in item_text:
                    k, v = item_text.split(":", 1)
                    current_item[k.strip()] = _strip_quotes(v)
                root[current_list_key].append(current_item)
            elif current_item is not None and ":" in stripped:
                k, v = stripped.split(":", 1)
                current_item[k.strip()] = _strip_quotes(v)

    return root


def load_citation_cff(path: Path) -> CitationMeta:
    """Parse a CITATION.cff file into CitationMeta, preferring ``preferred-citation``."""
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore[import-untyped]

        data = yaml.safe_load(text) or {}
    except ImportError:
        data = _parse_yaml_fallback(text)

    if not isinstance(data, dict):
        raise ValueError(f"Expected mapping in CITATION.cff at {path}")

    preferred = data.get("preferred-citation")
    source = preferred if isinstance(preferred, dict) and preferred.get("title") else data

    raw_type = str(
        source.get("type") or ("article" if source is preferred else "software")
    ).lower()
    entry_type = {
        "article": "article",
        "conference-paper": "inproceedings",
        "proceedings": "inproceedings",
        "book": "book",
        "software": "software",
    }.get(raw_type, "misc")

    title = str(source.get("title") or data.get("title") or path.parent.name).strip()
    authors = _extract_cff_authors(source.get("authors") or data.get("authors"))
    year = _extract_year(source) or _extract_year(data)
    venue = str(
        source.get("journal")
        or source.get("collection-title")
        or source.get("publisher")
        or ""
    ).strip()
    version = str(source.get("version") or data.get("version") or "").strip()
    doi = _extract_doi(source) or _extract_doi(data)
    url = str(
        source.get("url")
        or data.get("url")
        or data.get("repository-code")
        or ""
    ).strip()
    message = str(data.get("message") or "").strip()

    return CitationMeta(
        title=title,
        authors=authors,
        year=year,
        venue=venue,
        version=version,
        doi=doi,
        url=url,
        entry_type=entry_type,
        message=message,
    )
