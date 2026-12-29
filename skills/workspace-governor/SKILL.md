---
name: workspace-governor
description: Use when the user runs /workspace-governor to check a project's workspace layout, private paths in its public docs, or which runtime files could be published.
disable-model-invocation: true
---

# Purpose

Check workspace paths, the standard research layout, the split between public and private docs, and publish candidates. Every command is read-only for the project. It never moves, copies, rewrites or publishes files.

For the standard layout and publishing rules, read `references/workspace-policy.md`.

# Default Workflow

1. Prefer `assess --repo <path>` for a first non-mutating pass via `scripts/workspace_governor.py`. It checks that one project, prints a summary (questions, old paths, counts) and writes the full assessment to the `full_report` path. Open that file only for the detail a finding needs.
2. Run the full non-mutating assessment before pausing to discuss changes.
3. Report layout, documentation, old-path and publish-candidate findings together.
4. Use `publish-preview --repo <path>` only to list files. A listed file can still hold patient data or identifiers. The list is not approval to publish.

# Moving or publishing

This skill has no command for either. If the user wants files published, show the exact files and destination, and get approval for that list each time. Then follow the project's own publishing procedure. Never treat an earlier approval, a rerun or a clean preview as approval.

# Output Expectations

Report concrete path evidence, unresolved questions, publish risks and what was not checked. Leave every fix to a separate, approved step.
