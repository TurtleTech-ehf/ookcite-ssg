# sphinx-ookcite

SOTA Sphinx extension for [OokCite](https://ookcite.turtletech.us/):

- **Build-time `.bib` & JSON sync (`ookcite_collections`)**: fetches shared collections and their canonical `/export.bib` with disk caching and offline snapshot support (`sphinx-ookcite sync`).
- **`sphinxcontrib-bibtex` bridge**: automatically exports synced `.bib` files and feeds them into `bibtex_bibfiles` when `sphinxcontrib.bibtex` is enabled.
- **Rich faceted collection embeds (`.. ookcite-collection::`)**: full-text search, clickable year pills with counts, venue dropdown, tag chips, entry-type filter, OA PDF toggle, sort selector, and browser-side subset `.bib` / CSL-JSON export, plus optional `<ookcite-collection>` Web Component and `<iframe>` modes.
- **Embedded BibTeX viewer (`.. ookcite-bib::`)**: embeds the canonical exported `.bib` with copy and download buttons.
- **Native inline citations & page bibliographies (`:ookcite:` + `.. ookcite-bibliography::`)**: resolves cite keys against synced collections with hover popovers, anchor jump links, and `↩` backlinks.
- **`CITATION.cff` cards (`.. ookcite-cite::`)**: zero-dependency `CITATION.cff` parser with BibTeX copy, DOI, and JSON-LD SEO output.
- **Multi-builder support**: HTML, LaTeX/PDF, EPUB, and plain text.
