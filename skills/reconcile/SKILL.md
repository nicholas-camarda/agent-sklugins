---
name: reconcile
description: Use when the user asks whether finished work is really done or meets its acceptance criteria, or to compare results with the plan, resolve conflicting reports or check earlier evidence. Not for deciding which workspaces or branches to remove.
---

# Reconcile

Answer **“What can we honestly check off, and what changes because of it?”** Lead with the most consequential discrepancy or the verified outcome. For a single disputed claim, focus on that claim.

Judge the work, not the report. If this chat did the work, say so, then check each result as if someone else had done it: open the files and rerun the smallest check that could fail. When a mistake would be costly, recommend repeating the review in a fresh chat.

For Git round reviews and restarts, [classify unfinished work](references/consolidation.md) before recommending assignments. Propose dispositions only.

## Review outcomes

1. Recover the original goal, scope, completion criteria and decisions. Check Git status first where relevant. Read the current record and work products. Match checks, reviews and delivery evidence to the versions and inputs they cover.
2. Compare each material promise with the strongest direct evidence. Identify verified, partial, failed, transferred, superseded or unknown work as appropriate. Follow transfers to their destination. A completed investigation can establish that a repair is still needed.
3. Resolve contradictory claims at their source. Check for omitted cases, mismatched conditions, skipped checks, stale versions, unused outputs and changes to which examples were included. Distinguish execution success from support for a conclusion. Reuse valid evidence and identify exactly what requires rechecking.
4. Explain what stays closed, should reopen, is ready or should be reconsidered. Give a reason, owner and smallest useful next check for open work. Make clear what is recommended versus actually changed.
5. For a standalone review, present proposed corrections without writing. When authorized to update the record, re-read it first, preserve concurrent edits and use the required privacy checks and approved sender. Keep unresolved obligations visible in the active work record, link transfers and date significant corrections. Verify the saved state. If no tracker exists, report that gap and point to explicit tracking setup.

State any outstanding independent review requirement and which changed evidence needs that review. Reconciliation never launches another round, engages additional reviewers, releases a result or deletes work, even when the same message asks. Give the `$execute` or `/execute` line to send instead. For leftover workspaces and branches point to `$cleanup dry run` or `/cleanup dry run` in one line and do not assess them here.
