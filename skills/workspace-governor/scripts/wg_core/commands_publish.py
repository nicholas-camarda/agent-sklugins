from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from .git_io import write_json
from .publish_report import build_publish_report


def publish_preview(args: argparse.Namespace) -> dict[str, Any]:
    """List the runtime files a person could choose to publish. Nothing is copied or rewritten."""
    repo_root = Path(args.repo).expanduser().resolve()
    if not repo_root.exists():
        raise FileNotFoundError(f"Repo path does not exist: {repo_root}")
    payload = {"command": "publish-preview", "status": "ok", **build_publish_report(repo_root, args.snapshot_id)}
    if args.output:
        write_json(Path(args.output), payload)
    return payload
