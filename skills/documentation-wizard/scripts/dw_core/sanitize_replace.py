from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from .sanitize_patterns import LINK_TARGET_RE, InfraPattern

PLACEHOLDER_ROOT = "/path/to"
TAIL_PARTS = 2


def repo_names(root: Path) -> set[str]:
    """Return the folder names this repo goes by: its own, and the main checkout's for a worktree."""
    proc = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--path-format=absolute", "--git-common-dir"],
        capture_output=True,
        text=True,
    )
    names = {root.name}
    if proc.returncode == 0:
        names.add(Path(proc.stdout.strip()).parent.name)
    return names


def path_inside_repo(match: re.Match[str], pattern: InfraPattern, names: set[str]) -> str | None:
    """Return the repo-relative part of a workspace path that points into this repo."""
    parts = (match.group("tail") or "").strip("/").split("/")
    if pattern.folder != "workspace" or parts[0] not in names or len(parts) < 2:
        return None
    return "/".join(parts[1:])


def replacement_for(
    match: re.Match[str], pattern: InfraPattern, names: set[str], root: Path, doc: Path
) -> str | None:
    """Return a path-shaped replacement, or None when no safe one exists.

    Links are replaced only when the target is a file in this repo, because a placeholder link is a
    broken link. Elsewhere the replacement is always a path, so commands keep their shape.
    """
    inside = path_inside_repo(match, pattern, names)
    slash = "/" if match.group(0).endswith("/") else ""
    if LINK_TARGET_RE.search(match.string[: match.start()]):
        if inside is None or not (root / inside).exists():
            return None
        return Path(os.path.relpath(root / inside, doc.parent)).as_posix() + slash
    if inside is not None:
        return inside + slash
    tail = [part for part in (match.group("tail") or "").split("/") if part]
    return "/".join([PLACEHOLDER_ROOT, *(tail[-TAIL_PARTS:] or [pattern.folder])]) + slash
