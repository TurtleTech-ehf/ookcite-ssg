"""HTTP client, disk cache, offline snapshots, .bib export & CSL-JSON serialization for OokCite."""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from ._records import normalize_record
from ._records import split_name as _author_parts

DEFAULT_API_BASE = "https://ookcite-api.turtletech.us"
DEFAULT_APP_BASE = "https://ookcite.turtletech.us"
DEFAULT_TIMEOUT_S = 10.0
DEFAULT_CACHE_TTL_S = 3600

TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{6,64}$")
DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")

# Entry types of the API and of BibTeX, as CSL 1.0.2 names them.
CSL_TYPES = {
    "article": "article-journal",
    "book": "book",
    "booklet": "pamphlet",
    "conference": "paper-conference",
    "inbook": "chapter",
    "incollection": "chapter",
    "inproceedings": "paper-conference",
    "manual": "report",
    "mastersthesis": "thesis",
    "patent": "patent",
    "phdthesis": "thesis",
    "proceedings": "book",
    "report": "report",
    "software": "software",
    "techreport": "report",
    "thesis": "thesis",
    "unpublished": "manuscript",
}


@dataclass(frozen=True)
class CollectionEntry:
    """Normalized entry from a public OokCite shared collection."""

    title: str
    authors: tuple[str, ...] = ()
    year: int | None = None
    venue: str = ""
    doi: str = ""
    url: str = ""
    oa_pdf_url: str = ""
    abstract: str = ""
    bibtex: str = ""
    entry_type: str = "article"
    cite_key: str = ""
    volume: str = ""
    issue: str = ""
    pages: str = ""
    tags: tuple[str, ...] = ()
    names: tuple[dict[str, str], ...] = ()

    @property
    def resolved_key(self) -> str:
        return self.cite_key.strip() or _make_cite_key(self.surnames, self.year, self.title)

    @property
    def surnames(self) -> tuple[str, ...]:
        """Family names as the API gives them, so "Sen Gupta" stays whole."""
        names = self.names or tuple(_author_parts(author) for author in self.authors)
        return tuple(name.get("family") or name.get("literal", "") for name in names)

    def formatted_authors(self, max_authors: int = 6) -> str:
        if not self.authors:
            return ""
        if len(self.authors) <= max_authors:
            return ", ".join(self.authors)
        return ", ".join(self.authors[:max_authors]) + " et al."

    def short_cite_label(self) -> str:
        if not self.authors:
            surname = self.resolved_key
        else:
            surname = self.surnames[0]
            if len(self.authors) == 2:
                surname = f"{surname} & {self.surnames[1]}"
            elif len(self.authors) > 2:
                surname = f"{surname} et al."
        yr = str(self.year) if self.year is not None else "n.d."
        return f"{surname}, {yr}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "cite_key": self.resolved_key,
            "title": self.title,
            "authors": list(self.authors),
            "names": list(self.names),
            "year": self.year,
            "venue": self.venue,
            "doi": self.doi,
            "url": self.url,
            "oa_pdf_url": self.oa_pdf_url,
            "abstract": self.abstract,
            "bibtex": self.bibtex,
            "entry_type": self.entry_type,
            "volume": self.volume,
            "issue": self.issue,
            "pages": self.pages,
            "tags": list(self.tags),
        }

    def to_csl(self) -> dict[str, Any]:
        names = self.names or tuple(_author_parts(author) for author in self.authors)
        csl: dict[str, Any] = {
            "id": self.resolved_key,
            "type": CSL_TYPES.get(self.entry_type, "document"),
            "title": self.title,
            "author": [dict(name) for name in names],
        }
        if self.year is not None:
            csl["issued"] = {"date-parts": [[self.year]]}
        if self.venue:
            csl["container-title"] = self.venue
        for field_name, value in (
            ("volume", self.volume),
            ("issue", self.issue),
            ("page", self.pages),
        ):
            if value:
                csl[field_name] = value
        if self.doi:
            csl["DOI"] = self.doi
        if self.url:
            csl["URL"] = self.url
        return csl

    def to_jsonld(self) -> dict[str, Any]:
        obj: dict[str, Any] = {
            "@type": "ScholarlyArticle",
            "name": self.title,
        }
        if self.authors:
            obj["author"] = [{"@type": "Person", "name": a} for a in self.authors]
        if self.year is not None:
            obj["datePublished"] = str(self.year)
        if self.venue:
            obj["isPartOf"] = {"@type": "Periodical", "name": self.venue}
        if self.doi:
            obj["identifier"] = f"https://doi.org/{self.doi}"
            obj["sameAs"] = f"https://doi.org/{self.doi}"
        elif self.url:
            obj["url"] = self.url
        return obj

    def to_bibtex(self) -> str:
        if self.bibtex.strip():
            return self.bibtex.strip()
        key = self.resolved_key
        etype = self.entry_type.strip() or "article"
        lines = [f"@{etype}{{{key},"]
        if self.title:
            lines.append(f"  title = {{{{{self.title}}}}},")
        if self.authors:
            lines.append(f"  author = {{{' and '.join(self.authors)}}},")
        if self.venue:
            venue_field = "booktitle" if etype in {"inproceedings", "incollection"} else "journal"
            lines.append(f"  {venue_field} = {{{self.venue}}},")
        if self.year is not None:
            lines.append(f"  year = {{{self.year}}},")
        if self.volume:
            lines.append(f"  volume = {{{self.volume}}},")
        if self.issue:
            lines.append(f"  number = {{{self.issue}}},")
        if self.pages:
            lines.append(f"  pages = {{{self.pages}}},")
        if self.doi:
            lines.append(f"  doi = {{{self.doi}}},")
        if self.url:
            lines.append(f"  url = {{{self.url}}},")
        lines.append("}")
        return "\n".join(lines)


