from __future__ import annotations

from pathlib import Path
from typing import Any

from .files import read_text

SKILL_NAME = "documentation-wizard"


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
    """Check that this skill's files are present and consistent.

    `root` is the skill's `scripts/` directory.
    """
    skill_root = root.parent
    skill_md = skill_root / "SKILL.md"
    skill_text = read_text(skill_md) if skill_md.exists() else ""

    checks = [
        {"name": "skill-md-exists", "passed": skill_md.exists()},
        {"name": "frontmatter-name", "passed": _frontmatter_name(skill_text) == SKILL_NAME},
        {"name": "directory-name", "passed": skill_root.name == SKILL_NAME},
    ]
    passed = all(check["passed"] for check in checks)
    return {"skill": SKILL_NAME, "passed": passed, "checks": checks}
