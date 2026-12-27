"""Docutils nodes and HTML/LaTeX/text visitors for sphinx-ookcite."""

from __future__ import annotations

import dataclasses
import html
import re
import unicodedata
from typing import Any
from urllib.parse import quote, urlsplit

from docutils import nodes
from sphinx.util.osutil import relative_uri

from ._records import doi_url, query_value, reading_link, script_json
from .cff import CitationMeta
from .client import CollectionEntry, SharedCollection

SHIBUYA_ACCENT_MAP: dict[str, str] = {
    "teal": "#0d9488",
    "jade": "#059669",
    "green": "#16a34a",
    "blue": "#2563eb",
    "indigo": "#4f46e5",
    "iris": "#5b5bd6",
    "violet": "#7c3aed",
    "purple": "#9333ea",
    "crimson": "#dc2626",
    "red": "#dc2626",
    "amber": "#d97706",
    "orange": "#ea580c",
    "cyan": "#0891b2",
    "sky": "#0284c7",
}


class OokCiteCollectionNode(nodes.General, nodes.Element):
    """Represents ``.. ookcite-collection::``."""


class OokCiteBibNode(nodes.General, nodes.Element):
    """Represents ``.. ookcite-bib::`` (canonical BibTeX viewer & download)."""


class OokCiteBibliographyNode(nodes.General, nodes.Element):
    """Represents ``.. ookcite-bibliography::`` (cited references with backlinks)."""


class OokCiteCardNode(nodes.General, nodes.Element):
    """Represents ``.. ookcite-cite::``."""


class OokCiteInlineNode(nodes.Inline, nodes.Element):
    """Represents ``:ookcite:`` inline citation / DOI / collection role."""


def _bib_uri(builder: Any, alias: str) -> str:
    """Resolve the current document URI without adding a page suffix to the asset."""
    page = builder.get_target_uri(builder.current_docname)
    return relative_uri(page, f"_static/ookcite/{quote(alias)}.bib")


def _esc(text: str) -> str:
    # Exports separate the parts of some fields with control characters, which
    # the XHTML pages of an EPUB may not contain.
    return html.escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text), quote=True)


def _http_url(url: str) -> str:
    """Allow only http(s) URLs with a host and no embedded ASCII controls."""
    raw = url.strip()
    if not raw:
        return ""
    parts = urlsplit(raw)
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        return ""
    if any(c in raw for c in "\r\n\t\x00"):
        return ""
    return raw


def _bool_attr(val: bool) -> str:
    return "true" if val else "false"


