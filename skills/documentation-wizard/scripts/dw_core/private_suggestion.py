from __future__ import annotations

import re
from pathlib import Path

from .private_patterns import WORK_FOLDERS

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
