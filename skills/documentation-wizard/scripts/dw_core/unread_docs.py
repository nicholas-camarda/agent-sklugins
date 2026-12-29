from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .files_git import without_ignored
from .files_public import is_public_doc, public_doc_surfaces, relative


def linked_doc_folders(root: Path) -> list[str]:
    """List linked folders at or below docs/. The file walk never follows them."""
    docs = root / "docs"
    if docs.is_symlink():
        return ["docs"]
    found = [
        relative(Path(folder, name), root)
        for folder, names, _ in os.walk(docs)
        for name in names
        if Path(folder, name).is_symlink()
    ]
    return without_ignored(root, sorted(rel for rel in found if is_public_doc(f"{rel}/doc.md")))


def find_unread_docs(root: Path) -> list[dict[str, Any]]:
    """Return one finding per public doc location that could not be checked, so it never looks clean."""
    reasons = {rel: "it is a linked folder" for rel in linked_doc_folders(root)}
    for rel in public_doc_surfaces(root):
        if b"\0" in (root / rel).read_bytes():
            reasons[rel] = "it is not UTF-8 text (possibly UTF-16)"
    return [
        {
            "kind": "unread-doc",
            "severity": "P1",
            "evidence_basis": "Missing",
            "doc_ref": f"{rel}:1",
            "source_ref": "public-doc-policy",
            "message": f"Public docs at `{rel}` were not checked: {reason}.",
            "impact": "Private paths or outdated instructions there would go unnoticed.",
            "patch_direction": f"Check `{rel}` by hand, or convert it to UTF-8 files inside the repo.",
        }
        for rel, reason in reasons.items()
    ]
