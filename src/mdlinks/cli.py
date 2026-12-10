"""mdlinks command line entry point."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import TextIO

from . import __version__
from .check import check_file, find_markdown

DEFAULT_EXCLUDE = {".git", "node_modules", ".venv", "venv", "site-packages", "dist", "build"}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="mdlinks",
        description="Find broken relative links and heading anchors in Markdown files (offline).",
    )
    p.add_argument("paths", nargs="*", default=["."], help="files or directories (default: .)")
    p.add_argument("--root", help="project root for /absolute links (default: current directory)")
    p.add_argument("--exclude", action="append", default=[], help="directory name to skip (repeatable)")
    p.add_argument(
        "-f",
        "--format",
        choices=("text", "json", "github"),
        default="text",
        help="output format; 'github' emits workflow annotations (default: text)",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def _rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def main(argv: Sequence[str] | None = None, out: TextIO | None = None) -> int:
    out = out or sys.stdout
    args = build_parser().parse_args(argv)
    root = Path(args.root or ".").resolve()
    files = find_markdown([Path(p) for p in args.paths], DEFAULT_EXCLUDE | set(args.exclude))
    if not files:
        print("mdlinks: no Markdown files found", file=sys.stderr)
        return 2

    broken = []
    for f in files:
        broken.extend(check_file(f, root))
    if args.format == "json":
        items = [
            {
                "file": _rel(b.file, root),
                "line": b.link.line,
                "column": b.link.col,
                "target": b.link.target,
                "reason": b.reason,
            }
            for b in broken
        ]
        print(json.dumps({"files": len(files), "broken": items}, indent=2), file=out)
        return 1 if broken else 0
    for b in broken:
        if args.format == "github":
            print(
                f"::error file={_rel(b.file, root)},line={b.link.line},col={b.link.col},"
                f"title=Broken link::{b.link.target} ({b.reason})",
                file=out,
            )
        else:
            print(b.format(root), file=out)
    noun = "file" if len(files) == 1 else "files"
    print(f"{len(broken)} broken link(s) in {len(files)} {noun}", file=out)
    return 1 if broken else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
