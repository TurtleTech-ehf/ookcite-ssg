"""SOTA Sphinx extension for OokCite: faceted collections, .bib export/sync & inline citations."""

from __future__ import annotations

from pathlib import Path
from shutil import copyfile
from typing import Any

from sphinx.application import Sphinx
from sphinx.util import logging

from .client import (
    DEFAULT_API_BASE,
    DEFAULT_APP_BASE,
    DEFAULT_CACHE_TTL_S,
    DEFAULT_TIMEOUT_S,
    CollectionEntry,
    SharedCollection,
    fetch_shared_collection,
    validate_token,
)
from .directives import (
    OokCiteBibDirective,
    OokCiteBibliographyDirective,
    OokCiteCardDirective,
    OokCiteCollectionDirective,
)
from .nodes import (
    OokCiteBibliographyNode,
    OokCiteBibNode,
    OokCiteCardNode,
    OokCiteCollectionNode,
    OokCiteInlineNode,
    plain_nodes,
    visit_bib_html,
    visit_bib_latex,
    visit_bib_text,
    visit_bibliography_html,
    visit_bibliography_latex,
    visit_bibliography_text,
    visit_card_html,
    visit_card_latex,
    visit_card_text,
    visit_collection_html,
    visit_collection_latex,
    visit_collection_text,
    visit_inline_html,
    visit_inline_latex,
    visit_inline_text,
)
from .roles import ookcite_role

try:
    from ._version import __version__
except ImportError:
    __version__ = "0.1.0"

logger = logging.getLogger(__name__)
STATIC_DIR = Path(__file__).resolve().parent / "_static"


def _sync_named_collections(app: Sphinx) -> None:
    """Prefetch ``ookcite_collections`` at builder init & bridge ``sphinxcontrib-bibtex``."""
    cfg = app.config
    env = app.env
    collections_map: dict[str, str] = dict(cfg.ookcite_collections or {})
    previous: dict[str, SharedCollection] = dict(getattr(env, "ookcite_loaded_collections", {}))
    # Collections that pages of an earlier build named by their token.
    unnamed = {tok: tok for tok in previous if tok not in collections_map.values()}
    if not collections_map and not unnamed:
        return

    cache_dir: Path | None = None
    if cfg.ookcite_cache_dir:
        raw = Path(cfg.ookcite_cache_dir)
        cache_dir = raw if raw.is_absolute() else Path(app.doctreedir) / raw

    snapshot_dir: Path | None = None
    if cfg.ookcite_snapshot_dir:
        raw_snap = Path(cfg.ookcite_snapshot_dir)
        snapshot_dir = raw_snap if raw_snap.is_absolute() else Path(app.srcdir) / raw_snap

    loaded: dict[str, SharedCollection] = getattr(env, "ookcite_loaded_collections", {})
    alias_tokens: dict[str, str] = getattr(env, "ookcite_alias_tokens", {})
    synced_bib_relpaths: list[str] = []

    bib_out_dir: Path | None = None
    if cfg.ookcite_sync_bibtex:
        raw_bib = Path(cfg.ookcite_bib_dir)
        bib_out_dir = raw_bib if raw_bib.is_absolute() else Path(app.srcdir) / raw_bib
        bib_out_dir.mkdir(parents=True, exist_ok=True)

    for alias, raw_token in {**unnamed, **collections_map}.items():
        try:
            tok = validate_token(raw_token)
            col = fetch_shared_collection(
                tok,
                api_base=cfg.ookcite_api_base,
                cache_dir=cache_dir,
                snapshot_dir=snapshot_dir,
                cache_ttl_s=cfg.ookcite_cache_ttl,
                timeout_s=cfg.ookcite_timeout,
                include_bibtex=True,
                offline=cfg.ookcite_offline,
            )
        except Exception as exc:  # noqa: BLE001
            if alias not in collections_map:
                logger.info("sphinx-ookcite: kept the earlier copy of %s: %s", raw_token, exc)
                continue
            msg = f"sphinx-ookcite: failed syncing collection {alias!r} ({raw_token!r}): {exc}"
            if cfg.ookcite_strict:
                raise RuntimeError(msg) from exc
            logger.warning(msg)
            continue

        loaded[tok] = col
        alias_tokens[alias] = tok
        if tok in previous and previous[tok] != col:
            env.ookcite_changed = True

        if alias in collections_map and bib_out_dir is not None:
            bib_file = bib_out_dir / f"{alias}.bib"
            bib_file.write_text(col.to_bibtex(), encoding="utf-8")
            try:
                rel = str(bib_file.relative_to(Path(app.srcdir)))
            except ValueError:
                rel = str(bib_file)
            synced_bib_relpaths.append(rel)

    env.ookcite_loaded_collections = loaded
    env.ookcite_alias_tokens = alias_tokens

    # Automatically bridge sphinxcontrib-bibtex if it is enabled in conf.py!
    if synced_bib_relpaths and hasattr(cfg, "bibtex_bibfiles"):
        existing = list(cfg.bibtex_bibfiles or [])
        for rel in synced_bib_relpaths:
            if rel not in existing:
                existing.append(rel)
        cfg.bibtex_bibfiles = existing


