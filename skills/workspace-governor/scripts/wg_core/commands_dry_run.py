from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from .classify import parse_classifications, parse_repo_kind
from .git_io import write_json
from .metadata_profile import infer_project_profile
from .planning import build_dry_run_plan


def dry_run(args: argparse.Namespace) -> dict[str, Any]:
    """Inspect one repo and return its layout, documentation and path findings without changing it."""
    repo_root = Path(args.repo).expanduser().resolve()
    if not repo_root.exists():
        raise FileNotFoundError(f"Repo path does not exist: {repo_root}")
    classifications = parse_classifications(args.classify or [])
    profile = infer_project_profile(repo_root, repo_root.name)
    if args.kind:
        profile["profile_guess"] = parse_repo_kind(args.kind)
    report = build_dry_run_plan(repo_root, profile, classifications)
    if args.output:
        write_json(Path(args.output), report)
    return report
