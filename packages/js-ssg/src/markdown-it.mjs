import { parseKvBlock, validateToken } from "./client.mjs";
import { esc, renderBibHtml, renderCollectionHtml } from "./render.mjs";

// VitePress compiles the page as a Vue template. Vue drops script elements from
// templates, and with them the records, unless they come as a string.
function vueHtml(html) {
  return `<div v-html="${esc(JSON.stringify(html))}"></div>\n`;
}

const isVitePress = (env) => typeof env?.relativePath === "string" && "cleanUrls" in env;

/**
 * markdown-it plugin for VitePress and other markdown-it pipelines.
 *
 * markdown-it is synchronous, so the collections are loaded before: pass what
 * fetchCollectionBundle() returns as `payloads` and `bibs`, by token or alias.
 * Without them the browser loads the collection.
 */
export function markdownItOokcite(md, options = {}) {
  const collections = options.collections || {};
  const payloads = options.payloads || {};
  const bibs = options.bibs || {};
  const defaultFence =
    md.renderer.rules.fence ||
    ((tokens, idx, opts, _env, self) => self.renderToken(tokens, idx, opts));

  md.renderer.rules.fence = (tokens, idx, opts, env, self) => {
    const tokenObj = tokens[idx];
    const info = String(tokenObj.info || "").trim();
    if (info !== "ookcite-collection" && info !== "ookcite-bib") {
      return defaultFence(tokens, idx, opts, env, self);
    }
    const blockOpts = parseKvBlock(tokenObj.content);
    const raw = blockOpts.token || "";
    const token = validateToken(collections[raw] || raw);
    const urls = { apiBase: options.apiBase, appBase: options.appBase };
    const html =
      info === "ookcite-bib"
        ? renderBibHtml({ token, bib: bibs[token] || bibs[raw] || "", opts: blockOpts, ...urls })
        : renderCollectionHtml({
            token,
            payload: payloads[token] || payloads[raw] || null,
            opts: blockOpts,
            ...urls,
          });
    return options.vue ?? isVitePress(env) ? vueHtml(html) : html;
  };
}

export default markdownItOokcite;
