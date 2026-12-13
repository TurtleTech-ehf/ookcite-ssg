import assert from "node:assert/strict";
import test from "node:test";
import "../src/ookcite-ssg.js";

const core = globalThis.OokCiteSSG;

const SAMPLE = [
  {
    title: "Ultrafast Thermal Lens Spectroscopy",
    authors: ["Debabrata Goswami", "Rohit Goswami"],
    year: 2026,
    venue: "Journal of Molecular Liquids",
    doi: "10.1016/j.molliq.2026.129516",
    oa_pdf_url: "https://example.org/paper.pdf",
    entry_type: "article",
    tags: ["ultrafast", "thermal-lens"],
  },
  {
    title: "Adaptive Saddle Searches",
    authors: ["Rohit Goswami", "Hannes Jonsson"],
    year: 2025,
    venue: "J. Chem. Theory Comput.",
    doi: "10.1021/acs.jctc.5c00123",
    entry_type: "article",
    tags: ["gpr", "saddle"],
  },
  {
    title: "Reproducible HPC Workflows",
    authors: ["A. Engineer"],
    year: 2024,
    venue: "SC Workshop",
    entry_type: "inproceedings",
    tags: ["hpc"],
  },
];

test("filterAndSortEntries filters by year, venue, OA, tag, query, and sorts", () => {
  assert.equal(core.filterAndSortEntries(SAMPLE, { year: "2026" }).length, 1);
  assert.equal(core.filterAndSortEntries(SAMPLE, { oaOnly: true }).length, 1);
  assert.equal(core.filterAndSortEntries(SAMPLE, { tag: "gpr" }).length, 1);
  assert.equal(core.filterAndSortEntries(SAMPLE, { entryType: "inproceedings" }).length, 1);
  assert.equal(core.filterAndSortEntries(SAMPLE, { query: "thermal" }).length, 1);

  const asc = core.filterAndSortEntries(SAMPLE, { sort: "year-asc" });
  assert.equal(asc[0].year, 2024);
  const desc = core.filterAndSortEntries(SAMPLE, { sort: "year-desc" });
  assert.equal(desc[0].year, 2026);
});

test("exportSubsetBibtex and exportSubsetCsl emit valid artifacts", () => {
  const bib = core.exportSubsetBibtex(SAMPLE.slice(0, 2));
  assert.match(bib, /@article\{goswami2026ultrafast,/);
  assert.match(bib, /doi = \{10\.1016\/j\.molliq\.2026\.129516\}/);

  const csl = JSON.parse(core.exportSubsetCsl(SAMPLE.slice(0, 1)));
  assert.equal(csl.length, 1);
  assert.equal(csl[0].DOI, "10.1016/j.molliq.2026.129516");
  assert.deepEqual(csl[0].issued["date-parts"], [[2026]]);
});

test("formatCitation supports APA, IEEE, and Chicago", () => {
  const apa = core.formatCitation(SAMPLE[0], "apa");
  assert.match(apa, /\(2026\)\. Ultrafast Thermal Lens Spectroscopy\./);
  const ieee = core.formatCitation(SAMPLE[0], "ieee");
  assert.match(ieee, /"Ultrafast Thermal Lens Spectroscopy,"/);
  const chicago = core.formatCitation(SAMPLE[0], "chicago");
  assert.match(chicago, /\(2026\)\./);
});
