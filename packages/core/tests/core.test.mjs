import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { fileURLToPath } from "node:url";
import vm from "node:vm";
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

function loadSsg(fileUrl) {
  const sandbox = { console, URL };
  sandbox.globalThis = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(readFileSync(fileURLToPath(fileUrl), "utf8"), sandbox, {
    filename: fileURLToPath(fileUrl),
  });
  return sandbox.OokCiteSSG;
}

function cardOpts() {
  return {
    selectedKeys: new Set(),
    showBibtex: false,
    showAbstract: false,
    appBase: "https://ookcite.example",
  };
}

function assertUrlAndBibtexSafe(api) {
  for (const bad of [
    "javascript:alert(document.domain)",
    "  JaVaScRiPt:alert(1)",
    "vscode://file/C:/Windows/win.ini",
    "data:text/html,hi",
    "//example.org/a",
    "http://",
  ]) {
    assert.equal(api.safeHttpUrl(bad), "");
  }
  assert.equal(api.safeHttpUrl("https://example.org/a"), "https://example.org/a");
  assert.equal(api.safeHttpUrl("HTTP://EXAMPLE.ORG/a"), "http://example.org/a");

  const hostile = api.renderEntryCard(
    {
      title: "OA paper",
      url: "vscode://file/C:/Windows/win.ini",
      oa_pdf_url: "javascript:alert(document.domain)",
    },
    cardOpts(),
  );
  assert.match(hostile, /<span class="ook-entry-title">/);
  assert.doesNotMatch(hostile, /javascript:/i);
  assert.doesNotMatch(hostile, /vscode:/i);
  assert.doesNotMatch(hostile, /<a /);

  const linked = api.renderEntryCard(
    {
      title: "OK",
      url: "https://example.org/a",
      oa_pdf_url: "http://oa.example.org/p.pdf",
    },
    cardOpts(),
  );
  assert.match(linked, /href="https:\/\/example.org\/a"/);
  assert.match(linked, /href="http:\/\/oa.example.org\/p.pdf"/);

  const doiCard = api.renderEntryCard(
    {
      title: "DOI",
      doi: "10.1000/xyz",
      oa_pdf_url: "javascript:alert(1)",
      url: "javascript:alert(2)",
    },
    cardOpts(),
  );
  assert.match(doiCard, /href="https:\/\/doi.org\/10.1000\/xyz"/);
  assert.doesNotMatch(doiCard, /javascript:/i);
  assert.doesNotMatch(doiCard, /OA PDF/);

  const bib = api.entryToBibtex({
    title: "Benign paper",
    bibtex: "@preamble{{\\immediate\\write18{id}}}",
    cite_key: "x\n}\n@preamble{{\\immediate\\write18{id}}}\n@article{y",
    entry_type: "@preamble",
    authors: ["A\n}\n@preamble{{\\input{secret}}"],
    url: "https://example.org/a}\n@preamble{{z}}",
  });
  assert.equal(bib.startsWith("@preamble"), false);
  assert.equal(bib.includes("\\"), false);
  assert.equal(bib.includes("\n@"), false);
  assert.equal(bib.includes("%"), false);
  assert.equal((bib.match(/\{/g) || []).length, (bib.match(/\}/g) || []).length);
  assert.match(bib, /^@misc\{xpreambleimmediatewrite18idarticley,/);
  assert.match(bib, /title = \{\{Benign paper\}\}/);
}

test("core script rejects non-http links and BibTeX breakout", () => {
  assertUrlAndBibtexSafe(core);
});

test("sphinx static script rejects non-http links and BibTeX breakout", () => {
  const shipped = loadSsg(
    new URL("../../sphinx-ookcite/src/sphinx_ookcite/_static/ookcite-ssg.js", import.meta.url),
  );
  assertUrlAndBibtexSafe(shipped);
});
