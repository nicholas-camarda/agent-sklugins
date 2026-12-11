#!/usr/bin/env python3
"""Helper CLI for research-partner."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from rp_core.inventory import inventory_repo as _inventory_repo
from rp_core.peers import peer_skill_script
from rp_core.validate_bundle import validate_skill
from rp_core.workspace import (
    default_workspace_path_review,
    parse_declared_path,
    run_workspace_governor_dry_run,
)

def inventory_repo(repo_root: Path) -> dict:
    return _inventory_repo(repo_root, workspace_handoff=run_workspace_governor_dry_run)


def main() -> None:
    parser = argparse.ArgumentParser(description="research-partner helper")
    subparsers = parser.add_subparsers(dest="command", required=True)

    inventory_parser = subparsers.add_parser("inventory", help="Inventory repo artifacts before review")
    inventory_parser.add_argument("--repo", required=True)

    subparsers.add_parser("validate", help="Validate skill files")

    args = parser.parse_args()
    if args.command == "inventory":
        payload = inventory_repo(Path(args.repo).expanduser().resolve())
    else:
        payload = validate_skill(Path(__file__).resolve().parent)
    json.dump(payload, sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
