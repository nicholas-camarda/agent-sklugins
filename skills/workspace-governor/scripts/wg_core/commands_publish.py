from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from .publish_report import build_publish_report


def preview_status(report: dict[str, Any]) -> str:
    """Return ok only when a real runtime folder was read, so an empty list is never mistaken for clean."""
    runtime = report["publish_candidates"]
    if runtime["is_link"]:
        return "runtime-is-a-link"
    return "ok" if runtime["exists"] else "runtime-not-found"


def publish_preview(args: argparse.Namespace) -> dict[str, Any]:
    """List the runtime files a person could choose to publish. Nothing is copied or rewritten."""
    repo_root = Path(args.repo).expanduser().resolve()
    if not repo_root.exists():
        raise FileNotFoundError(f"Repo path does not exist: {repo_root}")
    report = build_publish_report(repo_root, args.snapshot_id)
    return {"command": "publish-preview", "status": preview_status(report), **report}
