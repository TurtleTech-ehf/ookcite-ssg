# @ookcite/ssg

OokCite plugins for JavaScript static site generators: **Astro**, **Eleventy (11ty)**, **VitePress**, **Docusaurus**, and **Remark / MDX**.

- `remarkOokcite` (`@ookcite/ssg/remark`) — transforms ```` ```ookcite-collection ```` and ```` ```ookcite-bib ```` blocks at build time with caching.
- `eleventyPluginOokcite` (`@ookcite/ssg/eleventy`) — registers `{% ookciteCollection %}` and `{% ookciteBib %}` async shortcodes + copies assets to `/assets/ookcite/`.
- `markdownItOokcite` (`@ookcite/ssg/markdown-it`) — VitePress / markdown-it fence plugin.
- `OokCiteCollection.astro` (`@ookcite/ssg/astro/OokCiteCollection.astro`) — zero-JS Astro component with build-time prefetch and client-side faceted UI.
