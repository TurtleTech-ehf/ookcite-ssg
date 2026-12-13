#!/usr/bin/env bash
# Build the ookcite-ssg Sphinx/Shibuya docs: docs/orgmode/*.org -> rst -> html
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "==> 1/3 sync shared core assets"
python3 scripts/sync_assets.py

echo "==> 2/3 export org -> rst"
bash docs/scripts/export_org_to_rst.sh

echo "==> 3/3 sphinx-build (Shibuya) -> docs/_build/html"
sphinx-build -b html -W docs/source docs/_build/html
