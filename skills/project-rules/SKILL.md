---
name: project-rules
description: Use when setting up or starting a new project folder, checking whether a project follows the usual folder layout (Workspaces, runtime, archive, Project Vault), or creating, auditing or updating a project's AGENTS.md or CLAUDE.md. Also use when the user asks whether the rules conflict, why agents are stuck or holding work back, or which holds are out of date. Covers software and research projects.
---

# Project rules

Set up a project's folders, and create, check and maintain its standing instructions, usually `AGENTS.md`. Treat that file as the current operating contract, not a history or migration log. It holds only what differs from the global instructions.

| Request | Do |
| --- | --- |
| Are the rules working? Why is work stuck? | Follow the [rule check](references/rule-check.md). Read-only. |
| Set up a new project, or check a project's folders | Follow [project setup](references/new-project.md). |
| Create or rewrite the file | Follow “Draft or update” below. |
| Audit the file | Verify its facts as below, then run the rule check. |
| Add or change one rule | Look for rules it contradicts, repeats or replaces, and for any circular wait it creates. Remove what it replaces in the same change. |

## Verify facts first

Inspect read-only sources in this order: `manifest.yaml` and any analysis registry; the repository tree, `.gitignore`, README, scripts, tests and configuration; for research, dictionaries, analysis plans, methods notes and published artifacts; then authorized runtime outputs and logs.

Do not read raw patient-level data unless the task explicitly requires it. Never copy identifiers into `AGENTS.md`, README files, reports or skill resources.

Classify every proposed statement:

- **Global preference:** stable guidance that applies everywhere. It belongs in the global file, not here.
- **Path truth:** a path or boundary verified from the manifest and filesystem.
- **Scientific definition:** a unit, cohort, endpoint, estimand or limitation supported by project documents or verified data relationships.
- **Implementation contract:** a command, filename, dependency, output or test verified from code and documentation.
- **Owner decision or hold:** who decided, when, and what ends it.
- **Unknown or conflict:** missing, contradictory or inferred. List it for review. Never guess, invent an estimand or treat a filename as clinical evidence.

## Draft or update

1. Inventory the sources and the current file. Note the repository root and the source, runtime and publication boundaries.
2. For research projects start from the [research template](references/research-template.md). For others keep only the sections that apply: layout, commands, checks, review and delivery, holds and pitfalls.
3. Keep paths and commands executable as written. Check script names, outputs, working directories, dependencies and `.gitignore` behavior against the repository.
4. When a dataset dictionary exists, preserve its structure and distinguish raw storage type, analytical role, observed levels and missingness. Record reference or `FALSE/0` coding only when verified. Do not infer factor levels from numeric appearance.
5. Give each hold an owner, a date and a condition that ends it. Keep temporary permissions and exceptions on the issue they serve. If one must be in the file, end its line with `[ends YYYY-MM-DD]` or `[ends when #N closes]`. Write “the current phase” instead of naming one. Define words that decide whether work proceeds, such as “blocker” or “release”.
6. Preserve user-managed and generated blocks unless asked to change them. Do not restate global rules. Workbook structure belongs to `diagnostics-workbook`. A project names only its result-family map and generation command.
7. Run the rule check on the draft.

## Propose, then apply

Return the diff, the sources for its facts, unresolved conflicts, what was validated and the changes that need approval. Never silently replace the file. After explicit approval, save a local backup and apply the accepted changes to this project only. Say that sessions already running must re-read the file.

Never edit the shared templates while working on a project. Their installed copies are live for every project. Describe a useful template change in the report. It needs its own approval and pull request in the skills repository.
