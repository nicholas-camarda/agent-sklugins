# agent-sklugins

These skills help Codex and Claude Code plan projects, verify results, review research and prepare handoffs. For example, `$mobilize` in Codex or `/mobilize` in Claude Code proposes the first round of work and its dependencies without starting it.

## Skills

| Skill | Use it to |
| --- | --- |
| [`sitrep`](skills/sitrep/SKILL.md) | Find out what changed, what is usable and who owns each blocker. |
| [`horizon`](skills/horizon/SKILL.md) | Rank unanswered questions and check which ones the project already covers. |
| [`mobilize`](skills/mobilize/SKILL.md) | Check prior attempts and plan assignments with evidence, staffing and dependencies. |
| [`execute`](skills/execute/SKILL.md) | Explicitly request tracking setup, recording or an approved round of work. |
| [`reconcile`](skills/reconcile/SKILL.md) | Check results against the plan and preview which local work can be removed. |
| [`cleanup`](skills/cleanup/SKILL.md) | Retire clean, idle workspaces and eligible local branches. |
| [`research-partner`](skills/research-partner/SKILL.md) | Review an analysis before it goes to collaborators or reviewers, one or more lanes (stats, interpretation, implementation, documentation, literature, robustness). |
| [`documentation-wizard`](skills/documentation-wizard/SKILL.md) | Check README and `docs/` claims against live CLI flags, schemas and paths (`scripts/documentation_wizard.py`). |
| [`workspace-governor`](skills/workspace-governor/SKILL.md) | Check one project's layout, private paths in public docs and publish candidates, without changing files (`scripts/workspace_governor.py`). |
| [`readme`](skills/readme/SKILL.md) | Write or audit a repository README against a fixed section order and wording rules; check links, private paths and length (`scripts/check_readme.py`). |
| [`research-agents`](skills/research-agents/SKILL.md) | Create or audit `AGENTS.md` files for research repositories. |
| [`journal-club`](skills/journal-club/SKILL.md) | Walk through shared papers figure by figure and table by table. |
| [`handoff`](skills/handoff/SKILL.md) | Write a self-contained brief for another agent or session. |
| [`manuscript-revision`](skills/manuscript-revision/SKILL.md) | Answer reviewers with the smallest set of correct changes, from a frozen submitted state. |
| [`diagnostics-workbook`](skills/diagnostics-workbook/SKILL.md) | Build and check the per-goal `diagnostics.xlsx` workbooks and `Record_Issues` sheets. |

## Requirements

- Python 3.10 or later for the helper scripts (standard library only).
- `coverage` only when generating coverage reports.

## Install

```bash
git clone https://github.com/nicholas-camarda/agent-sklugins.git
cd agent-sklugins
python scripts/install_skills.py install
```

This validates every skill, then symlinks each `skills/<name>/` into `~/.agents/skills/` (read by Codex) and `~/.claude/skills/` (read by Claude Code). Edits in the repository take effect immediately. Restart the agent to pick up new skills.

An existing real directory is replaced only if it is identical to the repository copy; otherwise the installer stops before changing anything. It refuses to run from any linked Git worktree, so links never point at a temporary folder. Use `--skill <name>` to link a subset and `--dry-run` to preview.

## Run a project

Use any command independently. In Claude Code, replace the leading `$` with `/`.

Agents can discover all six commands. Loading `execute` or `cleanup` grants no permission to act. Invoke `execute` explicitly. Cleanup requires an explicit request or an applicable standing closeout instruction.

| Example | Result |
| --- | --- |
| `$sitrep since the last release` | A briefing based on current evidence. |
| `$horizon Which assumptions would most change our conclusion?` | Ranked questions and the smallest useful checks. |
| `$mobilize Revise the plan. What have we tried?` | Each task shows the earlier outcome, its source and what changes this time. |
| `$execute Set up GitHub tracking only.` | Verify or establish Issues and a linked Project, then stop. |
| `$execute Start the approved first-round workers. No merge.` | Track the work, verify the results and stop after that round. |
| `$reconcile Which figures still match the dataset?` | A comparison of the actual versions and evidence. |
| `$reconcile` | Review outcomes and preview which workspaces and branches are safe to remove. |
| `$cleanup` | Recheck and remove eligible workspaces and local branches in this project in one step. |

The first three commands are read-only. Reconciliation writes only with authorization. A cleanup preview is optional. Cleanup preserves active work, unmerged commits, unique files, stashes and remote branches. It may close an unused shell once it verifies an empty prompt, no jobs and no unsaved work. After a verified squash merge it can remove a finished idle checkout and move an eligible branch into a recoverable local archive. With separate permission for idle unmerged work, it can also archive committed drafts after verifying their recorded findings and how to resume. The [archive checks](skills/cleanup/references/eligibility.md) protect the original commits and any branch still in use. The [GitHub setup](skills/execute/references/github-tracking.md) runs before approved execution rounds on GitHub projects. It needs access to the intended repository and Project. Existing issues remain the work records. A missing permission is reported separately from a missing tracker.

## Adding a skill

Create `skills/<name>/SKILL.md` with `name:` equal to the folder name and a `description:` that starts with "Use when". Put helper code in `skills/<name>/scripts/` and long reference text in `skills/<name>/references/`. A helper script named `<name_with_underscores>.py` that accepts `validate` is run by the installer. Add at least one row for the skill to `tests/skill_triggers.tsv`.

## Layout

```text
skills/<name>/SKILL.md      Skill instructions
skills/<name>/scripts/      Optional helper CLI
skills/<name>/references/   Optional detailed policy text
scripts/                    Installer, coverage generator, guidance check and live trigger check
tests/                      Synthetic-data tests and fixtures
```

## Development

```bash
python -m unittest tests/test_skills.py
python -m unittest discover -s tests/skills/documentation-wizard -v
python -m unittest discover -s tests/skills/research-partner -v
python -m unittest discover -s tests/skills/workspace-governor -v
python -m unittest discover -s tests/skills/readme -v
python -m unittest tests/test_check_guidance.py
python scripts/generate_skill_coverage.py   # writes runtime/skill-coverage/<skill>/coverage.xml
```

Use the [planning exercise](tests/fixtures/mobilize.md) to check whether `mobilize` reuses earlier results and handles missing evidence.

GitHub runs all of these on every pull request, on Python 3.10 and 3.14. Tests use synthetic examples in `tests/fixtures/`. The suite checks that `tests/skill_triggers.tsv` lists prompts for every skill. `scripts/check_triggers.py claude` or `codex` asks live sessions the same prompts and reports which skill each one loads. It uses your subscription, so run it after changing a description, not on every change. Answers vary a little between runs.

## Guidance check

`scripts/check_guidance.py` is a read-only report on the agent guidance files of every Git repository under a workspaces folder. It lists paths named in `AGENTS.md` or `manifest.yaml` that do not exist, guidance files tracked in Git, files over a word budget, sentences repeated from the global guidance file, untracked items at a project root, and which projects were edited in the last 30 days. It changes nothing.

```bash
python3 scripts/check_guidance.py --help
python3 scripts/check_guidance.py --report-dir runtime/guidance-check
python3 scripts/check_guidance.py --owner <account> --exclude <folder>   # skip other people's repos, or one folder by name
```

## License

See [LICENSE](LICENSE).
