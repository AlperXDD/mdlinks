"""Resolve links relative to their file and report the broken ones."""

from __future__ import annotations

import difflib
import os
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .extract import Link, extract_anchors, extract_links, undefined_references

_EXTERNAL_SCHEMES = {"http", "https", "mailto", "ftp", "tel", "data"}


@dataclass(frozen=True)
class Broken:
    file: Path
    link: Link
    reason: str
    suggestion: str | None = None  # a close existing target, e.g. "docs/guide.md#deploy"

    @property
    def message(self) -> str:
        hint = f"; did you mean {self.suggestion}?" if self.suggestion else ""
        return f"{self.link.target} ({self.reason}{hint})"

    def format(self, root: Path) -> str:
        try:
            rel = self.file.relative_to(root)
        except ValueError:
            rel = self.file
        return f"{rel.as_posix()}:{self.link.line}:{self.link.col}: {self.message}"


_CUTOFF = 0.75  # strict enough that "nope.md" doesn't turn into "my notes.md"


def _closest(word: str, options: list[str]) -> str | None:
    """The most similar option, compared case-insensitively."""
    lowered = {o.lower(): o for o in options}
    found = difflib.get_close_matches(word.lower(), list(lowered), n=1, cutoff=_CUTOFF)
    return lowered[found[0]] if found else None


def _suggest_file(rel_path: str, target: Path) -> str | None:
    """Same link with the last path segment replaced by a close existing name."""
    folder = target.parent
    if not folder.is_dir():
        return None
    # compare stems of same-type files, so the shared ".md" doesn't make everything look alike
    stems = {
        child.stem: child.name
        for child in folder.iterdir()
        if child.suffix.lower() == target.suffix.lower() and not child.name.startswith(".")
    }
    stem = _closest(target.stem, list(stems))
    if stem is None:
        return None
    match = stems[stem]
    head, _, _ = rel_path.rstrip("/").rpartition("/")
    return f"{head}/{match}" if head else match


@cache
def _names(directory: Path) -> frozenset[str]:
    try:
        return frozenset(os.listdir(directory))
    except OSError:
        return frozenset()


def _case_fixed(base: Path, rel_path: str) -> str | None:
    """`rel_path` with its real letter case, when it only differs from an existing path by case.

    Windows and macOS find `docs/guide.md` when the file is `docs/Guide.md`; Linux and GitHub
    don't, so such a link works locally and is broken once pushed.
    """
    current, fixed, changed = base, [], False
    for part in rel_path.split("/"):
        if part in ("", ".", ".."):
            current = current / part if part else current
            fixed.append(part)
            continue
        names = _names(current.resolve())
        if part not in names:
            match = next((n for n in sorted(names) if n.casefold() == part.casefold()), None)
            if match is None:
                return None
            part, changed = match, True
        fixed.append(part)
        current = current / part
    return "/".join(fixed) if changed else None


@cache
def _anchors_of(path: Path) -> frozenset[str]:
    return frozenset(extract_anchors(path.read_text(encoding="utf-8", errors="replace")))


def is_external(target: str) -> bool:
    scheme = urlsplit(target).scheme.lower()
    return scheme in _EXTERNAL_SCHEMES or target.startswith("//")


def check_file(path: Path, root: Path, linked: set[Path] | None = None) -> list[Broken]:
    """Broken links in one file. Resolved local targets are added to `linked` when given."""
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
            real = _case_fixed(base, rel_path.lstrip("/"))
            if real is not None:
                suggestion = ("/" if rel_path.startswith("/") else "") + real
                if fragment:
                    suggestion += f"#{fragment}"
                problems.append(Broken(path, link, "wrong letter case", suggestion))
                continue
            if not target.exists():
                suggestion = _suggest_file(rel_path, target)
                if suggestion and fragment:
                    suggestion += f"#{fragment}"
                problems.append(Broken(path, link, "file not found", suggestion))
                continue
            if root not in target.parents and target != root:
                problems.append(Broken(path, link, "points outside the project"))
                continue
            if linked is not None:
                linked.add(target)
        else:
            target = path

        if fragment and target.is_file() and target.suffix.lower() in (".md", ".markdown"):
            anchors = _anchors_of(target)
            if fragment not in anchors and fragment.lower() not in anchors:
                close = _closest(fragment, sorted(anchors))
                suggestion = f"{rel_path}#{close}" if close else None
                problems.append(Broken(path, link, f"no heading '#{fragment}'", suggestion))
    for ref in undefined_references(text):
        problems.append(Broken(path, ref, "reference has no definition"))
    problems.sort(key=lambda b: (b.link.line, b.link.col))
    return problems


# files people open directly, so nobody needs to link to them
ENTRY_POINTS = {"readme", "index", "changelog", "contributing", "license", "code_of_conduct", "security"}


def find_orphans(files: list[Path], linked: set[Path]) -> list[Path]:
    """Markdown files that no other scanned file links to (entry points like README excluded)."""
    return [f for f in files if f.resolve() not in linked and f.stem.lower() not in ENTRY_POINTS]


def find_markdown(paths: list[Path], exclude: set[str]) -> list[Path]:
    files: list[Path] = []
    for p in paths:
        if p.is_file():
            files.append(p)
            continue
        found = [*p.rglob("*.md"), *p.rglob("*.markdown")]
        for f in sorted(found):
            if not any(part in exclude for part in f.parts):
                files.append(f)
    return files
