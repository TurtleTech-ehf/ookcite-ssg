import path from "node:path";
import { fileURLToPath } from "node:url";
import { fetchCollectionBundle } from "./client.mjs";
import { renderBibHtml, renderCollectionHtml } from "./render.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

/**
 * Eleventy (11ty) plugin registering {% ookciteCollection %} and {% ookciteBib %} async shortcodes
 * and passing through shared CSS/JS assets to /assets/ookcite/.
 */
export function eleventyPluginOokcite(eleventyConfig, options = {}) {
  const collections = options.collections || {};
  const assetsSrc = path.resolve(__dirname, "..", "assets");
  if (typeof eleventyConfig.addPassthroughCopy === "function") {
    eleventyConfig.addPassthroughCopy({ [assetsSrc]: "assets/ookcite" });
  }

  eleventyConfig.addAsyncShortcode("ookciteCollection", async (rawToken, opts = {}) => {
    const mapped = collections[rawToken] || rawToken;
    const { token, payload } = await fetchCollectionBundle(mapped, options);
    return renderCollectionHtml({
      token,
      payload,
      opts,
      apiBase: options.apiBase,
      appBase: options.appBase,
    });
  });

  eleventyConfig.addAsyncShortcode("ookciteBib", async (rawToken, opts = {}) => {
    const mapped = collections[rawToken] || rawToken;
    const { token, bib } = await fetchCollectionBundle(mapped, options);
    return renderBibHtml({
      token,
      bib,
      opts,
      apiBase: options.apiBase,
      appBase: options.appBase,
    });
  });
}

export default eleventyPluginOokcite;
