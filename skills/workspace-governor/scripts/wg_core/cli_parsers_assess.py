from __future__ import annotations

import argparse
from datetime import datetime

from .classify import PROJECT_KINDS

KIND_HELP = f"Optional override: {', '.join(PROJECT_KINDS)} or general"


def add_assess_parsers(subparsers: argparse._SubParsersAction) -> None:
    assess_parser = subparsers.add_parser("assess", help="Run the full non-mutating assessment pass for one repo")
    assess_parser.add_argument("--repo", required=True, help="Path to the repository to assess")
    assess_parser.add_argument("--kind", help=KIND_HELP)
    assess_parser.add_argument(
        "--classify",
        action="append",
        help="Explicit classification, e.g. project=personal_project or project=research",
    )
    assess_parser.add_argument(
        "--snapshot-id",
        default=format(datetime.now().date(), "%Y-%m-%d"),
        help="Snapshot identifier for the cloud publish folder",
    )
    assess_parser.add_argument(
        "--output",
        help="Full assessment JSON path (default: system temp folder); stdout gets a summary",
    )

    dry_run_parser = subparsers.add_parser(
        "dry-run",
        help="Inspect one repo and list layout questions and old paths",
    )
    dry_run_parser.add_argument("--repo", required=True, help="Path to the repository to inspect")
    dry_run_parser.add_argument("--kind", help=KIND_HELP)
    dry_run_parser.add_argument(
        "--classify",
        action="append",
        help="Explicit classification, e.g. project=personal_project or project=research",
    )
    dry_run_parser.add_argument("--output", help="Write dry-run JSON to this path")
