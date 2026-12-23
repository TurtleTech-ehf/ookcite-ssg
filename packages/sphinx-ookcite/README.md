# sphinx-ookcite

SOTA Sphinx extension for [OokCite](https://ookcite.turtletech.us/):

- **Build-time `.bib` & JSON sync (`ookcite_collections`)**: fetches shared collections and their canonical `/export.bib` with disk caching and offline snapshot support (`sphinx-ookcite sync`).
- **`sphinxcontrib-bibtex` bridge**: automatically exports synced `.bib` files and feeds them into `bibtex_bibfiles` when `sphinxcontrib.bibtex` is enabled.
- **Rich faceted collection embeds (`.. ookcite-collection::`)**: full-text search, clickable year pills with counts, venue dropdown, tag chips, entry-type filter, OA PDF toggle, sort selector, and browser-side subset `.bib` / CSL-JSON export, plus optional `<ookcite-collection>` Web Component and `<iframe>` modes.
- **Embedded BibTeX viewer (`.. ookcite-bib::`)**: embeds the canonical exported `.bib` with copy and download buttons.
- **Native inline citations & page bibliographies (`:ookcite:` + `.. ookcite-bibliography::`)**: resolves cite keys against synced collections with hover popovers, anchor jump links, and `↩` backlinks.
- **`CITATION.cff` cards (`.. ookcite-cite::`)**: zero-dependency `CITATION.cff` parser with BibTeX copy, DOI, and JSON-LD SEO output.
- **Multi-builder support**: HTML, LaTeX/PDF, EPUB, and plain text.

## Install

The package is not on PyPI yet. Install it from this repository:

```bash
pip install "sphinx-ookcite @ git+https://github.com/TurtleTech-ehf/ookcite-ssg#subdirectory=packages/sphinx-ookcite"
```

## Usage

```python
# conf.py
extensions = ["sphinx_ookcite"]

ookcite_collections = {
    "refs": "y5LhzzlOEYdo",
}
```

```rst
See :ookcite:`refs:heuleHyperloglogPractice2013` and :ookcite:`10.1145/2660267.2660348`.

.. ookcite-bibliography::

.. ookcite-collection:: refs
   :group: year

.. ookcite-bib:: refs
   :collapsed: true

.. ookcite-cite::
   :cff: CITATION.cff
   :collection: refs
```

`:cff:` names a file inside the source directory. To build without a network, save a snapshot and point `ookcite_snapshot_dir` at it:

```bash
sphinx-ookcite sync y5LhzzlOEYdo -o _ookcite_snapshots
```

A citation leads to the bibliography on its page, or to a page with `.. ookcite-bibliography::` and `:all:`, or else to the DOI.
