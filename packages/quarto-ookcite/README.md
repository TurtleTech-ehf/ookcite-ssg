# quarto-ookcite

Quarto extension for [OokCite](https://ookcite.turtletech.us/) providing build-time collection prefetch, SOTA faceted HTML filtering, canonical `.bib` viewers, and a link plus a code block in PDF, Word, Typst and EPUB.

## Install

```bash
quarto add TurtleTech-ehf/ookcite-ssg/packages/quarto-ookcite
```

## Shortcodes

```markdown
{{< ookcite-collection y5LhzzlOEYdo group=year facets=true >}}

{{< ookcite-bib y5LhzzlOEYdo >}}
```

`ookcite-collection` takes `title`, `group`, `search`, `facets` and `limit`; both take `api-base` and `app-base`.
