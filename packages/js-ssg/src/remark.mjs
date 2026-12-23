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

// MDX has no place for raw HTML in its tree. It takes an element whose content
// is set as HTML; React and Astro name that property differently.
function htmlElement(html, inAstro) {
  const attribute = (name, expression) => ({
    type: "mdxJsxAttribute",
    name,
    value: {
      type: "mdxJsxAttributeValueExpression",
      value: JSON.stringify(html),
      data: {
        estree: {
          type: "Program",
          sourceType: "module",
          comments: [],
          body: [{ type: "ExpressionStatement", expression }],
        },
      },
    },
  });
  const literal = { type: "Literal", value: html, raw: JSON.stringify(html) };
  return {
    type: "mdxJsxFlowElement",
    name: "div",
    attributes: [
      inAstro
        ? attribute("set:html", literal)
        : attribute("dangerouslySetInnerHTML", {
            type: "ObjectExpression",
            properties: [
              {
                type: "Property",
                kind: "init",
                method: false,
                shorthand: false,
                computed: false,
                key: { type: "Identifier", name: "__html" },
                value: literal,
              },
            ],
          }),
    ],
    children: [],
  };
}

function readsMdx(processor) {
  const extensions = processor?.data?.().fromMarkdownExtensions || [];
  return extensions.flat(Infinity).some((extension) => extension?.enter?.mdxJsxFlowTag);
}

/**
 * Remark plugin for Astro, MDX, Docusaurus, and unified Markdown pipelines.
 * Transforms ```ookcite-collection and ```ookcite-bib fenced blocks into prerendered SOTA HTML.
 */
export function remarkOokcite(options = {}) {
  const collections = options.collections || {};
  const processor = this;
  return async function transformer(tree, file) {
    const mdx = readsMdx(processor);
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
      delete node.lang;
      delete node.meta;
      delete node.value;
      Object.assign(node, mdx ? htmlElement(html, Boolean(file?.data?.astro)) : { type: "html", value: html });
    }
  };
}

export default remarkOokcite;
