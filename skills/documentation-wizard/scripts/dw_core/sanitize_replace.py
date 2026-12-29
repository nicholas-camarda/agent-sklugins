from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from .files_public import run_git
from .sanitize_patterns import WORK_FOLDERS

PLACEHOLDER_ROOT = "/path/to"
TAIL_PARTS = 2


@dataclass(frozen=True)
class DocContext:
    """Where a document sits. `homes` are this repo's locations below a home folder, longest first."""

    root: Path
    doc: Path
    homes: tuple[str, ...]


def repo_homes(root: Path) -> tuple[str, ...]:
    """Return this repo's location below the home folder, and its main checkout's when it is a worktree."""
    folders = {root.resolve()}
    if (root / ".git").is_file():
        found = run_git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
        common = Path(os.fsdecode(found.stdout).strip())
        if found.returncode == 0 and common.name == ".git":
            folders.add(common.parent.resolve())
    home = Path.home().resolve()
    inside = [f"/{folder.relative_to(home).as_posix()}" for folder in folders if folder.is_relative_to(home)]
    return tuple(sorted(inside, key=len, reverse=True))


def inside_repo(match: re.Match[str], context: DocContext) -> str | None:
    """Return the repo-relative part of a path into this repo ("" for its root), else None."""
    below_home = (match.group("storage") or "") + match.group("tail")
    for home in context.homes:
        if below_home == home or below_home.startswith(f"{home}/"):
            return below_home[len(home) + 1 :]
    return None


def link_replacement(match: re.Match[str], context: DocContext) -> str | None:
    """Return the link target relative to its document, only when it exists inside the repo."""
    inside = inside_repo(match, context)
    if not inside:
        return None
    target = context.root / inside
    if not target.exists() or not target.resolve().is_relative_to(context.root.resolve()):
        return None
    return Path(os.path.relpath(target, context.doc.parent)).as_posix() + match.group("slash")


def prose_replacement(match: re.Match[str], context: DocContext) -> str | None:
    """Return a repo-relative path, or a placeholder that keeps the last two names."""
    inside = inside_repo(match, context)
    if inside:
        prefix = "./" if "/" not in inside or inside.startswith("-") else ""
        return prefix + inside + match.group("slash")
    names = [name for name in match.group("tail").split("/") if name]
    if Path(match.group("home")).name in names:
        return None
    if names and not match.group("storage") and names[0] in WORK_FOLDERS:
        names = names[1:] or ["workspace"]
    fallback = "project-records" if match.group("storage") else "home"
    return "/".join([PLACEHOLDER_ROOT, *(names[-TAIL_PARTS:] or [fallback])]) + match.group("slash")
