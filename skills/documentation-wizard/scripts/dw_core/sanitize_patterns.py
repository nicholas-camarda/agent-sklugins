from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class InfraPattern:
    """A private location. `folder` names it in a placeholder when nothing follows the root."""

    regex: re.Pattern[str]
    folder: str


# Placeholder accounts such as /Users/you are already portable.
HOME = r"(?:~|/Users/(?!(?:you|me|user|username)(?![\w-]|\.\w))[\w.-]*[\w-])"
# The rest of a path stops at spaces and at punctuation that belongs to the sentence, link or command.
TAIL = r"(?P<tail>/(?:[^\s`()\[\]\"'<>|;,]*[^\s`()\[\]\"'<>|;,.:!?])?)?"
END = r"(?![\w-])"
ONEDRIVE = r"/Library/CloudStorage/OneDrive(?:-Personal|\\? -\\? Personal)?"
SPACED_CATEGORIES = r"Clinical\\? and\\? Residency|Personal\\? Projects|Product\\? and\\? Hardware|Life\\? Admin"

PRIVATE_INFRA_PATTERNS = [
    InfraPattern(re.compile(rf"{HOME}/Workspaces{END}{TAIL}"), "workspace"),
    InfraPattern(
        re.compile(rf"{HOME}{ONEDRIVE}/Project\\? Vault{END}(?:/(?:{SPACED_CATEGORIES}))?{TAIL}"), "project-records"
    ),
    InfraPattern(re.compile(rf"{HOME}{ONEDRIVE}{END}{TAIL}"), "synced-files"),
    InfraPattern(re.compile(rf"{HOME}/ProjectsRuntime{END}{TAIL}"), "runtime"),
    InfraPattern(re.compile(rf"{HOME}/Projects{END}{TAIL}"), "source"),
    InfraPattern(re.compile(rf"{HOME.replace('~|', '')}{TAIL}"), "home"),
]
# A bare product name is a finding, but only a person can reword the sentence around it.
STORAGE_NAME_RE = re.compile(r"OneDrive(?:-Personal| - Personal)?")
LINK_TARGET_RE = re.compile(r"(?:\]\(\s*<?|(?:href|src)=[\"']|^\s*\[[^\]]+\]:\s*<?)$", re.IGNORECASE)
