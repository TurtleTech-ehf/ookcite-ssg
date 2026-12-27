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

async function open(body, { fetch } = {}) {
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
  if (window.document.readyState !== "complete") {
    await new Promise((resolve) => window.addEventListener("load", resolve));
  }
  window.eval(script);
  return window;
}

const titles = (window) =>
  [...window.document.querySelectorAll(".ook-entry-title")].map((el) => el.textContent);

function search(window, text) {
  const input = window.document.querySelector(".ook-search");
  input.value = text;
  input.dispatchEvent(new window.Event("input"));
}

test("the records in the page become a searchable list", async () => {
  const window = await open(shell(ENTRIES));
  assert.deepEqual(titles(window), ["Newer", "Older"]);
  search(window, "hopper");
  assert.deepEqual(titles(window), ["Older"]);
});

test("a download after a search without hits does not hold the earlier hits", async () => {
  const window = await open(shell(ENTRIES));
  const revoked = new Promise((resolve) => {
    window.URL.revokeObjectURL = resolve;
  });
  search(window, "nothing has this text");
  window.document.querySelector('[data-ook-export="bib"]').click();
  assert.equal(await window.downloads[0].size, 0);
  assert.equal(await revoked, "blob:x");
  window.close();
});

test("an empty selection stays empty instead of loading the whole collection", async () => {
  let requests = 0;
  const window = await open(shell([]), {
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
    const window = await open(`${shell(null, attrs).replace("<div class=\"ook-controls\">", '<span class="ook-title">Placeholder</span>$&')}`, { fetch });
    await new Promise((resolve) => setTimeout(resolve, 5));
    assert.equal(window.document.querySelector(".ook-title").textContent, heading);
  }
});

test("the way back from a bibliography survives, and leads only into the site", async () => {
  const backlinks = ["../page.html#ookcite-cite-b2026-1", "javascript:alert(1)#ookcite-cite-x"];
  const window = await open(shell([{ ...ENTRIES[0], backlinks }]));
  const links = [...window.document.querySelectorAll(".ook-backlinks a")];
  assert.deepEqual(links.map((el) => el.getAttribute("href")), ["../page.html#ookcite-cite-b2026-1"]);
});

function withClipboard(window) {
  const copied = [];
  Object.defineProperty(window.navigator, "clipboard", {
    value: { writeText: (text) => { copied.push(text); return Promise.resolve(); } },
  });
  return copied;
}

const button = (window, label) =>
  [...window.document.querySelectorAll("button")].find((el) => el.textContent === label);

test("every documented citation style can be copied", async () => {
  const window = await open(shell(ENTRIES.slice(0, 1)));
  const copied = withClipboard(window);
  for (const style of ["BibTeX", "APA", "IEEE", "Chicago"]) button(window, `Copy ${style}`).click();
  await new Promise((resolve) => setTimeout(resolve, 5));
  assert.equal(copied.length, 4);
  assert.match(copied[2], /^Ada Lovelace, "Newer,"/);
});

test("a second click keeps the label of the button", async () => {
  const window = await open('<button data-ook-copy-text="x">Copy .bib</button>');
  withClipboard(window);
  let restore = [];
  window.setTimeout = (run) => restore.push(run);
  window.clearTimeout = () => { restore = []; };
  const copy = button(window, "Copy .bib");
  for (let i = 0; i < 2; i++) {
    copy.click();
    await new Promise((resolve) => setTimeout(resolve, 5));
    assert.equal(copy.textContent, "Copied!");
  }
  restore.forEach((run) => run());
  assert.equal(copy.textContent, "Copy .bib");
});

test("entries with the same key stay apart", async () => {
  const twins = ["One", "Two"].map((title) => ({ cite_key: "same", title, year: 2020 }));
  const window = await open(shell(twins));
  const copied = withClipboard(window);
  const buttons = [...window.document.querySelectorAll("[data-ook-copy-bib]")];
  buttons.forEach((el) => el.click());
  await new Promise((resolve) => setTimeout(resolve, 5));
  assert.match(copied[0], /@article\{same,\n  title = \{\{One\}\}/);
  assert.match(copied[1], /@article\{sameb,\n  title = \{\{Two\}\}/);
});

test("choosing an entry keeps the focus on its checkbox", async () => {
  const window = await open(shell(ENTRIES));
  const box = window.document.querySelector("[data-ook-select]");
  box.focus();
  box.checked = true;
  box.dispatchEvent(new window.Event("change", { bubbles: true }));
  assert.equal(window.document.activeElement, box);
  assert.match(window.document.querySelector(".ook-status-text").textContent, /1 selected/);
});

test("a list that arrives after the page is started too", async () => {
  const window = await open("<main></main>");
  window.document.querySelector("main").innerHTML = shell(ENTRIES);
  await new Promise((resolve) => setTimeout(resolve, 5));
  assert.ok(window.document.querySelector(".ook-search"));
});
