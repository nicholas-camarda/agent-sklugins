---
name: research-partner
description: Use when asked to review an analysis, check whether results are defensible before sending to collaborators, or anticipate what a reviewer would ask. Not for code diffs or other people's papers.
---

# Research partner

A data-first review of one research analysis. You do the review yourself by reading the project; the helper script only maps the repository.

## 1. Map the project

Run `scripts/research_partner.py inventory --repo <repo>` for a JSON map of the project doc, scripts, notebooks, data-like folders and declared paths that do not exist. Then read, in order: the project `AGENTS.md` and `manifest.yaml`, `docs/methods.md` (goals table first), the latest run under `runtime/` (run record, results report, diagnostics workbooks), and whatever the user is about to send (results document, draft, abstract). If declared paths are missing or `runtime/` and the Project Vault disagree, resolve that before reviewing methods.

## 2. Pick the lanes the question needs

Run only the lanes that match the request; "is this ready to send?" usually needs stats, interpretation and documentation. A lane name can be passed as an argument, for example `/research-partner stats`.

- **implementation**: trace one result from raw input through joins, recoding, exclusions and endpoint definitions to the exported table or figure, and check the code does what `docs/methods.md` says.
- **stats**: estimand or prediction target; method fit to the data structure (clustering, censoring, competing events, sparse events); diagnostics actually reported; missing-data handling; calibration vs discrimination; unplanned tests.
- **interpretation**: claim type (descriptive, associational, causal, predictive), bias and measurement validity, generalizability, and wording stronger than the design supports.
- **documentation**: methods prose, README, captions and paths against the code and outputs; use the docs check in the `readme` skill for the mechanical part.
- **literature**: whether the method and setting are supported by peer-reviewed sources directly or only by analogy; cite only sources you have read.
- **robustness**: failure modes that would silently change a number, each with the smallest synthetic test that would catch it.

## 3. Report

One ranked list, most consequential first, duplicates across lanes merged. Each finding gives:

- **What**: the problem and the file, table or figure it appears in.
- **Evidence**: direct (seen in code, data or output), inference, or missing evidence.
- **Why it matters**: the concrete consequence for a reader or reviewer.
- **Check or fix**: the test, analysis or edit that settles it.

When the fix belongs in a diagnostics workbook, name [Diagnostics workbook](../diagnostics-workbook/SKILL.md) as the next step. When it changes a submitted manuscript, name [Manuscript revision](../manuscript-revision/SKILL.md).

End with what you did not check. Separate data reality, methodological limits, implementation choices, stale artifacts and genuine scientific limitations. Scientific choices go back to the user as questions with a recommended option; do not change the analysis during a review.

## Helper

- `inventory --repo <path>`: preflight map, JSON on stdout. Placeholder paths such as `<skill-name>` are ignored.
- `validate`: checks this skill's files and its peer skills.
