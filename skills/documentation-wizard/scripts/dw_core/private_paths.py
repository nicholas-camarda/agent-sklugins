from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .files import public_doc_surfaces
from .files_git import repo_homes
from .private_patterns import PLAIN_PATH_RE, PRIVATE_RE, WEB_URL_RE, WORK_FOLDERS

TAIL_NAMES = 2


def suggestion(path: re.Match[str], homes: tuple[str, ...]) -> str | None:
    """Suggest a portable path: repo-relative inside this repo, otherwise a placeholder.

    It is only a starting point. Whoever edits the line decides what fits a link, command or sentence.
    """
    below_home = (path.group("storage") or "") + path.group("tail")
    for home in homes:
        if below_home.startswith(f"{home}/"):
            return below_home[len(home) + 1 :]
    names = [name for name in path.group("tail").split("/") if name and name not in WORK_FOLDERS][-TAIL_NAMES:]
    user = Path(path.group("home")).name.lower()
    if not names or any(user in name.lower() for name in names):
        return None
    return "/".join(["/path/to", *names])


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
        text = (root / rel_path).read_bytes().decode("utf-8", errors="replace")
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
