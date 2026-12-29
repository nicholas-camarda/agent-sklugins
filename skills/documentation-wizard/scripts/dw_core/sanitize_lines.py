from __future__ import annotations

import re
from collections.abc import Iterator

MARKDOWN_SUFFIXES = {".md", ".mdx"}
FENCE_RE = re.compile(r"^[\s>]*(?:[-*+]\s+|\d+[.)]\s+)?(`{3,}|~{3,})(.*)$")
INDENTED_RE = re.compile(r"^(?: {4}|\t)")


def prose_lines(text: str, suffix: str) -> Iterator[tuple[int, str, bool]]:
    """Yield (number, line with its ending, is prose).

    Lines in fenced, indented or HTML code blocks are not prose, and neither is any line of a format
    other than Markdown, because its code and link syntax is not parsed here.
    """
    fence = ""
    preformatted = False
    for number, line in enumerate(text.splitlines(keepends=True), start=1):
        lowered = line.lower()
        preformatted = preformatted or "<pre" in lowered
        match = FENCE_RE.match(line.rstrip())
        inside = bool(fence)
        if match and not fence:
            fence = match.group(1)
        elif match and match.group(1).startswith(fence) and not match.group(2).strip():
            fence = ""
        code = inside or bool(match) or preformatted or bool(INDENTED_RE.match(line))
        yield number, line, suffix.lower() in MARKDOWN_SUFFIXES and not code
        preformatted = preformatted and "</pre>" not in lowered
