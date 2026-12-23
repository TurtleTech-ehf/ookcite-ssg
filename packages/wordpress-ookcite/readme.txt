=== OokCite Bibliographies ===
Contributors: turtletech
Tags: bibliography, citations, bibtex, academic, publications
Requires at least: 6.2
Tested up to: 6.8
Requires PHP: 7.4
Stable tag: 0.2.6
License: GPLv2 or later
License URI: https://www.gnu.org/licenses/gpl-2.0.html

Embed live, searchable, faceted academic bibliographies and BibTeX exports from OokCite shared collections.

== Description ==

OokCite Bibliographies lets university labs, faculty sites, and research groups embed live publication lists from public [OokCite](https://ookcite.turtletech.us/) collections without raw `<script>` or `<iframe>` tags.

Features:

* Gutenberg **OokCite Collection** block + `[ookcite_collection]` and `[ookcite_bib]` shortcodes.
* Server-side caching via WordPress Transients (`wp_remote_get`) so pages render fast, crawlable HTML and Schema.org `ScholarlyArticle` JSON-LD even on restricted university WordPress multisite installs.
* Zero-dependency faceted browser UI: full-text search, year pills, venue/type/tag filters, OA PDF toggle, subset `.bib` / CSL-JSON export, and Copy BibTeX / APA / IEEE / Chicago.
* Named collection aliases under **Settings -> OokCite**.

== Installation ==

1. Upload the `wordpress-ookcite` folder to `/wp-content/plugins/` or install the ZIP via **Plugins -> Add New**.
2. Activate **OokCite Bibliographies**.
3. Optionally configure named collection aliases under **Settings -> OokCite**.
4. Insert the **OokCite Collection** block or `[ookcite_collection token="SHARE_TOKEN"]` in any post or page.

== Changelog ==

Every release is described in https://github.com/TurtleTech-ehf/ookcite-ssg/blob/main/CHANGELOG.md.

= 0.2.0 =
* Initial public release with Gutenberg block, shortcodes, WP Transients cache, JSON-LD, and faceted UI.
