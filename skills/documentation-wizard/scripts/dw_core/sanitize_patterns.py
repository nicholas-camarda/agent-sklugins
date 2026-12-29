from __future__ import annotations

import re

# Placeholder accounts such as /Users/you are already portable.
USER = r"/Users/(?!(?:you|me|user|username)(?![\w-]|\.\w))"
STORAGE = r"/Library/CloudStorage/OneDrive(?:-Personal| - Personal)?"
WORK_FOLDERS = ("Workspaces", "ProjectsRuntime", "Projects")

# Anything here is a private location, wherever it appears in a line.
PRIVATE_RE = re.compile(
    rf"~/(?:{'|'.join(WORK_FOLDERS)}|Library/CloudStorage/OneDrive)(?![A-Za-z0-9])|{USER}[\w.-]+|OneDrive"
)
# A complete path made only of plain folder and file names. No "..", empty part, space, variable or wildcard.
PLAIN_PATH_RE = re.compile(
    rf"(?P<home>~|{USER}[\w.-]*[\w-])"
    rf"(?P<storage>{STORAGE}(?:/Project Vault"
    r"(?:/(?:Clinical and Residency|Personal Projects|Product and Hardware|Life Admin))?)?)?"
    r"(?P<tail>(?:/[\w.@+-]*[\w@+-])*)(?P<slash>/?)"
)
WEB_URL_RE = re.compile(r"https?://[^\s)>\]\"'`]+", re.IGNORECASE)
CODE_SPAN_RE = re.compile(r"(`+)(.+?)\1")

SECTION = r"(?:#[\w.-]*)?"
# (text before the path, text after it) for each link form whose target can be replaced.
LINK_FORMS = [
    (re.compile(r"\]\(\s*<?$"), re.compile(rf"{SECTION}>?(?:\s+\"[^\"]*\")?\s*\)")),
    (re.compile(r"^ {0,3}\[[^\]]+\]:\s*<?$"), re.compile(rf"{SECTION}>?(?:\s+[\"'(].*)?\s*$")),
    (re.compile(r"\s(?:href|src)=\"$", re.IGNORECASE), re.compile(rf"{SECTION}\"")),
    (re.compile(r"\s(?:href|src)='$", re.IGNORECASE), re.compile(rf"{SECTION}'")),
]
# A path standing on its own in a sentence, optionally in brackets, quotes or a code span.
ALONE_BEFORE_RE = re.compile(r"(?:^|[\s|]|(?<!\])\()(?P<quote>[\"'`]?)$")
ALONE_AFTER_RE = re.compile(r"[.,;:!?)]*(?=[\s|]|$)")
# A link definition nested in a quote or list. Its target base is unclear, so a person edits it.
LINK_DEFINITION_RE = re.compile(r"\]:\s*$")
NEW_PATH_RE = re.compile(r"(?:^|\s)[\"'`(]*[~/]\S*")