def _render_entry_html(
    entry: CollectionEntry,
    *,
    show_bibtex: bool,
    show_abstract: bool,
    app_base: str,
    backlinks: list[str] | None = None,
) -> str:
    key = entry.resolved_key
    title_html = _esc(entry.title)
    if entry.doi:
        target_url = doi_url(entry.doi)
    else:
        target_url = _http_url(entry.url or entry.oa_pdf_url or "")
    if target_url:
        title_block = (
            f'<a class="ook-entry-title" href="{_esc(target_url)}" '
            f'target="_blank" rel="noopener noreferrer">{title_html}</a>'
        )
    else:
        title_block = f'<span class="ook-entry-title">{title_html}</span>'

    authors_str = entry.formatted_authors()
    meta_parts: list[str] = []
    if entry.venue:
        meta_parts.append(f'<span class="ook-venue">{_esc(entry.venue)}</span>')
    if entry.year is not None:
        meta_parts.append(f'<span class="ook-year">{entry.year}</span>')
    for tg in entry.tags[:4]:
        meta_parts.append(f'<span class="ook-tag">{_esc(tg)}</span>')

    badges: list[str] = []
    if read := reading_link(entry.reading_copy, entry.title):
        badges.append(read)
    if entry.doi:
        badges.append(
            f'<a class="ook-badge" href="{_esc(doi_url(entry.doi))}" '
            f'target="_blank" rel="noopener noreferrer">DOI: {_esc(entry.doi)}</a>'
        )
        ook_lookup = f"{_esc(app_base.rstrip('/'))}/app?q={query_value(entry.doi)}"
        badges.append(
            f'<a class="ook-badge ook-badge--ook" href="{ook_lookup}" '
            f'target="_blank" rel="noopener noreferrer">OokCite</a>'
        )
    oa_pdf = _http_url(entry.oa_pdf_url)
    if oa_pdf:
        badges.append(
            f'<a class="ook-badge ook-badge--oa" href="{_esc(oa_pdf)}" '
            f'target="_blank" rel="noopener noreferrer">OA PDF</a>'
        )
    if show_bibtex:
        bib = entry.to_bibtex()
        badges.append(
            f'<button type="button" class="ook-badge" '
            f'data-ook-copy-text="{_esc(bib)}">Copy BibTeX</button>'
        )

    backlinks_html = ""
    if backlinks:
        anchors = "".join(
            f'<a href="{_esc(href)}" title="Jump back to citation {i + 1}">&#8617;</a>'
            for i, href in enumerate(backlinks)
        )
        backlinks_html = f'<span class="ook-backlinks">{anchors}</span>'

    abstract_html = ""
    if show_abstract and entry.abstract:
        abstract_html = (
            f'<details class="ook-abstract"><summary>Abstract</summary>'
            f"<p>{_esc(entry.abstract)}</p></details>"
        )

    return (
        f'<li class="ook-entry" id="ookcite-ref-{_esc(key)}" data-ook-key="{_esc(key)}">'
        f'<div class="ook-entry-main">{title_block}{backlinks_html}'
        + (f'<div class="ook-authors">{_esc(authors_str)}</div>' if authors_str else "")
        + (f'<div class="ook-meta">{" &#183; ".join(meta_parts)}</div>' if meta_parts else "")
        + (f'<div class="ook-badges">{"".join(badges)}</div>' if badges else "")
        + abstract_html
        + "</div></li>"
    )


def _page_record(entry: CollectionEntry, backlinks_map: dict[str, list[str]]) -> dict[str, Any]:
    record = entry.to_dict()
    # The browser script draws the list again and needs the links for that.
    if backlinks := backlinks_map.get(entry.resolved_key):
        record["backlinks"] = backlinks
    return record


