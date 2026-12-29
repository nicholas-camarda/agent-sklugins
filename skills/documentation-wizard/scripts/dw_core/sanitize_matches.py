from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

from .sanitize_context import safe_replacement
from .sanitize_lines import prose_lines
from .sanitize_patterns import PLAIN_PATH_RE, PRIVATE_RE, WEB_URL_RE
from .sanitize_replace import DocContext


@dataclass(frozen=True)
class PrivateMatch:
    """A private location in one line. `replacement` is None when a person must edit it."""

    start: int
    end: int
    text: str
    replacement: str | None


def private_matches(line: str, prose: bool, context: DocContext) -> list[PrivateMatch]:
    """Return the private locations in a line, in order and without overlaps."""
    found: list[PrivateMatch] = []
    links = [span.span() for span in WEB_URL_RE.finditer(line)]
    done = 0
    for hit in PRIVATE_RE.finditer(line):
        if hit.start() < done or any(start <= hit.start() < end for start, end in links):
            continue
        path = PLAIN_PATH_RE.match(line, hit.start()) if prose else None
        replacement = safe_replacement(line, path, context) if path else None
        if path and replacement is not None:
            found.append(PrivateMatch(*path.span(), path.group(0), replacement))
        else:
            start = max(done, len(line[: hit.start()].rstrip()) and line.rfind(" ", 0, hit.start()) + 1)
            word = re.match(r"\S+", line[start:].rstrip("\r\n"))
            end = max(hit.end(), start + (word.end() if word else 0))
            found.append(PrivateMatch(start, end, line[start:end].strip(), None))
        done = found[-1].end
    return found


def scan_text(text: str, context: DocContext) -> Iterator[tuple[int, str, list[PrivateMatch]]]:
    """Yield every line of a document with the private locations in it."""
    for number, line, prose in prose_lines(text, context.doc.suffix):
        yield number, line, private_matches(line, prose, context)
