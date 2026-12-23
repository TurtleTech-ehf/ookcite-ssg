# hugo-ookcite

Hugo Module for [OokCite](https://ookcite.turtletech.us/) providing build-time `resources.GetRemote` prefetch & caching, static `.bib` export, SOTA faceted client-side filtering, and citation cards.

## Install

The module needs Hugo 0.141 or later, and Go to download it. In a site that does not use modules yet, start with:

```bash
hugo mod init example.org/my-site
```

```toml
# hugo.toml
[module]
  [[module.imports]]
    path = "github.com/TurtleTech-ehf/ookcite-ssg/packages/hugo-ookcite"
```

Load the assets once in the `<head>` of your layout. Pages without a shortcode do not get them:

```html
{{ partial "ookcite/assets.html" . }}
```

The script of the OokCite API is added only on pages with a collection in `mode="component"` or `mode="iframe"`; the other pages show what the build has read. `ookcite_web_component = false` in the front matter leaves it out, `true` always adds it.

## Shortcodes

```markdown
{{< ookcite-collection token="-ncrROvWhZuA" group="year" facets="true" >}}

{{< ookcite-bib token="-ncrROvWhZuA" collapsed="true" >}}

{{< ookcite-cite title="My Paper" authors="Rohit Goswami" year="2026" doi="10.1016/j.molliq.2026.129516" >}}
```

When a collection cannot be loaded, the build prints a warning and the browser loads it. Hugo does not fetch from private addresses by default; for an instance of your own there, pass `api_base` and allow it under `security.http.urls`.