def _render_rich_shell(
    entries: list[CollectionEntry],
    *,
    token: str,
    alias: str,
    title: str,
    description: str,
    custom_title: str = "",
    app_base: str,
    api_base: str,
    static_bib_href: str,
    group: str,
    search: bool,
    facets: bool,
    bibtex: bool,
    abstract: bool,
    export: bool,
    compact: bool,
    hide_header: bool,
    limit: int,
    backlinks_map: dict[str, list[str]] | None = None,
    loaded: bool = False,
) -> str:
    """Render the widget.

    ``loaded`` says that ``entries`` is the whole answer, even when it is empty.
    Otherwise the browser loads the collection itself.
    """
    shared_url = (
        f"{_esc(app_base.rstrip('/'))}/shared/{_esc(token)}" if token else _esc(app_base.rstrip("/"))
    )
    export_url = (
        static_bib_href
        if static_bib_href
        else (f"{api_base.rstrip('/')}/api/v1/shared/{_esc(token)}/export.bib" if token else "")
    )
    total = len(entries)
    shown = entries[:limit] if limit > 0 else entries

    header_html = ""
    if not hide_header:
        count_pill = f'<span class="ook-count">{len(shown)}</span>' if total else ""
        actions: list[str] = []
        if export and export_url:
            actions.append(
                f'<a class="ook-btn" href="{_esc(export_url)}" '
                f'download="{_esc(alias or token or "references")}.bib">Export .bib</a>'
            )
        if token:
            actions.append(
                f'<a class="ook-btn ook-btn--primary" href="{shared_url}" '
                f'target="_blank" rel="noopener noreferrer">Open in OokCite &#8594;</a>'
            )
        desc_html = f'<p class="ook-desc">{_esc(description)}</p>' if description else ""
        header_html = (
            '<div class="ook-header">'
            f'<div class="ook-heading-wrap"><span class="ook-title">{_esc(title)}</span>'
            f"{count_pill}{desc_html}</div>"
            f'<div class="ook-actions">{"".join(actions)}</div>'
            "</div>"
        )

    body_html = ""
    if shown:
        if group == "year":
            grouped: dict[str, list[CollectionEntry]] = {}
            for e in shown:
                yr = str(e.year) if e.year is not None else "Other"
                grouped.setdefault(yr, []).append(e)
            sorted_years = sorted(
                grouped.keys(),
                key=lambda y: (0, -int(y)) if y.isdigit() else (1, 0),
            )
            sections: list[str] = []
            for yr in sorted_years:
                items_html = "".join(
                    _render_entry_html(
                        e,
                        show_bibtex=bibtex,
                        show_abstract=abstract,
                        app_base=app_base,
                        backlinks=(backlinks_map or {}).get(e.resolved_key),
                    )
                    for e in grouped[yr]
                )
                sections.append(
                    f'<section class="ook-year-group">'
                    f'<h4 class="ook-year-heading">{_esc(yr)}</h4>'
                    f'<ul class="ook-list">{items_html}</ul></section>'
                )
            body_html = "".join(sections)
        else:
            items_html = "".join(
                _render_entry_html(
                    e,
                    show_bibtex=bibtex,
                    show_abstract=abstract,
                    app_base=app_base,
                    backlinks=(backlinks_map or {}).get(e.resolved_key),
                )
                for e in shown
            )
            body_html = f'<ul class="ook-list">{items_html}</ul>'
    elif loaded:
        body_html = '<div class="ook-empty">No references.</div>'
    else:
        body_html = (
            '<div class="ook-empty">Loading references from '
            f'<a href="{shared_url}" target="_blank" rel="noopener noreferrer">OokCite</a>&#8230;</div>'
        )

    json_payload = (
        f'<script type="application/json" data-ook-data="1">'
        f"{script_json([_page_record(e, backlinks_map or {}) for e in shown])}</script>"
        if shown or loaded
        else ""
    )

    compact_cls = " ook-shell--compact" if compact else ""
    return (
        f'<div class="ookcite-shell{compact_cls}" '
        f'data-ook-token="{_esc(token)}" '
        f'data-ook-name="{_esc(alias or title)}" '
        f'data-ook-custom-title="{_esc(custom_title)}" '
        f'data-ook-api="{_esc(api_base.rstrip("/"))}" '
        f'data-ook-app="{_esc(app_base.rstrip("/"))}" '
        f'data-ook-group="{_esc(group)}" '
        f'data-ook-search="{_bool_attr(search)}" '
        f'data-ook-facets="{_bool_attr(facets)}" '
        f'data-ook-bibtex="{_bool_attr(bibtex)}" '
        f'data-ook-abstract="{_bool_attr(abstract)}" '
        f'data-ook-limit="{limit}">'
        f"{header_html}"
        '<div class="ook-controls"></div>'
        f'<div class="ook-body">{body_html}</div>'
        f"{json_payload}"
        '<div class="ook-footer">'
        "<span>Select entries or filter to export a custom <code>.bib</code> / CSL-JSON subset.</span>"
        f'<span>Powered by <a href="{_esc(app_base.rstrip("/"))}/" target="_blank" '
        'rel="noopener noreferrer">OokCite</a></span></div>'
        "</div>"
    )


