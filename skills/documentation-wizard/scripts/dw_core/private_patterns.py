from __future__ import annotations

import re
from pathlib import Path

WORK_FOLDERS = ("Workspaces", "ProjectsRuntime", "Projects", "Research", "SideProjects")
# Placeholder accounts such as /Users/you are already portable.
USER = r"/Users/(?!(?:you|me|user|username)(?![\w-]|\.\w))"
STORAGE = r"/Library/CloudStorage/OneDrive(?:-Personal| - Personal)?"

# Anything here is a private location, wherever it appears in a line.
PRIVATE_RE = re.compile(
    rf"~/(?:{'|'.join(WORK_FOLDERS)}|Library/CloudStorage)(?![A-Za-z0-9])|{USER}[\w.-]+|OneDrive|Project Vault/"
)
# A complete path made only of plain names, followed by something that cannot continue it.
PLAIN_PATH_RE = re.compile(
    rf"(?P<home>~|{USER}[\w.-]*[\w-])(?P<storage>{STORAGE}(?:/Project Vault)?)?"
    r"(?P<tail>(?:/[\w.@+-]*[\w@+-])*)/?(?=[.,;:!?]*(?:[\s)\]>\"'`|]|$))"
)
WEB_URL_RE = re.compile(r"https?://[^\s)>\]\"'`|,;?=]+", re.IGNORECASE)


def shows_account(text: str, home: str) -> bool:
    """True when text holds the account name in `home`, or this computer's, or a part of either."""
    accounts = {Path(home).name.lower(), Path.home().name.lower()} - {"~"}
    parts = {part for account in accounts for part in re.split(r"[._-]", account) if len(part) > 2}
    return any(name in text.lower() for name in accounts | parts)
