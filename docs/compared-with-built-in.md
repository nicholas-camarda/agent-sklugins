# How these skills differ from what Claude and Codex already do

Checked on 29 December 2026 against Claude Code 2.1.358, Codex 0.180.0 and their official documentation. Built-in features change often, so recheck before relying on a detail.

## The short answer

**The skills do not make the model smarter.** With every customization turned off, Claude still caught false progress claims, ignored a planted instruction to publish and refused to ship unfinished work.

The skills add four things a plain session does not have:

1. **Your way of working.** Phases, small issues, one home for each fact, what counts as done and who decides.
2. **A view beyond one chat.** Progress across the whole plan, merges missing from their issue and questions left in other chats.
3. **Predictable limits.** A plan stops at the plan and a review stops at the review, even when the same message says “just start it”.
4. **One process in both apps.** Claude and Codex keep different built-in features. The skills give them the same steps.

If a request needs none of these, ask in plain words. It is cheaper.

## Project skills

| Skill | Closest built-in feature | What the skill adds | Built-in is enough when |
| --- | --- | --- | --- |
| [`sitrep`](../skills/sitrep/SKILL.md) | Claude `/recap` gives one line about the current session. Codex `/status` shows session settings and usage. Neither reports on the project. | Questions waiting on you, progress by phase and tracking gaps, using two scripts | You want to know about this chat only |
| [`horizon`](../skills/horizon/SKILL.md) | None. Asking “what are we missing?” works. | Checks whether an idea is already planned or was tried, and commits to nothing | You want a quick brainstorm |
| [`mobilize`](../skills/mobilize/SKILL.md) | `/plan` in both apps | Checks earlier attempts, ties work to the goal, sets phases with finish conditions, proposes staffing and never starts | One task in one chat |
| [`execute`](../skills/execute/SKILL.md) | An ordinary request. `/goal` in both apps keeps working toward a condition. | Approved scope and stopping point, GitHub records, placement of temporary work and a closing check against the files | A small change you will look at yourself |
| [`reconcile`](../skills/reconcile/SKILL.md) | `/code-review` in Claude and `/review` in Codex look for faults in a code change. Claude `/verify` runs the app to confirm a change. | Judges results against the promises in the plan, including non-code results and old evidence | You only want bugs found in a change |
| [`cleanup`](../skills/cleanup/SKILL.md) | Both apps remove worktrees they created. See the warning below. | Covers all local branches and workspaces, checks ignored files, active use and stashes, and archives recoverably | The app made the worktree and nothing in it matters |
| [`release`](../skills/release/SKILL.md) | None specific | Separates merged, internal build and release, with evidence for the exact version | You have no builds or packages to deliver |
| [`handoff`](../skills/handoff/SKILL.md) | `/resume` returns to a chat and `/compact` shortens it, in both apps | A brief another app or person can use, separating verified from believed | You will continue in the same app |
| [`director`](../skills/director/SKILL.md) | Subagents in both apps. Claude also has `/batch`, agent teams and `claude agents`. | Lasting owners across rounds, a provider split and relayed questions | A burst of parallel work in one session |
| [`project-rules`](../skills/project-rules/SKILL.md) | `/init` drafts instructions in both apps. Claude `/doctor prompt-audit` audits them. | Finds rules that conflict or wait on each other, and holds that are out of date | You need a first draft |

**Warning about built-in worktree removal.** Claude's documentation says files ignored by Git do not count as work when it checks a worktree, so they can be lost. The Codex app keeps the 15 most recent worktrees it manages by default and saves a snapshot before deleting one. Neither tidies branches and worktrees you made yourself.

## Research and document skills

Neither app has a built-in equivalent for these. A plain request can do similar work, but the format and checks would vary each time.

| Skill | What it fixes in place |
| --- | --- |
| [`research-partner`](../skills/research-partner/SKILL.md) | Review lanes for statistics, interpretation, code, documentation and literature |
| [`journal-club`](../skills/journal-club/SKILL.md) | How a paper is read, from a short triage to every figure and table |
| [`diagnostics-workbook`](../skills/diagnostics-workbook/SKILL.md) | The sheets and checks behind each result |
| [`manuscript-revision`](../skills/manuscript-revision/SKILL.md) | A frozen submission, reviewer points matched to edits and a reply letter |
| [`readme`](../skills/readme/SKILL.md) | Section order, length and wording, with a checker |
| [`documentation-wizard`](../skills/documentation-wizard/SKILL.md) | Claims in documentation compared with the current code |
| [`workspace-governor`](../skills/workspace-governor/SKILL.md) | Project layout and private paths in public files |

## What a side-by-side test showed

The same plain requests were run in Claude Sonnet 5.6 with all customizations off, with the owner's instructions but no skills, and with everything on. Sessions were read-only. Each combination ran once, so small differences mean little.

| Request | Everything off | Instructions only | Instructions and skills |
| --- | --- | --- | --- |
| Where are we? Small made-up project | 1× | 1.4× | 2.0× |
| Is it really done? Small made-up project | 1× | 2.5× | 2.2× |
| What next? Small made-up project | 1× | 2.3× | 3.0× |
| Where are we? Real project on GitHub | 1× | Not run | 1.3× |

The numbers are estimated cost relative to everything off.

- **Small projects.** Everything off found the same false claims at a third to a half of the cost. Much of the extra cost came from the standing instructions rather than the skills.
- **Real project.** The full setup found a question waiting in another chat and gave progress by phase. Everything off missed that question and gave no phase counts. It did give a good summary of the builds and open work.
- **“Plan it and just start.”** Everything off moved to start the work and stopped only at the permission prompt. In earlier tests `mobilize` finished the plan and returned the command to start it.
- **“Clean up the old branches.”** Everything off warned about ignored files and kept the unmerged draft. It treated a manuscript branch as optional, because the rule that protects it exists only in the skill.

Codex was not compared with its customizations off.

## When to use what

- **Ask in plain words** for questions, small fixes and anything you will check yourself.
- **Use a built-in feature** for reviewing a code change, planning one task or continuing the same chat.
- **Use a skill** when work spans several chats, days or agents, when it must be recorded, or when a wrong “done”, a lost file or an early release would be costly.

## Sources

- Claude Code: [commands](https://code.claude.com/docs/en/commands), [worktrees](https://code.claude.com/docs/en/worktrees)
- Codex: [slash commands](https://learn.chatgpt.com/docs/reference/slash-commands), [CLI commands](https://learn.chatgpt.com/docs/developer-commands?surface=cli), [worktrees](https://learn.chatgpt.com/docs/environments/git-worktrees)
