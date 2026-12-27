import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { JSDOM } from "jsdom";

const widget = readFileSync(new URL("../src/ookcite-ssg.js", import.meta.url), "utf8");
const collection = readFileSync(new URL("../../../tests/shared/collections/reading.json", import.meta.url), "utf8");
const address = "https://read.turtletech.us/read/1234567890abcdef";

async function page(entries: unknown[]) {
  const { window } = new JSDOM(`<div class="ookcite-shell" data-ook-token="fixture">
    <div class="ook-controls"></div><div class="ook-body"></div>
    <script type="application/json" data-ook-data="1">${JSON.stringify(entries).replaceAll("<", "\\u003c")}</script>
  </div>`, { runScripts: "outside-only", url: "https://example.org/" });
  const requests: unknown[] = [];
  window.fetch = async (input: unknown): Promise<never> => {
    requests.push(input);
    throw new Error("A built list needs no network");
  };
  await new Promise<void>(resolve => window.addEventListener("load", () => resolve(), { once: true }));
  window.eval(widget);
  return { window, document: window.document, requests };
}

test("a reading copy is independent of a PDF and turns into an ordinary link", async t => {
  const { document, window, requests } = await page(JSON.parse(collection).entries);
  t.after(() => window.close());
  const links = Array.from(document.querySelectorAll<HTMLAnchorElement>("a.ook-read"));
  assert.deepEqual(links.map(a => a.textContent), ["Read (preprint)", "Read (accepted manuscript)", "Read"]);
  assert.equal(links[2]?.href, address);
  for (const link of links) {
    assert(link.relList.contains("noreferrer"));
    assert(link.getAttribute("aria-label")?.includes(link.closest("li")?.querySelector(".ook-entry-title")?.textContent || "missing"));
  }
  const online = document.querySelector<HTMLInputElement>('[data-ook-facet="reading"]');
  const pdf = document.querySelector<HTMLInputElement>('[data-ook-facet="oa"]');
  const reset = document.querySelector<HTMLButtonElement>("[data-ook-reset]");
  assert(online && pdf && reset);
  assert.match(online.parentElement?.textContent ?? "", /Read online \(3\)/);
  assert.match(pdf.parentElement?.textContent ?? "", /OA PDF \(1\)/);
  online.click();
  assert.equal(document.querySelectorAll(".ook-entry").length, 3);
  pdf.click();
  assert.equal(document.querySelectorAll(".ook-entry").length, 0);
  online.click();
  assert.equal(document.querySelector(".ook-entry-title")?.textContent, "File to keep");
  reset.click();
  assert.equal(online.checked || pdf.checked, false);
  assert.equal(document.querySelectorAll(".ook-entry").length, 8);
  assert.deepEqual(requests, []);
});

test("only a complete public path with a known version offers reading", async t => {
  const bad = [
    address + "#for=private-fixture", address + "?", address + "#", address + "\n",
    address + "/file", address.slice(0, -1), address.toUpperCase(), address + "?source=example",
    address.replace("https:", "http:"), address.replace(".us", ".us.example.org"),
    address.replace(".us", ".us:8080"), address.replace("read.", "reader."),
    address.replace("//", "//person@"), null, 42, [address],
  ];
  const entries: unknown[] = bad.map(url => ({ title: "Example", reading_copy: { url, version: "publishedVersion" } }));
  for (const version of [null, "constructor", "published", ["acceptedVersion"]]) {
    entries.push({ title: "Example", reading_copy: { url: address, version } });
  }
  const { window, document, requests } = await page(entries);
  t.after(() => window.close());
  assert.equal(document.querySelectorAll(".ook-entry").length, entries.length);
  assert.equal(document.querySelector(".ook-read, [data-ook-facet=reading]"), null);
  assert.deepEqual(requests, []);
});
