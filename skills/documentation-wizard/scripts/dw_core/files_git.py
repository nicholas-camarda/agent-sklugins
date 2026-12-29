from __future__ import annotations

import os
import subprocess
from pathlib import Path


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
