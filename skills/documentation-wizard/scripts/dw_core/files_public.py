from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .files_constants import DOC_SUFFIXES, HIDDEN_DOC_SEGMENTS, NON_PUBLIC_SEGMENTS, PRIVATE_DOC_SEGMENTS
from .files_walk import iter_files


def relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def is_public_doc(rel_path: str) -> bool:
    rel = Path(rel_path)
    name = rel.name.lower()
    checks = [
        ".local." in name,
        any(part.startswith(".") for part in rel.parts[:-1]),
        any(part.lower() in HIDDEN_DOC_SEGMENTS for part in rel.parts),
        any(part.lower() in NON_PUBLIC_SEGMENTS for part in rel.parts),
        any(part.lower() in PRIVATE_DOC_SEGMENTS for part in rel.parts),
    ]
    return not any(checks)


def run_git(root: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    """Run Git on `root`, ignoring variables such as GIT_DIR that a Git hook would pass on."""
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, env=env)


def git_files(root: Path) -> set[str] | None:
    """Return this repo's own files: tracked, or new and not ignored. None outside a Git repository.

    Ignored files and the contents of submodules are left out. A Git error stops the run.
    """
    if run_git(root, "rev-parse", "--is-inside-work-tree").returncode != 0:
        return None
    listed = run_git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    listed.check_returncode()
    return {os.fsdecode(name) for name in listed.stdout.split(b"\0") if name}


def public_doc_surfaces(root: Path) -> list[str]:
    """List public docs. The root runtime/ folder holds run outputs, so its files are never included."""
    if not root.is_dir():
        raise NotADirectoryError(f"Not a folder: {root}")
    own_files = git_files(root)
    doc_surfaces = []
    for path in iter_files(root, DOC_SUFFIXES):
        rel = relative(path, root)
        if rel.startswith("docs/") or path.name.upper().startswith(("README", "CHANGELOG", "CONTRIBUTING", "SECURITY")):
            doc_surfaces.append(rel)
    public = [rel for rel in doc_surfaces if is_public_doc(rel) and not rel.startswith("runtime/")]
    return [rel for rel in public if own_files is None or rel in own_files]
