"""Pull links and heading anchors out of Markdown text."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

_FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})")
_INLINE_CODE_RE = re.compile(r"(`+)(?:(?!\1).)+?\1")
_LINK_OPEN_RE = re.compile(r"\]\(")
_REF_USE_RE = re.compile(r"\[((?:[^\]\\]|\\.)+)\]\[((?:[^\]\\]|\\.)*)\]")
_SETEXT_RE = re.compile(r"^\s{0,3}(=+|-+)\s*$")
_REF_DEF_RE = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s+.*)?$")
_HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_HTML_ANCHOR_RE = re.compile(r"<a\s+[^>]*(?:name|id)=[\"']([^\"']+)[\"']", re.IGNORECASE)
_HTML_TAG_RE = re.compile(r"<[A-Za-z][A-Za-z0-9-]*\s[^<>]*>")
_HTML_URL_RE = re.compile(r"""\s(?:href|src)\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.IGNORECASE)
_LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d{1,9}[.)])(?:\s|$)")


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


def _indent(line: str) -> int:
    return len(line.expandtabs(4)) - len(line.expandtabs(4).lstrip())


def _blank_comments(line: str, in_comment: bool) -> tuple[str, bool]:
    """Blank out `<!-- ... -->` (which may span lines); returns the line and whether a comment
    is still open at its end."""
    out, i = [], 0
    while i < len(line):
        if in_comment:
            end = line.find("-->", i)
            stop = len(line) if end < 0 else end + 3
            out.append(" " * (stop - i))
            i, in_comment = stop, end < 0
        else:
            start = line.find("<!--", i)
            stop = len(line) if start < 0 else start
            out.append(line[i:stop])
            i, in_comment = stop, start >= 0
    return "".join(out), in_comment


def _code_free_lines(text: str):
    r"""Yield (lineno, line) with fenced and indented code blocks skipped, and inline code and
    HTML comments blanked.

    >>> text = "a\n\n    code\n- item\n\n    more of the item\n<!--\nx\n-->b"
    >>> [n for n, _ in _code_free_lines(text)]
    [1, 2, 4, 5, 6, 7, 8, 9]
    """
    fence: str | None = None
    in_comment = False
    in_list = False
    previous_blank = True
    for lineno, line in enumerate(text.splitlines(), start=1):
        match = _FENCE_RE.match(line) if not in_comment else None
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
        blank = not line.strip()
        if not in_comment and not blank:
            # an indented code block starts after a blank line, unless it continues a list item
            indented = _indent(line) >= 4
            if indented and previous_blank and not in_list:
                continue
            if _LIST_ITEM_RE.match(line):
                in_list = True
            elif not indented and _indent(line) == 0 and previous_blank:
                in_list = False
        previous_blank = blank
        line = _INLINE_CODE_RE.sub(lambda m: " " * len(m.group(0)), line)
        line, in_comment = _blank_comments(line, in_comment)
        yield lineno, line


def _destination(line: str, start: int) -> tuple[str, int] | None:
    """Parse a link destination starting at `start` (just after "]("), CommonMark-style:
    `<...>`, or a run without spaces where parentheses must balance, so `file_(v2).md` and
    Wikipedia-style URLs survive. Returns (destination, column) or None."""
    i = start
    while i < len(line) and line[i] in " \t":
        i += 1
    if i < len(line) and line[i] == "<":
        end = line.find(">", i + 1)
        return (line[i + 1 : end], i + 1) if end > i + 1 else None
    begin, depth = i, 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and i + 1 < len(line):
            i += 2
            continue
        if ch in " \t":
            break
        if ch == "(":
            depth += 1
        elif ch == ")":
            if depth == 0:
                break
            depth -= 1
        i += 1
    return (line[begin:i], begin) if i > begin else None


def extract_links(text: str) -> list[Link]:
    """Inline links/images and reference definitions, outside code.

    >>> [l.target for l in extract_links("[a](x_(1).md) [b](y.md 'title') [c](<my file.md>)")]
    ['x_(1).md', 'y.md', 'my file.md']
    >>> html = '<img src="logo.png" alt="x"> <a href="docs/">d</a> <!-- [x](old.md) -->'
    >>> [l.target for l in extract_links(html)]
    ['logo.png', 'docs/']
    """
    links: list[Link] = []
    for lineno, line in _code_free_lines(text):
        ref = _REF_DEF_RE.match(line)
        if ref:
            links.append(Link(ref.group(1), lineno, ref.start(1) + 1))
            continue
        for m in _LINK_OPEN_RE.finditer(line):
            parsed = _destination(line, m.end())
            if parsed:
                target, col = parsed
                links.append(Link(target, lineno, col + 1))
        for tag in _HTML_TAG_RE.finditer(line):
            for attr in _HTML_URL_RE.finditer(tag.group(0)):
                group = 1 if attr.group(1) is not None else 2
                if attr.group(group).strip():
                    links.append(Link(attr.group(group).strip(), lineno, tag.start() + attr.start(group) + 1))
    links.sort(key=lambda link: (link.line, link.col))
    return links


def _label(text: str) -> str:
    return " ".join(text.split()).casefold()


def undefined_references(text: str) -> list[Link]:
    r"""Uses of `[text][label]` / `[label][]` whose label has no `[label]: url` definition.

    >>> [l.target for l in undefined_references("[a][one] [Two][] [x][three]\n\n[ONE]: a.md\n[two]: b.md")]
    ['[three]']
    """
    defined: set[str] = set()
    uses: list[tuple[str, int, int]] = []
    for lineno, line in _code_free_lines(text):
        ref = re.match(r"^\s{0,3}\[([^\]]+)\]:", line)
        if ref:
            defined.add(_label(ref.group(1)))
            continue
        for m in _REF_USE_RE.finditer(line):
            label = m.group(2) or m.group(1)
            uses.append((label, lineno, m.start() + 1))
    return [Link(f"[{label}]", n, col) for label, n, col in uses if _label(label) not in defined]


def extract_anchors(text: str) -> set[str]:
    r"""Heading slugs (ATX `# x` and setext `x` + `===`/`---`) plus HTML `<a id>` anchors.

    >>> sorted(extract_anchors("Install\n=======\n\nUsage\n-----\n# Usage"))
    ['install', 'usage', 'usage-1']
    """
    anchors: set[str] = set()
    seen: dict[str, int] = {}
    previous = ""  # the paragraph line a setext underline would turn into a heading
    for _lineno, line in _code_free_lines(text):
        for m in _HTML_ANCHOR_RE.finditer(line):
            anchors.add(m.group(1))
        h = _HEADING_RE.match(line)
        setext = _SETEXT_RE.match(line) if previous.strip() else None
        if h:
            title, previous = h.group(2), ""
        elif setext:
            title, previous = previous.strip(), ""
        else:
            previous = line
            continue
        slug = slugify(title)
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        anchors.add(slug if n == 0 else f"{slug}-{n}")
    return anchors
