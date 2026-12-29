from __future__ import annotations

import re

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
