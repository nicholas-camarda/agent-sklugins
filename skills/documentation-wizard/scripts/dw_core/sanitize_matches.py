from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .sanitize_patterns import PRIVATE_INFRA_PATTERNS, STORAGE_NAME_RE
from .sanitize_replace import replacement_for


@dataclass(frozen=True)
class PrivateMatch:
    """A private location in one line. `replacement` is None when a person must edit it."""

    start: int
    end: int
    text: str
    replacement: str | None


def find_private_matches(line: str, names: set[str], root: Path, doc: Path) -> list[PrivateMatch]:
    """Return the private locations in a line, without overlaps, in order. The most specific pattern wins."""
    found: list[PrivateMatch] = []

    def add(match: re.Match[str], replacement: str | None) -> None:
        if all(match.end() <= kept.start or match.start() >= kept.end for kept in found):
            found.append(PrivateMatch(match.start(), match.end(), match.group(0), replacement))

    for pattern in PRIVATE_INFRA_PATTERNS:
        for match in pattern.regex.finditer(line):
            add(match, replacement_for(match, pattern, names, root, doc))
    for match in STORAGE_NAME_RE.finditer(line):
        add(match, None)
    return sorted(found, key=lambda item: item.start)
