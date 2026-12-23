# mkdocs-ookcite

MkDocs and Material for MkDocs plugin for [OokCite](https://ookcite.turtletech.us/) shared collections, canonical `.bib` embeds, and citation cards.

## Install

The package is not on PyPI yet. Install it from this repository:

```bash
pip install "mkdocs-ookcite @ git+https://github.com/TurtleTech-ehf/ookcite-ssg#subdirectory=packages/mkdocs-ookcite"
```

## Configuration (`mkdocs.yml`)

```yaml
plugins:
  - search
  - ookcite:
      collections:
        refs: y5LhzzlOEYdo
      prerender: true
      emit_jsonld: true
```

## Markdown Usage

````markdown
```ookcite-collection
token: refs
group: year
facets: true
```

```ookcite-bib
token: refs
collapsed: true
```

```ookcite-cite
title: My Scientific Package
authors: Rohit Goswami
year: 2026
doi: 10.5281/zenodo.123456
```
````

To show such a block as text, put it inside a longer fence, as this page does.
