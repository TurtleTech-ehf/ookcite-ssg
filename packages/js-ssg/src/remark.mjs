import { fetchCollectionBundle, parseKvBlock } from "./client.mjs";
import { renderBibHtml, renderCollectionHtml } from "./render.mjs";

function walkCodeNodes(node, out) {
  if (!node || typeof node !== "object") return;
  if (node.type === "code" && (node.lang === "ookcite-collection" || node.lang === "ookcite-bib")) {
    out.push(node);
    return;
  }
  if (Array.isArray(node.children)) {
    for (const child of node.children) walkCodeNodes(child, out);
  }
}

/**
 * Remark plugin for Astro, MDX, Docusaurus, and unified Markdown pipelines.
 * Transforms ```ookcite-collection and ```ookcite-bib fenced blocks into prerendered SOTA HTML.
 */
export function remarkOokcite(options = {}) {
  const collections = options.collections || {};
  return async function transformer(tree) {
    const targets = [];
    walkCodeNodes(tree, targets);
    for (const node of targets) {
      const opts = parseKvBlock(node.value);
      const raw = opts.token || "";
      const mapped = collections[raw] || raw;
      const { token, payload, bib } = await fetchCollectionBundle(mapped, options);
      const html =
        node.lang === "ookcite-bib"
          ? renderBibHtml({ token, bib, opts, apiBase: options.apiBase, appBase: options.appBase })
          : renderCollectionHtml({
              token,
              payload,
              opts,
              apiBase: options.apiBase,
              appBase: options.appBase,
            });
      node.type = "html";
      node.value = html;
      delete node.lang;
      delete node.meta;
    }
  };
}

export default remarkOokcite;