def _resolve_bibliographies(app: Sphinx, doctree: Any, docname: str) -> None:
    """Fill ``.. ookcite-bibliography::`` and point citations at a list that has them.

    ``docname`` is the start page when all pages become one document, as in a PDF,
    so every node carries the name of its own page.
    """
    env = app.env
    citations_by_doc: dict[str, list[tuple[str, str, CollectionEntry]]] = getattr(
        env, "ookcite_citations_by_doc", {}
    )
    loaded: dict[str, SharedCollection] = getattr(env, "ookcite_loaded_collections", {})
    bib_nodes = list(doctree.findall(OokCiteBibliographyNode))
    cite_nodes = [node for node in doctree.findall(OokCiteInlineNode) if node.get("cite_key")]
    pages = {node["docname"] for node in (*bib_nodes, *cite_nodes)} | {docname}

    def link(page: str, anchor: str) -> str:
        if page in pages:
            return f"#{anchor}"
        return f"{app.builder.get_relative_uri(docname, page)}#{anchor}"

    for bib_node in bib_nodes:
        entries_map: dict[str, CollectionEntry] = {}
        backlinks: dict[str, list[str]] = {}
        include_all = bib_node.get("include_all")
        if include_all:
            for col in loaded.values():
                for e in col.entries:
                    entries_map.setdefault(e.resolved_key, e)
        for page in sorted(citations_by_doc) if include_all else [bib_node["docname"]]:
            for key, cid, entry in citations_by_doc.get(page, []):
                entries_map.setdefault(key, entry)
                backlinks.setdefault(key, []).append(link(page, cid))
        bib_node["entries"] = tuple(entries_map.values())
        bib_node["backlinks"] = backlinks

    bibliographies: dict[str, bool] = getattr(env, "ookcite_bibliographies", {})
    complete = sorted(page for page, include_all in bibliographies.items() if include_all)
    listed = {
        entry.resolved_key
        for node in doctree.findall(OokCiteCollectionNode)
        if node["mode"] != "iframe"
        for entry in node["filtered_entries"][: node["limit"] or None]
    }
    for node in cite_nodes:
        anchor = f"ookcite-ref-{node['cite_key']}"
        if node["docname"] in bibliographies:
            node["href"] = link(node["docname"], anchor)
        elif complete:
            node["href"] = link(next((p for p in complete if p in pages), complete[0]), anchor)
        elif node["cite_key"] in listed:
            node["href"] = f"#{anchor}"
            node["in_bibliography"] = False
        else:
            node["href"] = node["source_href"]

    if app.builder.format in {"man", "texinfo"}:
        ours = (
            OokCiteBibliographyNode,
            OokCiteBibNode,
            OokCiteCardNode,
            OokCiteCollectionNode,
            OokCiteInlineNode,
        )
        for node in list(doctree.findall(lambda found: isinstance(found, ours))):
            node.parent.replace(node, plain_nodes(node))


def _outdated_docs(app: Sphinx, env: Any, added: Any, changed: Any, removed: Any) -> list[str]:
    """Read pages again when a collection they use has changed."""
    if not getattr(env, "ookcite_changed", False):
        return []
    env.ookcite_changed = False
    return sorted(getattr(env, "ookcite_docs", set()) & env.found_docs)


def _docs_to_rewrite(app: Sphinx, env: Any) -> list[str]:
    """A list of all citations depends on every page."""
    bibliographies: dict[str, bool] = getattr(env, "ookcite_bibliographies", {})
    return [page for page, include_all in bibliographies.items() if include_all]


def _copy_static_and_artifacts(app: Sphinx, exception: Exception | None) -> None:
    if exception is not None:
        return
    if getattr(app.builder, "format", "") != "html":
        return

    out_static = Path(app.outdir) / "_static"
    # Rebuilding an existing manual must refresh both parts of the widget.
    out_static.mkdir(parents=True, exist_ok=True)
    for name in ("ookcite-ssg.css", "ookcite-ssg.js"):
        copyfile(STATIC_DIR / name, out_static / name)

    # Emit downloadable .bib and .csl.json artifacts for every synced collection
    loaded: dict[str, SharedCollection] = getattr(app.env, "ookcite_loaded_collections", {})
    alias_tokens: dict[str, str] = getattr(app.env, "ookcite_alias_tokens", {})
    if loaded:
        art_dir = out_static / "ookcite"
        art_dir.mkdir(parents=True, exist_ok=True)
        tok_to_aliases: dict[str, list[str]] = {}
        for alias, tok in alias_tokens.items():
            tok_to_aliases.setdefault(tok, []).append(alias)
        for tok, col in loaded.items():
            names = set(tok_to_aliases.get(tok, [])) | {tok}
            bib_content = col.to_bibtex()
            csl_content = col.to_csl_json()
            for name in names:
                (art_dir / f"{name}.bib").write_text(bib_content, encoding="utf-8")
                (art_dir / f"{name}.csl.json").write_text(csl_content, encoding="utf-8")


