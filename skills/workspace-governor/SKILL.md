---
name: workspace-governor
description: Use when the user runs /workspace-governor to audit workspace layout, plan moves, or preview and run a publish.
disable-model-invocation: true
---

# Purpose

Runs only when invoked by name, because it can move files and publish. Use it to audit workspace paths, canonical research layout, public/private docs, migration plans and publish previews.

For canonical layout, safe-flow, and publish-flow details, read `references/workspace-policy.md`.

# Default Workflow

1. Prefer `assess --repo <path>` for a first non-mutating pass via `scripts/workspace_governor.py`. It prints a summary (questions, rewrite candidates, planned moves, counts) and writes the full assessment to the `full_report` path; open that file only for the detail a finding needs.
2. Run the full non-mutating assessment before pausing to discuss changes.
3. Surface classification, doc-contract, rewrite, move-plan, and publish-preview issues together.
4. Pause before mutating commands such as `apply` or `publish`.
5. Use `verify --manifest <json>` after any approved apply.

# Output Expectations

Report concrete path evidence, unresolved questions, publish risks, and verification steps. Do not merge destinations or silently rewrite files.