@dataclass(frozen=True)
class SharedCollection:
    """Normalized payload from ``GET /api/v1/shared/{token}`` + ``/export.bib``."""

    token: str
    name: str
    description: str = ""
    entries: tuple[CollectionEntry, ...] = field(default_factory=tuple)
    bibtex_export: str = ""

    @property
    def count(self) -> int:
        return len(self.entries)

    def to_bibtex(self) -> str:
        if self.bibtex_export.strip():
            return self.bibtex_export.strip() + "\n"
        return "\n\n".join(e.to_bibtex() for e in self.entries) + ("\n" if self.entries else "")

    def to_csl_json(self) -> str:
        return json.dumps([e.to_csl() for e in self.entries], ensure_ascii=False, indent=2)

    def to_jsonld(self, app_base: str = DEFAULT_APP_BASE) -> dict[str, Any]:
        return {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": self.name,
            "description": self.description or f"OokCite shared bibliography ({self.count} entries)",
            "url": f"{app_base.rstrip('/')}/shared/{self.token}",
            "numberOfItems": self.count,
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx + 1,
                    "item": e.to_jsonld(),
                }
                for idx, e in enumerate(self.entries)
            ],
        }

    def find_entry(self, key_or_doi: str) -> CollectionEntry | None:
        needle = key_or_doi.strip().lower()
        needle_doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", needle, flags=re.IGNORECASE)
        for entry in self.entries:
            if entry.resolved_key.lower() == needle:
                return entry
            if entry.cite_key and entry.cite_key.lower() == needle:
                return entry
            if entry.doi and entry.doi.lower() == needle_doi:
                return entry
        return None


def validate_token(token: str) -> str:
    """Validate and return a clean OokCite share token."""
    cleaned = token.strip()
    match = re.search(r"/shared/([A-Za-z0-9_-]{6,64})(?:/|$|\?)", cleaned)
    if match:
        cleaned = match.group(1)
    if not TOKEN_RE.match(cleaned):
        raise ValueError(f"Invalid OokCite share token: {token!r}")
    return cleaned


def resolve_token(token_or_alias: str, collections_map: dict[str, str] | None = None) -> tuple[str, str]:
    """Resolve an alias from ``ookcite_collections`` or validate a raw token.

    Returns ``(alias_or_token, validated_token)``.
    """
    raw = token_or_alias.strip()
    if collections_map and raw in collections_map:
        return raw, validate_token(collections_map[raw])
    tok = validate_token(raw)
    if collections_map:
        for alias, mapped in collections_map.items():
            try:
                if validate_token(mapped) == tok:
                    return alias, tok
            except ValueError:
                continue
    return tok, tok


def _make_cite_key(surnames: tuple[str, ...], year: int | None, title: str) -> str:
    surname = surnames[0] if surnames else "ref"
    surname_clean = re.sub(r"[^A-Za-z0-9]", "", surname).lower() or "ref"
    year_part = str(year) if year is not None else "nd"
    word = ""
    for candidate in re.findall(r"[A-Za-z0-9]+", title):
        low = candidate.lower()
        if low not in {"a", "an", "the", "on", "of", "in", "for", "and", "to", "with"}:
            word = low
            break
    return f"{surname_clean}{year_part}{word}"


def parse_shared_payload(
    token: str,
    payload: dict[str, Any],
    *,
    bibtex_export: str = "",
) -> SharedCollection:
    """Normalize OokCite ``/api/v1/shared/{token}`` JSON into a SharedCollection."""
    name = str(payload.get("name") or payload.get("title") or f"Collection {token}").strip()
    description = str(payload.get("description") or "").strip()
    entries: list[CollectionEntry] = []
    for item in payload.get("entries") or payload.get("items") or []:
        if not isinstance(item, dict):
            continue
        record = normalize_record(item)
        meta = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
        entries.append(
            CollectionEntry(
                **{
                    key: tuple(value) if isinstance(value, list) else value
                    for key, value in record.items()
                },
                bibtex=str(
                    item.get("bibtex") or meta.get("bibtex") or meta.get("raw_bibtex") or ""
                ).strip(),
            )
        )

    return SharedCollection(
        token=token,
        name=name,
        description=description,
        entries=tuple(entries),
        bibtex_export=bibtex_export,
    )


def _origin_of(url: str) -> tuple[str, str | None, int | None]:
    parts = urlsplit(url.strip())
    return (parts.scheme, parts.hostname, parts.port)


