from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .files import public_doc_surfaces
from .private_patterns import PLAIN_PATH_RE, PRIVATE_RE, WEB_URL_RE
from .private_suggestion import repo_homes, suggestion


def private_paths_in(line: str, homes: tuple[str, ...]) -> list[tuple[str, str | None]]:
    """Return (text, suggestion) for each private location in a line."""
    web = [span.span() for span in WEB_URL_RE.finditer(line)]
    found: list[tuple[str, str | None]] = []
    done = 0
    for hit in PRIVATE_RE.finditer(line):
        if hit.start() < done or any(start <= hit.start() < end for start, end in web):
            continue
        path = PLAIN_PATH_RE.match(line, hit.start())
        if path:
            found.append((path.group(0), suggestion(path, homes)))
            done = path.end()
        else:
            word = re.compile(r"\S+").match(line, hit.start())
            done = max(hit.end(), word.end() if word else 0)
            found.append((line[hit.start() : done], None))
    return found


def find_private_paths(root: Path) -> list[dict[str, Any]]:
    """Return one finding per private location in public docs, for a person to edit.

    An unreadable doc raises, so it never looks clean.
    """
    homes = repo_homes(root)
    unique: dict[tuple[str, str], dict[str, Any]] = {}
    for rel_path in public_doc_surfaces(root):
        content = (root / rel_path).read_bytes()
        if b"\0" in content:
            continue  # reported by find_unread_docs
        text = content.decode("utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), start=1):
            for matched, suggested in private_paths_in(line, homes):
                hint = f" Suggested: `{suggested}`." if suggested else ""
                unique.setdefault(
                    (f"{rel_path}:{number}", matched),
                    {
                        "kind": "private-infra-leak",
                        "severity": "P1",
                        "evidence_basis": "Direct",
                        "doc_ref": f"{rel_path}:{number}",
                        "source_ref": "public-doc-policy",
                        "message": f"Public doc exposes maintainer-specific infrastructure detail `{matched}`.",
                        "impact": "Collaborators see maintainer-only storage instead of portable setup guidance.",
                        "patch_direction": f"Read the whole line, then replace `{matched}` in {rel_path}.{hint}",
                        "suggested_replacement": suggested,
                    },
                )
    return list(unique.values())
