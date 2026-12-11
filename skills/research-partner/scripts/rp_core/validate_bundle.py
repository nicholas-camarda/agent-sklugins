from __future__ import annotations

from pathlib import Path
from typing import Any

from .peers import peer_skill_root, peer_skill_script
from .workspace import read_text

SKILL_NAME = "research-partner"

LANE_SKILLS = [
    "assess-literature-support",
    "design-robustness-tests",
    "inspect-analysis-artifacts",
    "review-documentation-consistency",
    "review-implementation-validity",
    "review-scientific-interpretation",
    "review-statistical-validity",
    "synthesize-review",
]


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
    """Check that this skill, its lane skills and its peer skills are present.

    `root` is the skill's `scripts/` directory.
    """
    skill_root = root.parent
    skills_dir = skill_root.parent
    skill_md = skill_root / "SKILL.md"
    skill_text = read_text(skill_md) if skill_md.exists() else ""

    checks = [
        {"name": "skill-md-exists", "passed": skill_md.exists()},
        {"name": "frontmatter-name", "passed": _frontmatter_name(skill_text) == SKILL_NAME},
        {"name": "directory-name", "passed": skill_root.name == SKILL_NAME},
        {
            "name": "default-flow",
            "passed": (
                "review-preflight" in skill_text
                and "documentation-wizard" in skill_text
                and "review-synthesizer" in skill_text
            ),
        },
        {
            "name": "docs-lane-dependency",
            "passed": (peer_skill_root("documentation-wizard") / "SKILL.md").exists(),
        },
        {
            "name": "workspace-governor-dependency",
            "passed": peer_skill_script("workspace-governor", "workspace_governor.py").exists(),
        },
        {"name": "workspace-handoff-docs", "passed": "workspace-governor" in skill_text},
    ]
    for lane in LANE_SKILLS:
        lane_md = skills_dir / lane / "SKILL.md"
        lane_text = read_text(lane_md) if lane_md.exists() else ""
        checks.append({"name": f"skill:{lane}", "passed": _frontmatter_name(lane_text) == lane})

    passed = all(check["passed"] for check in checks)
    return {"skill": SKILL_NAME, "passed": passed, "checks": checks}
