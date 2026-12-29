from __future__ import annotations

from pathlib import Path
from typing import Any

from .files import public_doc_surfaces
from .sanitize_matches import scan_text
from .sanitize_replace import DocContext, repo_homes


def rewrite_text(text: str, context: DocContext) -> tuple[str, list[dict[str, Any]], list[dict[str, Any]]]:
    """Return the new text, the replacements made and the matches a person must edit."""
    lines: list[str] = []
    replacements: list[dict[str, Any]] = []
    manual: list[dict[str, Any]] = []
    for number, line, matches in scan_text(text, context):
        for match in reversed(matches):
            if match.replacement is None:
                manual.append({"line": number, "matched": match.text})
                continue
            replacements.append({"line": number, "matched": match.text, "replacement": match.replacement})
            line = line[: match.start] + match.replacement + line[match.end :]
        lines.append(line)
    return "".join(lines), replacements, manual


def sanitize_public_docs(root: Path, write: bool = False) -> dict[str, Any]:
    """Preview or apply replacements of private paths in public docs.

    Symbolic links and files that are not UTF-8 are reported and never written.
    """
    homes = repo_homes(root)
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
        updated, replacements, manual = rewrite_text(original, DocContext(root, doc, homes))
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
