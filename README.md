# agent-sklugins

These skills help Codex and Claude Code plan projects, verify results, review research and prepare handoffs. For example, `$mobilize` in Codex or `/mobilize` in Claude Code proposes the first round of work and its dependencies without starting it.

## Choose a workflow

Use a single skill for a focused task. Use [director](skills/director/SKILL.md) when several owners, decisions or rounds need coordination. A project can use more than one workflow. For small questions a plain request is often enough. The [skill map](docs/skill-map.md) shows how they fit together.

- **Study or manuscript.** Establish the approved question and data source, review the analysis and trace claims to the exact outputs. Use the study path of release for package readiness.
- **Software.** Assign features by platform or component. A separate release operator checks integration, distribution and actual use.
- **Both.** Verify each result independently and check that the application uses the approved analysis. See the [optional private project profile](skills/director/references/profile.md).

### Direct a project

| Skill | Use it to |
| --- | --- |
| [`advisor`](skills/advisor/SKILL.md) | Talk through how a project is going while the director works. It reads the director's chat, explains what is going on, questions whether the approach is right and writes the message that tells the director what you want, for you to paste or have sent. The director can write to it when something needs you or is ready. You answer the director's questions in the director's chat, and the advisor sends on any answer you give it instead (`scripts/look.py`, `scripts/tell.py`, `scripts/report.py`). |
| [`director`](skills/director/SKILL.md) | Coordinate a saved team across rounds. Its chart is drawn from the saved team and Orca, with misplaced or unlabeled jobs listed (`scripts/team.py`). It finds the right issue and phase for each new decision or finding, combines overlapping work and shows what is not yet recorded. Before heavy builds and tests it checks how much room the Mac has (`scripts/capacity.py`). |
| [`sitrep`](skills/sitrep/SKILL.md) | See what is waiting on you, progress through every phase, what is usable and who owns each blocker (`scripts/phases.py`, `scripts/waiting.py`). |
| [`horizon`](skills/horizon/SKILL.md) | Rank unanswered questions and check which ones the project already covers. |
| [`deliberate`](skills/deliberate/SKILL.md) | Attack one idea, plan or claim before you rely on it. Your ideas are attacked in the chat. The chat's own ideas go to one fresh agent that has not seen its argument. |
| [`mobilize`](skills/mobilize/SKILL.md) | Check prior attempts and plan assignments with evidence, staffing and dependencies. |
| [`execute`](skills/execute/SKILL.md) | Explicitly request tracking setup, a project record cleanup, recording or an approved round of work. |
| [`reconcile`](skills/reconcile/SKILL.md) | Check whether finished work is really done, against the plan and the evidence. |
| [`handoff`](skills/handoff/SKILL.md) | Write a self-contained brief for another agent or session. |

### Deliver and close out work

| Skill | Use it to |
| --- | --- |
| [`testing`](skills/testing/SKILL.md) | Design, run and speed up tests that share costly steps, run in parallel and still catch planted faults. Finds what makes a run slow (`scripts/test_time.py`). |
| [`release`](skills/release/SKILL.md) | Check a merge, build, rollout or study package against its evidence and delivery permissions. |
| [`cleanup`](skills/cleanup/SKILL.md) | Preview or retire clean, idle workspaces and eligible local branches. |

### Conduct research and prepare a paper

| Skill | Use it to |
| --- | --- |
| [`journal-club`](skills/journal-club/SKILL.md) | Walk through shared papers figure by figure and table by table. |
| [`research-partner`](skills/research-partner/SKILL.md) | Review an analysis before it goes to collaborators or reviewers, one or more lanes (stats, interpretation, implementation, documentation, literature, robustness). |
| [`diagnostics-workbook`](skills/diagnostics-workbook/SKILL.md) | Build and check the per-goal `diagnostics.xlsx` workbooks and `Record_Issues` sheets. |
| [`manuscript-revision`](skills/manuscript-revision/SKILL.md) | Answer reviewers with the smallest set of correct changes, from a frozen submitted state. |

### Maintain a repository

| Skill | Use it to |
| --- | --- |
| [`project-rules`](skills/project-rules/SKILL.md) | Set up a new project's folders or check an existing one (`scripts/new_project.py`), write or audit its standing agent instructions, and find rules that conflict, wait on each other or are out of date (`scripts/rule_ends.py`). |
| [`readme`](skills/readme/SKILL.md) | Write or audit a repository README against a fixed section order and wording rules (`scripts/check_readme.py`), and check it and `docs/` for private paths, broken links and unknown options (`scripts/check_docs.py`). |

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

