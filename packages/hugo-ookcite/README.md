# hugo-ookcite

Hugo Module for [OokCite](https://ookcite.turtletech.us/) providing build-time `resources.GetRemote` prefetch & caching, static `.bib` export, SOTA faceted client-side filtering, and citation cards.

## Install

```toml
# hugo.toml
[module]
  [[module.imports]]
    path = "github.com/TurtleTech-ehf/ookcite-ssg/packages/hugo-ookcite"
```

Include assets once in your layout `<head>` or footer (lazy per page):

```html
{{ partial "ookcite/assets.html" . }}
```

## Shortcodes

```markdown
{{< ookcite-collection token="-ncrROvWhZuA" group="year" facets="true" >}}

{{< ookcite-bib token="-ncrROvWhZuA" collapsed="true" >}}

{{< ookcite-cite title="My Paper" authors="Rohit Goswami" year="2026" doi="10.1016/j.molliq.2026.129516" >}}
```
