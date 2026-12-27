Put an [OokCite](https://ookcite.turtletech.us/) collection on a publications page.
Visitors can find a paper by title, author, year, venue or tag, then copy a citation or download the references they selected.

## Read a paper

For a paper you have permission to share, [publish a reading copy](https://turtletech.us/reading-room/) from your Ridley group library.
Bring the public links into the shared collection in OokCite, then rebuild the site.
Open the page in a signed-out browser and choose **Read** beside the paper.
The [Reading Room](https://read.turtletech.us/) opens without a sign-in.

**Read online** filters the list to papers with a public reading copy.
The label identifies a preprint or an accepted manuscript.
**OA PDF** filters the list to open files.
A paper can have both links.
Neither filter changes the citation.

The generated list contains an ordinary link.
It makes no request to the Reading Room until someone follows it.
A withdrawn paper can leave a stale link in a built page.
Refresh the collection and rebuild the site to remove that link.

To add a collection to your site, install the plugin for your site generator from this repository.
Each package has instructions for installing from source. PyPI, npm and RubyGems have no published versions yet.

# Packages

| Package | Site generator | Language / Registry |
|----|----|----|
| `packages/core` | Shared browser script and theme styles | TypeScript and CSS (`@ookcite/core`) |
| `packages/sphinx-ookcite` | Sphinx (rST, Org-mode via `ox-rst`, MyST, Shibuya) | Python (`sphinx-ookcite`) |
| `packages/mkdocs-ookcite` | MkDocs & Material for MkDocs | Python (`mkdocs-ookcite`) |
| `packages/hugo-ookcite` | Hugo Module (shortcodes + `resources.GetRemote`) | Go / Hugo templates |
| `packages/jekyll-ookcite` | Jekyll (Liquid tags + generator + cache) | Ruby Gem (`jekyll-ookcite`) |
| `packages/js-ssg` | Astro, Eleventy (11ty), VitePress, Docusaurus, Remark | ESM JS (`@ookcite/ssg`) |
| `packages/quarto-ookcite` | Quarto (Lua shortcodes, HTML + LaTeX) | Lua extension |
| `packages/wordpress-ookcite` | WordPress (Gutenberg block + shortcodes + WP Transients) | PHP (GPL-2.0-or-later) |

# Features

- Select papers from a list or filter it by year, venue, article type, access or tag. Download the selection as BibTeX or Citation Style Language (CSL) JSON.
- Copy a single reference as BibTeX or in the style of the American Psychological Association (APA), the Institute of Electrical and Electronics Engineers (IEEE) or the Chicago Manual of Style.
- During the build each plugin fetches the public collection and `/export.bib`. Sphinx, MkDocs, Hugo and Jekyll also publish the `.bib` file. Sphinx adds a `.csl.json` file. If the build misses the collection, the browser requests it directly.
- The browser script has no runtime dependencies. Its colours follow the light and dark themes of Shibuya, Material for MkDocs, Hugo, Jekyll and Quarto.
- Sphinx, MkDocs and WordPress can include `ScholarlyArticle` metadata for search engines.
- The documentation lives in `docs/orgmode/*.org`. The build uses Emacs with the bundled `ox-rst` or pandoc to prepare the Sphinx pages.

# Development

``` bash
# Compile the browser script with Node 24 and copy the shared files
(cd packages/core && npm ci && npm run build)
python3 scripts/sync_assets.py

# Export the Org-mode docs and build Sphinx HTML (needs Emacs or pandoc)
pip install -r docs/requirements.txt
bash docs/build.sh
```

`CONTRIBUTING.md` says how to run the tests.

# License

[Software licence](LICENSE). Copyright 2026 Rohit Goswami, [TurtleTech ehf.](https://turtletech.us)
