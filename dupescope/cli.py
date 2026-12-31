"""Command-line interface: `dupescope PATH [PATH...] [options]`."""

from __future__ import annotations

import argparse
import json
import os
import sys

from dupescope import __version__
from dupescope.report import format_text
from dupescope.scanner import quarantine, scan


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dupescope",
        description="Find exact duplicate files and audit storage. "
        "Read-only by default; nothing is deleted.",
    )
    parser.add_argument("paths", nargs="+", help="Files or directories to scan")
    parser.add_argument(
        "--min-size",
        type=int,
        default=1,
        metavar="BYTES",
        help="Ignore files smaller than this (default: 1)",
    )
    parser.add_argument(
        "--ext",
        metavar=".jpg,.png",
        help="Only consider these extensions (comma-separated)",
    )
    parser.add_argument(
        "--include-hidden",
        action="store_true",
        help="Also scan dotfiles and hidden directories",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=20,
        metavar="N",
        help="How many largest files to list (default: 20)",
    )
    parser.add_argument(
        "--json-out",
        metavar="FILE",
        help="Also write the full report as JSON to FILE",
    )
    parser.add_argument(
        "--quarantine",
        metavar="DIR",
        help="Move extra copies (originals are kept) into DIR",
    )
    parser.add_argument(
        "--version", action="version", version=f"dupescope {__version__}"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    missing = [p for p in args.paths if not os.path.exists(p)]
    if missing:
        for path in missing:
            print(f"dupescope: no such path: {path}", file=sys.stderr)
        return 2

    extensions = None
    if args.ext:
        extensions = {
            (e if e.startswith(".") else f".{e}").lower()
            for e in args.ext.split(",")
            if e.strip()
        }

    result = scan(
        args.paths,
        min_size=args.min_size,
        include_hidden=args.include_hidden,
        extensions=extensions,
        top_n=args.top,
    )
    print(format_text(result))

    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as fh:
            json.dump(result.to_dict(), fh, indent=2)
            fh.write("\n")
        print(f"JSON report written to {args.json_out}")

    if args.quarantine:
        moved = quarantine(result.groups, args.quarantine)
        for src, dst in moved:
            print(f"moved: {src} -> {dst}")
        print(
            f"Quarantined {len(moved)} file(s) in {args.quarantine}. "
            "Nothing was deleted; move them back anytime."
        )
    return 0
