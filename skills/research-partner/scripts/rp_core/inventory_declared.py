from __future__ import annotations

import re
from pathlib import Path
from typing import Any

DECLARED_PATH_HINTS = (
    "/Users/",
    "/mnt/",
    "C:\\",
    "~/Workspaces",
    "~/Projects",
    "~/ProjectsRuntime",
    "Project Vault/",
    "SideProjects/",
    "Research/",
    "OneDrive",
)


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


# A path starts a word, so "and/or" and URLs do not count. An absolute path needs two parts, so a slash
# command such as /research-partner does not count. It may hold spaces and ends at , ; ` or a quote.
DECLARED_PATH_RE = re.compile(r"(?<![\w.~/-])(?:~/|/[^\s/,;`\"']+/)[^,;`\"']*")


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


def collect_declared_paths(project_doc: Path, registry: Path) -> list[str]:
    text = read_text(project_doc) + "\n" + read_text(registry)
    return sorted(
        {
            line.strip()
            for line in text.splitlines()
            if parse_declared_path(line) is not None or any(hint in line for hint in DECLARED_PATH_HINTS)
        }
    )


def missing_declared_path_findings(declared_paths: list[str]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for path in declared_paths:
        candidate = parse_declared_path(path)
        if candidate is None or "<" in str(candidate) or ">" in str(candidate):
            continue
        if not candidate.exists():
            findings.append(
                {
                    "title": f"Declared path missing: {candidate}",
                    "severity": "P2",
                    "evidence_basis": "Direct",
                    "message": "A path declared in project metadata does not exist locally.",
                }
            )
    return findings
