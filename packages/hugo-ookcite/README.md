# Hugo publication lists

The [OokCite](https://ookcite.turtletech.us/) module fetches the collection with `resources.GetRemote` when Hugo builds your site. Hugo caches the records and writes a `.bib` file. Visitors can filter papers, copy a citation and [read a public copy](https://read.turtletech.us/) from the list.

## Install

Install Hugo 0.141 or later and Go. For your first module, initialise the site with this command.

```bash
hugo mod init example.org/my-site
```

```toml
# hugo.toml
[module]
  [[module.imports]]
    path = "github.com/TurtleTech-ehf/ookcite-ssg/packages/hugo-ookcite"
```

Put the asset partial in the `<head>` of your layout. It loads the script and stylesheet once on each page that uses a shortcode.

```html
{{ partial "ookcite/assets.html" . }}
```

The partial loads the remote script for `mode="component"` and `mode="iframe"`. Other pages use the collection that Hugo fetched. Set `ookcite_web_component` in the front matter to `true` to include the script on every page or `false` to omit it.

## Shortcodes

```markdown
{{< ookcite-collection token="-ncrROvWhZuA" group="year" facets="true" >}}

{{< ookcite-bib token="-ncrROvWhZuA" collapsed="true" >}}

{{< ookcite-cite title="My Paper" authors="Rohit Goswami" year="2026" doi="10.1016/j.molliq.2026.129516" >}}
```

A failed request during the build produces a warning. The browser then requests the collection. If you run OokCite at a private address, set `api_base` and add that address to `security.http.urls`.
