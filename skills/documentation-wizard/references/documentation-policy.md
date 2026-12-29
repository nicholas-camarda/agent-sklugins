# Documentation Policy

Use this reference when documentation review requires more detail than the skill entrypoint contains.

## Source-Of-Truth Order

1. parser, schema, or CLI help output
2. generated docs when generation is canonical
3. maintained prose docs such as `README*` and `docs/`

Public docs should remain portable. Maintainer-specific infrastructure belongs in `AGENTS.md` or clearly internal docs such as `.local.md`.

## Helper Commands

- `inventory --repo <path>`
- `interfaces --repo <path>`
- `report --repo <path> [--output <file>]` (full report to the file, summary on stdout)
- `regression-check --repo <path> --kind <cli-flags|config-schema|referenced-paths|private-infra>` (prints a script that exits 1 while the full report still holds that kind of finding)
- `private-paths --repo <path>` (lists private paths with suggested replacements; edits nothing)
- `validate`

`validate` confirms the skill files are present and consistent.

## Machine Path Triage

The triage procedure is in `SKILL.md`. In short: diagnose before rewriting, and never replace a path just because it is absolute.

## Public Vs Private Docs

The intended policy is:

- public docs such as `README*` and publish-facing `docs/` should stay portable and should not expose private infrastructure, including:
  - Absolute `/Users/...` paths.
  - Local `Workspaces` source, runtime, results, and archive paths.
  - OneDrive `Project Vault` record paths.
  - Legacy local or synced roots such as `Projects`, `ProjectsRuntime`, `Research`, and `SideProjects`.
- private operational details should live in `AGENTS.md` or clearly internal docs such as `.local.md`
- edits to public docs are made one line at a time, after approval; `AGENTS.md` is left alone

## Limits

- CLI extraction is heuristic and currently optimized for Python `argparse`, Click, and Typer patterns
- config extraction currently targets JSON schema files
- `private-paths` reads public docs only: never ignored files or the root `runtime/` folder. It reads code blocks and every documentation format
- a suggested path is relative to the repo root, or `/path/to/<last two names>` for a location elsewhere; there is none when the path is unusual or would still show the account name
- text after a space in a folder name may be missing from a finding, so always read the whole line
- `/Users/you`, `/Users/me`, `/Users/user` and `/Users/username` count as placeholders; web addresses are skipped
- `/home/<name>`, `$HOME`, `~name`, Windows paths, lowercase or encoded forms such as `%2FUsers`, and other folders under `~` are not detected
- docs read are `.md`, `.mdx`, `.rst`, `.txt` and `.adoc` files under `docs/`, and README, CHANGELOG, CONTRIBUTING and SECURITY files anywhere; a file without one of these extensions, or an `.html` page, is not read
- folders named `archive`, `build`, `dist`, `node_modules`, `venv`, `internal` or `private`, hidden folders and `.local.` files are treated as not public
- a linked folder under `docs/` and a file that is not UTF-8 text such as UTF-16 give an `unread-doc` finding, which also fails every `regression-check`
- `regression-check` covers stale flags and keys, not undocumented ones
