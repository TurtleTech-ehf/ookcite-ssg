"""Inline ``:ookcite:`` role for resolved citations, DOIs, and shared collections."""

from __future__ import annotations

import re
from typing import Any

from docutils import nodes
from docutils.utils import unescape

from ._records import doi_url, query_value
from .client import DOI_RE, CollectionEntry, SharedCollection, validate_token
from .nodes import OokCiteInlineNode, _http_url

EXPLICIT_TITLE_RE = re.compile(r"^(.+?)\s*<([^<>]+)>$")


def _lookup_entry(env: Any, target: str) -> tuple[str, CollectionEntry] | None:
    loaded: dict[str, SharedCollection] = getattr(env, "ookcite_loaded_collections", {})
    alias_tokens: dict[str, str] = getattr(env, "ookcite_alias_tokens", {})

    if ":" in target and not target.startswith("token:") and not target.startswith("http"):
        alias, key = target.split(":", 1)
        tok = alias_tokens.get(alias)
        if tok and tok in loaded:
            entry = loaded[tok].find_entry(key)
            return (tok, entry) if entry else None

    for tok, col in loaded.items():
        entry = col.find_entry(target)
        if entry is not None:
            return tok, entry
    return None


def ookcite_role(
    name: str,
    rawtext: str,
    text: str,
    lineno: int,
    inliner: Any,
    options: dict[str, Any] | None = None,
    content: list[str] | None = None,
) -> tuple[list[nodes.Node], list[nodes.system_message]]:
    """Render an inline citation with hover popover & backlink, DOI pill, or collection badge.

    Supported syntax::

        :ookcite:`goswami2026ultrafast`
        :ookcite:`refs:goswami2026ultrafast`
        :ookcite:`10.1016/j.molliq.2026.129516`
        :ookcite:`FemtoLab References <token:MIBWB7dXfZki>`
    """
    env = inliner.document.settings.env
    app_base = str(env.config.ookcite_app_base).rstrip("/")
    style = str(env.config.ookcite_citation_style).strip().lower()

    # Docutils marks backslash escapes with null characters.
    text = unescape(text)
    match = EXPLICIT_TITLE_RE.match(text.strip())
    if match:
        custom_label = match.group(1).strip()
        target = match.group(2).strip()
    else:
        custom_label = ""
        target = text.strip()

    node = OokCiteInlineNode()

    if target.startswith("token:") or "/shared/" in target:
        raw_tok = target[6:] if target.startswith("token:") else target
        try:
            tok = validate_token(raw_tok)
        except ValueError as exc:
            msg = inliner.reporter.error(str(exc), line=lineno)
            return [inliner.problematic(rawtext, rawtext, msg)], [msg]
        node["kind"] = "collection"
        node["href"] = f"{app_base}/shared/{tok}"
        node["label"] = custom_label or f"OokCite:{tok}"
    else:
        hit = _lookup_entry(env, target)
        if hit is not None:
            token, entry = hit
            key = entry.resolved_key
            citations_by_doc: dict[str, list[tuple[str, str, CollectionEntry]]] = getattr(
                env, "ookcite_citations_by_doc", {}
            )
            doc_cites = citations_by_doc.setdefault(env.docname, [])
            cite_id = f"ookcite-cite-{key}-{len(doc_cites) + 1}"
            doc_cites.append((key, cite_id, entry))
            env.ookcite_citations_by_doc = citations_by_doc

            # Determine citation number for numeric style
            seen_keys: list[str] = []
            for k, _, _ in doc_cites:
                if k not in seen_keys:
                    seen_keys.append(k)
            num = seen_keys.index(key) + 1

            node["kind"] = "cite"
            node["cite_key"] = key
            node["cite_id"] = cite_id
            node["docname"] = env.docname
            node["href"] = f"#ookcite-ref-{key}"
            # Where the reference leads when no page lists it.
            node["source_href"] = (
                doi_url(entry.doi) if entry.doi else _http_url(entry.url) or f"{app_base}/shared/{token}"
            )
            if custom_label:
                node["label"] = custom_label
            elif style == "numeric":
                node["label"] = f"[{num}]"
            else:
                node["label"] = f"[{entry.short_cite_label()}]"
            node["pop_title"] = entry.title
            node["pop_authors"] = entry.formatted_authors(max_authors=4)
            node["pop_venue"] = entry.venue
            node["pop_year"] = entry.year or ""
        elif DOI_RE.match(target):
            node["kind"] = "doi"
            node["href"] = doi_url(target)
            node["label"] = custom_label or f"doi:{target}"
        else:
            node["kind"] = "query"
            node["href"] = f"{app_base}/app?q={query_value(target)}"
            node["label"] = custom_label or target

    used_docs: set[str] = getattr(env, "ookcite_docs", set())
    used_docs.add(env.docname)
    env.ookcite_docs = used_docs

    return [node], []
