---
name: handoff
description: Use when the user types /handoff or asks for a handoff, a summary for another agent, or a brief to continue this conversation elsewhere. Prints a self-contained brief that lets a fresh agent (Claude, Codex or another tool) either continue the work or independently cross-check it, without seeing this conversation. Only prints text; it never starts, messages or assigns another agent.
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
- For a coordinated run verify the live roster, including helpers, reviewers and delivery ownership. Distinguish active, finished, paused and unknown. Include each active task, actual model and effort if available, workspace, dependencies, pending answers, stopping conditions and how to reconnect. Record the last verified delivery and next action per target, model deadlines, cleanup exceptions and who owns each hold. If a fresh start is needed, give the explicit command without issuing it. Never imply a printed brief keeps workers running.
- Distill; do not retell the conversation chronologically. Include dead ends only when they stop the next agent repeating them.
- No patient identifiers or patient-level values. Refer to records by the file and row filter that finds them.
- No passwords, tokens, keys or other credentials, including inside commands, URLs and environment values. Name where the credential is stored instead.
- Keep it as short as completeness allows: usually one to two screens.

## Template

Use these headings. Drop a section only if it is genuinely empty, and say "None" rather than silently omitting Open questions.

```markdown
# Handoff: <short task name>
<date and time> · <workspace or folder> · <agent and model writing this>

## Goal
What the user is trying to finish, and what "done" looks like. The deliverable and who it is for (paper, abstract, collaborator, committee).

## Context
Project, data source, population, unit of analysis, outcome, estimand and method, as far as they apply. Where the authoritative definitions live (e.g. docs/methods.md).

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

1. Print the brief in the reply, inside one fenced `markdown` block, so it can be copied in one piece. Write no file: handoff state lives in the brief and on the GitHub issue, not in handoff files.
2. If the work is tracked on a GitHub issue, say which issue the next agent should read, and mention any unchecked items you added to it.
3. Do not start, message or assign another agent or session, including through Orca, even when the request says "hand off". The user decides where the brief goes. If they clearly asked for the work to be sent to a named agent, say this skill only writes the brief and use the tool they named for the sending.
