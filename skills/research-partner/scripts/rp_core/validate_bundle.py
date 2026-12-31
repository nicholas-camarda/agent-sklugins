from __future__ import annotations

from pathlib import Path
from typing import Any

from .inventory_declared import read_text
from .peers import peer_skill_root

SKILL_NAME = "research-partner"

def _frontmatter_name(text: str) -> str | None:
    """Return the `name` value from SKILL.md frontmatter, or None."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:]:
        if line.strip() == "---":
            return None
        if line.startswith("name:"):
            return line.split(":", 1)[1].strip()
    return None


def validate_skill(root: Path) -> dict[str, Any]:
    """Check that this skill and its peer skills are present.

    `root` is the skill's `scripts/` directory.
    """
    skill_root = root.parent
    skill_md = skill_root / "SKILL.md"
    skill_text = read_text(skill_md) if skill_md.exists() else ""

    checks = [
        {"name": "skill-md-exists", "passed": skill_md.exists()},
        {"name": "frontmatter-name", "passed": _frontmatter_name(skill_text) == SKILL_NAME},
        {"name": "directory-name", "passed": skill_root.name == SKILL_NAME},
        {"name": "procedure-documented", "passed": "## 2. Pick the lanes" in skill_text and "inventory" in skill_text},
        {
            "name": "docs-lane-dependency",
            "passed": (peer_skill_root("readme") / "scripts" / "check_docs.py").exists(),
        },
    ]

    passed = all(check["passed"] for check in checks)
    return {"skill": SKILL_NAME, "passed": passed, "checks": checks}
