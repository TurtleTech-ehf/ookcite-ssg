"""Sphinx directives for OokCite collections, .bib embeds, bibliographies, and citation cards."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from docutils import nodes
from docutils.parsers.rst import directives
from sphinx.util import logging
from sphinx.util.docutils import SphinxDirective

from .cff import CitationMeta, load_citation_cff
from .client import (
    CollectionEntry,
    SharedCollection,
    fetch_shared_collection,
    resolve_token,
)
from .nodes import (
    SHIBUYA_ACCENT_MAP,
    OokCiteBibliographyNode,
    OokCiteBibNode,
    OokCiteCardNode,
    OokCiteCollectionNode,
)

logger = logging.getLogger(__name__)


def _parse_bool(argument: str | None) -> bool:
    if argument is None or argument.strip() == "":
        return True
    low = argument.strip().lower()
    if low in {"true", "yes", "on", "1"}:
        return True
    if low in {"false", "no", "off", "0"}:
        return False
    raise ValueError(f"Expected boolean option, got {argument!r}")


def _choice(allowed: tuple[str, ...]) -> Any:
    return lambda arg: directives.choice(arg, allowed)


def _accent(argument: str) -> str:
    """A CSS colour. Nothing that could add another declaration passes."""
    value = directives.unchanged_required(argument).strip()
    if not re.fullmatch(r"[\w#%.,/() -]+", value):
        raise ValueError(f"Expected a CSS colour, got {argument!r}")
    return value


def _resolve_accent(config: Any, explicit: str | None) -> str:
    if explicit:
        return explicit.strip()
    if config.ookcite_default_accent:
        return str(config.ookcite_default_accent).strip()
    if getattr(config, "html_theme", "") == "shibuya":
        theme_opts = getattr(config, "html_theme_options", None) or {}
        accent_name = str(theme_opts.get("accent_color") or "").strip().lower()
        if accent_name in SHIBUYA_ACCENT_MAP:
            return SHIBUYA_ACCENT_MAP[accent_name]
    return ""


def _lock_base(override: str, configured: str) -> str:
    """Keep a per-directive base only when it is the configured https origin."""
    chosen = urlsplit(override.strip())
    pinned = urlsplit(configured.strip())
    same_origin = (chosen.scheme, chosen.hostname, chosen.port) == (
        pinned.scheme,
        pinned.hostname,
        pinned.port,
    )
    if chosen.scheme != "https" or not chosen.hostname or not same_origin:
        raise ValueError("api-base/app-base must match the configured https origin")
    host = chosen.hostname
    if ":" in host:
        host = f"[{host}]"
    if chosen.port:
        return f"https://{host}:{chosen.port}"
    return f"https://{host}"


def _directive_base(options: dict[str, Any], key: str, configured: str) -> str:
    if key in options:
        return _lock_base(str(options[key]), str(configured))
    return str(configured).strip().rstrip("/")


def resolve_citation_cff(cff_rel: str, doc_dir: Path, src_dir: Path) -> Path:
    """Resolve ``CITATION.cff`` only when the file stays inside the source root."""
    root = src_dir.resolve()
    rel = Path(cff_rel)
    if rel.is_absolute():
        raise ValueError("cff path must be relative")
    for base in (doc_dir, root):
        cand = (base / rel).resolve()
        if cand.is_relative_to(root) and cand.is_file():
            return cand
    raise FileNotFoundError(cff_rel)


def _resolve_paths(env: Any, cfg: Any) -> tuple[Path | None, Path | None]:
    cache_dir: Path | None = None
    if cfg.ookcite_cache_dir:
        raw_dir = Path(cfg.ookcite_cache_dir)
        cache_dir = raw_dir if raw_dir.is_absolute() else Path(env.doctreedir) / raw_dir

    snapshot_dir: Path | None = None
    if cfg.ookcite_snapshot_dir:
        raw_snap = Path(cfg.ookcite_snapshot_dir)
        snapshot_dir = raw_snap if raw_snap.is_absolute() else Path(env.srcdir) / raw_snap
    return cache_dir, snapshot_dir


def _load_or_fetch(
    env: Any,
    cfg: Any,
    alias: str,
    token: str,
    *,
    api_base: str,
    lineno: int,
) -> SharedCollection | None:
    loaded: dict[str, SharedCollection] = getattr(env, "ookcite_loaded_collections", {})
    if token in loaded:
        return loaded[token]

    cache_dir, snapshot_dir = _resolve_paths(env, cfg)
    try:
        col = fetch_shared_collection(
            token,
            api_base=api_base,
            cache_dir=cache_dir,
            snapshot_dir=snapshot_dir,
            cache_ttl_s=cfg.ookcite_cache_ttl,
            timeout_s=cfg.ookcite_timeout,
            include_bibtex=True,
            offline=cfg.ookcite_offline,
        )
    except Exception as exc:  # noqa: BLE001
        msg = f"sphinx-ookcite: could not prefetch shared collection {token!r}: {exc}"
        if cfg.ookcite_strict:
            raise RuntimeError(msg) from exc
        logger.warning(msg, location=(env.docname, lineno))
        return None

    loaded[token] = col
    env.ookcite_loaded_collections = loaded
    aliases: dict[str, str] = getattr(env, "ookcite_alias_tokens", {})
    aliases[alias] = token
    env.ookcite_alias_tokens = aliases
    return col


def _mark_doc_used(env: Any, *, needs_component_script: bool = False) -> None:
    used_docs: set[str] = getattr(env, "ookcite_docs", set())
    used_docs.add(env.docname)
    env.ookcite_docs = used_docs
    if needs_component_script:
        script_docs: set[str] = getattr(env, "ookcite_script_docs", set())
        script_docs.add(env.docname)
        env.ookcite_script_docs = script_docs


class OokCiteCollectionDirective(SphinxDirective):
    """Embed a public shared OokCite collection with rich faceted filtering & .bib export."""

    required_arguments = 1
    optional_arguments = 0
    final_argument_whitespace = False
    has_content = False

    option_spec = {
        "mode": _choice(("rich", "component", "iframe", "static")),
        "theme": _choice(("auto", "light", "dark")),
        "group": _choice(("year", "none")),
        "search": _parse_bool,
        "facets": _parse_bool,
        "bibtex": _parse_bool,
        "abstract": _parse_bool,
        "export": _parse_bool,
        "compact": _parse_bool,
        "hide-header": _parse_bool,
        "jsonld": _parse_bool,
        "limit": directives.nonnegative_int,
        "year": directives.unchanged,
        "tag": directives.unchanged,
        "oa-only": _parse_bool,
        "accent": _accent,
        "title": directives.unchanged,
        "height": directives.positive_int,
        "prerender": _parse_bool,
        "api-base": directives.unchanged_required,
        "app-base": directives.unchanged_required,
        "class": directives.class_option,
    }

    def run(self) -> list[nodes.Node]:
        cfg = self.config
        try:
            alias, token = resolve_token(self.arguments[0], cfg.ookcite_collections)
        except ValueError as exc:
            return [self.state.document.reporter.error(str(exc), line=self.lineno)]

        mode = self.options.get("mode", cfg.ookcite_default_mode)
        try:
            api_base = _directive_base(self.options, "api-base", cfg.ookcite_api_base)
            app_base = _directive_base(self.options, "app-base", cfg.ookcite_app_base)
        except ValueError as exc:
            return [self.state.document.reporter.error(str(exc), line=self.lineno)]
        prerender = self.options.get("prerender", cfg.ookcite_prerender)
        if mode == "static":
            prerender = True

        collection: SharedCollection | None = None
        if prerender:
            try:
                collection = _load_or_fetch(
                    self.env, cfg, alias, token, api_base=api_base, lineno=self.lineno
                )
            except RuntimeError as exc:
                return [self.state.document.reporter.error(str(exc), line=self.lineno)]

        entries: list[CollectionEntry] = list(collection.entries) if collection else []
        # Optional build-time pre-filtering
        year_filter = str(self.options.get("year") or "").strip()
        tag_filter = str(self.options.get("tag") or "").strip()
        oa_only = self.options.get("oa-only", False)
        if year_filter:
            entries = [e for e in entries if str(e.year or "") == year_filter]
        if tag_filter:
            entries = [e for e in entries if tag_filter in e.tags]
        if oa_only:
            entries = [e for e in entries if e.oa_pdf_url]

        node = OokCiteCollectionNode()
        node["token"] = token
        node["alias"] = alias
        node["mode"] = mode
        node["theme"] = self.options.get("theme", cfg.ookcite_default_theme)
        node["group"] = self.options.get("group", "year")
        node["search"] = self.options.get("search", True)
        node["facets"] = self.options.get("facets", True)
        node["bibtex"] = self.options.get("bibtex", True)
        node["abstract"] = self.options.get("abstract", True)
        node["export"] = self.options.get("export", True)
        node["compact"] = self.options.get("compact", False)
        node["hide_header"] = self.options.get("hide-header", False)
        node["jsonld"] = self.options.get("jsonld", cfg.ookcite_emit_jsonld)
        node["limit"] = self.options.get("limit", 0)
        node["accent"] = _resolve_accent(cfg, self.options.get("accent"))
        node["title"] = self.options.get("title", "")
        node["height"] = self.options.get("height", 480)
        node["api_base"] = api_base
        node["app_base"] = app_base
        node["collection"] = collection
        node["filtered_entries"] = tuple(entries)
        node["classes"] = list(self.options.get("class", []))

        _mark_doc_used(self.env, needs_component_script=(mode in {"component", "iframe"}))
        return [node]


class OokCiteBibDirective(SphinxDirective):
    """Embed the canonical ``.bib`` export of a shared OokCite collection."""

    required_arguments = 1
    optional_arguments = 0
    final_argument_whitespace = False
    has_content = False

    option_spec = {
        "title": directives.unchanged,
        "collapsed": _parse_bool,
        "api-base": directives.unchanged_required,
        "app-base": directives.unchanged_required,
    }

    def run(self) -> list[nodes.Node]:
        cfg = self.config
        try:
            alias, token = resolve_token(self.arguments[0], cfg.ookcite_collections)
        except ValueError as exc:
            return [self.state.document.reporter.error(str(exc), line=self.lineno)]

        try:
            api_base = _directive_base(self.options, "api-base", cfg.ookcite_api_base)
            app_base = _directive_base(self.options, "app-base", cfg.ookcite_app_base)
        except ValueError as exc:
            return [self.state.document.reporter.error(str(exc), line=self.lineno)]
        try:
            collection = _load_or_fetch(
                self.env, cfg, alias, token, api_base=api_base, lineno=self.lineno
            )
        except RuntimeError as exc:
            return [self.state.document.reporter.error(str(exc), line=self.lineno)]

        bib_text = collection.to_bibtex() if collection else f"% Unavailable: {token}\n"
        node = OokCiteBibNode()
        node["token"] = token
        node["alias"] = alias
        node["title"] = self.options.get("title") or (
            f"BibTeX — {collection.name}" if collection else f"BibTeX ({alias})"
        )
        node["bibtex"] = bib_text
        node["entry_count"] = collection.count if collection else 0
        node["collapsed"] = self.options.get("collapsed", False)
        node["api_base"] = api_base
        node["app_base"] = app_base

        _mark_doc_used(self.env)
        return [node]


class OokCiteBibliographyDirective(SphinxDirective):
    """Render a bibliography of entries cited via ``:ookcite:`` on this page (or whole site)."""

    required_arguments = 0
    optional_arguments = 0
    has_content = False

    option_spec = {
        "title": directives.unchanged,
        "all": _parse_bool,
        "group": _choice(("year", "none")),
        "search": _parse_bool,
        "facets": _parse_bool,
        "compact": _parse_bool,
    }

    def run(self) -> list[nodes.Node]:
        cfg = self.config
        node = OokCiteBibliographyNode()
        node["docname"] = self.env.docname
        node["title"] = self.options.get("title", "References")
        node["include_all"] = self.options.get("all", False)
        node["group"] = self.options.get("group", "none")
        node["search"] = self.options.get("search", True)
        node["facets"] = self.options.get("facets", True)
        node["compact"] = self.options.get("compact", False)
        node["app_base"] = cfg.ookcite_app_base
        node["api_base"] = cfg.ookcite_api_base
        node["entries"] = ()
        node["backlinks"] = {}
        bibliographies: dict[str, bool] = getattr(self.env, "ookcite_bibliographies", {})
        bibliographies[self.env.docname] = node["include_all"] or bibliographies.get(
            self.env.docname, False
        )
        self.env.ookcite_bibliographies = bibliographies

        _mark_doc_used(self.env)
        return [node]


class OokCiteCardDirective(SphinxDirective):
    """Render a 'How to cite' card from ``CITATION.cff`` or explicit fields."""

    required_arguments = 0
    optional_arguments = 1
    final_argument_whitespace = True
    has_content = True

    option_spec = {
        "cff": directives.unchanged_required,
        "title": directives.unchanged,
        "authors": directives.unchanged,
        "year": directives.positive_int,
        "venue": directives.unchanged,
        "version": directives.unchanged,
        "doi": directives.unchanged,
        "url": directives.unchanged,
        "type": directives.unchanged,
        "key": directives.unchanged,
        "heading": directives.unchanged,
        "message": directives.unchanged,
        "collection": directives.unchanged,
        "jsonld": _parse_bool,
        "app-base": directives.unchanged_required,
        "class": directives.class_option,
    }

    def run(self) -> list[nodes.Node]:
        cfg = self.config
        meta: CitationMeta | None = None

        if "cff" in self.options:
            cff_rel = self.options["cff"].strip()
            src_dir = Path(self.env.srcdir)
            doc_dir = Path(self.env.doc2path(self.env.docname)).parent
            try:
                cff_path = resolve_citation_cff(cff_rel, doc_dir, src_dir)
            except ValueError as exc:
                return [self.state.document.reporter.error(str(exc), line=self.lineno)]
            except FileNotFoundError:
                msg = f"sphinx-ookcite: no CITATION.cff at {cff_rel!r} inside the source directory"
                return [self.state.document.reporter.error(msg, line=self.lineno)]
            self.env.note_dependency(str(cff_path))
            try:
                meta = load_citation_cff(cff_path)
            except ValueError as exc:
                return [self.state.document.reporter.error(str(exc), line=self.lineno)]

        explicit_bibtex = "\n".join(self.content).strip() if self.content else ""
        arg_title = self.arguments[0].strip() if self.arguments else ""
        raw_authors = self.options.get("authors", "")
        authors = tuple(a.strip() for a in raw_authors.split(";") if a.strip()) or (
            meta.authors if meta else ()
        )
        title = self.options.get("title") or arg_title or (meta.title if meta else cfg.project)
        year = self.options.get("year") or (meta.year if meta else None)
        venue = self.options.get("venue") or (meta.venue if meta else "")
        version = self.options.get("version") or (meta.version if meta else "")
        doi = self.options.get("doi") or (meta.doi if meta else "")
        url = self.options.get("url") or (meta.url if meta else "")
        entry_type = self.options.get("type") or (meta.entry_type if meta else "software")
        cite_key = self.options.get("key") or (meta.cite_key if meta else "")
        message = self.options.get("message") or (meta.message if meta else "")

        final_meta = CitationMeta(
            title=title,
            authors=authors,
            year=year,
            venue=venue,
            version=version,
            doi=doi,
            url=url,
            entry_type=entry_type,
            cite_key=cite_key,
            bibtex=explicit_bibtex,
            message=message,
            names=meta.names if meta and authors == meta.authors else (),
        )

        collection_token = ""
        if "collection" in self.options:
            try:
                _, collection_token = resolve_token(self.options["collection"], cfg.ookcite_collections)
            except ValueError as exc:
                return [self.state.document.reporter.error(str(exc), line=self.lineno)]

        node = OokCiteCardNode()
        node["meta"] = final_meta
        node["heading"] = self.options.get("heading", "How to cite")
        node["collection_token"] = collection_token
        try:
            app_base = _directive_base(self.options, "app-base", cfg.ookcite_app_base)
        except ValueError as exc:
            return [self.state.document.reporter.error(str(exc), line=self.lineno)]
        node["jsonld"] = self.options.get("jsonld", cfg.ookcite_emit_jsonld)
        node["app_base"] = app_base
        node["classes"] = list(self.options.get("class", []))

        _mark_doc_used(self.env)
        return [node]