Director and release default to read-only assessments. Neither grants permission to dispatch workers, merge, publish or install. Invoke `execute` explicitly. Cleanup requires an explicit request or an applicable standing closeout instruction.

| Example | Result |
| --- | --- |
| `$advisor Why is this taking so long?` | A plain answer from what the director and its workers are doing. To change something, it writes the message for you to paste. Say “send it” to have it sent. |
| `$director regroup` | Identify missing owners, bottlenecks and work that can proceed independently. |
| `$release Check the proposed package` | Show verified evidence, missing checks and the next owner. |
| `$sitrep since the last release` | A briefing based on current evidence. |
| `$horizon Which assumptions would most change our conclusion?` | Ranked questions and the smallest useful checks. |
| `$mobilize Revise the plan. What have we tried?` | Each task shows the earlier outcome, its source and what changes this time. |
| `$execute Set up GitHub tracking only.` | Verify or establish phases, issues and the pinned overview, plus a linked Project for parallel work, then stop. |
| `$execute Clean up the roadmap.` | Show where every item would go, wait for approval, move it and check that nothing was lost. |
| `$execute Start the approved first-round workers. No merge.` | Track the work, verify the results and stop after that round. |
| `$deliberate` | The strongest case against the latest idea, a verdict and what would change it. |
| `$reconcile` | Check each finished result against its evidence. Say what is done, what should reopen and why. |
| `$testing Why does our full check take so long?` | The step or group that sets its length, a fix and proof that the same faults are still caught. |
| `$cleanup` | Recheck and remove eligible workspaces and local branches in this project in one step. Add `dry run` to see which could go, and why the rest stay, without changing anything. |

Sitrep, horizon and mobilize are read-only, even when the same message asks them to act. They reply with the `execute` line to send. Questions and small changes during an `execute` round do not end it. Say stop or hold to pause it. Reconciliation writes only with authorization and leaves removals to `cleanup`. Cleanup preserves active work, unmerged commits, unique files, stashes and remote branches. It may close an unused shell once it verifies an empty prompt, no jobs and no unsaved work. After a verified squash merge it can remove a finished idle checkout and move an eligible branch into a recoverable local archive. With separate permission for idle unmerged work, it can also archive committed drafts after verifying their recorded findings and how to resume. The [archive checks](skills/cleanup/references/eligibility.md) protect the original commits and any branch still in use. The [GitHub setup](skills/execute/references/github-tracking.md) runs before approved execution rounds on GitHub projects. It needs access to the intended repository and Project. Existing issues remain the work records. A missing permission is reported separately from a missing tracker.

## Adding a skill

Create `skills/<name>/SKILL.md` with `name:` equal to the folder name and a `description:` that starts with "Use when". Put helper code in `skills/<name>/scripts/` and long reference text in `skills/<name>/references/`. A helper script named `<name_with_underscores>.py` that accepts `validate` is run by the installer. Add at least one row for the skill to `tests/skill_triggers.tsv`.

## Development

```bash
python -m unittest discover -s tests
for suite in tests/skills/*/; do python -m unittest discover -s "$suite" -v || break; done
python scripts/generate_skill_coverage.py   # writes runtime/skill-coverage/<skill>/coverage.xml
```

Use the [planning exercise](tests/fixtures/mobilize.md) to check whether `mobilize` reuses earlier results and handles missing evidence.

GitHub runs the test suites and a temporary installation on every pull request, on Python 3.10 and 3.14. Tests use synthetic examples in `tests/fixtures/`. The suite checks that `tests/skill_triggers.tsv` lists prompts for every skill. `scripts/check_triggers.py claude` or `codex` asks live sessions the same prompts and reports which skill each one loads. It uses your subscription, so run it after changing a description, not on every change. Answers vary a little between runs. By default Codex sees only skill names, so it often needs `$name`; add `--show-descriptions` to test the wording itself.

## Guidance check

`scripts/check_guidance.py` is a read-only report on the agent guidance files of every Git repository under a workspaces folder. It lists paths named in local project guidance or `manifest.yaml` that do not exist, guidance files tracked in Git, files over a word budget, sentences repeated from the global guidance file, untracked items at a project root, and which projects were edited in the last 30 days. It changes nothing.

```bash
python3 scripts/check_guidance.py --help
python3 scripts/check_guidance.py --report-dir runtime/guidance-check
python3 scripts/check_guidance.py --owner <account> --exclude <folder>   # skip other people's repos, or one folder by name
```

## License

See [LICENSE](LICENSE).
