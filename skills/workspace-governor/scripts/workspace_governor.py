#!/usr/bin/env python3
"""Read-only checks of a workspace repo: layout, private paths in docs, and publish candidates."""

from __future__ import annotations

import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from wg_core import _host
from wg_core.cli import build_parser, command_payload
from wg_core.commands_assess import assess
from wg_core.commands_publish import publish_preview
from wg_core.destination import (
    build_dry_run_questions,
    immediate_root_label,
    rewrite_candidates,
    suggested_destination,
)
from wg_core.docs_bridge import doc_policy_report, ensure_dual_doc_contract
from wg_core.metadata import infer_project_profile
from wg_core.metadata_parse import slugify
from wg_core.paths import (
    configured_cloud_home,
    configured_publish_root_name,
    configured_runtime_home,
    configured_source_home,
    default_cloud_home,
    normalized_project_slug,
    project_publish_denylist,
)
from wg_core.planning import build_dry_run_plan
from wg_core.skill_validate import validate_skill


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        payload = command_payload(args)
    except Exception as exc:  # noqa: BLE001
        payload = {"command": getattr(args, "command", None), "status": "failed", "error": str(exc)}
        json.dump(payload, sys.stdout, indent=2)
        sys.stdout.write("\n")
        raise SystemExit(1) from exc
    json.dump(payload, sys.stdout, indent=2)
    sys.stdout.write("\n")


_host.bind(sys.modules[__name__])

if __name__ == "__main__":
    main()
