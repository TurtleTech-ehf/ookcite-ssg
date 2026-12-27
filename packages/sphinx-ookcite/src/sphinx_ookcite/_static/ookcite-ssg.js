"use strict";
// The shared bibliography script. All seven site plugins serve the same compiled file.
(function (root) {
    "use strict";
    function isRecord(value) {
        return value !== null && typeof value === "object" && !Array.isArray(value);
    }
    function isName(value) {
        return isRecord(value) && ["given", "family", "literal"].every(key => value[key] === undefined || typeof value[key] === "string");
    }
    function escHtml(str) {
        return String(str == null ? "" : str)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }
    // Older DOIs contain characters such as "<", "#" and "?".
    function doiUrl(value) {
        const doi = String(value || "").trim().replace(/^https?:\/\/(?:dx\.)?doi\.org\//i, "");
        if (!doi)
            return "";
        try {
            return safeHttpUrl("https://doi.org/" + encodeURI(doi)
                .replace(/%25([0-9A-F]{2})/gi, "%$1").replace(/#/g, "%23").replace(/\?/g, "%3F"));
        }
        catch (_err) {
            return "";
        }
    }
    function text(value) {
        return value == null || typeof value === "object" || typeof value === "boolean" ? "" : String(value).trim();
    }
    // A name written as "Given Family" or "Family, Given".
    function splitName(name) {
        const comma = name.indexOf(",");
        if (comma !== -1) {
            const family = name.slice(0, comma).trim();
            const given = name.slice(comma + 1).trim();
            return family && given ? { family: family, given: given } : { literal: name };
        }
        const words = name.split(/\s+/);
        return words.length > 1 ? { family: words.pop(), given: words.join(" ") } : { literal: name };
    }
    function readAuthor(raw) {
        if (isRecord(raw)) {
            const family = text(raw.family || raw.last);
            const given = text(raw.given || raw.first);
            if (family && given)
                return { name: given + " " + family, parts: { family: family, given: given } };
            const whole = family || given || text(raw.literal);
            if (whole)
                return { name: whole, parts: { literal: whole } };
            raw = raw.name || raw.full_name;
        }
        const name = text(raw);
        return name ? { name: name, parts: splitName(name) } : null;
    }
    function readYear(value) {
        if (isRecord(value)) {
            const parts = value["date-parts"];
            return readYear(Array.isArray(parts) && Array.isArray(parts[0]) && parts[0].length ? parts[0][0] : text(value.year));
        }
        const match = text(value).match(/(?:^|\D)([12]\d{3})(?!\d)/);
        return match ? Number(match[1]) : null;
    }
    function isEmpty(value) {
        return value == null || value === "" || (typeof value === "object" && !Object.keys(value).length);
    }
    // A reading copy is a separate offer on the collection entry. A bibliographic
    // URL, an author file and the words of a citation never create an offer.
    const readingLabels = {
        submittedVersion: "Read (preprint)",
        acceptedVersion: "Read (accepted manuscript)",
        publishedVersion: "Read",
    };
    function readingCopy(value) {
        if (!isRecord(value))
            return;
        const { url, version } = value;
        if (typeof url !== "string" || !/^https:\/\/read\.turtletech\.us\/read\/[0-9a-f]{16}$/.test(url))
            return;
        if (version !== "submittedVersion" && version !== "acceptedVersion" && version !== "publishedVersion")
            return;
        return { url, version };
    }
    function readingLink(entry) {
        const copy = readingCopy(entry.reading_copy);
        if (!copy)
            return "";
        const label = readingLabels[copy.version];
        const description = escHtml(label + " - " + (entry.title || "Untitled")).replace(/\{\{/g, "&#123;&#123;")
            .replace(/\r/g, "&#13;").replace(/\n/g, "&#10;");
        return '<a class="ook-badge ook-read" href="' + copy.url + '" rel="noreferrer noopener" ' +
            'aria-label="' + description + '">' + label + '</a>';
    }
    // A personal invitation sometimes gets pasted into the reference itself.
    function publicField(value) {
        const url = text(value);
        return url.includes("/read/") && /[?#&]for=/i.test(url) ? "" : url;
    }
    // The rules are those of packages/core/python/records.py; tests/shared holds
    // the records that every plugin has to read the same way.
    function normalizeEntry(item) {
        const meta = isRecord(item.metadata) ? item.metadata : {};
        function pick(...keys) {
            for (const source of [meta, item]) {
                for (const key of keys) {
                    if (!isEmpty(source[key]))
                        return source[key];
                }
            }
            return null;
        }
        const byline = pick("authors", "author");
        const list = typeof byline === "string" ? byline.split(/\s+and\s+|;/) : Array.isArray(byline) ? byline : [byline];
        const authors = list.map(readAuthor).filter(author => author !== null);
        // A record that went through here before keeps the names it was given.
        const names = !item.metadata && Array.isArray(item.names) && item.names.length === authors.length && item.names.every(isName)
            ? item.names
            : authors.map(author => author.parts);
        // The API writes types outside its own list as {"Other": "Misc"}.
        let type = pick("entry_type", "type");
        if (isRecord(type))
            type = Object.values(type)[0];
        let tags = isEmpty(item.tags) ? pick("tags", "keywords") || [] : item.tags;
        if (typeof tags === "string")
            tags = tags.split(",");
        const record = {
            cite_key: text(pick("cite_key", "citation_key", "key")),
            title: text(pick("title")) || "Untitled",
            authors: authors.map(function (author) { return author.name; }),
            names: names,
            year: readYear(pick("year")) || readYear(pick("published_year")) || readYear(pick("publication_year")) ||
                readYear(pick("date")) || readYear(pick("issued")),
            venue: text(pick("venue", "journal", "container_title", "container-title", "booktitle", "institution", "school", "publisher")),
            doi: text(pick("doi")).replace(/^(?:https?:\/\/(?:dx\.)?doi\.org\/|doi:\s*)/i, ""),
            url: publicField(pick("url")),
            oa_pdf_url: publicField(pick("oa_pdf_url", "pdf_url", "open_access_url")),
            abstract: text(pick("abstract", "abstract_text")),
            entry_type: text(type).toLowerCase() || "article",
            volume: text(pick("volume")),
            issue: text(pick("issue", "number")),
            pages: text(pick("pages")),
            tags: Array.isArray(tags) ? tags.map(text).filter(Boolean) : [],
        };
        const copy = readingCopy(item.reading_copy);
        if (copy)
            record.reading_copy = copy;
        // Links from a page bibliography back to the citations.
        const backlinks = (Array.isArray(item.backlinks) ? item.backlinks : []).filter(function (href) {
            return typeof href === "string" && /^[^:]*#ookcite-cite-/.test(href);
        });
        if (backlinks.length)
            record.backlinks = backlinks;
        return record;
    }
    function normalizeEntries(payload) {
        const raw = isRecord(payload) && (payload.entries || payload.items);
        return (Array.isArray(raw) ? raw : [])
            .filter(isRecord)
            .map(normalizeEntry);
    }
    function entryNames(entry) {
        if (Array.isArray(entry.names))
            return entry.names;
        return (entry.authors || []).map(readAuthor).filter(author => author !== null).map(function (author) {
            return author.parts;
        });
    }
    function makeCiteKey(entry) {
        if (entry.cite_key)
            return String(entry.cite_key).trim();
        const first = entryNames(entry)[0] || {};
        const surname = String(first.family || first.literal || "").replace(/[^A-Za-z0-9]/g, "").toLowerCase() || "ref";
        const year = entry.year ? String(entry.year) : "nd";
        const words = String(entry.title || "").match(/[A-Za-z0-9]+/g) || [];
        const stop = ["a", "an", "the", "on", "of", "in", "for", "and", "to", "with"];
        let word = "";
        for (const candidate of words) {
            const low = candidate.toLowerCase();
            if (stop.indexOf(low) === -1) {
                word = low;
                break;
            }
        }
        return surname + year + word;
    }
    // The rules for BibTeX are those of packages/core/python/records.py. BibTeX
    // that came with a record is never copied: it can carry "@preamble" and
    // commands that the visible reference does not show.
    const BIB_ALIASES = { thesis: "phdthesis", report: "techreport" };
    // Field that holds the venue, for each BibTeX entry type.
    const BIB_VENUES = {
        article: "journal",
        book: "publisher",
        booklet: "howpublished",
        conference: "booktitle",
        inbook: "booktitle",
        incollection: "booktitle",
        inproceedings: "booktitle",
        manual: "organization",
        mastersthesis: "school",
        misc: "howpublished",
        phdthesis: "school",
        proceedings: "publisher",
        software: "publisher",
        techreport: "institution",
        unpublished: "note",
    };
    function lookup(table, key) {
        return Object.prototype.hasOwnProperty.call(table, key) ? table[key] : undefined;
    }
    // Plain text that TeX prints and does not obey. Backslashes, braces and
    // percent signs could end the value or start a command, so they are dropped.
    // "^" has to go too: TeX reads "^^5c" as a backslash.
    function bibText(value) {
        return String(value == null ? "" : value)
            .replace(/[\r\n\u2028\u2029]+/g, " ")
            .replace(/[\\{}%\x00-\x08\x0b-\x1f\x7f]/g, "")
            .replace(/[&#$_]/g, "\\$&")
            .replace(/\^/g, "\\textasciicircum{}")
            .replace(/~/g, "\\textasciitilde{}")
            .trim();
    }
    // A URL or DOI that stays usable after TeX read it.
    function bibUrl(value) {
        return String(value == null ? "" : value)
            .replace(/[\\{}\s\x00-\x1f\x7f]/g, "")
            .replace(/%(?![0-9A-Fa-f]{2})/g, "")
            .replace(/\^/g, "%5E")
            .replace(/~/g, "%7E")
            .replace(/\$/g, "%24")
            .replace(/[&#_%]/g, "\\$&");
    }
    // Braces keep a name together that BibTeX would split.
    function bibName(parts) {
        const family = bibText(parts.family);
        const given = bibText(parts.given);
        if (family && given) {
            const name = family + ", " + given;
            return /\sand\s/i.test(name) ? "{" + name + "}" : name;
        }
        const whole = bibText(parts.literal) || family || given;
        return /[\s,]/.test(whole) ? "{" + whole + "}" : whole;
    }
    function bibKey(value) {
        return String(value || "").replace(/[^A-Za-z0-9_:-]/g, "") || "ref";
    }
    function bibType(value) {
        let etype = String(value || "").trim().toLowerCase();
        etype = lookup(BIB_ALIASES, etype) || etype;
        return lookup(BIB_VENUES, etype) ? etype : "misc";
    }
    function safeHttpUrl(value) {
        const s = publicField(value);
        if (!/^https?:\/\//i.test(s))
            return "";
        try {
            const u = new URL(s);
            if ((u.protocol !== "http:" && u.protocol !== "https:") || !u.hostname)
                return "";
            return u.username || u.password ? "" : publicField(u.href);
        }
        catch (_err) {
            return "";
        }
    }
    function entryToBibtex(entry) {
        const etype = bibType(entry.entry_type || entry.type || "article");
        const title = bibText(entry.title);
        const pages = String(entry.pages || "").replace(/([^\s\-\u2013])\s*[-\u2013]+\s*(?=[^\s\-\u2013])/g, "$1--");
        const fields = [
            ["title", title ? "{" + title + "}" : ""],
            ["author", entryNames(entry).map(bibName).filter(Boolean).join(" and ")],
            [BIB_VENUES[etype], bibText(entry.venue || entry.journal)],
            ["year", bibText(entry.year)],
            ["volume", bibText(entry.volume)],
            ["number", bibText(entry.issue || entry.number)],
            ["pages", bibText(pages)],
            ["doi", bibUrl(entry.doi)],
            ["url", bibUrl(publicField(entry.url))],
        ];
        const lines = fields.filter(function (field) { return field[1]; }).map(function (field) {
            return "  " + field[0] + " = {" + field[1] + "},";
        });
        return ["@" + etype + "{" + bibKey(makeCiteKey(entry)) + ","].concat(lines, "}").join("\n");
    }
    // Entry types of the API and of BibTeX, as CSL 1.0.2 names them.
    const CSL_TYPES = {
        article: "article-journal",
        book: "book",
        booklet: "pamphlet",
        conference: "paper-conference",
        inbook: "chapter",
        incollection: "chapter",
        inproceedings: "paper-conference",
        manual: "report",
        mastersthesis: "thesis",
        patent: "patent",
        phdthesis: "thesis",
        proceedings: "book",
        report: "report",
        software: "software",
        techreport: "report",
        thesis: "thesis",
        unpublished: "manuscript",
    };
    function entryToCsl(entry) {
        const csl = {
            id: makeCiteKey(entry),
            type: lookup(CSL_TYPES, String(entry.entry_type || "article").toLowerCase()) || "document",
            title: entry.title || "Untitled",
            author: entryNames(entry),
        };
        if (entry.year)
            csl.issued = { "date-parts": [[Number(entry.year)]] };
        if (entry.venue || entry.journal)
            csl["container-title"] = entry.venue || entry.journal;
        if (entry.volume)
            csl.volume = entry.volume;
        if (entry.issue)
            csl.issue = entry.issue;
        if (entry.pages)
            csl.page = entry.pages;
        if (entry.doi)
            csl.DOI = entry.doi;
        const url = publicField(entry.url);
        if (url)
            csl.URL = url;
        return csl;
    }
    // Citation styles that can be copied, with the names their buttons have.
    const STYLES = { apa: "APA", ieee: "IEEE", chicago: "Chicago" };
    function formatCitation(entry, style) {
        const authors = Array.isArray(entry.authors) ? entry.authors : [];
        const authorStr = authors.length > 6 ? authors.slice(0, 6).join(", ") + " et al." : authors.join(", ");
        const year = entry.year ? String(entry.year) : "n.d.";
        const title = entry.title || "Untitled";
        const venue = entry.venue || entry.journal || "";
        const doiPart = entry.doi ? " " + doiUrl(entry.doi) : "";
        if (style === "ieee") {
            return (authorStr ? authorStr + ', "' : '"') + title + '," ' + (venue ? venue + ", " : "") + year + "." + doiPart;
        }
        if (style === "chicago") {
            return (authorStr ? authorStr + ". " : "") + '"' + title + '." ' + (venue ? venue + " " : "") + "(" + year + ")." + doiPart;
        }
        // Default APA-like format
        return (authorStr ? authorStr + " " : "") + "(" + year + "). " + title + "." + (venue ? " " + venue + "." : "") + doiPart;
    }
    function filterAndSortEntries(entries, state) {
        const q = String(state.query || "").trim().toLowerCase();
        const year = state.year ? String(state.year) : "";
        const venue = state.venue ? String(state.venue) : "";
        const tag = state.tag ? String(state.tag) : "";
        const entryType = state.entryType ? String(state.entryType) : "";
        const oaOnly = Boolean(state.oaOnly);
        const sortBy = state.sort || "year-desc";
        const filtered = entries.filter(function (e) {
            if (year && String(e.year || "") !== year)
                return false;
            if (venue && String(e.venue || e.journal || "") !== venue)
                return false;
            if (entryType && String(e.entry_type || "article").toLowerCase() !== entryType)
                return false;
            if (oaOnly && !e.oa_pdf_url)
                return false;
            if (state.readingOnly && !readingCopy(e.reading_copy))
                return false;
            if (tag) {
                const tags = Array.isArray(e.tags) ? e.tags : [];
                if (tags.indexOf(tag) === -1)
                    return false;
            }
            if (q) {
                const hay = [
                    e.title,
                    Array.isArray(e.authors) ? e.authors.join(" ") : e.authors,
                    e.venue,
                    e.journal,
                    e.year,
                    e.doi,
                    e.abstract,
                    Array.isArray(e.tags) ? e.tags.join(" ") : "",
                ]
                    .join(" ")
                    .toLowerCase();
                if (hay.indexOf(q) === -1)
                    return false;
            }
            return true;
        });
        filtered.sort(function (a, b) {
            if (sortBy === "year-asc")
                return (Number(a.year) || 9999) - (Number(b.year) || 9999);
            if (sortBy === "author-asc") {
                const aa = (Array.isArray(a.authors) && a.authors[0]) || "";
                const ba = (Array.isArray(b.authors) && b.authors[0]) || "";
                return String(aa).localeCompare(String(ba));
            }
            if (sortBy === "title-asc")
                return String(a.title || "").localeCompare(String(b.title || ""));
            return (Number(b.year) || 0) - (Number(a.year) || 0);
        });
        return filtered;
    }
    function exportSubsetBibtex(entries) {
        return entries.map(entryToBibtex).join("\n\n") + (entries.length ? "\n" : "");
    }
    function exportSubsetCsl(entries) {
        return JSON.stringify(entries.map(entryToCsl), null, 2);
    }
    const api = {
        escHtml: escHtml,
        normalizeEntry: normalizeEntry,
        normalizeEntries: normalizeEntries,
        makeCiteKey: makeCiteKey,
        entryToBibtex: entryToBibtex,
        entryToCsl: entryToCsl,
        formatCitation: formatCitation,
        filterAndSortEntries: filterAndSortEntries,
        exportSubsetBibtex: exportSubsetBibtex,
        exportSubsetCsl: exportSubsetCsl,
        safeHttpUrl: safeHttpUrl,
        renderEntryCard,
        readingLink,
    };
    Object.assign(root, { OokCiteSSG: api });
    if (typeof document === "undefined") {
        return;
    }
    function copyToClipboard(text, btn, label) {
        if (!text)
            return;
        function flash() {
            // A second click may come while the first one is still confirmed.
            if (btn._ookLabel == null)
                btn._ookLabel = btn.textContent;
            clearTimeout(btn._ookTimer);
            btn.textContent = label || "Copied!";
            btn._ookTimer = setTimeout(function () {
                btn.textContent = btn._ookLabel ?? null;
                btn._ookLabel = null;
            }, 1500);
        }
        if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(text).then(flash, function () {
                fallbackCopy(text, flash);
            });
        }
        else {
            fallbackCopy(text, flash);
        }
    }
    function fallbackCopy(text, onDone) {
        const ta = document.createElement("textarea");
        ta.value = text;
        ta.setAttribute("readonly", "");
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        try {
            document.execCommand("copy");
            onDone();
        }
        catch (_err) {
            // Ignore restricted clipboard contexts.
        }
        document.body.removeChild(ta);
    }
    function downloadFile(filename, content, mime) {
        const blob = new Blob([content], { type: mime || "text/plain;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        setTimeout(function () {
            URL.revokeObjectURL(url);
        }, 1000);
    }
    function renderEntryCard(entry, opts) {
        const key = makeCiteKey(entry);
        const authors = Array.isArray(entry.authors) ? entry.authors : [];
        const authorStr = authors.length > 6 ? authors.slice(0, 6).join(", ") + " et al." : authors.join(", ");
        const venue = entry.venue || entry.journal || "";
        const doi = String(entry.doi || "").replace(/^https?:\/\/(?:dx\.)?doi\.org\//i, "");
        const doiHref = doiUrl(doi);
        const href = doiHref || safeHttpUrl(entry.url) || safeHttpUrl(entry.oa_pdf_url);
        const titleHtml = href
            ? '<a class="ook-entry-title" href="' + escHtml(href) + '" target="_blank" rel="noopener noreferrer">' + escHtml(entry.title || "Untitled") + "</a>"
            : '<span class="ook-entry-title">' + escHtml(entry.title || "Untitled") + "</span>";
        const meta = [];
        if (venue)
            meta.push('<span class="ook-venue">' + escHtml(venue) + "</span>");
        if (entry.year)
            meta.push('<span class="ook-year">' + escHtml(entry.year) + "</span>");
        if (Array.isArray(entry.tags) && entry.tags.length) {
            entry.tags.slice(0, 4).forEach(function (t) {
                meta.push('<span class="ook-tag">' + escHtml(t) + "</span>");
            });
        }
        const badges = [];
        const read = readingLink(entry);
        if (read)
            badges.push(read);
        if (doiHref) {
            badges.push('<a class="ook-badge" href="' + escHtml(doiHref) + '" target="_blank" rel="noopener noreferrer">DOI: ' + escHtml(doi) + '</a>');
            badges.push('<a class="ook-badge ook-badge--ook" href="' + escHtml(opts.appBase) + "/app?q=" + encodeURIComponent(doi) + '" target="_blank" rel="noopener noreferrer">OokCite</a>');
        }
        const oaHref = safeHttpUrl(entry.oa_pdf_url);
        if (oaHref) {
            badges.push('<a class="ook-badge ook-badge--oa" href="' + escHtml(oaHref) + '" target="_blank" rel="noopener noreferrer">OA PDF</a>');
        }
        if (opts.showBibtex) {
            badges.push('<button type="button" class="ook-badge" data-ook-copy-bib="' + escHtml(key) + '">Copy BibTeX</button>');
            Object.keys(STYLES).forEach(function (style) {
                badges.push('<button type="button" class="ook-badge" data-ook-copy-cite="' + escHtml(key) + '" data-ook-style="' + style + '">Copy ' +
                    STYLES[style] + "</button>");
            });
        }
        let abstractHtml = "";
        if (opts.showAbstract && entry.abstract) {
            abstractHtml = '<details class="ook-abstract"><summary>Abstract</summary><p>' + escHtml(entry.abstract) + "</p></details>";
        }
        let backlinksHtml = "";
        if (Array.isArray(entry.backlinks) && entry.backlinks.length) {
            backlinksHtml = '<span class="ook-backlinks">' + entry.backlinks.map(function (href, i) {
                return '<a href="' + escHtml(href) + '" title="Jump back to citation ' + (i + 1) + '">&#8617;</a>';
            }).join("") + "</span>";
        }
        const checked = opts.selectedKeys.has(key) ? " checked" : "";
        return ('<li class="ook-entry" id="ookcite-ref-' + escHtml(key) + '" data-ook-key="' + escHtml(key) + '">' +
            '<input type="checkbox" class="ook-select-cb" data-ook-select="' + escHtml(key) + '" aria-label="Select reference"' + checked + ">" +
            '<div class="ook-entry-main">' +
            titleHtml + backlinksHtml +
            (authorStr ? '<div class="ook-authors">' + escHtml(authorStr) + "</div>" : "") +
            (meta.length ? '<div class="ook-meta">' + meta.join(" &middot; ") + "</div>" : "") +
            (badges.length ? '<div class="ook-badges">' + badges.join("") + "</div>" : "") +
            abstractHtml +
            "</div></li>");
    }
    function mountRichWidget(shell, items, opts) {
        const entries = items.filter(isRecord).map(normalizeEntry);
        const entryMap = Object.create(null);
        entries.forEach(function (e) {
            // Buttons, checkboxes and BibTeX files find an entry by its key.
            const key = makeCiteKey(e);
            for (let i = 0; entryMap[e.cite_key || key]; i++) {
                e.cite_key = key + (i < 25 ? String.fromCharCode(98 + i) : "-" + (i + 2));
            }
            entryMap[makeCiteKey(e)] = e;
        });
        const state = {
            query: "",
            year: "",
            venue: "",
            tag: "",
            entryType: "",
            oaOnly: false,
            readingOnly: false,
            sort: "year-desc",
        };
        const selectedKeys = new Set();
        // Compute facet counts
        const yearCounts = Object.create(null);
        const venueCounts = Object.create(null);
        const tagCounts = Object.create(null);
        const typeCounts = Object.create(null);
        let oaCount = 0;
        let readingCount = 0;
        entries.forEach(function (e) {
            if (e.year)
                yearCounts[String(e.year)] = (yearCounts[String(e.year)] || 0) + 1;
            const v = e.venue || e.journal || "";
            if (v)
                venueCounts[v] = (venueCounts[v] || 0) + 1;
            const t = String(e.entry_type || "article").toLowerCase();
            typeCounts[t] = (typeCounts[t] || 0) + 1;
            if (e.oa_pdf_url)
                oaCount += 1;
            if (e.reading_copy)
                readingCount += 1;
            if (Array.isArray(e.tags)) {
                e.tags.forEach(function (tg) {
                    tagCounts[tg] = (tagCounts[tg] || 0) + 1;
                });
            }
        });
        const controlsEl = shell.querySelector(".ook-controls");
        const bodyEl = shell.querySelector(".ook-body");
        if (!controlsEl || !bodyEl)
            return;
        const years = Object.keys(yearCounts).sort(function (a, b) {
            return Number(b) - Number(a);
        });
        const venues = Object.keys(venueCounts).sort(function (a, b) {
            return (venueCounts[b] ?? 0) - (venueCounts[a] ?? 0) || a.localeCompare(b);
        });
        const tags = Object.keys(tagCounts).sort(function (a, b) {
            return (tagCounts[b] ?? 0) - (tagCounts[a] ?? 0) || a.localeCompare(b);
        });
        const types = Object.keys(typeCounts).sort();
        const showFacets = opts.showFacets !== false;
        let controlsHtml = "";
        if (opts.showSearch !== false || showFacets) {
            controlsHtml += '<div class="ook-search-row">';
            if (opts.showSearch !== false) {
                controlsHtml +=
                    '<input type="search" class="ook-search" placeholder="Search ' +
                        entries.length +
                        ' references (title, author, venue, DOI, tag)..." aria-label="Search references">';
            }
            if (showFacets && venues.length > 1) {
                controlsHtml +=
                    '<select class="ook-select" data-ook-facet="venue" aria-label="Filter by venue">' +
                        '<option value="">All venues (' + venues.length + ")</option>" +
                        venues
                            .map(function (v) {
                            return '<option value="' + escHtml(v) + '">' + escHtml(v) + " (" + venueCounts[v] + ")</option>";
                        })
                            .join("") +
                        "</select>";
            }
            if (showFacets && types.length > 1) {
                controlsHtml +=
                    '<select class="ook-select" data-ook-facet="type" aria-label="Filter by entry type">' +
                        '<option value="">All types</option>' +
                        types
                            .map(function (t) {
                            return '<option value="' + escHtml(t) + '">' + escHtml(t) + " (" + typeCounts[t] + ")</option>";
                        })
                            .join("") +
                        "</select>";
            }
            if (showFacets) {
                controlsHtml +=
                    '<select class="ook-select" data-ook-facet="sort" aria-label="Sort references">' +
                        '<option value="year-desc">Newest first</option>' +
                        '<option value="year-asc">Oldest first</option>' +
                        '<option value="author-asc">Author (A-Z)</option>' +
                        '<option value="title-asc">Title (A-Z)</option>' +
                        "</select>";
            }
            if (showFacets && readingCount > 0) {
                controlsHtml +=
                    '<label class="ook-toggle"><input type="checkbox" data-ook-facet="reading"> Read online (' + readingCount + ")</label>";
            }
            if (showFacets && oaCount > 0) {
                controlsHtml +=
                    '<label class="ook-toggle"><input type="checkbox" data-ook-facet="oa"> OA PDF (' + oaCount + ")</label>";
            }
            controlsHtml += "</div>";
        }
        if (showFacets && years.length > 1) {
            controlsHtml +=
                '<div class="ook-chips" data-ook-chip-group="year">' +
                    '<button type="button" class="ook-chip is-active" data-ook-year="">All <span class="ook-chip-count">' + entries.length + "</span></button>" +
                    years
                        .slice(0, 12)
                        .map(function (yr) {
                        return ('<button type="button" class="ook-chip" data-ook-year="' + escHtml(yr) + '">' +
                            escHtml(yr) + ' <span class="ook-chip-count">' + yearCounts[yr] + "</span></button>");
                    })
                        .join("") +
                    "</div>";
        }
        if (showFacets && tags.length > 0) {
            controlsHtml +=
                '<div class="ook-chips" data-ook-chip-group="tag">' +
                    tags
                        .slice(0, 12)
                        .map(function (tg) {
                        return ('<button type="button" class="ook-chip" data-ook-tag="' + escHtml(tg) + '">#' +
                            escHtml(tg) + ' <span class="ook-chip-count">' + tagCounts[tg] + "</span></button>");
                    })
                        .join("") +
                    "</div>";
        }
        controlsHtml +=
            '<div class="ook-status-bar">' +
                '<span class="ook-status-text" aria-live="polite"></span>' +
                '<div class="ook-export-bar">' +
                '<button type="button" class="ook-btn" data-ook-export="bib">Download .bib</button>' +
                '<button type="button" class="ook-btn" data-ook-export="csl">Download CSL-JSON</button>' +
                '<button type="button" class="ook-btn" data-ook-export="copy-bib">Copy subset BibTeX</button>' +
                '<button type="button" class="ook-btn" data-ook-reset="1" style="display:none;">Reset filters</button>' +
                "</div></div>";
        controlsEl.innerHTML = controlsHtml;
        const statusText = controlsEl.querySelector(".ook-status-text");
        const resetBtn = controlsEl.querySelector("[data-ook-reset]");
        function activeExportSet(visible) {
            if (selectedKeys.size > 0) {
                return entries.filter(function (e) {
                    return selectedKeys.has(makeCiteKey(e));
                });
            }
            return visible;
        }
        function renderStatus(visible) {
            const isFiltered = Boolean(state.query || state.year || state.venue || state.tag || state.entryType || state.oaOnly || state.readingOnly);
            if (resetBtn)
                resetBtn.style.display = isFiltered || selectedKeys.size > 0 ? "" : "none";
            const target = activeExportSet(visible);
            if (statusText) {
                let msg = "Showing " + visible.length + " of " + entries.length;
                if (selectedKeys.size > 0)
                    msg += " \u00b7 " + selectedKeys.size + " selected for export";
                statusText.textContent = msg;
            }
            shell._ookVisible = target;
        }
        const renderList = () => {
            const visible = filterAndSortEntries(entries, state);
            renderStatus(visible);
            if (!visible.length) {
                bodyEl.innerHTML = '<div class="ook-empty">' +
                    (entries.length ? "No references match the current filters." : "No references.") + "</div>";
                return;
            }
            const renderOpts = {
                appBase: opts.appBase,
                showBibtex: opts.showBibtex !== false,
                showAbstract: opts.showAbstract !== false,
                selectedKeys: selectedKeys,
            };
            if (opts.group === "year" && (state.sort === "year-desc" || state.sort === "year-asc")) {
                const buckets = Object.create(null);
                const order = [];
                visible.forEach(function (e) {
                    const yr = e.year ? String(e.year) : "Other";
                    if (!buckets[yr]) {
                        buckets[yr] = [];
                        order.push(yr);
                    }
                    buckets[yr].push(e);
                });
                bodyEl.innerHTML = order
                    .map(function (yr) {
                    return ('<section class="ook-year-group"><h4 class="ook-year-heading">' + escHtml(yr) + "</h4>" +
                        '<ul class="ook-list">' +
                        (buckets[yr] ?? []).map(function (e) { return renderEntryCard(e, renderOpts); }).join("") +
                        "</ul></section>");
                })
                    .join("");
            }
            else {
                bodyEl.innerHTML =
                    '<ul class="ook-list">' +
                        visible.map(function (e) { return renderEntryCard(e, renderOpts); }).join("") +
                        "</ul>";
            }
        };
        const searchInput = controlsEl.querySelector(".ook-search");
        if (searchInput) {
            searchInput.addEventListener("input", function () {
                state.query = searchInput.value;
                renderList();
            });
        }
        controlsEl.addEventListener("change", function (ev) {
            const el = ev.target;
            if (!(el instanceof HTMLInputElement || el instanceof HTMLSelectElement))
                return;
            const facet = el.getAttribute("data-ook-facet");
            if (facet === "venue")
                state.venue = el.value;
            else if (facet === "type")
                state.entryType = el.value;
            else if (facet === "sort")
                state.sort = el.value;
            else if (facet === "reading" && el instanceof HTMLInputElement)
                state.readingOnly = el.checked;
            else if (facet === "oa" && el instanceof HTMLInputElement)
                state.oaOnly = el.checked;
            else
                return;
            renderList();
        });
        controlsEl.addEventListener("click", function (ev) {
            if (!(ev.target instanceof Element))
                return;
            const yearBtn = ev.target.closest("[data-ook-year]");
            if (yearBtn) {
                state.year = yearBtn.getAttribute("data-ook-year") || "";
                controlsEl.querySelectorAll("[data-ook-year]").forEach(function (b) {
                    b.classList.toggle("is-active", b === yearBtn);
                });
                renderList();
                return;
            }
            const tagBtn = ev.target.closest("[data-ook-tag]");
            if (tagBtn) {
                const clickedTag = tagBtn.getAttribute("data-ook-tag") || "";
                state.tag = state.tag === clickedTag ? "" : clickedTag;
                controlsEl.querySelectorAll("[data-ook-tag]").forEach(function (b) {
                    b.classList.toggle("is-active", b.getAttribute("data-ook-tag") === state.tag);
                });
                renderList();
                return;
            }
            const reset = ev.target.closest("[data-ook-reset]");
            if (reset) {
                state.query = "";
                state.year = "";
                state.venue = "";
                state.tag = "";
                state.entryType = "";
                state.oaOnly = false;
                state.readingOnly = false;
                selectedKeys.clear();
                if (searchInput)
                    searchInput.value = "";
                controlsEl.querySelectorAll("select[data-ook-facet]").forEach(function (s) {
                    if (s.getAttribute("data-ook-facet") !== "sort")
                        s.value = "";
                });
                controlsEl.querySelectorAll('input[type="checkbox"][data-ook-facet]').forEach(input => {
                    input.checked = false;
                });
                controlsEl.querySelectorAll("[data-ook-year]").forEach(function (b) {
                    b.classList.toggle("is-active", b.getAttribute("data-ook-year") === "");
                });
                controlsEl.querySelectorAll("[data-ook-tag]").forEach(function (b) {
                    b.classList.remove("is-active");
                });
                renderList();
                return;
            }
            const expBtn = ev.target.closest("[data-ook-export]");
            if (expBtn) {
                const mode = expBtn.getAttribute("data-ook-export");
                const subset = shell._ookVisible || entries;
                const baseName = (opts.name || opts.token || "ookcite").replace(/[^A-Za-z0-9_-]+/g, "-");
                if (mode === "bib") {
                    downloadFile(baseName + ".bib", exportSubsetBibtex(subset), "application/x-bibtex;charset=utf-8");
                }
                else if (mode === "csl") {
                    downloadFile(baseName + ".csl.json", exportSubsetCsl(subset), "application/json;charset=utf-8");
                }
                else if (mode === "copy-bib") {
                    copyToClipboard(exportSubsetBibtex(subset), expBtn, "Copied " + subset.length + "!");
                }
            }
        });
        bodyEl.addEventListener("change", function (ev) {
            if (!(ev.target instanceof Element))
                return;
            const cb = ev.target.closest("[data-ook-select]");
            if (!cb)
                return;
            const key = cb.getAttribute("data-ook-select");
            if (!key)
                return;
            if (cb.checked)
                selectedKeys.add(key);
            else
                selectedKeys.delete(key);
            // Drawing the list again would take the focus from the checkbox.
            renderStatus(filterAndSortEntries(entries, state));
        });
        bodyEl.addEventListener("click", function (ev) {
            if (!(ev.target instanceof Element))
                return;
            const bibBtn = ev.target.closest("[data-ook-copy-bib]");
            if (bibBtn) {
                const entry = entryMap[bibBtn.getAttribute("data-ook-copy-bib") ?? ""];
                if (entry)
                    copyToClipboard(entryToBibtex(entry), bibBtn, "Copied BibTeX!");
                return;
            }
            const citeBtn = ev.target.closest("[data-ook-copy-cite]");
            if (citeBtn) {
                const cited = entryMap[citeBtn.getAttribute("data-ook-copy-cite") ?? ""];
                const style = citeBtn.getAttribute("data-ook-style") ?? "apa";
                if (cited)
                    copyToClipboard(formatCitation(cited, style), citeBtn, "Copied " + STYLES[style] + "!");
            }
        });
        renderList();
    }
    function wireInlinePopovers() {
        let activePop = null;
        function closePop() {
            if (activePop && activePop.parentNode)
                activePop.parentNode.removeChild(activePop);
            activePop = null;
        }
        document.addEventListener("mouseover", function (ev) {
            if (!(ev.target instanceof Element))
                return;
            const link = ev.target.closest(".ook-inline[data-ook-title]");
            if (!link)
                return;
            closePop();
            const pop = document.createElement("div");
            pop.className = "ook-popover";
            const title = link.getAttribute("data-ook-title") || "";
            const authors = link.getAttribute("data-ook-authors") || "";
            const venue = link.getAttribute("data-ook-venue") || "";
            const year = link.getAttribute("data-ook-year") || "";
            pop.innerHTML =
                '<div class="ook-popover-title">' + escHtml(title) + "</div>" +
                    '<div class="ook-popover-meta">' + escHtml([authors, venue, year].filter(Boolean).join(" \u00b7 ")) + "</div>";
            document.body.appendChild(pop);
            const rect = link.getBoundingClientRect();
            let top = rect.bottom + 6;
            if (top + pop.offsetHeight > window.innerHeight - 10) {
                top = Math.max(8, rect.top - pop.offsetHeight - 6);
            }
            const left = Math.min(Math.max(8, rect.left), window.innerWidth - pop.offsetWidth - 8);
            pop.style.top = top + "px";
            pop.style.left = left + "px";
            activePop = pop;
        });
        document.addEventListener("mouseout", function (ev) {
            if (!(ev.target instanceof Element))
                return;
            if (ev.target.closest(".ook-inline[data-ook-title]"))
                closePop();
        });
        window.addEventListener("scroll", closePop, { passive: true });
    }
    function highlightHashRef() {
        const hash = window.location.hash;
        if (!hash || hash.indexOf("#ookcite-ref-") !== 0)
            return;
        const el = document.getElementById(hash.slice(1));
        if (!el)
            return;
        // The list was drawn after the browser had looked for the target.
        if (el.scrollIntoView)
            el.scrollIntoView({ block: "center" });
        el.classList.add("is-highlighted");
        setTimeout(function () {
            el.classList.remove("is-highlighted");
        }, 2400);
    }
    function bootShell(shell) {
        if (shell.getAttribute("data-ook-booted") === "1")
            return;
        const host = shell.closest("ookcite-collection");
        if (host && host.shadowRoot)
            return;
        shell.setAttribute("data-ook-booted", "1");
        const token = shell.getAttribute("data-ook-token") || "";
        const apiBase = (shell.getAttribute("data-ook-api") || "https://ookcite-api.turtletech.us").replace(/\/$/, "");
        const appBase = (shell.getAttribute("data-ook-app") || "https://ookcite.turtletech.us").replace(/\/$/, "");
        const proxyUrl = shell.getAttribute("data-ook-proxy") || "";
        const opts = {
            token: token,
            name: shell.getAttribute("data-ook-name") || token,
            appBase: appBase,
            group: shell.getAttribute("data-ook-group") || "year",
            showSearch: shell.getAttribute("data-ook-search") !== "false",
            showFacets: shell.getAttribute("data-ook-facets") !== "false",
            showBibtex: shell.getAttribute("data-ook-bibtex") !== "false",
            showAbstract: shell.getAttribute("data-ook-abstract") !== "false",
        };
        const jsonScript = shell.querySelector('script[type="application/json"][data-ook-data]');
        if (jsonScript) {
            try {
                const parsed = JSON.parse(jsonScript.textContent || "[]");
                if (Array.isArray(parsed)) {
                    mountRichWidget(shell, parsed, opts);
                    return;
                }
            }
            catch (_err) {
                // Fall through to live fetch.
            }
        }
        if (!token)
            return;
        const endpoint = proxyUrl
            ? proxyUrl + (proxyUrl.indexOf("?") === -1 ? "?" : "&") + "token=" + encodeURIComponent(token)
            : apiBase + "/api/v1/shared/" + encodeURIComponent(token);
        fetch(endpoint)
            .then(function (r) {
            if (!r.ok)
                throw new Error("HTTP " + r.status);
            return r.json();
        })
            .catch(function () {
            if (!proxyUrl)
                throw new Error("upstream failed");
            return fetch(apiBase + "/api/v1/shared/" + encodeURIComponent(token)).then(function (r) {
                if (!r.ok)
                    throw new Error("HTTP " + r.status);
                return r.json();
            });
        })
            .then(function (data) {
            if (!isRecord(data))
                return;
            const items = data.entries || data.items || [];
            if (!Array.isArray(items))
                return;
            const limit = parseInt(shell.getAttribute("data-ook-limit") || "0", 10) || 0;
            const subset = limit > 0 ? items.slice(0, limit) : items;
            const titleEl = shell.querySelector(".ook-title");
            if (titleEl && typeof data.name === "string" && data.name && !shell.getAttribute("data-ook-custom-title")) {
                titleEl.textContent = data.name;
            }
            const countEl = shell.querySelector(".ook-count");
            if (countEl)
                countEl.textContent = String(subset.length);
            if (typeof data.name === "string" && data.name)
                opts.name = data.name;
            mountRichWidget(shell, subset, opts);
        })
            .catch(function () {
            // Keep static prerendered fallback.
        });
    }
    function initAll() {
        // Global click handler for standalone copy buttons (cards, bib blocks)
        document.addEventListener("click", function (ev) {
            if (!(ev.target instanceof Element))
                return;
            const btn = ev.target.closest("[data-ook-copy-text]");
            if (btn) {
                ev.preventDefault();
                copyToClipboard(btn.getAttribute("data-ook-copy-text"), btn, "Copied!");
            }
        });
        wireInlinePopovers();
        window.addEventListener("hashchange", highlightHashRef);
        bootShells();
        highlightHashRef();
        // Sites that load the next page into this one (Material for MkDocs,
        // VitePress, Docusaurus) bring new lists without a new document.
        if (typeof MutationObserver === "function") {
            new MutationObserver(function (records) {
                const added = records.some(function (record) { return record.addedNodes.length > 0; });
                if (added && document.querySelector(".ookcite-shell:not([data-ook-booted])"))
                    bootShells();
            }).observe(document.body, { childList: true, subtree: true });
        }
    }
    function bootShells() {
        const shells = document.querySelectorAll(".ookcite-shell:not([data-ook-booted])");
        shells.forEach(function (shell) {
            if (shell.closest("ookcite-collection")) {
                if (shell._ookWaits)
                    return;
                shell._ookWaits = true;
                setTimeout(function () {
                    bootShell(shell);
                }, 700);
            }
            else {
                bootShell(shell);
            }
        });
    }
    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initAll);
    }
    else {
        initAll();
    }
})(typeof globalThis !== "undefined" ? globalThis : window);
