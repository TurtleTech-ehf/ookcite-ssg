"""MkDocs plugin entrypoint for mkdocs-ookcite."""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any
from urllib.parse import quote

from mkdocs.config import config_options
from mkdocs.plugins import BasePlugin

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
FENCE_RE = re.compile(
    r"```(ookcite-collection|ookcite-bib|ookcite-cite)\s*\n(.*?)\n```",
    re.DOTALL,
)


class OokCitePlugin(BasePlugin):
    """MkDocs plugin rendering SOTA OokCite collection embeds, .bib viewers, and citation cards."""

    config_scheme = (
        ("api_base", config_options.Type(str, default=DEFAULT_API_BASE)),
        ("app_base", config_options.Type(str, default=DEFAULT_APP_BASE)),
        ("collections", config_options.Type(dict, default={})),
        ("cache_dir", config_options.Type(str, default=".ookcite_cache")),
        ("cache_ttl", config_options.Type(int, default=3600)),
        ("prerender", config_options.Type(bool, default=True)),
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
        if raw_token in collections_map:
            alias = raw_token
            token = validate_token(collections_map[raw_token])
        else:
            token = validate_token(raw_token)
            alias = token

        if alias not in self._bundles:
            if self.config["prerender"]:
                payload, bib = fetch_collection_bundle(
                    token,
                    api_base=self.config["api_base"],
                    cache_dir=Path(self.config["cache_dir"]),
                    cache_ttl_s=self.config["cache_ttl"],
                    offline=self.config["offline"],
                )
            else:
                payload, bib = None, ""
            self._bundles[alias] = (token, payload, bib)
        tok, payload, bib = self._bundles[alias]
        return alias, tok, payload, bib

    def on_page_markdown(self, markdown: str, page: Any, config: Any, files: Any) -> str:
        depth = len(Path(page.file.dest_uri).parent.parts)
        prefix = "../" * depth if depth > 0 else ""

        def _replace(match: re.Match[str]) -> str:
            kind = match.group(1)
            opts = parse_kv_block(match.group(2))
            if kind == "ookcite-cite":
                return render_cite_card_html(opts, app_base=self.config["app_base"])

            raw_tok = opts.get("token", "")
            alias, token, payload, bib = self._resolve_and_fetch(raw_tok)
            static_bib_href = f"{prefix}assets/ookcite/{quote(alias)}.bib"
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
            )

        return FENCE_RE.sub(_replace, markdown)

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
