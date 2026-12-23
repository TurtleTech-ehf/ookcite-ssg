import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";
import { JSDOM } from "jsdom";

const script = fs.readFileSync(new URL("../src/ookcite-ssg.js", import.meta.url), "utf8");

const ENTRIES = [
  { cite_key: "b2026", title: "Newer", authors: ["Ada Lovelace"], year: 2026, venue: "J. One", tags: ["x"] },
  { cite_key: "a2020", title: "Older", authors: ["Grace Hopper"], year: 2020, venue: "J. Two", tags: [] },
];

function shell(entries, attrs = "") {
  const data = entries ? `<script type="application/json" data-ook-data="1">${JSON.stringify(entries)}</script>` : "";
  return `<div class="ookcite-widget"><div class="ookcite-shell" data-ook-token="DemoTok123" ${attrs}>
    <div class="ook-controls"></div><div class="ook-body">prerendered</div>${data}</div></div>`;
}

function open(body, { fetch } = {}) {
  const { window } = new JSDOM(`<!doctype html><body>${body}</body>`, {
    runScripts: "outside-only",
    url: "https://example.org/",
  });
  window.fetch = fetch || (() => Promise.reject(new Error("no network")));
  window.downloads = [];
  window.URL.createObjectURL = (blob) => {
    window.downloads.push(blob);
    return "blob:x";
  };
  window.HTMLAnchorElement.prototype.click = () => {};
  window.eval(script);
  if (window.document.readyState === "loading") {
    window.document.dispatchEvent(new window.Event("DOMContentLoaded"));
  }
  return window;
}

const titles = (window) =>
  [...window.document.querySelectorAll(".ook-entry-title")].map((el) => el.textContent);

function search(window, text) {
  const input = window.document.querySelector(".ook-search");
  input.value = text;
  input.dispatchEvent(new window.Event("input"));
}

test("the records in the page become a searchable list", () => {
  const window = open(shell(ENTRIES));
  assert.deepEqual(titles(window), ["Newer", "Older"]);
  search(window, "hopper");
  assert.deepEqual(titles(window), ["Older"]);
});

test("a download after a search without hits does not hold the earlier hits", async () => {
  const window = open(shell(ENTRIES));
  search(window, "nothing has this text");
  window.document.querySelector('[data-ook-export="bib"]').click();
  assert.equal(await window.downloads[0].size, 0);
});

test("an empty selection stays empty instead of loading the whole collection", async () => {
  let requests = 0;
  const window = open(shell([]), {
    fetch: () => {
      requests += 1;
      return Promise.resolve({ ok: true, json: () => Promise.resolve({ entries: ENTRIES }) });
    },
  });
  await new Promise((resolve) => setTimeout(resolve, 5));
  assert.equal(requests, 0);
  assert.match(window.document.querySelector(".ook-body").textContent, /No references/);
});

test("a collection loaded in the browser brings its own name", async () => {
  const answer = { name: "Loaded", entries: ENTRIES };
  const fetch = () => Promise.resolve({ ok: true, json: () => Promise.resolve(answer) });
  for (const [attrs, heading] of [['data-ook-custom-title=""', "Loaded"], ['data-ook-custom-title="Mine"', "Placeholder"]]) {
    const window = open(`${shell(null, attrs).replace("<div class=\"ook-controls\">", '<span class="ook-title">Placeholder</span>$&')}`, { fetch });
    await new Promise((resolve) => setTimeout(resolve, 5));
    assert.equal(window.document.querySelector(".ook-title").textContent, heading);
  }
});

test("the way back from a bibliography survives, and leads only into the site", () => {
  const backlinks = ["../page.html#ookcite-cite-b2026-1", "javascript:alert(1)#ookcite-cite-x"];
  const window = open(shell([{ ...ENTRIES[0], backlinks }]));
  const links = [...window.document.querySelectorAll(".ook-backlinks a")];
  assert.deepEqual(links.map((el) => el.getAttribute("href")), ["../page.html#ookcite-cite-b2026-1"]);
});
