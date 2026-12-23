"""CLI utility for refreshing deterministic offline OokCite snapshots (.json + .bib)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from .client import (
    DEFAULT_API_BASE,
    fetch_bibtex_text,
    fetch_payload,
    parse_shared_payload,
    validate_token,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sphinx-ookcite",
        description="Sync public OokCite shared collections into local JSON + BibTeX snapshots.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sync_p = sub.add_parser("sync", help="Fetch and save JSON, .bib, and .csl.json snapshots")
    sync_p.add_argument("tokens", nargs="+", help="Share tokens or shared URLs to snapshot")
    sync_p.add_argument(
        "-o",
        "--out-dir",
        type=Path,
        default=Path("_ookcite_snapshots"),
        help="Output snapshot directory (default: _ookcite_snapshots)",
    )
    sync_p.add_argument("--api-base", default=DEFAULT_API_BASE, help="OokCite API base URL")

    # Share tokens can start with "-", which argparse takes for an option.
    argv = [
        f"/shared/{arg}" if re.fullmatch(r"-(?![-ho])[A-Za-z0-9_-]{5,63}", arg) else arg
        for arg in (sys.argv[1:] if argv is None else argv)
    ]
    args = parser.parse_args(argv)
    failed = [raw for raw in args.tokens if not _sync(raw, args.api_base, args.out_dir)]
    return 1 if failed else 0


def _sync(raw: str, api_base: str, out_dir: Path) -> bool:
    """Write one snapshot. Without a complete answer the earlier one stays."""
    try:
        token = validate_token(raw)
        url = f"{api_base.rstrip('/')}/api/v1/shared/{token}"
        # Without a cache an API that is down is an error, not an old copy.
        payload = fetch_payload(url)
        collection = parse_shared_payload(
            token, payload, bibtex_export=fetch_bibtex_text(f"{url}/export.bib")
        )
    except (OSError, ValueError) as exc:
        print(f"{raw}: {exc}", file=sys.stderr)
        return False
    out_dir.mkdir(parents=True, exist_ok=True)
    snapshot = json.dumps(payload, ensure_ascii=False, indent=2)
    (out_dir / f"{token}.json").write_text(snapshot, encoding="utf-8")
    (out_dir / f"{token}.bib").write_text(collection.to_bibtex(), encoding="utf-8")
    (out_dir / f"{token}.csl.json").write_text(collection.to_csl_json(), encoding="utf-8")
    print(f"synced {token} ({collection.name}: {collection.count} entries) -> {out_dir}")
    return True


if __name__ == "__main__":
    raise SystemExit(main())
