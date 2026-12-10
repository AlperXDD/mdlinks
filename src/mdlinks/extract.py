"""Pull links and heading anchors out of Markdown text."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

_FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})")
_INLINE_CODE_RE = re.compile(r"(`+)(?:(?!\1).)+?\1")
_INLINE_LINK_RE = re.compile(r"!?\[(?:[^\]\\]|\\.)*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
_REF_DEF_RE = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s+.*)?$")
_HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_HTML_ANCHOR_RE = re.compile(r"<a\s+[^>]*(?:name|id)=[\"']([^\"']+)[\"']", re.IGNORECASE)


@dataclass(frozen=True)
class Link:
    target: str
    line: int
    col: int


def slugify(heading: str) -> str:
    """GitHub-style heading anchor."""
    # drop code ticks and emphasis markers, but keep intra-word underscores (snake_case)
    text = re.sub(r"`|\*+|(?<!\w)_+|_+(?!\w)", "", heading)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # [label](url) -> label
    text = unicodedata.normalize("NFKC", text).lower()
    text = "".join(ch for ch in text if ch.isalnum() or ch in " -_")
    return text.replace(" ", "-")


def _code_free_lines(text: str):
    """Yield (lineno, line) with fenced blocks skipped and inline code blanked."""
    fence: str | None = None
    for lineno, line in enumerate(text.splitlines(), start=1):
        match = _FENCE_RE.match(line)
        if match:
            marker = match.group(2)
            if fence is None:
                fence = marker[0] * len(marker)
                continue
            if marker.startswith(fence):
                fence = None
                continue
        if fence is not None:
            continue
        yield lineno, _INLINE_CODE_RE.sub(lambda m: " " * len(m.group(0)), line)


def extract_links(text: str) -> list[Link]:
    links: list[Link] = []
    for lineno, line in _code_free_lines(text):
        ref = _REF_DEF_RE.match(line)
        if ref:
            links.append(Link(ref.group(1), lineno, ref.start(1) + 1))
            continue
        for m in _INLINE_LINK_RE.finditer(line):
            links.append(Link(m.group(1), lineno, m.start(1) + 1))
    return links


def extract_anchors(text: str) -> set[str]:
    anchors: set[str] = set()
    seen: dict[str, int] = {}
    for _lineno, line in _code_free_lines(text):
        for m in _HTML_ANCHOR_RE.finditer(line):
            anchors.add(m.group(1))
        h = _HEADING_RE.match(line)
        if not h:
            continue
        slug = slugify(h.group(2))
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        anchors.add(slug if n == 0 else f"{slug}-{n}")
    return anchors
