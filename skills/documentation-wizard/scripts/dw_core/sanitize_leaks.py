from __future__ import annotations

from pathlib import Path
from typing import Any

from .files import public_doc_surfaces
from .sanitize_matches import PrivateMatch, scan_text
from .sanitize_replace import DocContext, repo_homes


def leak_finding(rel_path: str, line_number: int, match: PrivateMatch) -> dict[str, Any]:
    """Describe one private location found in a public doc."""
    if match.replacement is None:
        direction = f"Edit `{match.text}` in {rel_path} by hand; it has no safe automatic replacement."
    else:
        direction = (
            f"Replace `{match.text}` with `{match.replacement}` in {rel_path} "
            "and keep the concrete path in AGENTS.md or internal docs."
        )
    return {
        "kind": "private-infra-leak",
        "severity": "P1",
        "evidence_basis": "Direct",
        "doc_ref": f"{rel_path}:{line_number}",
        "source_ref": "public-doc-policy",
        "message": f"Public doc exposes maintainer-specific infrastructure detail `{match.text}`.",
        "impact": "Collaborators see maintainer-only storage topology instead of portable setup guidance.",
        "patch_direction": direction,
        "replacement": match.replacement,
    }


def find_private_infra_leaks(root: Path) -> list[dict[str, Any]]:
    """Return one finding per private location. An unreadable doc raises, so it never looks clean."""
    homes = repo_homes(root)
    unique: dict[tuple[str, str], dict[str, Any]] = {}
    for rel_path in public_doc_surfaces(root):
        doc = root / rel_path
        text = doc.read_bytes().decode("utf-8", errors="replace")
        for line_number, _, matches in scan_text(text, DocContext(root, doc, homes)):
            for match in matches:
                finding = leak_finding(rel_path, line_number, match)
                unique.setdefault((finding["doc_ref"], finding["message"]), finding)
    return list(unique.values())
