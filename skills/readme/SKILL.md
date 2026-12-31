---
name: readme
description: Use when writing, rewriting, auditing or updating a repository README, when checking whether a README or docs still match the code, options or paths, when docs links are broken or point to one machine, when the user types /readme, or when they say a README is not what they want. Applies a fixed section order, present-state wording and a 120-line budget, with checker scripts for links, private paths, options and wording.
---

# README

A README is for a reader who has never seen the project and wants to know, in this order: what it is, whether it works for them, how to run it, and where the detail lives. It documents the present state only. Everything else belongs in `docs/`, the issue tracker or `AGENTS.md`.

To check whether a README or `docs/` still match the code, or to fix their paths, follow [Check docs against the code](references/docs-check.md) instead of rewriting.

## Before writing

1. **Name the reader and the repository type.** The type decides which sections apply.
   - *Research analysis*: code behind a paper, abstract or collaborator package. Readers are co-investigators, reviewers and other analysts.
   - *App or tool*: something a person installs and uses.
   - *Skill, plugin or library collection*: readers pick one item and install it.
   - *Prototype or hobby project*: say in the first paragraph what exists today.
   If the people who run it do not write code, see "Readers who do not code".
2. **Collect facts from the repository, not from memory or the old README:** entry points and their real flags (`--help`), versions from the lockfile, the test command CI runs, the licence file, the files in `docs/`, and an existing screenshot or figure.
3. **If a README exists, audit it first.** Run the checker (below), read the README against the rules, and list findings as `line · rule · problem · fix` before editing. Keep text that already passes; do not rewrite it for style.

## Section order

Use sentence-case headings that say what the reader does or learns ("Install and first run", not "Overview"). Drop a section that has nothing to say.

1. **Title and opening.** One or two sentences on what the project does, with one concrete example of use or one headline result. No heading above it.
2. **Screenshot or figure**, when the project has an interface or a result that can be shown. Caption it in one line: what it shows, and that the data are synthetic when they are.
3. **Research questions and outputs** (research analysis only; see below).
4. **Requirements.** Versions as pinned in the lockfile, operating system, and any data, account or hardware the reader must already have.
5. **Install and first run.** Copy-paste commands that work from a fresh clone, then one line on how long it takes and what a successful run looks like.
6. **Common usage.** Short bullets or a `To | Do` table. One command per task.
7. **Limits.** Stated once, as specific bullets.
8. **Development and testing.** A few lines and links into `docs/`.
9. **How to cite** (only when a paper or preprint exists), then **License and contact**.

## Rules

- **Present state only.** No history, progress or plans: "now supports", "no longer", "previously", "migrated", status banners, roadmaps, "future target".
- **One place per fact.** A command, path or number appears once. If two sections need it, the second links to the first.
- **About 120 lines.** When the README is longer, move reference material to `docs/` and leave a one-line link: path and environment-variable tables, output trees below the top level, publish and packaging workflows, formulas and model detail, test inventories, troubleshooting. Moved text goes into the docs file in the same change, with personal paths replaced by placeholders. Text the "Leave out" list covers is removed, not moved; name each removal in the report. If a passage has no obvious home, list it and ask.
- **No contents list** at this length. Headings are the navigation.
- **Tables for lookups** (views, commands, cohorts); prose for anything that needs a reason.
- **Placeholders, not personal paths.** Write `/path/to/data` or name the environment variable. Never `/Users/<name>`, OneDrive or Project Vault locations, recipient names, or machine-specific defaults.
- **Plain wording.** Rewrite project jargon unless the word is the subject matter: canonical, source of truth, currently, legacy, contract, surface, fail closed, intentionally.
- **Describe what the project does.** Do not list what it does not do, except in Limits, and do not add disclaimers after results.
- **Badges** only when a workflow backs them. One CI badge is enough.
- **Links** are relative for files in the repository and point at the specific section of a docs file.

## Leave out

Workspace and storage layout (source, runtime, archive, publish roots); agent instructions and process notes (`AGENTS.md`, handoffs, task lists, planning frameworks); implementation rationale; credentials, including local defaults; collaborator packaging steps; anything that describes one person's machine.

## Research analysis repositories

Add these, in this order, after the opening:

- **Research questions.** A numbered list, each one sentence, in the words the paper uses. Take them from the manuscript or the methods document. If you had to derive them from anything else (an old README, the code), say so in the report and ask the author to confirm them. Link `docs/methods.md` once for methods; do not restate methods, assumptions or formulas in the README.
- **Data access.** One short paragraph: what data the analysis needs, that they are not in the repository, who to ask for access, and what can be run without them (the synthetic-data tests).
- **Outputs.** The top level of a run folder as a short tree or table, and the one file to open first.
- **Paper output map**, once a manuscript draft exists: a table of `Figure or table | Script | Output file`. If `docs/methods.md` already holds this map, link it and do not repeat it.
- **How to read the results.** At most five bullets on points that change interpretation (how event dates were recorded, what a group label means, which model is exploratory), each one sentence, with a link to methods. If the repository has no methods document, leave this section and the paper output map out and report the gap; do not write them from the code alone.
- **Run time and success sign.** After the run command: roughly how long a full run takes on a laptop, and what marks a finished run (for example the final line of the run record).
- **Paper link and citation**, only once a preprint or DOI exists: link it under the opening paragraph and add "How to cite" before the licence. Until then there is no placeholder.

No patient-level values, record identifiers, or counts that are not already published.

## Readers who do not code

When the people running the project do not write code (for example bench scientists running an analysis script), put the click-by-click setup (opening a terminal, installing the language, creating the environment) in `docs/getting-started.md`. The README keeps the short path for someone with the tools installed and links to that guide in the first line of "Install and first run".

## Checks before finishing

1. Run the checker and resolve every finding, or say why one stands:

   ```bash
   python <this skill's folder>/scripts/check_readme.py /path/to/repo
   ```

   It reports length over budget, private paths, jargon and history wording, links to working notes, broken relative links and anchors, repeated commands, and title-case headings. Its findings are prompts: a flagged word that is the subject matter stays.
2. Read each command and what it calls before running it. Run the ones whose effects stay inside a clean clone (a fresh `git clone` into a temporary folder). Do not run commands that act outside it: installers that change the home folder or system, deploy, publish, upload, send, or delete. Use their dry-run or `--help` instead. State exactly which commands were not run and why (acts outside the clone, needs the clinical data, needs a signing identity). Run analysis commands with their output sent to a temporary folder (for example through the project's output-path environment variable), never into the live output folder; use the timing for the run-time line.
3. Check each flag and option against `--help` or the code, and the licence sentence against the `LICENSE` file.
4. Look at the rendered README: images load, tables and code fences render, the screenshot matches the current interface.
5. Report what changed, what moved to `docs/` and where, and what was not verified.