def visit_collection_html(self: Any, node: OokCiteCollectionNode) -> None:
    token = node["token"]
    alias = node.get("alias", token)
    mode = node["mode"]
    api_base = node["api_base"].rstrip("/")
    app_base = node["app_base"].rstrip("/")
    extra_cls = " ".join(node.get("classes", []))
    wrap_cls = f"ookcite-widget ookcite-widget--{mode}" + (f" {extra_cls}" if extra_cls else "")
    collection: SharedCollection | None = node.get("collection")
    entries: list[CollectionEntry] = list(node.get("filtered_entries", ()))
    title = node["title"] or (collection.name if collection else f"OokCite Collection ({token})")
    description = collection.description if collection else ""
    accent_style = f' style="--ook-accent:{_esc(node["accent"])};"' if node.get("accent") else ""

    theme_attr = f' data-ook-theme="{_esc(node["theme"])}"' if node["theme"] != "auto" else ""

    static_bib_href = _bib_uri(self.builder, alias or token) if collection is not None else ""

    self.body.append(f'<div class="{_esc(wrap_cls)}"{theme_attr}{accent_style}>')

    if mode == "iframe":
        params = [
            f"theme={_esc(node['theme'])}",
            f"group={_esc(node['group'])}",
            f"search={_bool_attr(node['search'])}",
            f"bibtex={_bool_attr(node['bibtex'])}",
            f"abstract={_bool_attr(node['abstract'])}",
            f"export={_bool_attr(node['export'])}",
            f"compact={_bool_attr(node['compact'])}",
            f"hide_header={_bool_attr(node['hide_header'])}",
        ]
        if node["limit"] > 0:
            params.append(f"limit={node['limit']}")
        if node["accent"]:
            params.append(f"accent={query_value(node['accent'])}")
        src = f"{_esc(api_base)}/api/v1/shared/{_esc(token)}/embed?{'&amp;'.join(params)}"
        self.body.append(
            f'<iframe class="ook-iframe" src="{src}" title="{_esc(title)}" '
            f'loading="lazy" width="100%" height="{node["height"]}" '
            'style="border:0;border-radius:10px;" data-ookcite-embed="true"></iframe>'
        )
    elif mode == "component":
        attrs = [
            f'token="{_esc(token)}"',
            f'api-base="{_esc(api_base)}"',
            f'theme="{_esc(node["theme"])}"',
            f'group="{_esc(node["group"])}"',
            f'search="{_bool_attr(node["search"])}"',
            f'bibtex="{_bool_attr(node["bibtex"])}"',
            f'abstract="{_bool_attr(node["abstract"])}"',
            f'export="{_bool_attr(node["export"])}"',
            f'compact="{_bool_attr(node["compact"])}"',
            f'hide-header="{_bool_attr(node["hide_header"])}"',
        ]
        if node["limit"] > 0:
            attrs.append(f'limit="{node["limit"]}"')
        if node["accent"]:
            attrs.append(f'accent="{_esc(node["accent"])}"')
        shell_html = _render_rich_shell(
            entries,
            token=token,
            alias=alias,
            title=title,
            custom_title=node["title"],
            description=description,
            app_base=app_base,
            api_base=api_base,
            static_bib_href=static_bib_href,
            group=node["group"],
            search=node["search"],
            facets=node["facets"],
            bibtex=node["bibtex"],
            abstract=node["abstract"],
            export=node["export"],
            compact=node["compact"],
            hide_header=node["hide_header"],
            limit=node["limit"],
            loaded=collection is not None,
        )
        self.body.append(f"<ookcite-collection {' '.join(attrs)}>{shell_html}</ookcite-collection>")
    else:
        # "rich" (default SOTA faceted UI) or "static"
        self.body.append(
            _render_rich_shell(
                entries,
                token=token,
                alias=alias,
                title=title,
                custom_title=node["title"],
                description=description,
                app_base=app_base,
                api_base=api_base,
                static_bib_href=static_bib_href,
                group=node["group"],
                search=node["search"],
                facets=node["facets"] and mode != "static",
                bibtex=node["bibtex"],
                abstract=node["abstract"],
                export=node["export"],
                compact=node["compact"],
                hide_header=node["hide_header"],
                limit=node["limit"],
                loaded=collection is not None,
            )
        )

    if node.get("jsonld") and collection is not None:
        # Search engines get what the page shows.
        shown = dataclasses.replace(collection, entries=tuple(entries[: node["limit"] or None]))
        self.body.append(
            '<script type="application/ld+json">'
            f"{script_json(shown.to_jsonld(app_base))}</script>"
        )

    self.body.append("</div>\n")
    raise nodes.SkipNode