def _inject_page_assets(
    app: Sphinx,
    pagename: str,
    templatename: str,
    context: dict[str, Any],
    doctree: Any,
) -> None:
    if getattr(app.builder, "format", "") != "html":
        return
    env = app.env
    used_docs: set[str] = getattr(env, "ookcite_docs", set())
    if pagename not in used_docs:
        return

    app.add_css_file("ookcite-ssg.css")
    app.add_js_file("ookcite-ssg.js", loading_method="defer")

    script_docs: set[str] = getattr(env, "ookcite_script_docs", set())
    if app.config.ookcite_inject_script and pagename in script_docs:
        api_base = str(app.config.ookcite_api_base).rstrip("/")
        app.add_js_file(
            f"{api_base}/api/v1/embed/collection.js",
            loading_method="defer",
        )


def _purge_doc(app: Sphinx, env: Any, docname: str) -> None:
    for attr in ("ookcite_docs", "ookcite_script_docs"):
        docs = getattr(env, attr, None)
        if isinstance(docs, set):
            docs.discard(docname)
    for attr in ("ookcite_citations_by_doc", "ookcite_bibliographies"):
        by_doc = getattr(env, attr, None)
        if isinstance(by_doc, dict):
            by_doc.pop(docname, None)


def _merge_env(app: Sphinx, env: Any, docnames: list[str], other: Any) -> None:
    for attr in ("ookcite_docs", "ookcite_script_docs"):
        merged = set(getattr(env, attr, set()))
        merged.update(getattr(other, attr, set()))
        setattr(env, attr, merged)
    for dict_attr in (
        "ookcite_loaded_collections",
        "ookcite_alias_tokens",
        "ookcite_citations_by_doc",
        "ookcite_bibliographies",
    ):
        merged_d = dict(getattr(env, dict_attr, {}))
        merged_d.update(getattr(other, dict_attr, {}))
        setattr(env, dict_attr, merged_d)


def setup(app: Sphinx) -> dict[str, Any]:
    """Register sphinx-ookcite directives, roles, nodes, and configuration."""
    app.add_config_value("ookcite_api_base", DEFAULT_API_BASE, "html")
    app.add_config_value("ookcite_app_base", DEFAULT_APP_BASE, "html")
    app.add_config_value("ookcite_collections", {}, "env")
    app.add_config_value("ookcite_default_theme", "auto", "html")
    app.add_config_value("ookcite_default_mode", "rich", "html")
    app.add_config_value("ookcite_default_accent", "", "html")
    app.add_config_value("ookcite_citation_style", "author-year", "env")
    app.add_config_value("ookcite_prerender", True, "env")
    app.add_config_value("ookcite_cache_dir", "ookcite_cache", "env")
    app.add_config_value("ookcite_snapshot_dir", "", "env")
    app.add_config_value("ookcite_cache_ttl", DEFAULT_CACHE_TTL_S, "env")
    app.add_config_value("ookcite_timeout", DEFAULT_TIMEOUT_S, "env")
    app.add_config_value("ookcite_offline", False, "env")
    app.add_config_value("ookcite_sync_bibtex", False, "env")
    app.add_config_value("ookcite_bib_dir", "_ookcite_bibs", "env")
    app.add_config_value("ookcite_emit_jsonld", True, "html")
    app.add_config_value("ookcite_inject_script", True, "html")
    app.add_config_value("ookcite_strict", False, "env")

    app.add_node(
        OokCiteCollectionNode,
        html=(visit_collection_html, None),
        latex=(visit_collection_latex, None),
        text=(visit_collection_text, None),
    )
    app.add_node(
        OokCiteBibNode,
        html=(visit_bib_html, None),
        latex=(visit_bib_latex, None),
        text=(visit_bib_text, None),
    )
    app.add_node(
        OokCiteBibliographyNode,
        html=(visit_bibliography_html, None),
        latex=(visit_bibliography_latex, None),
        text=(visit_bibliography_text, None),
    )
    app.add_node(
        OokCiteCardNode,
        html=(visit_card_html, None),
        latex=(visit_card_latex, None),
        text=(visit_card_text, None),
    )
    app.add_node(
        OokCiteInlineNode,
        html=(visit_inline_html, None),
        latex=(visit_inline_latex, None),
        text=(visit_inline_text, None),
    )

    app.add_directive("ookcite-collection", OokCiteCollectionDirective)
    app.add_directive("ookcite-bib", OokCiteBibDirective)
    app.add_directive("ookcite-bibliography", OokCiteBibliographyDirective)
    app.add_directive("ookcite-cite", OokCiteCardDirective)
    app.add_role("ookcite", ookcite_role)

    # Priority 400 runs BEFORE sphinxcontrib-bibtex (default 500) so synced .bib files are ready!
    app.connect("builder-inited", _sync_named_collections, priority=400)
    app.connect("env-get-outdated", _outdated_docs)
    app.connect("env-updated", _docs_to_rewrite)
    app.connect("env-purge-doc", _purge_doc)
    app.connect("env-merge-info", _merge_env)
    app.connect("doctree-resolved", _resolve_bibliographies)
    app.connect("html-page-context", _inject_page_assets)
    app.connect("build-finished", _copy_static_and_artifacts)

    return {
        "version": __version__,
        "env_version": 2,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