class _SameOriginRedirect(urllib.request.HTTPRedirectHandler):
    """Follow redirects only when they stay on the URL's own origin."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        if _origin_of(newurl) != _origin_of(req.full_url):
            raise urllib.error.URLError(f"redirect left configured origin: {newurl}")
        if _origin_of(newurl)[0] not in {"http", "https"}:
            raise urllib.error.URLError(f"redirect scheme refused: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _urlopen(req: urllib.request.Request, timeout: float):
    scheme, host, _port = _origin_of(req.full_url)
    if scheme not in {"http", "https"} or not host:
        raise urllib.error.URLError(f"refusing non-http fetch: {req.full_url}")
    opener = urllib.request.build_opener(_SameOriginRedirect)
    return opener.open(req, timeout=timeout)


def _fetch_text(url: str, *, accept: str, timeout_s: float) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "Accept": accept,
            "User-Agent": "sphinx-ookcite/0.1 (+https://ookcite.turtletech.us)",
        },
    )
    with _urlopen(req, timeout_s) as resp:
        final = resp.geturl()
        if _origin_of(final) != _origin_of(url):
            raise urllib.error.URLError(f"redirect left configured origin: {final}")
        return resp.read().decode("utf-8")


def fetch_shared_bibtex(
    token: str,
    *,
    api_base: str = DEFAULT_API_BASE,
    cache_dir: Path | None = None,
    snapshot_dir: Path | None = None,
    cache_ttl_s: int = DEFAULT_CACHE_TTL_S,
    timeout_s: float = DEFAULT_TIMEOUT_S,
    offline: bool = False,
) -> str:
    """Fetch canonical BibTeX from ``GET /api/v1/shared/{token}/export.bib``."""
    clean_token = validate_token(token)
    if snapshot_dir is not None:
        snap_bib = snapshot_dir / f"{clean_token}.bib"
        if snap_bib.is_file():
            return snap_bib.read_text(encoding="utf-8")

    cache_path: Path | None = None
    if cache_dir is not None:
        cache_dir.mkdir(parents=True, exist_ok=True)
        cache_path = cache_dir / f"{clean_token}.bib"
        if cache_path.is_file():
            age = time.time() - cache_path.stat().st_mtime
            if offline or cache_ttl_s < 0 or age <= cache_ttl_s:
                return cache_path.read_text(encoding="utf-8")

    if offline:
        return ""

    url = f"{api_base.rstrip('/')}/api/v1/shared/{clean_token}/export.bib"
    try:
        bib = _fetch_text(url, accept="application/x-bibtex, text/plain", timeout_s=timeout_s)
    except (urllib.error.URLError, TimeoutError, OSError):
        if cache_path is not None and cache_path.is_file():
            return cache_path.read_text(encoding="utf-8")
        return ""

    if cache_path is not None and bib.strip():
        cache_path.write_text(bib, encoding="utf-8")
    return bib


def fetch_shared_collection(
    token: str,
    *,
    api_base: str = DEFAULT_API_BASE,
    cache_dir: Path | None = None,
    snapshot_dir: Path | None = None,
    cache_ttl_s: int = DEFAULT_CACHE_TTL_S,
    timeout_s: float = DEFAULT_TIMEOUT_S,
    include_bibtex: bool = True,
    offline: bool = False,
) -> SharedCollection:
    """Fetch a public shared collection from OokCite with snapshot & disk caching."""
    clean_token = validate_token(token)
    payload: dict[str, Any] | None = None

    if snapshot_dir is not None:
        snap_json = snapshot_dir / f"{clean_token}.json"
        if snap_json.is_file():
            payload = json.loads(snap_json.read_text(encoding="utf-8"))

    cache_path: Path | None = None
    if payload is None and cache_dir is not None:
        cache_dir.mkdir(parents=True, exist_ok=True)
        cache_path = cache_dir / f"{clean_token}.json"
        if cache_path.is_file():
            age = time.time() - cache_path.stat().st_mtime
            if offline or cache_ttl_s < 0 or age <= cache_ttl_s:
                payload = json.loads(cache_path.read_text(encoding="utf-8"))

    if payload is None:
        if offline:
            raise FileNotFoundError(
                f"Offline mode enabled and no cached/snapshot payload found for {clean_token}"
            )
        url = f"{api_base.rstrip('/')}/api/v1/shared/{clean_token}"
        try:
            raw_text = _fetch_text(url, accept="application/json", timeout_s=timeout_s)
            payload = json.loads(raw_text)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
            if cache_path is not None and cache_path.is_file():
                payload = json.loads(cache_path.read_text(encoding="utf-8"))
            else:
                raise
        if cache_path is not None:
            cache_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

    bib_text = ""
    if include_bibtex:
        bib_text = fetch_shared_bibtex(
            clean_token,
            api_base=api_base,
            cache_dir=cache_dir,
            snapshot_dir=snapshot_dir,
            cache_ttl_s=cache_ttl_s,
            timeout_s=timeout_s,
            offline=offline,
        )

    return parse_shared_payload(clean_token, payload, bibtex_export=bib_text)
