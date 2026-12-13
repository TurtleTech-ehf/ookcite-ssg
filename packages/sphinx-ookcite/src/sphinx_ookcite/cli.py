"""CLI utility for refreshing deterministic offline OokCite snapshots (.json + .bib)."""

from __future__ import annotations

import argparse
from pathlib import Path

from .client import DEFAULT_API_BASE, fetch_shared_collection, validate_token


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

    args = parser.parse_args(argv)
    if args.command == "sync":
        args.out_dir.mkdir(parents=True, exist_ok=True)
        for raw in args.tokens:
            tok = validate_token(raw)
            col = fetch_shared_collection(
                tok,
                api_base=args.api_base,
                cache_dir=args.out_dir,
                cache_ttl_s=0,
                include_bibtex=True,
            )
            bib_path = args.out_dir / f"{tok}.bib"
            bib_path.write_text(col.to_bibtex(), encoding="utf-8")
            csl_path = args.out_dir / f"{tok}.csl.json"
            csl_path.write_text(col.to_csl_json(), encoding="utf-8")
            print(f"synced {tok} ({col.name}: {col.count} entries) -> {args.out_dir}")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
