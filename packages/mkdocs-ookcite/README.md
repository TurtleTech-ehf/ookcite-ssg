# Publication lists in MkDocs

Add a public [OokCite](https://ookcite.turtletech.us/) collection, a `.bib` file or a citation card to MkDocs or Material for MkDocs. The **Read** link opens a [reading copy](https://read.turtletech.us/) when the author has made one public.

## Install

Install the package from this repository.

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

## Add a collection in Markdown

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
