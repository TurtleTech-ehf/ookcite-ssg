# Changelog

All notable changes to **ookcite-ssg** are documented in this file.
This project adheres to [Semantic Versioning](https://semver.org/) and Conventional Commits via Cocogitto.

- - -
## Release [v0.3.1](https://github.com/TurtleTech-ehf/ookcite-ssg/compare/v0.3.0..v0.3.1) - 2026-12-31

This release completes the citation metadata in `CITATION.cff`.
That file now records the author's `orcid`, the license (`MIT`) and a short description of the plugins.
Pushing a version tag publishes a GitHub release, which Zenodo archives.

- - -
## Release [v0.3.0](https://github.com/TurtleTech-ehf/ookcite-ssg/compare/v0.2.6..v0.3.0) - 2026-12-26

Visitors can open a public copy beside the citation on a publications page.
The link names the version of the manuscript.
A separate link offers the PDF when the collection includes a file for download.

All seven plugins check the link before they send it to the browser.
Each plugin accepts public Reading Room addresses and leaves personal invitations out of the list and its data.
The build compiles the browser script from TypeScript and checks that every plugin carries the same script.

- - -
## [v0.2.6](https://github.com/TurtleTech-ehf/ookcite-ssg/compare/v0.2.5..v0.2.6) - 2026-12-23
A Hugo site loads the script of the OokCite API only on pages with a collection in `mode="component"` or
`mode="iframe"`. Readers of the other pages no longer contact the API.

- A Hugo page with the element `<ookcite-collection>` but without the shortcode needs `ookcite_web_component = true`
  in its front matter, beside `ookcite_assets = true`.
- Every package names the version of the release. Before, they said 0.1.0 or 0.2.0 whatever the release was.

#### Bug Fixes
- (**hugo**) load the script of the API only where it is needed - ([137baee](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/137baee231f520bf15cb339ee4fa8464674fcafd)) - [@HaoZeke](https://github.com/HaoZeke)
- give every package the version of the release - ([71ebcf6](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/71ebcf6f47652d9291af63908bb16d6dcfe7652a)) - [@HaoZeke](https://github.com/HaoZeke)
#### CI & Automation
- audit history for files at or above 1M - ([e15c71f](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/e15c71fe818f68bff06057e9ccd15cce406aeda9)) - [@HaoZeke](https://github.com/HaoZeke)

- - -
## [v0.2.5](https://github.com/TurtleTech-ehf/ookcite-ssg/compare/v0.2.4..v0.2.5) - 2026-12-23
#### Bug Fixes
- (**core**) start lists on pages that arrive later, and keep copies apart - ([032c373](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/032c3730f20b7325cc094b4ae3e38f878aadd1c5)) - [@HaoZeke](https://github.com/HaoZeke)
- (**hugo**) report collections that cannot be loaded, and name the version needed - ([0e37c44](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/0e37c44a7c6b55944860cfe560a9abc21abfa189)) - [@HaoZeke](https://github.com/HaoZeke)
- (**jekyll**) make the BibTeX download work and survive a broken answer - ([abd4e00](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/abd4e00636b0c09081bc70eb6be70c0ee5c46a12)) - [@HaoZeke](https://github.com/HaoZeke)
- (**js-ssg**) work in MDX, Docusaurus, VitePress and Astro as documented - ([9eae7fc](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/9eae7fc93c2e8ccf57bd42d82222067ec231c2b6)) - [@HaoZeke](https://github.com/HaoZeke)
- (**mkdocs**) accept the documented configuration and show examples as text - ([a894504](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/a8945044fa39e8bd721634b15e3e4336eabac30b)) - [@HaoZeke](https://github.com/HaoZeke)
- (**security**) keep TeX in record text from becoming commands - ([29c08e8](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/29c08e86db9da4c0ab2b50ee199eb34326cd7b03)) - [@HaoZeke](https://github.com/HaoZeke)
- (**security**) keep record text inside the element, attribute or URL it is put in - ([799b9fe](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/799b9fea12ea3247108dcd984078b6c8aa8432db)) - [@HaoZeke](https://github.com/HaoZeke)
- (**sphinx**) write manual pages and Texinfo, and describe what the page shows - ([b4fa461](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/b4fa4617a18d321503958bae278584aa527522f3)) - [@HaoZeke](https://github.com/HaoZeke)
- (**sphinx**) read real CITATION.cff files, and let a failed sync fail - ([d11538b](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/d11538be7f45841f21f8c056e729efbbd51d5be5)) - [@HaoZeke](https://github.com/HaoZeke)
- (**sphinx**) link citations to a list that has them, and notice changes - ([fca60ab](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/fca60abcd49a23eea1a4c2ed917865603c59cc77)) - [@HaoZeke](https://github.com/HaoZeke)
- (**wordpress**) load the new script after an update - ([63563e6](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/63563e6afa6c2bc0d88dee0bbdad5e78c73ff55e)) - [@HaoZeke](https://github.com/HaoZeke)
- (**wordpress**) bring the search and filter list to WordPress pages - ([0b8281e](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/0b8281e4a0eaf14a5cfd1c7873176ed1b32e8b3a)) - [@HaoZeke](https://github.com/HaoZeke)
- keep control characters of an export out of HTML pages - ([4ee851f](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/4ee851fa402e7dfb611d6e4597434e86ef0b0fca)) - [@HaoZeke](https://github.com/HaoZeke)
- build PDFs and EPUBs from real collections - ([26090de](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/26090dec19b11a9f99ec3700550233329f10dc7b)) - [@HaoZeke](https://github.com/HaoZeke)
- show the name of a collection that the browser loads - ([db05619](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/db056199372f06826d1588ee644f9e85bc67b2e5)) - [@HaoZeke](https://github.com/HaoZeke)
- keep an empty selection empty - ([6a67146](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/6a6714693ebfb613d10c7b74879ff7e6bd26db4e)) - [@HaoZeke](https://github.com/HaoZeke)
- show titles, authors and dates of real collections in every generator - ([ec9c807](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/ec9c8073517f5fdcc543d2e4314bb612e1c8d32d)) - [@HaoZeke](https://github.com/HaoZeke)
#### Documentation
- make every README example work for a new user - ([e0b0cc3](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/e0b0cc3286c6a9f5e6a15020c2f013d7fb3a34b7)) - [@HaoZeke](https://github.com/HaoZeke)
- make the documented docs build work - ([f5bd3aa](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/f5bd3aa69abeb70ef947e49624803ef8c4366d75)) - [@HaoZeke](https://github.com/HaoZeke)
#### CI & Automation
- (**commit-lint**) run the commit check in this repository - ([52c161c](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/52c161cef48829f0554c3e151ddb8f7305d80b27)) - [@HaoZeke](https://github.com/HaoZeke)
- test every generator on each change - ([fdddb9b](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/fdddb9b0ca717800f8d8f5d9ac0f2f0c28e9fa47)) - [@HaoZeke](https://github.com/HaoZeke)

- - -
## [v0.2.4](https://github.com/TurtleTech-ehf/ookcite-ssg/compare/f75d4854a58e6587c7c3dd81b6cf017dc1cdbb74..v0.2.4) - 2026-12-20
#### Bug Fixes
- (**sphinx**) stop spaced verbatim terminators from closing the block - ([88b211a](https://github.com/TurtleTech-ehf/ookcite-ssg/commit/88b211a07c729bafb61823420d1c9fdfd00b76e2)) - [@HaoZeke](https://github.com/HaoZeke)

- - -


## [Unreleased]

## [0.2.1] - 2026-12-17

### Documentation

- Add context7.json, llms.txt, and CITATION.cff for citation and tool discovery

### Chores

- Adopt TurtleTech developer standards (`ttech-dev-standards`)
