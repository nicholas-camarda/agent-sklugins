from __future__ import annotations

from pathlib import Path
from typing import Any

from .publish_deny import path_denied, relative_to_runtime


def iter_publish_candidates(runtime_root: Path, denylist: list[str]) -> dict[str, Any]:
    """Sort runtime files into candidates for a person to choose from, and skipped files.

    A candidate is only a file no rule excludes. It can still hold patient data, so the list is
    never permission to copy. Links are skipped because they can point outside the project.
    """
    candidates: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    for path in sorted(runtime_root.rglob("*")) if runtime_root.exists() else []:
        if path.is_dir() and not path.is_symlink():
            continue
        rel = relative_to_runtime(path, runtime_root)
        item = {"source_path": str(path), "relative_path": rel, "bytes": path.lstat().st_size}
        if path.is_symlink() or path_denied(rel, denylist):
            skipped.append(item)
        else:
            candidates.append(item)
    return {
        "runtime_root": str(runtime_root),
        "exists": runtime_root.exists(),
        "candidates": candidates,
        "skipped": skipped,
    }