def visit_collection_text(self: Any, node: OokCiteCollectionNode) -> None:
    collection: SharedCollection | None = node.get("collection")
    entries: list[CollectionEntry] = list(node.get("filtered_entries", ()))
    app_base = node["app_base"].rstrip("/")
    token = node["token"]
    title = node["title"] or (collection.name if collection else f"OokCite Collection {token}")
    self.new_state(0)
    self.add_text(f"{title} ({app_base}/shared/{token})")
    self.end_state()
    if node["limit"] > 0:
        entries = entries[: node["limit"]]
    for e in entries:
        authors = e.formatted_authors()
        yr = f" ({e.year})" if e.year else ""
        doi = f" doi:{e.doi}" if e.doi else ""
        self.new_state(2)
        self.add_text(f"- {authors}{yr}. {e.title}.{doi}")
        self.end_state()
    raise nodes.SkipNode


# What pdfLaTeX prints with the fonts Sphinx loads; it stops at anything else.
_PDFLATEX_REFUSES = re.compile(
    r"[^\x00-\u017f\u2013\u2014\u2018-\u201a\u201c-\u201e\u2020-\u2022\u2026\u20ac\u2122]"
)
_GREEK_CAPITALS = frozenset("gamma delta theta lambda xi pi sigma upsilon phi psi omega".split())


def _is_pdflatex(visitor: Any) -> bool:
    return getattr(getattr(visitor, "config", None), "latex_engine", "") == "pdflatex"


def _code_point(match: re.Match[str]) -> str:
    return f"U+{ord(match.group(0)):04X}"


def _math_letter(match: re.Match[str]) -> str:
    """Greek letters are common in titles, and TeX has them for formulas."""
    kind, _, letter = unicodedata.name(match.group(0), "").rpartition(" LETTER ")
    letter = {"LAMDA": "LAMBDA", "FINAL SIGMA": "VARSIGMA"}.get(letter, letter).lower()
    if kind == "GREEK SMALL" and letter.isalpha() and letter != "omicron":
        return f"\\ensuremath{{\\{letter}}}"
    if kind == "GREEK CAPITAL" and letter in _GREEK_CAPITALS:
        return f"\\ensuremath{{\\{letter.capitalize()}}}"
    return _code_point(match)


def _tex(visitor: Any, text: str) -> str:
    """Quote text for TeX, which stops at control characters and U+2028."""
    quoted = visitor.encode(re.sub(r"[\x00-\x1f\x7f\u2028\u2029]+", " ", text))
    return _PDFLATEX_REFUSES.sub(_math_letter, quoted) if _is_pdflatex(visitor) else quoted


def _tex_key(key: str) -> str:
    """Name a reference for ``\\cite``; TeX characters stay out of the name."""
    return re.sub(r"[^A-Za-z0-9:.-]", lambda match: f"-{ord(match.group(0)):x}-", key)


def visit_collection_latex(self: Any, node: OokCiteCollectionNode) -> None:
    collection: SharedCollection | None = node.get("collection")
    entries: list[CollectionEntry] = list(node.get("filtered_entries", ()))
    app_base = node["app_base"].rstrip("/")
    token = node["token"]
    title = node["title"] or (collection.name if collection else f"OokCite Collection {token}")
    self.body.append(f"\n\\textbf{{{_tex(self, title)}}} ")
    self.body.append(f"(\\sphinxurl{{{_tex(self, app_base)}/shared/{_tex(self, token)}}})\n")
    if entries:
        if node["limit"] > 0:
            entries = entries[: node["limit"]]
        self.body.append("\\begin{itemize}\n")
        for e in entries:
            authors = _tex(self, e.formatted_authors())
            yr = f" ({e.year})" if e.year else ""
            ttl = _tex(self, e.title)
            doi = f" doi:{_tex(self, e.doi)}" if e.doi else ""
            self.body.append(f"\\item{{}} {authors}{yr}. {ttl}.{doi}\n")
        self.body.append("\\end{itemize}\n")
    raise nodes.SkipNode


