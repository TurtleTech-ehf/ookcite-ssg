import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import { fetchCollectionBundle, markdownItOokcite, remarkOokcite, renderCollectionHtml } from "../src/index.mjs";

const TITLE = "Braces {{ 6*7 }} & <b>";
const PAYLOAD = { name: "Refs", entries: [{ title: TITLE, authors: ["Ada Lovelace"], year: 2026 }] };

function cacheWith(files) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "ookcite-js-ssg-"));
  for (const [name, content] of Object.entries(files)) fs.writeFileSync(path.join(dir, name), content);
  return dir;
}

async function withFetch(answer, run) {
  const original = globalThis.fetch;
  globalThis.fetch = async () => answer();
  try {
    return await run();
  } finally {
    globalThis.fetch = original;
  }
}

test("an old copy is used while the API answers with an error", async () => {
  const cacheDir = cacheWith({ "DemoTok123.json": JSON.stringify(PAYLOAD), "DemoTok123.bib": "@misc{old,\n}\n" });
  const load = () => fetchCollectionBundle("DemoTok123", { cacheDir, cacheTtl: 1 });
  const past = new Date(Date.now() - 60_000);
  for (const name of fs.readdirSync(cacheDir)) fs.utimesSync(path.join(cacheDir, name), past, past);
  for (const answer of [
    () => new Response("down", { status: 503 }),
    () => new Response("<html>gateway</html>", { status: 200 }),
    () => { throw new Error("no network"); },
  ]) {
    const { payload } = await withFetch(answer, load);
    assert.equal(payload?.name, "Refs");
  }
  const { bib } = await withFetch(() => new Response("down", { status: 503 }), load);
  assert.match(bib, /@misc\{old/);
});

const tree = () => ({
  type: "root",
  children: [{ type: "code", lang: "ookcite-collection", value: "token: DemoTok123\n" }],
});
const mdxProcessor = {
  data: () => ({ fromMarkdownExtensions: [[{ enter: { mdxJsxFlowTag() {} } }]] }),
};
const options = () => ({ offline: true, cacheDir: cacheWith({ "DemoTok123.json": JSON.stringify(PAYLOAD) }) });

test("MDX gets an element, because its tree cannot hold raw HTML", async () => {
  const react = tree();
  await remarkOokcite.call(mdxProcessor, options())(react, { data: {} });
  const [node] = react.children;
  assert.equal(node.type, "mdxJsxFlowElement");
  assert.equal(node.attributes[0].name, "dangerouslySetInnerHTML");
  const [property] = node.attributes[0].value.data.estree.body[0].expression.properties;
  assert.match(property.value.value, /ookcite-shell/);

  const astro = tree();
  await remarkOokcite.call(mdxProcessor, options())(astro, { data: { astro: { frontmatter: {} } } });
  assert.equal(astro.children[0].attributes[0].name, "set:html");
  assert.match(astro.children[0].attributes[0].value.data.estree.body[0].expression.value, /ookcite-shell/);
});

function renderFence(info, env, extra = {}) {
  const md = { renderer: { rules: {} } };
  markdownItOokcite(md, { payloads: { DemoTok123: PAYLOAD }, bibs: { DemoTok123: "@misc{a,\n}\n" }, ...extra });
  return md.renderer.rules.fence([{ info, content: "token: DemoTok123\n" }], 0, {}, env, {});
}

test("VitePress gets the records as a string that Vue does not compile", () => {
  const html = renderFence("ookcite-collection", { relativePath: "index.md", cleanUrls: false });
  const value = html.match(/^<div v-html="([^"]*)"><\/div>\n$/)[1];
  const decoded = value.replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">")
    .replace(/&#123;/g, "{").replace(/&amp;/g, "&");
  assert.match(JSON.parse(decoded), /<script type="application\/json" data-ook-data="1">/);
  assert.equal(renderFence("ookcite-collection", {}, { vue: true }), html);
});

test("a title cannot run code in a Vue template", () => {
  assert.ok(!renderCollectionHtml({ token: "DemoTok123", payload: PAYLOAD }).split("<script")[0].includes("{{"));
});

test("markdown-it shows the BibTeX export", () => {
  assert.match(renderFence("ookcite-bib", {}), /@misc\{a,/);
  assert.match(renderFence("ookcite-bib", {}, { bibs: {} }), /% https:\/\/ookcite-api\.turtletech\.us/);
});

test("the stylesheet and the script can be imported", () => {
  for (const name of ["ookcite-ssg.css", "ookcite-ssg.js"]) {
    assert.ok(fs.existsSync(new URL(import.meta.resolve(`@ookcite/ssg/assets/${name}`))));
  }
});

test("control characters of an export stay out of the page", () => {
  const html = renderFence("ookcite-bib", {}, { bibs: { DemoTok123: "@misc{a,\n  refs = {1\x1f2},\n}\n" } });
  assert.ok(!html.includes("\x1f"));
  assert.match(html, /refs = \{1 2\}/);
});
