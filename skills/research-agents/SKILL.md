---
name: research-agents
description: Use when creating, auditing, or updating AGENTS.md files for research or analysis repositories, especially when project paths, data contracts, estimands, outputs, and scientific validity need to be made explicit.
---

# Research AGENTS

Create and maintain evidence-backed `AGENTS.md` files for research and analysis repositories. Treat the file as a current operating contract, not a history or migration log.

## Source-first workflow

Inspect read-only sources in this order:

1. Workspace `manifest.yaml` and any `analysis_registry.yaml`.
2. Repository tree, `.gitignore`, README, scripts, tests and configuration.
3. Dataset dictionaries, analysis plans, methods notes and published artifacts.
4. Runtime outputs and validation logs when they are available and authorized.

Do not read raw patient-level data unless the task explicitly requires it. Never copy identifiers into `AGENTS.md`, README files, generated reports or skill resources.

When a dataset dictionary exists, preserve its user-authored structure and keep a type/coding field that distinguishes raw storage type from analytical role, observed levels and missingness. Record binary `FALSE/0` or reference-level coding only when it is verified from code, data or source documentation. Do not infer factor levels or defaults from numeric appearance.

## Fact classification

Classify every proposed statement as one of:

- **Global preference:** stable user or repository-wide research guidance.
- **Path truth:** a path or boundary verified from the manifest and filesystem.
- **Scientific definition:** a unit, cohort, endpoint, estimand or limitation supported by project documents or verified data relationships.
- **Implementation contract:** a command, filename, dependency, output or test verified from code and documentation.
- **Unknown or conflict:** missing, contradictory or inference-dependent information.

Unknowns and conflicts become explicit review items. The skill does not guess, invent estimands, or use filenames as clinical evidence.

## Draft and audit workflow

1. Inventory the sources and current `AGENTS.md`; note the repository root and the canonical source/runtime/publication boundaries.
2. Draft from [references/contract-template.md](references/contract-template.md), filling only verified facts and stable global preferences.
3. Include project structure, workspace/recovery, dependencies/execution, scientific scope, data/output handling, deliverable diagnostics, validation, documentation/review and runtime pitfalls when relevant.
4. Keep commands and paths executable as written. Check script names, output names, working-directory assumptions, dependency declarations and `.gitignore` behavior against the repository.
5. Preserve existing user-managed or generated blocks unless the user explicitly asks to change them.
6. Produce a reviewable diff plus a short fact ledger containing sources, conflicts and unresolved items. Never silently replace `AGENTS.md`.
7. After explicit user confirmation, apply the accepted changes and promote repeated confirmed corrections into the shared template only when they generalize beyond one project.

## Research validity rules

- Inspect actual data flow, runtime artifacts and code before giving generic methodological advice.
- Distinguish descriptive, associational, causal and predictive claims.
- Do not conflate discrimination, calibration, significance, practical importance, internal validation or external validity.
- State the target estimand or prediction target when it is known; mark it unresolved when it is not.
- Preserve denominator units, missingness, censoring, competing events and endpoint timing limitations.
- Keep dataset dictionaries explicit about storage type, analytical role, observed levels, missingness and verified reference/zero coding.
- Report discrepancies rather than silently rewriting source data or adding fallback paths.
- Keep public README content to current verified behavior; keep private paths and interpretation in local instructions.

## Deliverable diagnostics

- Inspect scientific tables/figures and their producing result objects. Draft a reviewable map from each result family to its deliverables, one shared Excel (`.xlsx`) diagnostic workbook, and the generation command. Consolidate related families where appropriate; avoid deep folders and duplicate technical exports.
- Specify named sheets for method/coding, denominators/sample flow, applicable assumptions and numerical diagnostics, warnings/limitations, and artifact/run provenance, following the contract template. State the reported effect measure, units, contrast direction/reference and plain-language interpretation beside the method; verify they match the fitted model and displayed deliverable (for example, a hazard ratio is not a fixed-time risk ratio). Generate workbooks reproducibly from the same run's aggregate result objects and verified export metadata; reference the shared run record rather than copying provenance into every workbook.
- Keep diagnostics as generated runtime artifacts within the project's accepted output/privacy boundaries. Preserve its estimands, eligibility, coding and unresolved definitions; do not export patient records, identifiers, individual residuals or fitted objects.
- Distinguish execution/export checks from scientific assumptions. Leave unperformed checks unassessed, explain inapplicable checks, and retain warnings and limitations. Do not prescribe generic clinical rules or model thresholds, certify validity from execution success, or add model rescues/fallbacks.
- Prefer an established standard Excel writer and small explicit calls in the existing reporting workflow. Require mapped companions and evidence before verified full-run completion; an analysis/export failure must not become a successful empty or partial companion.
- Include a fact ledger and focused verification plan: read back named sheets and aggregate values, reconcile denominators/coding, check artifact/run mapping and export metadata, and verify privacy and failure on missing required evidence. Record rendered readability review separately; workbook generation does not certify visual quality.

## Output contract

For a generation request, return:

1. the proposed `AGENTS.md` diff or draft;
2. the fact ledger with source locations;
3. unresolved conflicts and questions;
4. validation results for paths, commands, filenames and output locations;
5. a concise list of changes that require explicit confirmation.

For deliverable-diagnostic work, also include the proposed result-family/workbook map and focused verification plan.

For an audit request, return the same evidence and identify stale, unsupported, contradictory or overly broad instructions. Do not add compatibility hacks or silent failovers to make a documented command pass.
