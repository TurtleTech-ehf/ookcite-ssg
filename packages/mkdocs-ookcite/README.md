# mkdocs-ookcite

MkDocs and Material for MkDocs plugin for [OokCite](https://ookcite.turtletech.us/) shared collections, canonical `.bib` embeds, and citation cards.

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
