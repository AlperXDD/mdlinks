"""Resolve links relative to their file and report the broken ones."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .extract import Link, extract_anchors, extract_links

_EXTERNAL_SCHEMES = {"http", "https", "mailto", "ftp", "tel", "data"}


@dataclass(frozen=True)
class Broken:
    file: Path
    link: Link
    reason: str

    def format(self, root: Path) -> str:
        try:
            rel = self.file.relative_to(root)
        except ValueError:
            rel = self.file
        return f"{rel.as_posix()}:{self.link.line}:{self.link.col}: {self.link.target} ({self.reason})"


@lru_cache(maxsize=None)
def _anchors_of(path: Path) -> frozenset[str]:
    return frozenset(extract_anchors(path.read_text(encoding="utf-8", errors="replace")))


def is_external(target: str) -> bool:
    scheme = urlsplit(target).scheme.lower()
    return scheme in _EXTERNAL_SCHEMES or target.startswith("//")


def check_file(path: Path, root: Path) -> list[Broken]:
    path = path.resolve()
    text = path.read_text(encoding="utf-8", errors="replace")
    problems: list[Broken] = []
    for link in extract_links(text):
        if is_external(link.target):
            continue
        parts = urlsplit(link.target)
        rel_path, fragment = unquote(parts.path), unquote(parts.fragment)

        if rel_path:
            base = root if rel_path.startswith("/") else path.parent
            target = (base / rel_path.lstrip("/")).resolve()
            if not target.exists():
                problems.append(Broken(path, link, "file not found"))
                continue
            if root not in target.parents and target != root:
                problems.append(Broken(path, link, "points outside the project"))
                continue
        else:
            target = path

        if fragment and target.is_file() and target.suffix.lower() in (".md", ".markdown"):
            if fragment not in _anchors_of(target) and fragment.lower() not in _anchors_of(target):
                problems.append(Broken(path, link, f"no heading '#{fragment}'"))
    return problems


def find_markdown(paths: list[Path], exclude: set[str]) -> list[Path]:
    files: list[Path] = []
    for p in paths:
        if p.is_file():
            files.append(p)
            continue
        for f in sorted(p.rglob("*.md")):
            if not any(part in exclude for part in f.parts):
                files.append(f)
    return files
