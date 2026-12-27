#!/usr/bin/env bash
# Writes the version of a release into every package and page that names it.
# `cog bump` runs it in the root of the repository (pre_bump_hooks in cog.toml).
set -euo pipefail

if [ "$#" -ne 1 ]; then
  echo "Usage: $0 <version>" >&2
  exit 1
fi

version="${1#v}"
if ! [[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.-]+)?$ ]]; then
  echo "Error: not a version: $1" >&2
  exit 1
fi

python3 - "$version" <<'PY'
import re
import sys
from datetime import date
from pathlib import Path

version = sys.argv[1]
today = date.today().isoformat()

JSON = r'^(  "version": ")[^"]+(",)$'
CFF = r'^(version: ")[^"]+(")$'
RELEASED = r'^(date-released: ")[^"]+(")$'

# The value goes between the two groups of a pattern.
PLACES = [
    ("CITATION.cff", CFF, version),
    ("CITATION.cff", RELEASED, today),
    ("docs/source/conf.py", r'^(release = ")[^"]+(")$', version),
    ("packages/core/package.json", JSON, version),
    ("packages/core/package-lock.json", JSON, version),
    ("packages/core/package-lock.json", r'^(      "name": "@ookcite/core",\n      "version": ")[^"]+(",)$', version),
    ("packages/jekyll-ookcite/lib/jekyll/ookcite/version.rb", r'^(    VERSION = ")[^"]+(")$', version),
    ("packages/js-ssg/package.json", JSON, version),
    ("packages/js-ssg/src/client.mjs", r'("User-Agent": "@ookcite/ssg/)[^"]+(")', version),
    ("packages/mkdocs-ookcite/pyproject.toml", r'^(version = ")[^"]+(")$', version),
    ("packages/mkdocs-ookcite/src/mkdocs_ookcite/renderer.py", r'("User-Agent": "mkdocs-ookcite/)[^"]+(")', version),
    # Quarto puts this version into the address of the script, so readers get the new one.
    ("packages/quarto-ookcite/_extensions/ookcite/ookcite.lua", r'^(      version = ")[^"]+(",)$', version),
    ("packages/quarto-ookcite/_extensions/ookcite/_extension.yml", r"^(version: )\S+()$", version),
    ("packages/sphinx-ookcite/CITATION.cff", CFF, version),
    ("packages/sphinx-ookcite/CITATION.cff", RELEASED, today),
    # For copies without the history: a build from Git reads the tag.
    ("packages/sphinx-ookcite/pyproject.toml", r'^(fallback-version = ")[^"]+(")$', version),
    ("packages/sphinx-ookcite/src/sphinx_ookcite/__init__.py", r'^(    __version__ = ")[^"]+(")$', version),
    ("packages/wordpress-ookcite/blocks/collection/block.json", JSON, version),
    ("packages/wordpress-ookcite/blocks/collection/editor.asset.php", r"^(\t'version' +=> ')[^']+(',)$", version),
    ("packages/wordpress-ookcite/ookcite-wordpress.php", r"^( \* Version: )\S+()$", version),
    ("packages/wordpress-ookcite/ookcite-wordpress.php", r"^(define\( 'OOKCITE_WP_VERSION', ')[^']+(' \);)$", version),
    ("packages/wordpress-ookcite/readme.txt", r"^(Stable tag: )\S+()$", version),
]

for rel, pattern, value in PLACES:
    path = Path(rel)
    text, count = re.subn(pattern, rf"\g<1>{value}\g<2>", path.read_text(encoding="utf-8"), flags=re.MULTILINE)
    if count != 1:
        sys.exit(f"Error: {count} places in {rel} match {pattern}")
    path.write_text(text, encoding="utf-8")
print(f"Wrote version {version} into {len({rel for rel, _, _ in PLACES})} files")
PY
