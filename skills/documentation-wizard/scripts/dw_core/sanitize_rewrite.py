from __future__ import annotations

from pathlib import Path
from typing import Any

from .files import public_doc_surfaces
from .sanitize_matches import find_private_matches
from .sanitize_replace import repo_names


def rewrite_text(text: str, names: set[str], root: Path, doc: Path) -> tuple[str, list[dict[str, Any]], list[dict]]:
    """Return the new text, the replacements made and the matches a person must edit."""
    lines: list[str] = []
    replacements: list[dict[str, Any]] = []
    manual: list[dict[str, Any]] = []
    for number, line in enumerate(text.splitlines(keepends=True), start=1):
        for match in reversed(find_private_matches(line, names, root, doc)):
            if match.replacement is None:
                manual.append({"line": number, "matched": match.text})
                continue
            replacements.append({"line": number, "matched": match.text, "replacement": match.replacement})
            line = line[: match.start] + match.replacement + line[match.end :]
        lines.append(line)
    return "".join(lines), replacements, manual


def sanitize_public_docs(root: Path, write: bool = False) -> dict[str, Any]:
    """Preview or apply replacements of private paths in public docs.

    Files that are not UTF-8, and links to other files, are reported and never written.
    """
    names = repo_names(root)
    rewrites: list[dict[str, Any]] = []
    manual_edits: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    for rel_path in public_doc_surfaces(root):
        doc = root / rel_path
        if doc.is_symlink():
            skipped.append({"path": rel_path, "reason": "symbolic link"})
            continue
        try:
            original = doc.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            skipped.append({"path": rel_path, "reason": "not UTF-8"})
            continue
        updated, replacements, manual = rewrite_text(original, names, root, doc)
        manual_edits.extend({"path": rel_path, **item} for item in manual)
        if not replacements:
            continue
        rewrites.append({"path": rel_path, "changed": True, "write": write, "replacements": replacements})
        if write:
            doc.write_bytes(updated.encode("utf-8"))
    return {
        "repo_root": str(root),
        "write": write,
        "changed_files": len(rewrites),
        "rewrites": rewrites,
        "manual_edits": manual_edits,
        "skipped_files": skipped,
    }
