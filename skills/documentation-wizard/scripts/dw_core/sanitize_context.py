from __future__ import annotations

import re

from .sanitize_patterns import (
    ALONE_AFTER_RE,
    ALONE_BEFORE_RE,
    CODE_SPAN_RE,
    LINK_DEFINITION_RE,
    LINK_FORMS,
    NEW_PATH_RE,
)
from .sanitize_replace import DocContext, link_replacement, prose_replacement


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
