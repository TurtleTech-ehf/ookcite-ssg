"""MkDocs plugin entrypoint for mkdocs-ookcite."""

from __future__ import annotations

import re
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import quote

from mkdocs.config import config_options
from mkdocs.exceptions import PluginError
from mkdocs.plugins import BasePlugin, get_plugin_logger

from .renderer import (
    DEFAULT_API_BASE,
    DEFAULT_APP_BASE,
    fetch_collection_bundle,
    parse_kv_block,
    render_bib_html,
    render_cite_card_html,
    render_collection_html,
    validate_token,
)

STATIC_DIR = Path(__file__).resolve().parent / "_static"
FENCE_RE = re.compile(r"^([ \t]*)(`{3,}|~{3,})[ \t]*([^\s`]*)")
KINDS = ("ookcite-collection", "ookcite-bib", "ookcite-cite")

log = get_plugin_logger("ookcite")


def replace_fences(markdown: str, render: Callable[[str, str], str]) -> str:
    """Replace the OokCite blocks, but not those a longer fence shows as text."""
    out: list[str] = []
    fence = kind = indent = ""
    body: list[str] = []
    for line in markdown.split("\n"):
        match = FENCE_RE.match(line)
        closes = fence and match and not match[3] and match[2].startswith(fence)
        if not fence and match:
            indent, fence, kind = match[1], match[2], match[3]
            body = []
            if kind in KINDS:
                continue
        elif kind in KINDS:
            if closes:
                out.append(indent + render(kind, "\n".join(body)))
                fence = kind = ""
            else:
                body.append(line)
            continue
        elif closes:
            fence = kind = ""
        out.append(line)
    if kind in KINDS:
        # The block is never closed; Markdown shows it as text.
        out += [f"{indent}{fence}{kind}", *body]
    return "\n".join(out)


class OokCitePlugin(BasePlugin):
    """MkDocs plugin rendering SOTA OokCite collection embeds, .bib viewers, and citation cards."""

    config_scheme = (
        ("api_base", config_options.Type(str, default=DEFAULT_API_BASE)),
        ("app_base", config_options.Type(str, default=DEFAULT_APP_BASE)),
        ("collections", config_options.Type(dict, default={})),
        ("cache_dir", config_options.Type(str, default=".ookcite_cache")),
        ("cache_ttl", config_options.Type(int, default=3600)),
        ("prerender", config_options.Type(bool, default=True)),
        ("emit_jsonld", config_options.Type(bool, default=True)),
        ("offline", config_options.Type(bool, default=False)),
    )

    def __init__(self) -> None:
        super().__init__()
        self._bundles: dict[str, tuple[str, dict[str, Any] | None, str]] = {}

    def on_config(self, config: Any) -> Any:
        css_rel = "assets/ookcite/ookcite-ssg.css"
        js_rel = "assets/ookcite/ookcite-ssg.js"
        if css_rel not in config["extra_css"]:
            config["extra_css"].append(css_rel)
        if js_rel not in config["extra_javascript"]:
            config["extra_javascript"].append(js_rel)
        return config

    def _resolve_and_fetch(self, raw_token: str) -> tuple[str, str, dict[str, Any] | None, str]:
        collections_map: dict[str, str] = self.config["collections"] or {}
        try:
            token = validate_token(str(collections_map.get(raw_token, raw_token)))
        except ValueError as exc:
            raise PluginError(f"ookcite: {exc}") from exc
        alias = raw_token if raw_token in collections_map else token

        if alias not in self._bundles:
            if self.config["prerender"]:
                payload, bib = fetch_collection_bundle(
                    token,
                    api_base=self.config["api_base"],
                    cache_dir=Path(self.config["cache_dir"]),
                    cache_ttl_s=self.config["cache_ttl"],
                    offline=self.config["offline"],
                )
                if payload is None:
                    log.warning(
                        "collection %r could not be loaded; the page will load it in the browser", alias
                    )
            else:
                payload, bib = None, ""
            self._bundles[alias] = (token, payload, bib)
        tok, payload, bib = self._bundles[alias]
        return alias, tok, payload, bib

    def on_page_markdown(self, markdown: str, page: Any, config: Any, files: Any) -> str:
        depth = len(Path(page.file.dest_uri).parent.parts)
        prefix = "../" * depth if depth > 0 else ""

        def _render(kind: str, body: str) -> str:
            opts = parse_kv_block(body)
            if kind == "ookcite-cite":
                return render_cite_card_html(opts, app_base=self.config["app_base"])

            raw_tok = opts.get("token", "")
            alias, token, payload, bib = self._resolve_and_fetch(raw_tok)
            # The file is only written when there is something to write.
            static_bib_href = (
                f"{prefix}assets/ookcite/{quote(alias)}.bib"
                if bib.strip()
                else f"{self.config['api_base'].rstrip('/')}/api/v1/shared/{token}/export.bib"
            )
            if kind == "ookcite-bib":
                return render_bib_html(
                    token,
                    alias,
                    bib or f"% Export from {self.config['api_base']}/api/v1/shared/{token}/export.bib\n",
                    opts=opts,
                    app_base=self.config["app_base"],
                    static_bib_href=static_bib_href,
                )
            return render_collection_html(
                token,
                alias,
                payload,
                opts=opts,
                api_base=self.config["api_base"],
                app_base=self.config["app_base"],
                static_bib_href=static_bib_href,
                jsonld=self.config["emit_jsonld"],
            )

        return replace_fences(markdown, _render)

    def on_post_build(self, config: Any) -> None:
        dest = Path(config["site_dir"]) / "assets" / "ookcite"
        dest.mkdir(parents=True, exist_ok=True)
        for fname in ("ookcite-ssg.css", "ookcite-ssg.js"):
            src = STATIC_DIR / fname
            if src.is_file():
                shutil.copy2(src, dest / fname)
        for alias, (_tok, _payload, bib) in self._bundles.items():
            if bib.strip():
                (dest / f"{alias}.bib").write_text(bib, encoding="utf-8")
