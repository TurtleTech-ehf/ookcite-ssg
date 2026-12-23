#!/usr/bin/env bash
# Export docs/orgmode/*.org -> docs/source/*.rst
# Uses Emacs + vendored docs/vendor/ox-rst/ox-rst.el when Emacs is available,
# or falls back to pandoc. Set OOKCITE_DOC_EXPORTER=emacs|pandoc to force.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

ORG_DIR="docs/orgmode"
OUT_DIR="docs/source"
mkdir -p "$OUT_DIR"

exporter="${OOKCITE_DOC_EXPORTER:-auto}"
if [[ "$exporter" == "auto" ]]; then
  if command -v emacs >/dev/null 2>&1; then
    exporter=emacs
  elif command -v pandoc >/dev/null 2>&1; then
    exporter=pandoc
  else
    echo "error: need emacs or pandoc to export org -> rst" >&2
    exit 1
  fi
fi

echo "export_org_to_rst: using $exporter"
if [[ "$exporter" == "emacs" ]]; then
  emacs --batch -l docs/export.el
else
  shopt -s nullglob
  for org in "$ORG_DIR"/*.org; do
    base="$(basename "$org" .org)"
    # Only a standalone document keeps "#+title:".
    title=(-s)
    if grep -qi '^#+options:.*title:nil' "$org"; then title=(); fi
    pandoc -f org -t rst "${title[@]}" --wrap=preserve --columns=400 -o "$OUT_DIR/${base}.rst" "$org"
    # Pandoc omits a blank line immediately after raw rst export blocks in some versions.
    python3 - "$OUT_DIR/${base}.rst" <<'PY'
import re, sys
from pathlib import Path
p = Path(sys.argv[1])
txt = p.read_text(encoding="utf-8")
# Ensure blank line after field list or directive options before unindented paragraph/heading
txt = re.sub(r"(^:[A-Za-z0-9_-]+: .+)\n(?=\S)", r"\1\n\n", txt, flags=re.M)
txt = re.sub(r"(^   :[A-Za-z0-9_-]+: .+)\n(?=\S)", r"\1\n\n", txt, flags=re.M)
p.write_text(txt, encoding="utf-8")
PY
    echo "  wrote $OUT_DIR/${base}.rst"
  done
fi
