#!/usr/bin/env python3
"""Helper CLI for documentation-wizard."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from dw_core.files import iter_files
from dw_core.interfaces import extract_interfaces
from dw_core.private_paths import find_private_paths
from dw_core.skill_validate import validate_skill
from dw_core.reporting import build_regression_check, build_report, inventory_docs
from dw_core.report_summary import default_report_path, summarize_report, write_report
from dw_core.unread_docs import find_unread_docs

# Compatibility exports for tests and downstream imports.
__all__ = [
    "build_report",
    "extract_interfaces",
    "find_private_paths",
    "inventory_docs",
    "iter_files",
    "validate_skill",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="documentation-wizard helper")
    subparsers = parser.add_subparsers(dest="command", required=True)

    inventory_parser = subparsers.add_parser(
        "inventory",
        help="List documentation surfaces and source-of-truth candidates",
    )
    inventory_parser.add_argument("--repo", required=True)

    interfaces_parser = subparsers.add_parser(
        "interfaces",
        help="Extract live CLI flags, config keys, and referenced paths",
    )
    interfaces_parser.add_argument("--repo", required=True)

    report_parser = subparsers.add_parser(
        "report",
        help="Write the full drift report to a file and print a summary",
    )
    report_parser.add_argument("--repo", required=True)
    report_parser.add_argument("--output", help="New file outside the repo (default: system temp folder)")

    regression_parser = subparsers.add_parser("regression-check", help="Generate a lightweight regression check")
    regression_parser.add_argument("--repo", required=True)
    regression_parser.add_argument(
        "--kind",
        required=True,
        choices=["cli-flags", "config-schema", "referenced-paths", "private-infra"],
    )

    private_parser = subparsers.add_parser(
        "private-paths",
        help="List every private path in public docs with a suggested replacement; edits nothing",
    )
    private_parser.add_argument("--repo", required=True)

    subparsers.add_parser("validate", help="Validate skill files")

    args = parser.parse_args()
    if args.command == "validate":
        payload = validate_skill(Path(__file__).resolve().parent)
    else:
        root = Path(args.repo).expanduser().resolve()
        if args.command == "inventory":
            payload = inventory_docs(root)
        elif args.command == "interfaces":
            payload = extract_interfaces(root)
        elif args.command == "report":
            output = Path(args.output).expanduser().resolve() if args.output else default_report_path(root)
            report = build_report(root)
            write_report(report, output)
            payload = summarize_report(report, output)
        elif args.command == "private-paths":
            keys = ("doc_ref", "message", "suggested_replacement")
            paths = [{key: item[key] for key in keys} for item in find_private_paths(root)]
            unread = [item["message"] for item in find_unread_docs(root)]
            payload = {"repo_root": str(root), "count": len(paths), "private_paths": paths, "unread": unread}
        else:
            kind_map = {
                "cli-flags": "cli-flags",
                "config-schema": "stale-config-key",
                "referenced-paths": "broken-referenced-path",
                "private-infra": "private-infra-leak",
            }
            payload = build_regression_check(root, kind_map[args.kind])
    json.dump(payload, sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
