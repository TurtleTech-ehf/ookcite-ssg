import { DEFAULT_API_BASE, DEFAULT_APP_BASE } from "./client.mjs";

export function esc(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

export function normalizeEntries(payload) {
  const raw = payload?.entries || payload?.items || [];
  return raw
    .filter((it) => it && typeof it === "object")
    .map((it) => {
      const authors = Array.isArray(it.authors)
        ? it.authors
            .map((a) =>
              typeof a === "string"
                ? a
                : a?.name || [a?.given, a?.family].filter(Boolean).join(" ")
            )
            .filter(Boolean)
        : [];
      const doi = String(it.doi || "")
        .trim()
        .replace(/^https?:\/\/(?:dx\.)?doi\.org\//i, "");
      return {
        cite_key: it.cite_key || it.key || "",
        title: it.title || "Untitled",
        authors,
        year: it.year || it.published_year || null,
        venue: it.venue || it.journal || "",
        doi,
        url: it.url || "",
        oa_pdf_url: it.oa_pdf_url || it.pdf_url || "",
        abstract: it.abstract || "",
        bibtex: it.bibtex || "",
        entry_type: String(it.entry_type || "article").toLowerCase(),
        tags: Array.isArray(it.tags) ? it.tags.map(String) : [],
      };
    });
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
  const sharedUrl = `${appBase.replace(/\/$/, "")}/shared/${esc(token)}`;
  const exportUrl = bibHref || `${apiBase.replace(/\/$/, "")}/api/v1/shared/${esc(token)}/export.bib`;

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
            }</div></li>`
        )
        .join("")}</ul>`
    : `<div class="ook-empty">Loading references from <a href="${sharedUrl}" target="_blank" rel="noopener">OokCite</a>&hellip;</div>`;

  const jsonTag = entries.length
    ? `<script type="application/json" data-ook-data="1">${JSON.stringify(entries).replace(
        /<\//g,
        "<\\/"
      )}</script>`
    : "";

  return `<div class="ookcite-widget ookcite-widget--rich">
  <div class="ookcite-shell" data-ook-token="${esc(token)}" data-ook-name="${esc(title)}" data-ook-custom-title="${esc(title)}" data-ook-api="${esc(apiBase.replace(/\/$/, ""))}" data-ook-app="${esc(appBase.replace(/\/$/, ""))}" data-ook-group="${esc(group)}" data-ook-search="${search}" data-ook-facets="${facets}" data-ook-limit="${limit}">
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
    <div class="ook-body">${body}</div>
    ${jsonTag}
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
  const sharedUrl = `${appBase.replace(/\/$/, "")}/shared/${esc(token)}`;
  const exportUrl = bibHref || `${apiBase.replace(/\/$/, "")}/api/v1/shared/${esc(token)}/export.bib`;
  return `<div class="ookcite-bib-block">
  <div class="ook-bib-head">
    <span class="ook-title">${esc(title)}</span>
    <div class="ook-actions">
      <button type="button" class="ook-btn" data-ook-copy-text="${esc(bib)}">Copy .bib</button>
      <a class="ook-btn" href="${esc(exportUrl)}" download="${esc(token)}.bib">Download .bib</a>
      <a class="ook-btn ook-btn--primary" href="${sharedUrl}" target="_blank" rel="noopener noreferrer">Open in OokCite &rarr;</a>
    </div>
  </div>
  <details class="ook-bib-details"${openAttr}><summary>BibTeX source (${esc(token)}.bib)</summary><pre class="ook-bib-pre"><code>${esc(bib)}</code></pre></details>
</div>`;
}
