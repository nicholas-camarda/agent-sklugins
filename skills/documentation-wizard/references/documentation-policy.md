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
- `sanitize-public-docs --repo <path> [--write]`
- `validate`

`validate` confirms the skill files are present and consistent.

## Machine Path Triage

The triage procedure is in `SKILL.md`. In short: diagnose before rewriting, and never sanitize a path just because it is absolute.

## Public Vs Private Docs

The intended policy is:

- public docs such as `README*` and publish-facing `docs/` should stay portable and should not expose private infrastructure, including:
  - Absolute `/Users/...` paths.
  - Local `Workspaces` source, runtime, results, and archive paths.
  - OneDrive `Project Vault` record paths.
  - Legacy local or synced roots such as `Projects`, `ProjectsRuntime`, `Research`, and `SideProjects`.
- private operational details should live in `AGENTS.md` or clearly internal docs such as `.local.md`
- `sanitize-public-docs` rewrites the public side only; it does not touch `AGENTS.md`
- `sanitize-public-docs` is an explicit approved action, not the default response to a machine-path request

## Limits

- CLI extraction is heuristic and currently optimized for Python `argparse`, Click, and Typer patterns
- config extraction currently targets JSON schema files
- path sanitization uses rule-based rewrites, so the result should still be reviewed by a human
- `sanitize-public-docs` rewrites only what cannot change meaning, and only in Markdown:
  - a link whose target exists in this repo becomes relative to its document
  - a plain path standing alone in a sentence or as a whole code span becomes repo-relative, or `/path/to/<last two names>` when it points elsewhere
- everything else is listed under `manual_edits`: commands, code blocks, paths with spaces, `..`, variables or wildcards, other links, other file formats, and bare storage names
- `/Users/you`, `/Users/me`, `/Users/user` and `/Users/username` count as placeholders; web addresses are left alone
- only this repo's own files are read as public docs, never ignored files, submodule contents or the root `runtime/` folder; symbolic links and files that are not UTF-8 are listed under `skipped_files` and never written
- `/home/<name>`, `$HOME` and Windows paths are not detected
- `regression-check` covers stale flags and keys, not undocumented ones
