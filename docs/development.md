# Development

The [README](../README.md#development) has the test commands.

## Adding a skill

Create `skills/<name>/SKILL.md` with `name:` equal to the folder name and a `description:` that starts with "Use when". Put helper code in `skills/<name>/scripts/` and long reference text in `skills/<name>/references/`. A helper script named `<name_with_underscores>.py` that accepts `validate` is run by the installer. Add at least one row for the skill to `tests/skill_triggers.tsv`.

## Tests

Use the [planning exercise](../tests/fixtures/mobilize.md) to check whether `mobilize` reuses earlier results and handles missing evidence.

GitHub runs the test suites and a temporary installation on every pull request, on Python 3.10 and 3.14. Tests use synthetic examples in `tests/fixtures/`. The suite checks that `tests/skill_triggers.tsv` lists prompts for every skill. `scripts/check_triggers.py claude` or `codex` asks live sessions the same prompts and reports which skill each one loads. It uses your subscription, so run it after changing a description, not on every change. Answers vary a little between runs. By default Codex sees only skill names, so it often needs `$name`; add `--show-descriptions` to test the wording itself.

## Guidance check

`scripts/check_guidance.py` is a read-only report on the agent guidance files of every Git repository under a workspaces folder. It lists paths named in local project guidance or `manifest.yaml` that do not exist, guidance files tracked in Git, files over a word budget, sentences repeated from the global guidance file, untracked items at a project root, and which projects were edited in the last 30 days. It changes nothing.

```bash
python3 scripts/check_guidance.py --help
python3 scripts/check_guidance.py --report-dir runtime/guidance-check
python3 scripts/check_guidance.py --owner <account> --exclude <folder>   # skip other people's repos, or one folder by name
```
