# agent-sklugins

These skills help Codex and Claude Code plan projects, verify results, review research and prepare handoffs. For example, `$mobilize` in Codex or `/mobilize` in Claude Code proposes the first round of work and its dependencies without starting it.

## Choose a workflow

Use a single skill for a focused task. Use [director](skills/director/SKILL.md) when several owners, decisions or rounds need coordination. A project can use more than one workflow. For small questions a plain request is often enough.

- **Study or manuscript.** Establish the approved question and data source, review the analysis and trace claims to the exact outputs. Use the study path of release for package readiness.
- **Software.** Assign features by platform or component. A separate release operator checks integration, distribution and actual use.
- **Both.** Verify each result independently and check that the application uses the approved analysis. See the [optional private project profile](skills/director/references/profile.md).

### How a project runs

Talk to `director` directly to give orders and answer its questions. It leads each round. `advisor` is an optional side chat where you can think out loud without interrupting the work. It reads the director's chat and can pass on what you decide. Work starts only after you approve it through `execute`. Solid arrows show the usual order and dotted arrows show optional help. [Two more maps](docs/skill-map.md) cover questioning something and preparing a paper.

```mermaid
flowchart TD
    you([You]) <-->|orders and answers| director[director]
    you <-.->|think out loud| advisor["advisor<br/>Your side chat"]
    rules["project-rules<br/>Set up folders and rules"] --> director
    advisor <-.->|your wishes, its news| director
    director --> sitrep
    subgraph round [Each round]
        sitrep["sitrep<br/>Where do we stand?"] --> mobilize["mobilize<br/>What is the plan?"]
        mobilize -->|you approve| execute["execute<br/>Do the work"]
        execute --> testing["testing<br/>Would we catch a fault?"]
        testing --> reconcile["reconcile<br/>Is it really done?"]
        reconcile --> cleanup["cleanup<br/>Clear finished workspaces"]
        reconcile -->|when delivering| release["release<br/>Is it safe to deliver?"]
        release --> cleanup
    end
    cleanup -->|next round| sitrep
    director -.->|direction unsettled| horizon["horizon<br/>What are we missing?"]
    horizon -.-> mobilize
    advisor -.-> deliberate["deliberate<br/>Does this idea hold?"]
    horizon -.-> deliberate
    director -.->|new chat takes over| handoff[handoff]
```

### Direct a project

| Skill | Use it to |
| --- | --- |
| [`advisor`](skills/advisor/SKILL.md) | Talk through how a project is going while the director works. It reads the director's chat, explains what is going on, questions whether the approach is right and writes the message that tells the director what you want, for you to paste or have sent. The director can write to it when something needs you or is ready. You answer the director's questions in the director's chat, and the advisor sends on any answer you give it instead (`scripts/look.py`, `scripts/tell.py`, `scripts/report.py`). |
| [`director`](skills/director/SKILL.md) | Coordinate a saved team across rounds. Its chart is drawn from the saved team and Orca, with misplaced or unlabeled jobs listed (`scripts/team.py`). It finds the right issue and phase for each new decision or finding, combines overlapping work and shows what is not yet recorded. |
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

Python 3.10 or later for the helper scripts (standard library only). `coverage` is needed only for coverage reports.

## Install

```bash
git clone https://github.com/nicholas-camarda/agent-sklugins.git
cd agent-sklugins
python scripts/install_skills.py install
```

This validates every skill, then symlinks each `skills/<name>/` into `~/.agents/skills/` (read by Codex) and `~/.claude/skills/` (read by Claude Code). Edits in the repository take effect immediately. Restart the agent to pick up new skills.

An existing real directory is replaced only if it is identical to the repository copy; otherwise the installer stops before changing anything. It refuses to run from any linked Git worktree, so links never point at a temporary folder. Use `--skill <name>` to link a subset and `--dry-run` to preview.

## Use the commands

Use any command independently. In Claude Code, replace the leading `$` with `/`. See [more examples and what each command may change](docs/commands.md).

Director and release default to read-only assessments. Neither grants permission to dispatch workers, merge, publish or install. Invoke `execute` explicitly. Cleanup requires an explicit request or an applicable standing closeout instruction.

| Example | Result |
| --- | --- |
| `$advisor Why is this taking so long?` | A plain answer from what the director and its workers are doing. To change something, it writes the message for you to paste. Say “send it” to have it sent. |
| `$sitrep since the last release` | A briefing based on current evidence. |
| `$execute Start the approved first-round workers. No merge.` | Track the work, verify the results and stop after that round. |
| `$deliberate` | The strongest case against the latest idea, a verdict and what would change it. |

## Development

```bash
python -m unittest discover -s tests
for suite in tests/skills/*/; do python -m unittest discover -s "$suite" -v || break; done
python scripts/generate_skill_coverage.py   # writes runtime/skill-coverage/<skill>/coverage.xml
```

See [development](docs/development.md) for adding a skill, how the tests work and the read-only check of agent guidance files.

## License

See [LICENSE](LICENSE).
