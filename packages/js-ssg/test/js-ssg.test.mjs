import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import {
  eleventyPluginOokcite,
  markdownItOokcite,
  remarkOokcite,
} from "../src/index.mjs";

function makeFixtureCache() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "ookcite-js-ssg-"));
  fs.writeFileSync(
    path.join(dir, "DemoTok123.json"),
    JSON.stringify({
      name: "JS SSG Refs",
      entries: [
        {
          title: "Astro & Eleventy Citations",
          authors: ["Rohit Goswami"],
          year: 2026,
          venue: "Web Journal",
          doi: "10.1000/demo.1",
        },
      ],
    })
  );
  fs.writeFileSync(
    path.join(dir, "DemoTok123.bib"),
    "@article{goswami2026astro,\n  title = {{Astro & Eleventy Citations}},\n}\n"
  );
  return dir;
}

test("remarkOokcite transforms collection and bib fenced code blocks", async () => {
  const cacheDir = makeFixtureCache();
  const tree = {
    type: "root",
    children: [
      { type: "code", lang: "ookcite-collection", value: "token: refs\ngroup: year\n" },
      { type: "code", lang: "ookcite-bib", value: "token: refs\ncollapsed: true\n" },
    ],
  };
  const plugin = remarkOokcite({
    collections: { refs: "DemoTok123" },
    cacheDir,
    offline: true,
  });
  await plugin(tree);
  assert.equal(tree.children[0].type, "html");
  assert.match(tree.children[0].value, /JS SSG Refs/);
  assert.match(tree.children[0].value, /Astro &amp; Eleventy Citations/);
  assert.equal(tree.children[1].type, "html");
  assert.match(tree.children[1].value, /ookcite-bib-block/);
});

test("eleventyPluginOokcite registers shortcodes and renders HTML", async () => {
  const cacheDir = makeFixtureCache();
  const shortcodes = {};
  const copies = [];
  const fake11ty = {
    addPassthroughCopy(arg) {
      copies.push(arg);
    },
    addAsyncShortcode(name, fn) {
      shortcodes[name] = fn;
    },
  };
  eleventyPluginOokcite(fake11ty, {
    collections: { refs: "DemoTok123" },
    cacheDir,
    offline: true,
  });
  assert.equal(copies.length, 1);
  const colHtml = await shortcodes.ookciteCollection("refs");
  assert.match(colHtml, /JS SSG Refs/);
  const bibHtml = await shortcodes.ookciteBib("refs");
  assert.match(bibHtml, /goswami2026astro/);
});

test("markdownItOokcite renders ookcite-collection fence", () => {
  const fakeMd = { renderer: { rules: {} } };
  markdownItOokcite(fakeMd, {
    collections: { refs: "DemoTok123" },
    payloads: { DemoTok123: { name: "VitePress Refs", entries: [{ title: "Paper", year: 2026 }] } },
  });
  const html = fakeMd.renderer.rules.fence(
    [{ info: "ookcite-collection", content: "token: refs\n" }],
    0,
    {},
    {},
    { renderToken: () => "" }
  );
  assert.match(html, /VitePress Refs/);
  assert.match(html, /data-ook-data="1"/);
});
