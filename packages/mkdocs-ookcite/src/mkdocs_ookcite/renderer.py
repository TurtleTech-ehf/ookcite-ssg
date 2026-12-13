"""HTML rendering and HTTP caching for mkdocs-ookcite."""

from __future__ import annotations

import html
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{6,64}$")
DEFAULT_API_BASE = "https://ookcite-api.turtletech.us"
DEFAULT_APP_BASE = "https://ookcite.turtletech.us"


def esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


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
    json_path = cache_dir / f"{clean}.json" if cache_dir else None
    bib_path = cache_dir / f"{clean}.bib" if cache_dir else None
    if cache_dir:
        cache_dir.mkdir(parents=True, exist_ok=True)

    payload: dict[str, Any] | None = None
    if json_path and json_path.is_file():
        age = time.time() - json_path.stat().st_mtime
        if offline or cache_ttl_s < 0 or age <= cache_ttl_s:
            payload = json.loads(json_path.read_text(encoding="utf-8"))

    if payload is None and not offline:
        req = urllib.request.Request(
            f"{api_base.rstrip('/')}/api/v1/shared/{clean}",
            headers={"Accept": "application/json", "User-Agent": "mkdocs-ookcite/0.1"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            if json_path:
                json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
            if json_path and json_path.is_file():
                payload = json.loads(json_path.read_text(encoding="utf-8"))

    bib = ""
    if bib_path and bib_path.is_file():
        age = time.time() - bib_path.stat().st_mtime
        if offline or cache_ttl_s < 0 or age <= cache_ttl_s:
            bib = bib_path.read_text(encoding="utf-8")

    if not bib and not offline:
        req_b = urllib.request.Request(
            f"{api_base.rstrip('/')}/api/v1/shared/{clean}/export.bib",
            headers={"Accept": "application/x-bibtex, text/plain", "User-Agent": "mkdocs-ookcite/0.1"},
        )
        try:
            with urllib.request.urlopen(req_b, timeout=timeout_s) as resp:
                bib = resp.read().decode("utf-8")
            if bib_path and bib.strip():
                bib_path.write_text(bib, encoding="utf-8")
        except (urllib.error.URLError, TimeoutError, OSError):
            if bib_path and bib_path.is_file():
                bib = bib_path.read_text(encoding="utf-8")

    return payload, bib


def normalize_entries(payload: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not payload:
        return []
    out: list[dict[str, Any]] = []
    for item in payload.get("entries") or payload.get("items") or []:
        if not isinstance(item, dict):
            continue
        authors = item.get("authors") or []
        if isinstance(authors, str):
            authors = [a.strip() for a in re.split(r"\s+and\s+|;", authors) if a.strip()]
        elif isinstance(authors, list):
            norm_a = []
            for a in authors:
                if isinstance(a, str):
                    norm_a.append(a)
                elif isinstance(a, dict):
                    norm_a.append(
                        a.get("name")
                        or " ".join(p for p in (a.get("given"), a.get("family")) if p)
                    )
            authors = [a for a in norm_a if a]
        doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", str(item.get("doi") or "").strip(), flags=re.I)
        out.append(
            {
                "cite_key": item.get("cite_key") or item.get("key") or "",
                "title": item.get("title") or "Untitled",
                "authors": authors,
                "year": item.get("year") or item.get("published_year"),
                "venue": item.get("venue") or item.get("journal") or "",
                "doi": doi,
                "url": item.get("url") or "",
                "oa_pdf_url": item.get("oa_pdf_url") or item.get("pdf_url") or "",
                "abstract": item.get("abstract") or "",
                "bibtex": item.get("bibtex") or "",
                "entry_type": str(item.get("entry_type") or "article").lower(),
                "tags": item.get("tags") if isinstance(item.get("tags"), list) else [],
            }
        )
    return out


def render_collection_html(
    token: str,
    alias: str,
    payload: dict[str, Any] | None,
    *,
    opts: dict[str, str],
    api_base: str,
    app_base: str,
    static_bib_href: str,
) -> str:
    entries = normalize_entries(payload)
    limit = int(opts.get("limit", "0") or "0")
    if limit > 0:
        entries = entries[:limit]
    title = opts.get("title") or (payload.get("name") if payload else f"OokCite ({token})")
    desc = (payload.get("description") if payload else "") or ""
    group = opts.get("group", "year")
    facets = opts.get("facets", "true").lower() != "false"
    search = opts.get("search", "true").lower() != "false"
    shared_url = f"{app_base.rstrip('/')}/shared/{esc(token)}"

    items_html = "".join(
        f'<li class="ook-entry"><div class="ook-entry-main">'
        f'<span class="ook-entry-title">{esc(e["title"])}</span>'
        f'<div class="ook-authors">{esc(", ".join(e["authors"][:6]))}</div>'
        f'</div></li>'
        for e in entries
    )
    body = f'<ul class="ook-list">{items_html}</ul>' if entries else (
        f'<div class="ook-empty">Loading from <a href="{shared_url}" target="_blank" rel="noopener">OokCite</a>&hellip;</div>'
    )
    json_tag = (
        '<script type="application/json" data-ook-data="1">'
        + json.dumps(entries, ensure_ascii=False).replace("</", "<\\/")
        + "</script>"
        if entries
        else ""
    )

    return (
        '<div class="ookcite-widget ookcite-widget--rich">'
        f'<div class="ookcite-shell" data-ook-token="{esc(token)}" '
        f'data-ook-name="{esc(alias)}" data-ook-custom-title="{esc(title)}" '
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
        '</div></div>'
    )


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
    shared_url = f"{app_base.rstrip('/')}/shared/{esc(token)}"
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
    bib = "\n".join(
        [
            f"@software{{{key},",
            f"  title = {{{{{title}}}}},",
            *([] if not authors else [f"  author = {{{authors}}},"]),
            *([] if not year else [f"  year = {{{year}}},"]),
            *([] if not doi else [f"  doi = {{{doi}}},"]),
            *([] if not url else [f"  url = {{{url}}},"]),
            "}",
        ]
    )
    cit = " ".join(p for p in (authors, f"({year})" if year else "", f"{title}.", f"doi:{doi}" if doi else url) if p)
    actions = [f'<button type="button" class="ook-badge" data-ook-copy-text="{esc(bib)}">Copy BibTeX</button>']
    if doi:
        actions.append(f'<a class="ook-badge" href="https://doi.org/{esc(doi)}" target="_blank" rel="noopener">DOI</a>')
        actions.append(
            f'<a class="ook-badge ook-badge--ook" href="{esc(app_base.rstrip("/"))}/app?q={esc(doi)}" '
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
