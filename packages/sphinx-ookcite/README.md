# Sphinx publication lists

A Sphinx project can cite a paper from a public [OokCite](https://ookcite.turtletech.us/) collection and print the bibliography below its text.

- Set `ookcite_collections` to fetch the records and `/export.bib` during a build. Use `sphinx-ookcite sync` to save a local copy for offline builds.
- Enable `sphinxcontrib.bibtex` to add these files to `bibtex_bibfiles`.
- Add `.. ookcite-collection::` for a searchable list. Visitors can filter by year, venue, tag or type, open a [public reading copy](https://read.turtletech.us/) and export selected records as BibTeX or `csl.json`. The directive also supports the web component and inline frames.
- Add `.. ookcite-bib::` to let visitors copy or download the full `.bib` file.
- Cite a key with `:ookcite:`. The citation and the entry in `.. ookcite-bibliography::` link to each other.
- Use `.. ookcite-cite::` with `CITATION.cff` to show a citation card with a digital object identifier (DOI), BibTeX and structured data.
- Sphinx can build web pages, a PDF with LaTeX, an e-book or plain text.

## Install

Install the package from this repository.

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

A citation points to its own page bibliography first, then to a page with `.. ookcite-bibliography::` and `:all:`. If neither exists, the citation links to the digital object identifier.
