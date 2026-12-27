"""HTML rendering and HTTP caching for mkdocs-ookcite."""

from __future__ import annotations

import html
import json
import re
import time
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ._records import bib_entry, bib_text, doi_url, normalize_records, query_value, reading_link, script_json

TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{6,64}$")
DEFAULT_API_BASE = "https://ookcite-api.turtletech.us"
DEFAULT_APP_BASE = "https://ookcite.turtletech.us"


def esc(val: Any) -> str:
    # The result goes through Markdown, where a blank line ends an HTML block.
    # Exports separate the parts of some fields with control characters.
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", str(val or ""))
    text = html.escape(text, quote=True)
    return text.replace("\r", "&#13;").replace("\n", "&#10;")


def validate_token(raw: str) -> str:
    cleaned = raw.strip()
    m = re.search(r"/shared/([A-Za-z0-9_-]{6,64})(?:/|$|\?)", cleaned)
    if m:
        cleaned = m.group(1)
    if not TOKEN_RE.match(cleaned):
        raise ValueError(f"Invalid OokCite share token: {raw!r}")
    return cleaned


def parse_kv_block(body: str) -> dict[str, str]:
    opts: dict[str, str] = {}
    for line in body.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if ":" in s:
            k, v = s.split(":", 1)
            opts[k.strip().lower()] = v.strip().strip("'\"")
        elif "token" not in opts:
            opts["token"] = s
    return opts


def fetch_collection_bundle(
    token: str,
    *,
    api_base: str = DEFAULT_API_BASE,
    cache_dir: Path | None = None,
    cache_ttl_s: int = 3600,
    timeout_s: float = 10.0,
    offline: bool = False,
) -> tuple[dict[str, Any] | None, str]:
    """Fetch JSON payload + canonical export.bib for a shared collection."""
    clean = validate_token(token)
    if cache_dir:
        cache_dir.mkdir(parents=True, exist_ok=True)

    def load(suffix: str, path: str, accept: str, parse: Callable[[str], Any]) -> Any:
        """Read the fresh copy, else the API, else the old copy."""
        cached = cache_dir / f"{clean}{suffix}" if cache_dir else None

        def read_cached() -> Any:
            return parse(cached.read_text(encoding="utf-8")) if cached and cached.is_file() else None

        if cached and cached.is_file():
            age = time.time() - cached.stat().st_mtime
            if (offline or cache_ttl_s < 0 or age <= cache_ttl_s) and (value := read_cached()):
                return value
        if offline:
            return None
        request = urllib.request.Request(
            f"{api_base.rstrip('/')}/api/v1/shared/{clean}{path}",
            headers={"Accept": accept, "User-Agent": "mkdocs-ookcite/0.2.6"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout_s) as resp:
                text = resp.read().decode("utf-8")
        except (OSError, ValueError):
            return read_cached()
        value = parse(text)
        if not value:
            return read_cached()
        if cached:
            cached.write_text(text, encoding="utf-8")
        return value

    payload = load(".json", "", "application/json", _parse_payload)
    bib = load(".bib", "/export.bib", "application/x-bibtex, text/plain", _parse_bibtex)
    return payload, f"{bib}\n" if bib else ""


def _parse_bibtex(text: str) -> str:
    # Some gateways answer with an HTML page and status 200.
    return "" if text.lstrip().startswith("<") else text.strip()


def _parse_payload(text: str) -> dict[str, Any] | None:
    try:
        payload = json.loads(text)
    except ValueError:
        return None
    return payload if isinstance(payload, dict) else None


def render_collection_html(
    token: str,
    alias: str,
    payload: dict[str, Any] | None,
    *,
    opts: dict[str, str],
    api_base: str,
    app_base: str,
    static_bib_href: str,
    jsonld: bool = False,
) -> str:
    entries = normalize_records(payload)
    limit = int(opts["limit"]) if opts.get("limit", "").isdigit() else 0
    if limit > 0:
        entries = entries[:limit]
    title = opts.get("title") or (payload.get("name") if payload else f"OokCite ({token})")
    desc = (payload.get("description") if payload else "") or ""
    group = opts.get("group", "year")
    facets = opts.get("facets", "true").lower() != "false"
    search = opts.get("search", "true").lower() != "false"
    shared_url = esc(f"{app_base.rstrip('/')}/shared/{token}")

    items_html = "".join(
        f'<li class="ook-entry"><div class="ook-entry-main">'
        f'<span class="ook-entry-title">{esc(e["title"])}</span>'
        f'<div class="ook-authors">{esc(", ".join(e["authors"][:6]))}</div>'
        f'{reading_link(e.get("reading_copy"), e["title"])}'
        f'</div></li>'
        for e in entries
    )
    empty = (
        '<div class="ook-empty">No references.</div>'
        if payload is not None
        else f'<div class="ook-empty">Loading from <a href="{shared_url}" target="_blank" '
        'rel="noopener">OokCite</a>&hellip;</div>'
    )
    body = f'<ul class="ook-list">{items_html}</ul>' if entries else empty
    json_tag = (
        '<script type="application/json" data-ook-data="1">'
        + script_json(entries)
        + "</script>"
        if payload is not None
        else ""
    )

    return (
        '<div class="ookcite-widget ookcite-widget--rich">'
        f'<div class="ookcite-shell" data-ook-token="{esc(token)}" '
        f'data-ook-name="{esc(alias)}" data-ook-custom-title="{esc(opts.get("title"))}" '
        f'data-ook-api="{esc(api_base.rstrip("/"))}" data-ook-app="{esc(app_base.rstrip("/"))}" '
        f'data-ook-group="{esc(group)}" data-ook-search="{str(search).lower()}" '
        f'data-ook-facets="{str(facets).lower()}" data-ook-limit="{limit}">'
        '<div class="ook-header">'
        f'<div class="ook-heading-wrap"><span class="ook-title">{esc(title)}</span>'
        + (f'<span class="ook-count">{len(entries)}</span>' if entries else "")
        + (f'<p class="ook-desc">{esc(desc)}</p>' if desc else "")
        + '</div><div class="ook-actions">'
        + f'<a class="ook-btn" href="{esc(static_bib_href)}" download="{esc(alias)}.bib">Export .bib</a>'
        + f'<a class="ook-btn ook-btn--primary" href="{shared_url}" target="_blank" rel="noopener">Open in OokCite &rarr;</a>'
        + '</div></div>'
        '<div class="ook-controls"></div>'
        f'<div class="ook-body">{body}</div>'
        f'{json_tag}'
        f'<div class="ook-footer"><span>Filter or select to export .bib / CSL-JSON</span>'
        f'<span>Powered by <a href="{esc(app_base.rstrip("/"))}/" target="_blank" rel="noopener">OokCite</a></span></div>'
        + ("</div>" + (_jsonld(title, entries) if jsonld and entries else "") + "</div>")
    )


def _jsonld(name: str, entries: list[dict[str, Any]]) -> str:
    items = []
    for position, entry in enumerate(entries, start=1):
        article: dict[str, Any] = {"@type": "ScholarlyArticle", "name": entry["title"]}
        if entry["authors"]:
            article["author"] = [{"@type": "Person", "name": author} for author in entry["authors"]]
        if entry["year"]:
            article["datePublished"] = str(entry["year"])
        if entry["venue"]:
            article["isPartOf"] = {"@type": "Periodical", "name": entry["venue"]}
        if entry["doi"]:
            article["sameAs"] = doi_url(entry["doi"])
        items.append({"@type": "ListItem", "position": position, "item": article})
    data = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": name,
        "numberOfItems": len(items),
        "itemListElement": items,
    }
    return f'<script type="application/ld+json">{script_json(data)}</script>'


