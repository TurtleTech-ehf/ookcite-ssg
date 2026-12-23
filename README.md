Static site generator plugins for [OokCite](https://ookcite.turtletech.us) — bringing live, searchable, faceted academic bibliographies, build-time `.bib` and CSL-JSON sync, `CITATION.cff` cards, inline citation popovers, and `sphinxcontrib-bibtex` bridging to every major SSG.

The packages are not on PyPI, npm or RubyGems yet. The README of each one says how to install it from this repository.

# Packages

| Package | Target SSG | Language / Registry |
|----|----|----|
| `packages/core` | Shared zero-dep browser engine + theme-aware CSS | JS/CSS (`@ookcite/core`) |
| `packages/sphinx-ookcite` | Sphinx (rST, Org-mode via `ox-rst`, MyST, Shibuya) | Python (`sphinx-ookcite`) |
| `packages/mkdocs-ookcite` | MkDocs & Material for MkDocs | Python (`mkdocs-ookcite`) |
| `packages/hugo-ookcite` | Hugo Module (shortcodes + `resources.GetRemote`) | Go / Hugo templates |
| `packages/jekyll-ookcite` | Jekyll (Liquid tags + generator + cache) | Ruby Gem (`jekyll-ookcite`) |
| `packages/js-ssg` | Astro, Eleventy (11ty), VitePress, Docusaurus, Remark | ESM JS (`@ookcite/ssg`) |
| `packages/quarto-ookcite` | Quarto (Lua shortcodes, HTML + LaTeX) | Lua extension |
| `packages/wordpress-ookcite` | WordPress (Gutenberg block + shortcodes + WP Transients) | PHP (GPL-2.0-or-later) |

# Features

- **Zero-dependency faceted browser UI** (`packages/core`): full-text search, clickable year pills with counts, venue dropdown, entry-type filter, tag chips, open-access PDF filter, sort controls, checkbox selection, and client-side **subset export** (`.bib` / CSL-JSON) plus **Copy BibTeX / APA / IEEE / Chicago**.
- **Build-time prefetch & static artifacts**: every plugin fetches public shared collections and `/export.bib` at build time and keeps a copy. Sphinx, MkDocs, Hugo and Jekyll publish the `.bib` file with the site, Sphinx also a `.csl.json` file. When a collection cannot be loaded, the browser loads it.
- **Theme-aware CSS**: automatically inherits light/dark tokens from Shibuya, Material for MkDocs, Hugo, Jekyll, and Quarto themes.
- **Schema.org JSON-LD**: optional `ScholarlyArticle` metadata for SEO in Sphinx, MkDocs and WordPress.
- **Org-mode-first documentation**: docs live in `docs/orgmode/*.org` and export via `docs/export.el` (vendored `ox-rst`) or `pandoc` into Sphinx.

# Development

``` bash
# Copy the shared files of packages/core into the plugins
python3 scripts/sync_assets.py

# Export the Org-mode docs and build Sphinx HTML (needs Emacs or pandoc)
pip install -r docs/requirements.txt
bash docs/build.sh
```

`CONTRIBUTING.md` says how to run the tests.

# License

MIT — Copyright (c) 2026 [TurtleTech ehf.](https://turtletech.us)
