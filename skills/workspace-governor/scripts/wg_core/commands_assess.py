from __future__ import annotations

import argparse
import tempfile
from pathlib import Path
from typing import Any

from .commands_dry_run import dry_run
from .commands_publish import preview_status
from .git_io import refuse_overwrite, write_json
from .paths import normalized_project_slug, now_stamp
from .paths_topology import main_checkout
from .publish_report import build_publish_report
from .roots import PROJECT_VAULT_ROOT, WORKSPACES_ROOT

SUMMARY_ITEMS = 10


def assessment_outcome(
    rewrite_count: int,
    publish_requires_doc_review: bool,
    doc_contract_passed: bool,
) -> tuple[str, str]:
    """Return the most important finding and the next step for it."""
    if rewrite_count > 0:
        return "rewrite-review-needed", "review the old paths found in project files"
    if publish_requires_doc_review:
        return "publish-doc-review-needed", "review private paths and unread files in public docs"
    if not doc_contract_passed:
        return "doc-contract-missing", "add the missing README or AGENTS.md"
    return "no-issues-found", "no action is needed"


def publish_preview_report(repo_root: Path, snapshot_id: str, dry_run_report: dict[str, Any]) -> dict[str, Any]:
    if dry_run_report["proposed_cloud_home"] is None:
        return {
            "command": "publish-preview",
            "status": "not-applicable",
            "requires_doc_review": False,
            "publish_candidates": {"candidates": [], "skipped": []},
            "message": "An unmanaged repository needs an explicit cloud_home before publish preview is available.",
        }
    report = build_publish_report(repo_root, snapshot_id, dry_run_report["profile_guess"])
    return {"command": "publish-preview", "status": preview_status(report), **report}


def assess(args: argparse.Namespace) -> dict[str, Any]:
    """Run every read-only check on one repo. Other projects are never scanned."""
    dry_run_report = dry_run(argparse.Namespace(repo=args.repo, kind=args.kind, classify=args.classify))
    repo_root = Path(dry_run_report["repo_root"])
    preview = publish_preview_report(repo_root, args.snapshot_id, dry_run_report)
    rewrite_count = len(dry_run_report["rewrite_candidates"])
    doc_contract_passed = dry_run_report["doc_contract"]["passed"]
    outcome, next_step = assessment_outcome(rewrite_count, preview["requires_doc_review"], doc_contract_passed)
    return {
        "command": "assess",
        "status": "ok",
        "generated_at": now_stamp(),
        "repo_root": str(repo_root),
        "repo_slug": normalized_project_slug(repo_root),
        "dry_run": dry_run_report,
        "publish_preview": preview,
        "summary": {
            "dry_run_question_count": len(dry_run_report["questions"]),
            "dry_run_rewrite_candidate_count": rewrite_count,
            "doc_contract_passed": doc_contract_passed,
            "publish_requires_doc_review": preview["requires_doc_review"],
            "publish_candidate_count": len(preview["publish_candidates"]["candidates"]),
            "skipped_publish_candidate_count": len(preview["publish_candidates"]["skipped"]),
            "assessment_outcome": outcome,
            "next_step": next_step,
        },
    }


def default_assess_path(repo_root: Path) -> Path:
    """Return the default location for the full assessment: the system temp folder, outside the repo."""
    return Path(tempfile.gettempdir()) / "workspace-governor" / repo_root.name / "assess.json"


def assess_command(args: argparse.Namespace) -> dict[str, Any]:
    """Run assess, write the full payload to a file and return a summary that points to it."""
    repo_root = Path(args.repo).expanduser().resolve()
    output = Path(args.output).expanduser().resolve() if args.output else default_assess_path(repo_root)
    if args.output:
        refuse_overwrite(output)
        protected = (repo_root, main_checkout(repo_root), WORKSPACES_ROOT, PROJECT_VAULT_ROOT)
        if any(output.is_relative_to(folder.resolve()) for folder in protected):
            raise ValueError(f"Output must be outside every project and the Project Vault: {output}")
    payload = assess(args)
    write_json(output, payload)
    dry_run_report = payload["dry_run"]
    return {
        "command": "assess",
        "status": payload["status"],
        "repo_root": payload["repo_root"],
        "full_report": str(output),
        "summary": payload["summary"],
        "questions": dry_run_report["questions"],
        "first_rewrite_candidates": dry_run_report["rewrite_candidates"][:SUMMARY_ITEMS],
        "publish_preview_status": payload["publish_preview"]["status"],
    }
