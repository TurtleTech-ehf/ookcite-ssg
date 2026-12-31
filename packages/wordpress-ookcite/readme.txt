=== OokCite Bibliographies ===
Contributors: turtletech
Tags: bibliography, citations, bibtex, academic, publications
Requires at least: 6.2
Tested up to: 6.8
Requires PHP: 7.4
Stable tag: 0.3.1
License: GPLv2 or later
License URI: https://www.gnu.org/licenses/gpl-2.0.html

Add a searchable list of papers to your site. Readers can open public reading copies and export citations.

== Description ==

Put an [OokCite](https://ookcite.turtletech.us/) collection on a lab or faculty page. Choose **Read online** to find the papers that open in the [Reading Room](https://read.turtletech.us/). A paper with an open PDF has a separate download link.

The plugin includes the following controls.

* Use the **OokCite Collection** block or the `[ookcite_collection]` and `[ookcite_bib]` shortcodes.
* WordPress caches the collection in transients. The page includes the references and structured data for each scholarly article.
* Search by text, year, venue, type or tag. Copy a citation or export selected references.
* Name collections under **Settings -> OokCite**.

== Installation ==

1. Upload the `wordpress-ookcite` folder to `/wp-content/plugins/` or install the ZIP via **Plugins -> Add New**.
2. Activate **OokCite Bibliographies**.
3. Optionally configure named collection aliases under **Settings -> OokCite**.
4. Insert the **OokCite Collection** block or `[ookcite_collection token="SHARE_TOKEN"]` in any post or page.

== Changelog ==

Every release is described in https://github.com/TurtleTech-ehf/ookcite-ssg/blob/main/CHANGELOG.md.

= 0.2.0 =
* Initial public release with Gutenberg block, shortcodes, WP Transients cache, JSON-LD, and faceted UI.
