from __future__ import annotations

from pathlib import Path
from typing import Any

from .files import public_doc_surfaces, read_text
from .sanitize_matches import PrivateMatch, find_private_matches
from .sanitize_replace import repo_names


def leak_finding(rel_path: str, line_number: int, match: PrivateMatch) -> dict[str, Any]:
    """Describe one private location found in a public doc."""
    if match.replacement is None:
        direction = f"Edit `{match.text}` in {rel_path} by hand; no safe automatic replacement exists."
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
    names = repo_names(root)
    unique: dict[tuple[str, str], dict[str, Any]] = {}
    for rel_path in public_doc_surfaces(root):
        doc = root / rel_path
        for line_number, line in enumerate(read_text(doc).splitlines(), start=1):
            for match in find_private_matches(line, names, root, doc):
                finding = leak_finding(rel_path, line_number, match)
                unique.setdefault((finding["doc_ref"], finding["message"]), finding)
    return list(unique.values())