def visit_bib_html(self: Any, node: OokCiteBibNode) -> None:
    bib_text = node["bibtex"]
    token = node["token"]
    alias = node["alias"]
    title = node["title"]
    app_base = node["app_base"].rstrip("/")
    collapsed = node.get("collapsed", False)
    count = node.get("entry_count", 0)
    download_href = _bib_uri(self.builder, alias or token)

    open_attr = "" if collapsed else ' open="open"'
    count_pill = f'<span class="ook-count">{count}</span>' if count else ""
    self.body.append(
        '<div class="ookcite-bib-block">'
        '<div class="ook-bib-head">'
        f'<div><span class="ook-title">{_esc(title)}</span>{count_pill}</div>'
        '<div class="ook-actions">'
        f'<button type="button" class="ook-btn" data-ook-copy-text="{_esc(bib_text)}">Copy .bib</button>'
        f'<a class="ook-btn" href="{_esc(download_href)}" download="{_esc(alias)}.bib">Download .bib</a>'
        f'<a class="ook-btn ook-btn--primary" href="{_esc(app_base)}/shared/{_esc(token)}" '
        'target="_blank" rel="noopener noreferrer">Open in OokCite &#8594;</a>'
        "</div></div>"
        f'<details class="ook-bib-details"{open_attr}>'
        f"<summary>BibTeX source ({_esc(alias)}.bib)</summary>"
        f'<pre class="ook-bib-pre"><code>{_esc(bib_text)}</code></pre></details>'
        "</div>\n"
    )
    raise nodes.SkipNode


def visit_bib_text(self: Any, node: OokCiteBibNode) -> None:
    self.new_state(0)
    self.add_text(f"{node['title']}\n\n{node['bibtex']}")
    self.end_state()
    raise nodes.SkipNode


# fancyvrb ends sphinxVerbatim on the tokens of \end{sphinxVerbatim}. A space
# after \end is ignored when commandchars make backslash an escape, so the
# terminator has to stop being that control sequence.
_VERBATIM_END = re.compile(r"\\[ \t]*end[ \t]*\{[ \t]*sphinxVerbatim[ \t]*\}")


def neutralize_sphinx_verbatim(bib: str) -> str:
    """Break Sphinx verbatim terminators without turning on commandchars."""
    return _VERBATIM_END.sub(lambda match: "\\textbackslash " + match.group(0)[1:], bib)


def visit_bib_latex(self: Any, node: OokCiteBibNode) -> None:
    # No commandchars: BibTeX backslashes stay literal. The terminator is
    # rewritten so neither the catcode-12 scanner nor commandchars can close
    # the environment early.
    bib = neutralize_sphinx_verbatim(node["bibtex"])
    bib = re.sub(r"[\x00-\x08\x0b-\x1f\x7f\u2028\u2029]", " ", bib)
    if _is_pdflatex(self):
        bib = _PDFLATEX_REFUSES.sub(_code_point, bib)
    self.body.append("\n\\begin{sphinxVerbatim}\n" + bib + "\n\\end{sphinxVerbatim}\n")
    raise nodes.SkipNode


def visit_bibliography_html(self: Any, node: OokCiteBibliographyNode) -> None:
    entries: list[CollectionEntry] = list(node.get("entries", ()))
    backlinks: dict[str, list[str]] = node.get("backlinks", {})
    title = node.get("title") or "References"
    app_base = node["app_base"].rstrip("/")
    api_base = node["api_base"].rstrip("/")
    shell = _render_rich_shell(
        entries,
        token="",
        alias="references",
        title=title,
        description="",
        app_base=app_base,
        api_base=api_base,
        static_bib_href="",
        group=node.get("group", "none"),
        search=node.get("search", True),
        facets=node.get("facets", True),
        bibtex=True,
        abstract=True,
        export=False,
        compact=node.get("compact", False),
        hide_header=False,
        limit=0,
        backlinks_map=backlinks,
        loaded=True,
    )
    self.body.append(f'<div class="ookcite-widget ookcite-widget--bibliography">{shell}</div>\n')
    raise nodes.SkipNode


