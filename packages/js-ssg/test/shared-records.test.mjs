import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";
import { esc, renderCollectionHtml } from "../src/index.mjs";

// The records in tests/shared are the ones every plugin has to read the same way.
const read = (kind, name) =>
  JSON.parse(fs.readFileSync(new URL(`../../../tests/shared/${kind}/${name}.json`, import.meta.url), "utf8"));

for (const name of ["antics", "mixed", "shapes"]) {
  test(`the ${name} collection keeps titles, authors and dates`, () => {
    const expected = read("expected", name);
    const html = renderCollectionHtml({ token: "DemoTok123", payload: read("collections", name) });
    assert.deepEqual(JSON.parse(html.match(/data-ook-data="1">(.*?)<\/script>/s)[1]), expected);
    for (const entry of expected) {
      assert.ok(html.includes(`<span class="ook-entry-title">${esc(entry.title)}</span>`));
      assert.ok(html.includes(esc(entry.authors.slice(0, 6).join(", "))));
    }
  });
}
