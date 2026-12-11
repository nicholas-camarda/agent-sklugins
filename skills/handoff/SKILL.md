---
name: handoff
description: Use when the user types /handoff or asks for a handoff, a summary for another agent, or a brief to continue this conversation elsewhere. Writes a self-contained brief that lets a fresh agent (Claude, Codex or another tool) either continue the work or independently cross-check it, without seeing this conversation.
---

# Handoff

Write a brief that a capable agent with no access to this conversation can pick up cold. The same brief must serve two readers, so do not ask what it is for:

- **A continuing agent** (usage ran out, new session): needs the state, the decisions and the next steps, so it does not redo work or reopen settled choices.
- **A cross-checking agent**: needs each claim separated from the evidence behind it and told how it was verified, so it can check the work independently instead of inheriting conclusions.

## Rules

- Write from the actual conversation, files and outputs. Re-check anything you are unsure of (open the file, list the run folder) rather than recalling it. If you cannot verify something, say so.
- Be specific: absolute paths, run IDs, commit hashes, branch and worktree names, exact numbers with their denominators, exact commands.
- Separate what was **verified** (and how), what was **done but not verified**, and what is **believed or inferred**. Never let an unchecked step read as checked.
- Name your own weak points: where you might be wrong, which assumptions carry the most weight, what you would check first if you were reviewing this.
- Record the user's stated decisions and preferences from this conversation in their own terms, with the reason they gave. Mark which are settled and which are still open.
- Distill; do not retell the conversation chronologically. Include dead ends only when they stop the next agent repeating them.
- No patient identifiers or patient-level values. Refer to records by the file and row filter that finds them.
- Keep it as short as completeness allows: usually one to two screens.

## Template

Use these headings. Drop a section only if it is genuinely empty, and say "None" rather than silently omitting Open questions.

```markdown
# Handoff: <short task name>
<date and time> · <workspace or folder> · <agent and model writing this>

## Goal
What the user is trying to finish, and what "done" looks like. The deliverable and who it is for (paper, abstract, collaborator, committee).

## Context
Project, data source, population, unit of analysis, outcome, estimand and method, as far as they apply. Where the authoritative definitions live (e.g. source/docs/methods.md).

## Where things are
- Workspace / repo / branch / worktree / last commit
- Key files and outputs (absolute paths), current run ID
- Uncommitted changes, if any

## Decisions made
| Decision | Choice | Reason | Settled or open |

## Current state
- Verified: <claim> — <how it was verified>
- Done, not verified: <item> — <what check is missing>
- In progress: <item> — <exactly where it stopped>

## Key results so far
Numbers with denominators and CIs, each with the file it comes from. Mark anything provisional.

## Open questions
Scientific choices still waiting on the user, with any recommendation already given.

## Risks and things to check
Where this could be wrong, assumptions that carry the most weight, and the first checks an independent reviewer should run.

## Dead ends and gotchas
Approaches tried and abandoned (and why), data quirks, tool or environment problems.

## Next steps
Ordered list of what to do next, each concrete enough to start on.
```

## Output

1. Choose the folder:
   - **Inside a Git repository:** `docs/handoff/` at the repository root (in a research workspace that is `<workspace>/source/docs/handoff/`).
   - **Outside Git** (e.g. a personal folder such as `Household/`): a `handoff/` subfolder of the folder the session is working in, e.g. `Household/handoff/`. Create it if it does not exist. Never write a handoff loose in the folder itself.

   Name the file `<YYYY-MM-DD-HHMM>-<short-task>.md`.
2. In a Git repository only, confirm the folder is ignored before writing: `git check-ignore -q docs/handoff/x.md` from the repo root. It is covered by the global ignore file (`~/.config/git/ignore`). If it is not ignored, stop and tell the user rather than writing a file Git would pick up. Never add it to the project's `.gitignore`.
3. Write the file with the file-writing tool, not a shell `echo` or heredoc (backticks and `$(...)` in the text get mangled).
4. Print the full brief in the reply so it can be copied directly, followed by the file's absolute path.
5. Do not start another agent or session; the user decides where it goes.