def visit_bibliography_text(self: Any, node: OokCiteBibliographyNode) -> None:
    self.new_state(0)
    self.add_text(node.get("title") or "References")
    self.end_state()
    for e in node.get("entries", ()):
        self.new_state(2)
        self.add_text(f"- {e.formatted_authors()} ({e.year or 'n.d.'}). {e.title}.")
        self.end_state()
    raise nodes.SkipNode


def visit_bibliography_latex(self: Any, node: OokCiteBibliographyNode) -> None:
    entries: list[CollectionEntry] = list(node.get("entries", ()))
    if not entries:
        raise nodes.SkipNode
    self.body.append("\\begin{thebibliography}{99}\n")
    for e in entries:
        self.body.append(
            f"\\bibitem{{{_tex_key(e.resolved_key)}}} "
            f"{_tex(self, e.formatted_authors())} ({e.year or 'n.d.'}). "
            f"{_tex(self, e.title)}.\n"
        )
    self.body.append("\\end{thebibliography}\n")
    raise nodes.SkipNode


def visit_card_html(self: Any, node: OokCiteCardNode) -> None:
    meta: CitationMeta = node["meta"]
    app_base = node["app_base"].rstrip("/")
    heading = node.get("heading") or "How to cite"
    collection_token = node.get("collection_token") or ""
    extra_cls = " ".join(node.get("classes", []))
    wrap_cls = "ookcite-card" + (f" {extra_cls}" if extra_cls else "")
    bibtex = meta.to_bibtex()

    actions: list[str] = [
        f'<button type="button" class="ook-badge" '
        f'data-ook-copy-text="{_esc(bibtex)}">Copy BibTeX</button>'
    ]
    if meta.doi:
        actions.append(
            f'<a class="ook-badge" href="{_esc(doi_url(meta.doi))}" '
            f'target="_blank" rel="noopener noreferrer">DOI: {_esc(meta.doi)}</a>'
        )
        actions.append(
            f'<a class="ook-badge ook-badge--ook" '
            f'href="{_esc(app_base)}/app?q={query_value(meta.doi)}" '
            f'target="_blank" rel="noopener noreferrer">Open in OokCite</a>'
        )
    elif safe_url := _http_url(meta.url):
        actions.append(
            f'<a class="ook-badge" href="{_esc(safe_url)}" '
            f'target="_blank" rel="noopener noreferrer">Repository</a>'
        )
    if collection_token:
        actions.append(
            f'<a class="ook-badge ook-badge--ook" '
            f'href="{_esc(app_base)}/shared/{_esc(collection_token)}" '
            f'target="_blank" rel="noopener noreferrer">Collection in OokCite</a>'
        )

    msg_html = f'<p class="ook-card-msg">{_esc(meta.message)}</p>' if meta.message else ""
    jsonld_html = ""
    if node.get("jsonld"):
        jsonld_html = (
            f'<script type="application/ld+json">{script_json(meta.to_jsonld())}</script>'
        )
    self.body.append(
        f'<aside class="{_esc(wrap_cls)}">'
        f'<div class="ook-card-head"><span class="ook-card-title">{_esc(heading)}</span>'
        f'<div class="ook-badges">{"".join(actions)}</div></div>'
        f"{msg_html}"
        f'<p class="ook-card-citation">{_esc(meta.formatted_citation())}</p>'
        f'<details class="ook-card-bib"><summary>BibTeX</summary>'
        f"<pre><code>{_esc(bibtex)}</code></pre></details>"
        f"{jsonld_html}</aside>\n"
    )
    raise nodes.SkipNode


