from __future__ import annotations

import os
import subprocess
from pathlib import Path


def run_git(root: Path, *args: str) -> list[str]:
    """Run Git on `root` and return its NUL-separated output, or nothing when Git fails.

    Variables such as GIT_DIR, which a Git hook would pass on, are ignored.
    """
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, env=env)
    return [os.fsdecode(item) for item in proc.stdout.split(b"\0") if item] if proc.returncode == 0 else []


def without_ignored(root: Path, rel_paths: list[str]) -> list[str]:
    """Drop files under the root runtime/ folder and files Git ignores. Without Git, only runtime/ is dropped."""
    listed = run_git(root, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--directory")
    files = {path for path in listed if not path.endswith("/")}
    folders = ("runtime/", *(path for path in listed if path.endswith("/")))
    return [rel for rel in rel_paths if rel not in files and not rel.startswith(folders)]


def repo_homes(root: Path) -> tuple[str, ...]:
    """Return this repo's location below the home folder, and its main checkout's when it is a worktree."""
    folders = {root.resolve()}
    if (root / ".git").is_file():
        for line in run_git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"):
            common = Path(line.strip())
            if common.name == ".git":
                folders.add(common.parent.resolve())
    home = Path.home().resolve()
    inside = [f"/{folder.relative_to(home).as_posix()}" for folder in folders if folder.is_relative_to(home)]
    return tuple(sorted(inside, key=len, reverse=True))
