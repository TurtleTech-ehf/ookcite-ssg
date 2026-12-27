# Quarto publication lists

Quarto fetches an [OokCite](https://ookcite.turtletech.us/) collection at build time. The web page lets visitors filter papers, open [reading copies](https://read.turtletech.us/) and inspect the `.bib` file. The PDF, Word, Typst and e-book editions include a link and a code block.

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
