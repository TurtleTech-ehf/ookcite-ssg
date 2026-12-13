import assert from "node:assert/strict";
import test from "node:test";
import "../src/ookcite-ssg.js";

const core = globalThis.OokCiteSSG;

test("the public collection format supplies authors, year and citation key", () => {
  const item = { metadata: {
    title: "Two-dimensional RMSD projections for reaction path visualization and validation",
    authors: [{ given: "Rohit", family: "Goswami" }],
    citation_key: "goswami2026",
    date: { year: 2026, month: 6 },
    doi: "10.1016/j.mex.2026.103851",
  }};
  const record = core.normalizeEntry(item);
  assert.deepEqual(record.authors, ["Rohit Goswami"]);
  assert.equal(core.makeCiteKey(record), "goswami2026");
  assert.match(core.entryToBibtex(record), /year = \{2026\}/);
  assert.deepEqual(core.entryToCsl(record).issued, { "date-parts": [[2026]] });
  const dated = core.normalizeEntry({ issued: { "date-parts": [[2011, 5]] } });
  assert.equal(dated.year, 2011);
  assert.equal(core.normalizeEntry({ date: {} }).year, null);
});
