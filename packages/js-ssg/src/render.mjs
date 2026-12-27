import "../assets/ookcite-ssg.js";
import { DEFAULT_API_BASE, DEFAULT_APP_BASE } from "./client.mjs";

export function esc(val) {
  return String(val ?? "")
    // Exports separate the parts of some fields with control characters.
    .replace(/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/g, " ")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;")
    // The result may go through Markdown, where a blank line ends an HTML block.
    .replace(/\r/g, "&#13;")
    .replace(/\n/g, "&#10;")
    // Vue runs what is between double braces, also in the pages of VitePress.
    .replace(/\{\{/g, "&#123;&#123;");
}

// Without a "<" the text can neither end the script element nor, with
// "<!--<script>", hide the rest of the page in it.
function scriptJson(data) {
  return JSON.stringify(data).replace(
    /[<>&\u2028\u2029]/g,
    (char) => `\\u${char.charCodeAt(0).toString(16).padStart(4, "0")}`
  );
}

export function normalizeEntries(payload) {
  return globalThis.OokCiteSSG.normalizeEntries(payload);
}

export function renderCollectionHtml({
  token,
  payload,
  opts = {},
  apiBase = DEFAULT_API_BASE,
  appBase = DEFAULT_APP_BASE,
  bibHref = "",
}) {
  let entries = normalizeEntries(payload);
  const limit = Number(opts.limit || 0) || 0;
  if (limit > 0) entries = entries.slice(0, limit);

  const title = opts.title || payload?.name || `OokCite Collection (${token})`;
  const desc = payload?.description || "";
  const group = opts.group || "year";
  const facets = String(opts.facets ?? "true") !== "false";
  const search = String(opts.search ?? "true") !== "false";
  const sharedUrl = esc(`${appBase.replace(/\/$/, "")}/shared/${token}`);
  const exportUrl = bibHref || `${apiBase.replace(/\/$/, "")}/api/v1/shared/${token}/export.bib`;

  const body = entries.length
    ? `<ul class="ook-list">${entries
        .map(
          (e) =>
            `<li class="ook-entry"><div class="ook-entry-main"><span class="ook-entry-title">${esc(
              e.title
            )}</span>${
              e.authors.length
                ? `<div class="ook-authors">${esc(e.authors.slice(0, 6).join(", "))}</div>`
                : ""
            }${globalThis.OokCiteSSG.readingLink(e)}</div></li>`
        )
        .join("")}</ul>`
    : payload
      ? `<div class="ook-empty">No references.</div>`
      : `<div class="ook-empty">Loading references from <a href="${sharedUrl}" target="_blank" rel="noopener">OokCite</a>&hellip;</div>`;

  const jsonTag = payload
    ? `<script type="application/json" data-ook-data="1">${scriptJson(entries)}</script>`
    : "";

  return `<div class="ookcite-widget ookcite-widget--rich">
  <div class="ookcite-shell" data-ook-token="${esc(token)}" data-ook-name="${esc(title)}" data-ook-custom-title="${esc(opts.title)}" data-ook-api="${esc(apiBase.replace(/\/$/, ""))}" data-ook-app="${esc(appBase.replace(/\/$/, ""))}" data-ook-group="${esc(group)}" data-ook-search="${search}" data-ook-facets="${facets}" data-ook-limit="${limit}">
    <div class="ook-header">
      <div class="ook-heading-wrap">
        <span class="ook-title">${esc(title)}</span>${entries.length ? `<span class="ook-count">${entries.length}</span>` : ""}${desc ? `<p class="ook-desc">${esc(desc)}</p>` : ""}
      </div>
      <div class="ook-actions">
        <a class="ook-btn" href="${esc(exportUrl)}" download="${esc(token)}.bib">Export .bib</a>
        <a class="ook-btn ook-btn--primary" href="${sharedUrl}" target="_blank" rel="noopener noreferrer">Open in OokCite &rarr;</a>
      </div>
    </div>
    <div class="ook-controls"></div>
    <div class="ook-body">${body}</div>${jsonTag}
    <div class="ook-footer"><span>Filter or select entries to export .bib / CSL-JSON</span><span>Powered by <a href="${esc(appBase.replace(/\/$/, ""))}/" target="_blank" rel="noopener">OokCite</a></span></div>
  </div>
</div>`;
}

export function renderBibHtml({
  token,
  bib,
  opts = {},
  apiBase = DEFAULT_API_BASE,
  appBase = DEFAULT_APP_BASE,
  bibHref = "",
}) {
  const title = opts.title || `BibTeX (${token})`;
  const openAttr = String(opts.collapsed || "false") === "true" ? "" : " open";
  const sharedUrl = esc(`${appBase.replace(/\/$/, "")}/shared/${token}`);
  const exportUrl = bibHref || `${apiBase.replace(/\/$/, "")}/api/v1/shared/${token}/export.bib`;
  const text = bib || `% ${exportUrl}\n`;
  return `<div class="ookcite-bib-block">
  <div class="ook-bib-head">
    <span class="ook-title">${esc(title)}</span>
    <div class="ook-actions">
      <button type="button" class="ook-btn" data-ook-copy-text="${esc(text)}">Copy .bib</button>
      <a class="ook-btn" href="${esc(exportUrl)}" download="${esc(token)}.bib">Download .bib</a>
      <a class="ook-btn ook-btn--primary" href="${sharedUrl}" target="_blank" rel="noopener noreferrer">Open in OokCite &rarr;</a>
    </div>
  </div>
  <details class="ook-bib-details"${openAttr}><summary>BibTeX source (${esc(token)}.bib)</summary><pre class="ook-bib-pre"><code>${esc(text)}</code></pre></details>
</div>`;
}
