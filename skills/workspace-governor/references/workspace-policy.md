# Workspace Policy

Use this reference for detailed workspace-governor behavior.

## Canonical Layout

Active project machinery lives under `~/Workspaces/<project>/`.

Each managed workspace is itself the Git repository. At its root:

- `runtime/` holds local heavy intermediates and generated scratch artifacts.
- `archive/` holds local retired workspace material.
- `manifest.yaml` records path ownership, old aliases, project category, and verification commands.

None of these three is tracked. The project `.gitignore` lists them anchored to the root (`/runtime/`, `/archive/`, `/manifest.yaml`), the global `~/.config/git/ignore` lists them too, and `.git/hooks/pre-commit` links `~/.config/git/hooks/workspace-guard`, which refuses them and data files outside `tests/`. Nested folders with the same names, such as `openspec/changes/archive/`, are not affected.

Orca keeps worktrees under `~/orca/workspaces/<project>/<task>/`. The Claude and Codex apps use their own defaults, `.claude/worktrees/<task>/` (ignored) and `~/.codex/worktrees/`. Code resolves `runtime/` from the main checkout, never from the current worktree. There is no `source/` subfolder and no top-level `worktrees/` folder.

Durable cloud records live under `~/Library/CloudStorage/OneDrive-Personal/Project Vault/<category>/<project>/`.

The residency administrative root remains `~/Library/CloudStorage/OneDrive-Personal/residency`.

## Commands

- `assess --repo <path>`: every check on one project (summary on stdout, full JSON at `full_report`, by default in the system temp folder)
- `dry-run --repo <path>`: layout questions, documentation split and old paths only
- `publish-preview --repo <path>`: runtime files that no rule excludes, and private paths in public docs

None of them changes the project. `assess --output` accepts only a new file outside every project and the Project Vault. There is no command that moves or publishes files.

## Dual-Doc Contract

Managed projects should keep:

- public `README*` and public `docs/` portable and publish-safe
- private path truth in `AGENTS.md`
- project-specific publish overrides in `analysis_registry.yaml` when present, with `AGENTS.md` as fallback

`publish-preview` uses `documentation-wizard` to show which public docs mention private paths. It also lists docs that could not be read. Editing them is a separate, approved step in that skill.

## Publish Policy

- Published records go under `<Project Vault home>/outputs/<YYYY-MM-DD>/` (a project can override the folder name with `publish_root_name` in `analysis_registry.yaml`). Never overwrite a published folder.
- A person chooses the exact files and approves them each time. The preview is a starting list, not a selection.
- The preview skips links (including a linked `runtime/`), logs, caches, virtual environments, test output and similar intermediates. Projects can add patterns with `publish_denylist` in `analysis_registry.yaml`.
- A `status` of `runtime-not-found` or `runtime-is-a-link` means no files were read, not that there is nothing to publish.
- Skipping by pattern cannot recognize patient data. Check raw data, databases and record-level files by hand.
- `diagnostics.xlsx` is listed, because the `diagnostics-workbook` skill includes it in published outputs. Follow that skill's sharing rules for `Record_Issues`.

## Limits

- old-path discovery is heuristic and does not edit files
- ambiguous project classification still requires explicit user input
- weakly signaled ordinary repos are treated as general software projects

## Helper Validation

Run `scripts/workspace_governor.py validate` to confirm this skill's own files are present and consistent.
