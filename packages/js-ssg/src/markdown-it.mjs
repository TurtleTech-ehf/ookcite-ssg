import { parseKvBlock, validateToken } from "./client.mjs";
import { renderCollectionHtml } from "./render.mjs";

/**
 * markdown-it plugin for VitePress and Eleventy markdown-it pipelines.
 * Renders synchronous client-hydrated or pre-seeded SOTA OokCite collection blocks.
 */
export function markdownItOokcite(md, options = {}) {
  const collections = options.collections || {};
  const payloads = options.payloads || {};
  const defaultFence =
    md.renderer.rules.fence ||
    ((tokens, idx, opts, _env, self) => self.renderToken(tokens, idx, opts));

  md.renderer.rules.fence = (tokens, idx, opts, env, self) => {
    const tokenObj = tokens[idx];
    const info = String(tokenObj.info || "").trim();
    if (info === "ookcite-collection") {
      const blockOpts = parseKvBlock(tokenObj.content);
      const raw = blockOpts.token || "";
      const tok = validateToken(collections[raw] || raw);
      return renderCollectionHtml({
        token: tok,
        payload: payloads[tok] || payloads[raw] || null,
        opts: blockOpts,
        apiBase: options.apiBase,
        appBase: options.appBase,
      });
    }
    return defaultFence(tokens, idx, opts, env, self);
  };
}

export default markdownItOokcite;
