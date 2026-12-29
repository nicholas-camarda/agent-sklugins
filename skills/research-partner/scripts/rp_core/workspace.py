from __future__ import annotations

import re
from pathlib import Path

from .workspace_handoff import add_unique_action, append_workspace_findings, run_workspace_governor_dry_run
from .workspace_paths import is_relative_to
from .workspace_topology import classify_workspace_topology, default_workspace_path_review

__all__ = [
    "add_unique_action",
    "append_workspace_findings",
    "classify_workspace_topology",
    "default_workspace_path_review",
    "is_relative_to",
    "parse_declared_path",
    "read_text",
    "run_workspace_governor_dry_run",
]


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


# A path starts a word, so "and/or" and URLs do not count. An absolute path needs two parts, so a slash
# command such as /research-partner does not count. It may hold spaces and ends at , ; ` or a quote.
DECLARED_PATH_RE = re.compile(r"(?<![\w.~/:-])(?:~/|/[^\s/,;`\"']+/)[^,;`\"']*")


def parse_declared_path(line: str) -> Path | None:
    """Return the first absolute or home-relative path named in a line.

    Folder names can hold spaces ("Project Vault"), so the longest run of words that exists on disk
    wins. When none exists, words are kept while they continue the path (they contain a slash).
    """
    match = DECLARED_PATH_RE.search(line)
    if not match:
        return None
    words = match.group(0).split()
    for count in range(len(words), 0, -1):
        cut = Path(" ".join(words[:count]).rstrip(".:)")).expanduser()
        if cut.exists():
            return cut
    count = 1
    while count < len(words) and "/" in words[count].strip("/") and not words[count].startswith(("/", "~")):
        count += 1
    return Path(" ".join(words[:count]).rstrip(".:)")).expanduser()
