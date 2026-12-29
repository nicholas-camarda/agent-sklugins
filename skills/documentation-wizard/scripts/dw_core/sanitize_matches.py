from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

from .sanitize_lines import prose_lines
from .sanitize_patterns import (
    ALONE_AFTER_RE,
    ALONE_BEFORE_RE,
    CODE_SPAN_RE,
    LINK_DEFINITION_RE,
    LINK_FORMS,
    NEW_PATH_RE,
    PLAIN_PATH_RE,
    PRIVATE_RE,
    WEB_URL_RE,
)
from .sanitize_replace import DocContext, link_replacement, prose_replacement


@dataclass(frozen=True)
class PrivateMatch:
    """A private location in one line. `replacement` is None when a person must edit it."""

    start: int
    end: int
    text: str
    replacement: str | None


def stands_alone(line: str, start: int, end: int) -> bool:
    """True when the path is a whole word of a sentence, not part of a command or a name with spaces."""
    before = ALONE_BEFORE_RE.search(line[:start])
    if not before or LINK_DEFINITION_RE.search(line[:start]):
        return False
    quote = before.group("quote")
    after = line[end:]
    if not after.startswith(quote) or not ALONE_AFTER_RE.match(after[len(quote) :]):
        return False
    spans = [span for span in CODE_SPAN_RE.finditer(line) if span.start() < start < span.end()]
    if spans:
        return spans[0].group(2) == line[start:end]
    if "`" in CODE_SPAN_RE.sub("", line):
        return False
    # "…/Client Files/x": a later word with a slash may be the rest of this path, unless it starts a new one.
    clause = "" if quote else re.split(r"[.,;:!?)|](?=\s|$)", after)[0]
    return "/" not in NEW_PATH_RE.sub("", clause)


def safe_replacement(line: str, path: re.Match[str], context: DocContext) -> str | None:
    for before, after in LINK_FORMS:
        if before.search(line[: path.start()]):
            return link_replacement(path, context) if after.match(line[path.end() :]) else None
    return prose_replacement(path, context) if stands_alone(line, path.start(), path.end()) else None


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
