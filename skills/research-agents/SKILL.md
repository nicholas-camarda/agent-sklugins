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
3. Include project structure, workspace/recovery overrides, dependencies/execution, scientific scope, data/output handling, the diagnostics workbook map, validation and runtime pitfalls when relevant.
4. Keep commands and paths executable as written. Check script names, output names, working-directory assumptions, dependency declarations and `.gitignore` behavior against the repository.
5. Preserve existing user-managed or generated blocks unless the user explicitly asks to change them.
6. Produce a reviewable diff plus a short fact ledger containing sources, conflicts and unresolved items. Never silently replace `AGENTS.md`.
7. After explicit user confirmation, apply the accepted changes to this project only. Never edit the shared template while working on a project: its installed copy is live for every project. When a confirmed correction would help other projects, describe the proposed template change in the report. It goes through its own approval and pull request in the skills repository.

## What belongs in a project AGENTS.md

The global AGENTS.md is loaded in every session, so a project file holds only project-specific facts and the overrides that differ from it: paths, data authorization, scientific definitions and agreed numbers, commands, output layout and project pitfalls. Do not restate global rules (claim types, figure conventions, workspace layout, Git policy, README rules); when a project rule matches a global one, delete it from the project file. Workbook structure belongs to the `diagnostics-workbook` skill; a project file names only its result-family-to-workbook map and generation command.

## Output contract

For a generation request, return:

1. the proposed `AGENTS.md` diff or draft;
2. the fact ledger with source locations;
3. unresolved conflicts and questions;
4. validation results for paths, commands, filenames and output locations;
5. a concise list of changes that require explicit confirmation.

For deliverable-diagnostic work, also include the proposed result-family/workbook map, following the `diagnostics-workbook` skill.

For an audit request, return the same evidence and identify stale, unsupported, contradictory or overly broad instructions. Do not add compatibility hacks or silent failovers to make a documented command pass.