def visit_card_text(self: Any, node: OokCiteCardNode) -> None:
    meta: CitationMeta = node["meta"]
    self.new_state(0)
    self.add_text(f"{node.get('heading') or 'How to cite'}:\n{meta.formatted_citation()}\n")
    self.end_state()
    raise nodes.SkipNode


def visit_card_latex(self: Any, node: OokCiteCardNode) -> None:
    meta: CitationMeta = node["meta"]
    heading = _tex(self, node.get("heading") or "How to cite")
    self.body.append(f"\n\\textbf{{{heading}:}} {_tex(self, meta.formatted_citation())}\n")
    raise nodes.SkipNode


def visit_inline_html(self: Any, node: OokCiteInlineNode) -> None:
    href = node["href"]
    label = node["label"]
    kind = node.get("kind", "doi")
    cite_id = node.get("cite_id", "")
    is_internal = href.startswith("#")
    target_attrs = "" if is_internal else ' target="_blank" rel="noopener noreferrer"'
    id_attr = f' id="{_esc(cite_id)}"' if cite_id else ""
    pop_attrs = ""
    if node.get("pop_title"):
        pop_attrs = (
            f' data-ook-title="{_esc(node["pop_title"])}"'
            f' data-ook-authors="{_esc(node.get("pop_authors", ""))}"'
            f' data-ook-venue="{_esc(node.get("pop_venue", ""))}"'
            f' data-ook-year="{_esc(str(node.get("pop_year") or ""))}"'
        )
    self.body.append(
        f'<a class="ook-inline ook-inline--{_esc(kind)}"{id_attr} '
        f'href="{_esc(href)}"{target_attrs}{pop_attrs}>{_esc(label)}</a>'
    )
    raise nodes.SkipNode


def visit_inline_text(self: Any, node: OokCiteInlineNode) -> None:
    # Plain text has no anchors to jump to.
    where = f" ({node['href']})" if node["href"].startswith("http") else ""
    self.add_text(node["label"] + where)
    raise nodes.SkipNode


def visit_inline_latex(self: Any, node: OokCiteInlineNode) -> None:
    listed = node["href"].startswith("#") and node.get("in_bibliography", True)
    if node.get("cite_key") and listed:
        self.body.append(f"\\cite{{{_tex_key(node['cite_key'])}}}")
    else:
        # A tilde is an ordinary character in a link.
        href = _tex(self, node["href"]).replace(r"\textasciitilde{}", "~")
        self.body.append(f"\\sphinxhref{{{href}}}{{{_tex(self, node['label'])}}}")
    raise nodes.SkipNode


def _reference_line(entry: CollectionEntry) -> str:
    authors = f"{entry.formatted_authors()} " if entry.authors else ""
    doi = f" doi:{entry.doi}" if entry.doi else ""
    return f"{authors}({entry.year or 'n.d.'}). {entry.title}.{doi}"


def plain_nodes(node: nodes.Element) -> list[nodes.Node]:
    """Write a node with standard nodes, for manual pages and other formats."""
    if isinstance(node, OokCiteInlineNode):
        if node["href"].startswith("http"):
            return [nodes.reference("", node["label"], refuri=node["href"])]
        return [nodes.inline("", node["label"])]
    if isinstance(node, OokCiteBibNode):
        return [nodes.literal_block(node["bibtex"], node["bibtex"])]
    if isinstance(node, OokCiteCardNode):
        return [nodes.paragraph("", node["meta"].formatted_citation())]
    if isinstance(node, OokCiteCollectionNode):
        collection = node["collection"]
        title = node["title"] or (collection.name if collection else node["alias"])
        entries = node["filtered_entries"][: node["limit"] or None]
    else:
        title, entries = node["title"], node["entries"]
    items = [nodes.list_item("", nodes.paragraph("", _reference_line(entry))) for entry in entries]
    heading = nodes.paragraph("", "", nodes.strong("", title))
    return [heading, nodes.bullet_list("", *items, bullet="-")] if items else [heading]
