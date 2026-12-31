from __future__ import annotations

from pathlib import Path

CURRENT_SKILL_ROOT = Path(__file__).resolve().parents[2]


def peer_skill_root(skill_name: str) -> Path:
    """Return the sibling skill directory next to this skill."""
    return CURRENT_SKILL_ROOT.parent / skill_name
