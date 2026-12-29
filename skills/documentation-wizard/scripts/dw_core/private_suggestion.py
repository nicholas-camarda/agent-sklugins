from __future__ import annotations

import re
from pathlib import Path

from .files_git import run_git
from .private_patterns import WORK_FOLDERS

TAIL_NAMES = 2


def repo_homes(root: Path) -> tuple[str, ...]:
    """Return this repo's location below the home folder, and its main checkout's when it is a worktree."""
    folders = {root.resolve()}
    if (root / ".git").is_file():
        for line in run_git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"):
            common = Path(line.strip())
            if common.name == ".git":
                folders.add(common.parent.resolve())
    home = Path.home().resolve()
    inside = [f"/{folder.relative_to(home).as_posix()}" for folder in folders if folder.is_relative_to(home)]
    return tuple(sorted(inside, key=len, reverse=True))


def suggestion(path: re.Match[str], homes: tuple[str, ...]) -> str | None:
    """Suggest a portable path: repo-relative inside this repo, otherwise a placeholder.

    It is only a starting point. Whoever edits the line decides what fits a link, command or sentence.
    """
    below_home = (path.group("storage") or "") + path.group("tail")
    for home in homes:
        if below_home.startswith(f"{home}/"):
            return below_home[len(home) + 1 :]
    names = [name for name in path.group("tail").split("/") if name and name not in WORK_FOLDERS][-TAIL_NAMES:]
    accounts = {Path(path.group("home")).name.lower(), Path.home().name.lower()} - {"~"}
    parts = {part for account in accounts for part in re.split(r"[._-]", account) if len(part) > 2} | accounts
    if not names or any(part in name.lower() for part in parts for name in names):
        return None
    return "/".join(["/path/to", *names])