def render_bib_html(
    token: str,
    alias: str,
    bib_text: str,
    *,
    opts: dict[str, str],
    app_base: str,
    static_bib_href: str,
) -> str:
    title = opts.get("title") or f"BibTeX — {alias}"
    collapsed = opts.get("collapsed", "false").lower() == "true"
    open_attr = "" if collapsed else " open"
    shared_url = esc(f"{app_base.rstrip('/')}/shared/{token}")
    return (
        '<div class="ookcite-bib-block">'
        '<div class="ook-bib-head">'
        f'<span class="ook-title">{esc(title)}</span>'
        '<div class="ook-actions">'
        f'<button type="button" class="ook-btn" data-ook-copy-text="{esc(bib_text)}">Copy .bib</button>'
        f'<a class="ook-btn" href="{esc(static_bib_href)}" download="{esc(alias)}.bib">Download .bib</a>'
        f'<a class="ook-btn ook-btn--primary" href="{shared_url}" target="_blank" rel="noopener">Open in OokCite &rarr;</a>'
        '</div></div>'
        f'<details class="ook-bib-details"{open_attr}><summary>BibTeX source ({esc(alias)}.bib)</summary>'
        f'<pre class="ook-bib-pre"><code>{esc(bib_text)}</code></pre></details>'
        '</div>'
    )


def render_cite_card_html(opts: dict[str, str], *, app_base: str) -> str:
    title = opts.get("title", "Software")
    authors = opts.get("authors", "")
    year = opts.get("year", "")
    doi = opts.get("doi", "")
    url = opts.get("url", "")
    key = re.sub(r"[^a-z0-9]", "", f"{authors.split()[0] if authors else 'ref'}{year}").lower()
    bib = bib_entry(
        key,
        {"entry_type": "software", "title": title, "year": year, "doi": doi, "url": url},
        [bib_text(name) for name in re.split(r"\s+and\s+|;", authors)],
    )
    cit = " ".join(p for p in (authors, f"({year})" if year else "", f"{title}.", f"doi:{doi}" if doi else url) if p)
    actions = [f'<button type="button" class="ook-badge" data-ook-copy-text="{esc(bib)}">Copy BibTeX</button>']
    if doi:
        actions.append(f'<a class="ook-badge" href="{esc(doi_url(doi))}" target="_blank" rel="noopener">DOI</a>')
        actions.append(
            f'<a class="ook-badge ook-badge--ook" href="{esc(app_base.rstrip("/"))}/app?q={query_value(doi)}" '
            'target="_blank" rel="noopener">Open in OokCite</a>'
        )
    return (
        '<aside class="ookcite-card">'
        f'<div class="ook-card-head"><span class="ook-card-title">{esc(opts.get("heading", "How to cite"))}</span>'
        f'<div class="ook-badges">{"".join(actions)}</div></div>'
        f'<p class="ook-card-citation">{esc(cit)}</p>'
        f'<details class="ook-card-bib"><summary>BibTeX</summary><pre><code>{esc(bib)}</code></pre></details>'
        '</aside>'
    )
