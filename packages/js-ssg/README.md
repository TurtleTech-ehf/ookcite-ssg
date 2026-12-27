# Publication lists on JavaScript sites

Use `@ookcite/ssg` to put a public [OokCite](https://ookcite.turtletech.us/) collection on a site built with Astro, Eleventy, VitePress, Docusaurus or Remark. A visitor can choose **Read online** to find the [public reading copies](https://read.turtletech.us/) in the collection.

## Install

Install the package from a clone of this repository.

```bash
git clone https://github.com/TurtleTech-ehf/ookcite-ssg
npm install ./ookcite-ssg/packages/js-ssg
```

Every page with a list needs the stylesheet and the script from `@ookcite/ssg/assets/`. The examples below load both.

## Blocks

In Markdown, a fenced block embeds a collection. `token` is a share token, a share link or a name from the `collections` option:

````markdown
```ookcite-collection
token: y5LhzzlOEYdo
group: year
```

```ookcite-bib
token: y5LhzzlOEYdo
collapsed: true
```
````

## Eleventy

```js
// eleventy.config.js
import eleventyPluginOokcite from "@ookcite/ssg/eleventy";

export default function (eleventyConfig) {
  eleventyConfig.addPlugin(eleventyPluginOokcite, {
    collections: { refs: "y5LhzzlOEYdo" },
  });
}
```

Set `"type": "module"` in `package.json`. The plugin copies the stylesheet and script to `/assets/ookcite/`. Load both in your layout.

```html
<link rel="stylesheet" href="/assets/ookcite/ookcite-ssg.css">
<script defer src="/assets/ookcite/ookcite-ssg.js"></script>
```

Eleventy uses shortcodes in place of the blocks:

```liquid
{% ookciteCollection "refs" %}
{% ookciteBib "refs" %}
```

## Astro

The component needs no configuration:

```astro
---
import OokCiteCollection from "@ookcite/ssg/astro/OokCiteCollection.astro";
import "@ookcite/ssg/assets/ookcite-ssg.css";
---
<OokCiteCollection token="y5LhzzlOEYdo" group="year" />
<script>
  import "@ookcite/ssg/assets/ookcite-ssg.js";
</script>
```

Add the Remark plugin to use blocks in Markdown or `.mdx` files. With Astro 7, run `npm install @astrojs/markdown-remark` too.

```js
// astro.config.mjs
import { remarkOokcite } from "@ookcite/ssg/remark";

export default {
  markdown: {
    remarkPlugins: [[remarkOokcite, { collections: { refs: "y5LhzzlOEYdo" } }]],
  },
};
```

## Docusaurus

```js
// docusaurus.config.js
import { remarkOokcite } from "@ookcite/ssg/remark";

export default {
  // …
  clientModules: ["@ookcite/ssg/assets/ookcite-ssg.css", "@ookcite/ssg/assets/ookcite-ssg.js"],
  presets: [
    ["classic", { docs: { remarkPlugins: [remarkOokcite] } }],
  ],
};
```

## VitePress

Load the collections in the configuration before `markdown-it` runs. Its renderer is synchronous.

```js
// .vitepress/config.mjs
import { fetchCollectionBundle } from "@ookcite/ssg";
import { markdownItOokcite } from "@ookcite/ssg/markdown-it";

const { token, payload, bib } = await fetchCollectionBundle("y5LhzzlOEYdo");

export default {
  markdown: {
    config: (md) => md.use(markdownItOokcite, { payloads: { [token]: payload }, bibs: { [token]: bib } }),
  },
};
```

```js
// .vitepress/theme/index.js
import DefaultTheme from "vitepress/theme";
import "@ookcite/ssg/assets/ookcite-ssg.css";

export default {
  extends: DefaultTheme,
  enhanceApp() {
    if (!import.meta.env.SSR) import("@ookcite/ssg/assets/ookcite-ssg.js");
  },
};
```

A collection that is not in `payloads` is loaded by the browser. With another Vue-based generator, set the option `vue: true`.

## Options

| Option | Default | Meaning |
|----|----|----|
| `collections` | `{}` | Names for share tokens |
| `cacheDir` | `.ookcite_cache` | Where answers are kept; `""` keeps none |
| `cacheTtl` | `3600` | Seconds until a copy is loaded again |
| `offline` | `false` | Use only the copies |
| `apiBase`, `appBase` | the public OokCite service | Addresses of another instance |
