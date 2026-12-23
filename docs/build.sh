#!/usr/bin/env bash
# Build the ookcite-ssg Sphinx/Shibuya docs: docs/orgmode/*.org -> rst -> html
# Needs: pip install -r docs/requirements.txt, and emacs or pandoc.
# Arguments go to sphinx-build.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "==> 1/3 sync shared core assets"
python3 scripts/sync_assets.py

echo "==> 2/3 export org -> rst"
bash docs/scripts/export_org_to_rst.sh
# Sphinx reads a CITATION.cff only from inside its source directory.
cp packages/sphinx-ookcite/CITATION.cff docs/source/CITATION.cff

echo "==> 3/3 sphinx-build (Shibuya) -> docs/_build/html"
python3 -m sphinx -b html -W --keep-going "$@" docs/source docs/_build/html
