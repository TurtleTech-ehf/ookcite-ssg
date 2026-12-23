"""Lightweight CITATION.cff parser with optional PyYAML and zero-dependency fallback."""

from __future__ import annotations

import dataclasses
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ._records import bib_entry, bib_key, bib_name, bib_text, doi_url, split_name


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
    # The parts of each author, when the source has them.
    names: tuple[dict[str, str], ...] = ()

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
        # ``bibtex`` is not used: that field is a second channel for ``@preamble``
        # and ``\\write18`` that the visible card does not show.
        key = bib_key(self.cite_key) or _default_key(self.authors, self.year, self.title)
        names = [
            bib_name(name) if " " in name.get("family", " ") else bib_text(author)
            for author, name in zip(self.authors, self.names, strict=True)
        ] if self.names else [_one_author(author) for author in self.authors]
        return bib_entry(key, dataclasses.asdict(self), names)


def _one_author(author: str) -> str:
    name = bib_text(author)
    return f"{{{name}}}" if re.search(r"\sand\s", name, flags=re.IGNORECASE) else name


def _default_key(authors: tuple[str, ...], year: int | None, title: str) -> str:
    surname = "project"
    if authors:
        first = authors[0].strip()
        surname = first.split(",", 1)[0] if "," in first else first.split()[-1]
    clean_surname = re.sub(r"[^A-Za-z0-9]", "", surname).lower() or "project"
    clean_title = re.sub(r"[^A-Za-z0-9]", "", title.split()[0] if title.split() else "").lower()
    year_s = str(year) if year is not None else "nd"
    return f"{clean_surname}{year_s}{clean_title}"


def _extract_cff_authors(raw_authors: Any) -> tuple[tuple[str, dict[str, str]], ...]:
    """Read authors as the text to show and the parts of the name."""
    if not isinstance(raw_authors, list):
        return ()
    out: list[tuple[str, dict[str, str]]] = []
    for entry in raw_authors:
        if isinstance(entry, str) and entry.strip():
            out.append((entry.strip(), split_name(entry)))
        elif isinstance(entry, dict):
            if entry.get("name"):
                name = str(entry["name"]).strip()
                out.append((name, {"literal": name}))
                continue
            given = str(entry.get("given-names") or "").strip()
            particle = str(entry.get("name-particle") or "").strip()
            family = str(entry.get("family-names") or "").strip()
            suffix = str(entry.get("name-suffix") or "").strip()
            surname = " ".join(p for p in (particle, family) if p)
            shown = " ".join(p for p in (given, surname, suffix) if p)
            if surname and given:
                parts = {"family": f"{surname}, {suffix}" if suffix else surname, "given": given}
                out.append((shown, parts))
            elif shown:
                out.append((shown, {"literal": shown}))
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
    """Read a CITATION.cff file when PyYAML is not installed."""
    data = _YamlSubset(text).block()
    return data if isinstance(data, dict) else {}


class _YamlSubset:
    """The part of YAML that CITATION.cff files use.

    Mappings, lists, plain, quoted and block scalars, and comments. Every
    scalar stays text.
    """

    _KEY = re.compile(r"""("[^"]*"|'[^']*'|[^\s:#"'\[{&*!|>%@`-][^:#]*?)\s*:(?:\s+(.*))?$""")

    def __init__(self, text: str) -> None:
        self.lines = [line.rstrip() for line in text.expandtabs().splitlines()]
        self.pos = 0

    def _peek(self) -> tuple[int, str] | None:
        while self.pos < len(self.lines):
            line = self.lines[self.pos]
            content = line.lstrip()
            if content and not content.startswith("#") and line not in {"---", "..."}:
                return len(line) - len(content), content
            self.pos += 1
        return None

    def block(self) -> Any:
        ahead = self._peek()
        if ahead is None:
            return ""
        indent, content = ahead
        return self._list(indent) if re.match(r"-(\s|$)", content) else self._mapping(indent)

    def _list(self, indent: int) -> list[Any]:
        items: list[Any] = []
        while (ahead := self._peek()) and ahead[0] == indent and re.match(r"-(\s|$)", ahead[1]):
            rest = ahead[1][1:].lstrip()
            column = indent + len(ahead[1]) - len(rest)
            if self._KEY.match(rest):
                # The first key of an entry shares its line with the dash.
                self.lines[self.pos] = " " * column + rest
                items.append(self._mapping(column))
                continue
            self.pos += 1
            if rest and not rest.startswith("#"):
                items.append(self._scalar(rest, indent))
            elif (ahead := self._peek()) and ahead[0] > indent:
                items.append(self.block())
        return items

    def _mapping(self, indent: int) -> dict[str, Any]:
        data: dict[str, Any] = {}
        while (ahead := self._peek()) and ahead[0] >= indent:
            match = self._KEY.match(ahead[1]) if ahead[0] == indent else None
            if ahead[0] == indent and ahead[1].startswith("-"):
                break
            self.pos += 1
            if not match:
                continue
            key, rest = match.group(1).strip("\"'"), (match.group(2) or "").strip()
            if rest and not rest.startswith("#"):
                data[key] = self._scalar(rest, indent)
                continue
            ahead = self._peek()
            is_list = ahead is not None and ahead[0] == indent and ahead[1].startswith("-")
            data[key] = self.block() if ahead and (ahead[0] > indent or is_list) else ""
        return data

    def _scalar(self, text: str, indent: int) -> Any:
        if re.fullmatch(r"[|>][-+0-9]*(\s+#.*)?", text):
            return self._block_scalar(indent, "\n" if text[0] == "|" else " ")
        # A value may go on in deeper lines.
        while self.pos < len(self.lines):
            line = self.lines[self.pos]
            if not line.strip() or len(line) - len(line.lstrip()) <= indent:
                break
            text = f"{text} {line.strip()}"
            self.pos += 1
        if match := re.match(r'"((?:[^"\\]|\\.)*)"', text):
            try:
                return str(json.loads(match.group(0)))
            except ValueError:
                return match.group(1)
        if match := re.match(r"'((?:[^']|'')*)'", text):
            return match.group(1).replace("''", "'")
        text = re.sub(r"\s+#.*$", "", text)
        if text.startswith("[") and text.endswith("]"):
            return [part.strip().strip("\"'") for part in text[1:-1].split(",") if part.strip()]
        return "" if text in {"~", "null"} else text

    def _block_scalar(self, indent: int, joint: str) -> str:
        lines: list[str] = []
        while self.pos < len(self.lines):
            line = self.lines[self.pos]
            if line.strip() and len(line) - len(line.lstrip()) <= indent:
                break
            lines.append(line.strip())
            self.pos += 1
        return joint.join(lines).strip()


def load_citation_cff(path: Path) -> CitationMeta:
    """Parse a CITATION.cff file into CitationMeta, preferring ``preferred-citation``."""
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore[import-untyped]

        # BaseLoader keeps every scalar as text: version 1.10 is not 1.1.
        data = yaml.load(text, Loader=yaml.BaseLoader) or {}
    except ImportError:
        data = _parse_yaml_fallback(text)
    except yaml.YAMLError as exc:
        raise ValueError(f"{path.name} is not valid YAML: {exc}") from exc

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
        authors=tuple(shown for shown, _parts in authors),
        year=year,
        venue=venue,
        version=version,
        doi=doi,
        url=url,
        entry_type=entry_type,
        message=message,
        names=tuple(parts for _shown, parts in authors),
    )
