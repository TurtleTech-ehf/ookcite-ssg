import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";
import "../src/ookcite-ssg.js";

const core = globalThis.OokCiteSSG;
const read = (kind, name) =>
  JSON.parse(fs.readFileSync(new URL(`../../../tests/shared/${kind}/${name}.json`, import.meta.url), "utf8"));

// The records in tests/shared are the ones every plugin has to read the same way.
for (const name of ["antics", "mixed", "shapes", "hostile", "reading", "empty", "tex"]) {
  test(`the ${name} collection is read like every plugin reads it`, () => {
    const expected = read("expected", name);
    const records = core.normalizeEntries(read("collections", name));
    assert.deepEqual(records, expected);
    // The browser reads the plugin's records again; nothing may change then.
    assert.deepEqual(records.map(core.normalizeEntry), expected);
  });
}

test("exports keep family names and entry types", () => {
  const [entry] = core.normalizeEntries({
    entries: [{ metadata: {
      title: "T",
      authors: [{ given: "Sayam", family: "Sen Gupta" }, { literal: "OokCite Consortium" }],
      entry_type: "InProceedings",
      pages: "1-2",
    } }],
  });
  const csl = core.entryToCsl(entry);
  assert.deepEqual(csl.author, [{ given: "Sayam", family: "Sen Gupta" }, { literal: "OokCite Consortium" }]);
  assert.equal(csl.type, "paper-conference");
  assert.equal(csl.page, "1-2");
  assert.equal(core.makeCiteKey(entry), "senguptandt");
});

test("words that name object members are ordinary words", () => {
  assert.equal(core.makeCiteKey({ title: "Constructor Theory", year: 2013 }), "ref2013constructor");
  assert.match(core.entryToBibtex({ title: "T", entry_type: "constructor" }), /^@misc\{/);
});

test("links quote the characters old DOIs contain", () => {
  const card = core.renderEntryCard(
    { title: "T", doi: "10.1000/a?b#c&d<e>" },
    { selectedKeys: new Set(), appBase: "https://ookcite.example" },
  );
  assert.ok(card.includes('href="https://doi.org/10.1000/a%3Fb%23c&amp;d%3Ce%3E"'), card);
  assert.ok(card.includes('href="https://ookcite.example/app?q=10.1000%2Fa%3Fb%23c%26d%3Ce%3E"'), card);
});

for (const name of ["mixed", "shapes", "tex"]) {
  test(`BibTeX of the ${name} collection is the one Sphinx writes`, () => {
    const expected = fs.readFileSync(new URL(`../../../tests/shared/expected/${name}.bib`, import.meta.url), "utf8");
    assert.equal(core.exportSubsetBibtex(core.normalizeEntries(read("collections", name))), expected);
  });
}
