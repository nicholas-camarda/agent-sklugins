from __future__ import annotations

import json
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

TOP_FINDINGS = 10


def default_report_path(root: Path) -> Path:
    """Return the default location for a full report: the system temp folder, outside the repo."""
    return Path(tempfile.gettempdir()) / "documentation-wizard" / root.name / "report.json"


def write_report(report: dict[str, Any], output: Path) -> None:
    """Write the full report as JSON to a new file outside the repo, creating parent folders."""
    root = Path(report["repo_root"])
    if output.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Output must be outside the repo: {output}")
    if output != default_report_path(root) and output.exists():
        if not output.is_file() or output.stat().st_size > 0:
            raise FileExistsError(f"Output already exists; choose a new file: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def summarize_report(report: dict[str, Any], output: Path) -> dict[str, Any]:
    """Return counts by kind and the first findings, with the path to the full report."""
    findings = report["findings"]
    return {
        "scope": report["scope"],
        "repo_root": report["repo_root"],
        "full_report": str(output),
        "finding_count": len(findings),
        "counts_by_kind": dict(Counter(item["kind"] for item in findings)),
        "top_findings": [
            {key: item.get(key) for key in ("kind", "severity", "doc_ref", "message")}
            for item in findings[:TOP_FINDINGS]
        ],
        "recommended_actions": report["recommended_actions"],
    }
