from __future__ import annotations

from pathlib import Path
from typing import Any

REVIEW_LANES = ["implementation", "stats", "interpretation", "documentation", "literature", "robustness"]

from .inventory_declared import collect_declared_paths, missing_declared_path_findings
from .inventory_scan import scan_repo_artifacts


def inventory_repo(root: Path) -> dict[str, Any]:
    project_doc = root / "AGENTS.md"
    registry = root / "analysis_registry.yaml"
    scripts, notebooks, data_dirs = scan_repo_artifacts(root)
    declared_paths = collect_declared_paths(project_doc, registry)
    findings = missing_declared_path_findings(declared_paths)

    if findings:
        recommended_actions = ["Resolve missing declared paths before running specialist review lanes."]
    else:
        recommended_actions = ["Proceed to specialist review lanes."]

    return {
        "scope": "analysis-review-preflight",
        "artifact_map": {
            "repo_root": str(root),
            "project_doc": str(project_doc) if project_doc.exists() else None,
            "analysis_registry": str(registry) if registry.exists() else None,
            "scripts_and_tests": sorted(scripts),
            "notebooks": sorted(notebooks),
            "data_like_dirs": sorted(data_dirs),
            "declared_paths": declared_paths,
        },
        "findings": findings,
        "direct_evidence_vs_inference": (
            "Inventory findings are grounded in the repo tree and declared project metadata."
        ),
        "required_tests_checks": [
            "Confirm that declared runtime and published-output paths match the actual environment.",
        ],
        "recommended_actions": recommended_actions,
        "lanes": REVIEW_LANES,
    }
