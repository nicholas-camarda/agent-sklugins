---
name: reconcile
description: Use when the user asks whether finished work meets its acceptance criteria, or to compare results with the plan, resolve conflicting reports, check earlier evidence or preview which merged workspaces and local branches can be removed.
---

# Reconcile

Answer **“What can we honestly check off, and what changes because of it?”** Lead with the most consequential discrepancy or the verified outcome. For a single disputed claim, focus on that claim.

For a bare `$reconcile` or `/reconcile` in a Git project, review outcomes and include a read-only cleanup preview. For a preview-only request, go straight to the preview. For a narrower evidence question, stay on that question.

For Git round reviews and restarts, [classify unfinished work](references/consolidation.md) before recommending assignments. Propose dispositions only.

## Review outcomes

1. Recover the original goal, scope, completion criteria and decisions. Check Git status first where relevant. Read the current record and work products. Match checks, reviews and delivery evidence to the versions and inputs they cover.
2. Compare each material promise with the strongest direct evidence. Identify verified, partial, failed, transferred, superseded or unknown work as appropriate. Follow transfers to their destination. A completed investigation can establish that a repair is still needed.
3. Resolve contradictory claims at their source. Check for omitted cases, mismatched conditions, skipped checks, stale versions, unused outputs and changes to which examples were included. Distinguish execution success from support for a conclusion. Reuse valid evidence and identify exactly what requires rechecking.
4. Explain what stays closed, should reopen, is ready or should be reconsidered. Give a reason, owner and smallest useful next check for open work. Make clear what is recommended versus actually changed.
5. For a standalone review, present proposed corrections without writing. When authorized to update the record, re-read it first, preserve concurrent edits and use the required privacy checks and approved sender. Keep unresolved obligations visible in the active work record, link transfers and date significant corrections. Verify the saved state. If no tracker exists, report that gap and point to explicit tracking setup.

State any outstanding independent review requirement and which changed evidence needs that review. Reconciliation never launches another round, engages additional reviewers, releases a result or deletes work.

## Preview cleanup

Check Git status first. Read the shared [eligibility checks](../cleanup/references/eligibility.md) relative to this skill's resolved directory. Keep the preview read-only. Report workspace removal and branch deletion separately. Distinguish completed work from unique commit history. For verified squashes and separately authorized idle work, report the workspace decision and either the recoverable local archive destination or the reason to retain the branch. Never create archives in a preview. Flag any unused shell that cleanup would close. List protected and unverified items with reasons. If the checklist or required evidence is unavailable, report the gap and leave affected items unverified.

Stop after reporting. Never invoke cleanup, close sessions, remove files or delete branches, even when the same message asks for removal. That request does not authorize it here. Give the exact `$cleanup` or `/cleanup` line to send, which rechecks each item before removing it.
