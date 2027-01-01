---
name: execute
description: Use when the user explicitly invokes $execute or /execute to carry out an approved plan, record it or set up project tracking. Also use when the user asks to clean up, shorten or reorganize a project roadmap, which starts with a read-only preview. A quoted example, agreement with an idea or a status request does not authorize action.
---

# Execute

Loading this skill grants no permission. Before changing tracking or starting work, verify that the user explicitly invoked `$execute` or `/execute` for this scope, including in a follow-up during ongoing work. A quote, example, expression of agreement or status question alone grants no authority. Without an applicable invocation, stop here. One exception is read-only: a request to clean up a roadmap may get the preview in [roadmap cleanup](references/roadmap-cleanup.md) and nothing more.

Carry out the requested action through verification. Use the latest instructions and applicable working agreement. Reuse an unambiguous approval already given in this conversation. The skill name by itself does not specify a plan, grant access or authorize workers.

## Establish scope and persist progress

1. Identify the target, agreed plan, authorized assignments, exclusions and stopping point. If using Git, check status first. Resolve conflicting plans or owners before dependent work. If no plan is identifiable, ask a focused question. Tracking setup alone only needs an unambiguous target and purpose.
2. Use the existing project record. For a GitHub project, **read and follow [GitHub tracking](references/github-tracking.md) before starting the round**. Check both Issues and Projects. Set up missing parts for active work within the user's authority, even if they did not ask separately for setup. Respect requests for local-only work or a different tracker. Never create a remote repository just to track a project.
3. Honor the requested boundary.

| Request | Action and stopping point |
| --- | --- |
| Set up tracking only | Establish or repair the tracker, verify it and return links. Stop. |
| Clean up a roadmap | Follow [roadmap cleanup](references/roadmap-cleanup.md). Preview, wait for approval, move, verify. Stop. |
| Record only | Ensure tracking, record the agreed plan and verify the saved contents. Stop. |
| Execute a round | Record the approved scope, confirm dependencies and perform the authorized work. Stop after reconciling that scope. |

A request limited to checking tracking is read-only. If recording is required before dispatch and it cannot be verified, hold dispatch. Preserve existing work and state the precise gap. Do not silently substitute a second tracker.

## Carry out an approved round

**Before new assignments**

- Put the work and each step in **Close the round** in the client's task list if it has one.
- For a GitHub project, run the [phase check](../sitrep/scripts/phases.py) with `--repo OWNER/REPO`. Within scope, fix problems that affect this round. Report the rest. Exit status 2 means the tracker was not read, so its state is unknown.
- In a Git round, apply the [consolidation plan](../reconcile/references/consolidation.md) within scope. Reuse current evidence and verified decisions. Resolve in-scope foundations before dependent work.

**Assign the work**

- Before anyone writes or runs tests, apply [Testing](../testing/SKILL.md). Give a worker that link and say which checks it runs and which run once on the combined result.
- Work solo unless delegation is authorized. For workers, follow the available orchestration procedure and routing rules. Verify workspace, permitted provider, included capacity, model and effort before dispatch or retry. Give each worker a distinct assignment, output, exclusions and acceptance test. Respect writer limits and independent review rules.
- Before creating a workspace, or giving a short job to one, read [Place temporary work](references/temporary-work.md). It sets the owner, place, label and end of each.
- Match each launch to a live worker or verified completion, actual settings and assignment. Investigate uncertain starts before retrying to avoid duplicates.
- Confirm ownership before touching shared resources. Only contact other people or coordinators when authorized. Give them the specific overlap, reusable evidence and action needed.

**While it runs**

- Supervise through the agreed stopping point. Continue independent authorized work through blockers. Respect time limits.
- **A failed attempt is a finding, not a blocker.** Say what you expected, what happened and what best explains it. Then test the most informative alternative within scope. After two failures of one idea, stop patching it, recheck the cause and how others solve it, and try only a genuinely different approach. Before a third attempt, write on the issue what ruled out the old idea and what is different about the new one. If two different approaches in a row bring neither progress nor a new explanation, stop that goal, record the best result so far and move to other work. Build what depends on an experiment only after it succeeds. Call work blocked only when it needs an owner decision, needs evidence or access you cannot get, would cross a limit, or has run out of time or usage.
- **Explain each choice that shapes later work** so that the owner can question it, in about five short lines: the problem, what you expected and found, why this beat the simplest alternative, the main tradeoff and how sure you are. Keep the evidence on the issue.
- When a worker needs a decision from the user, ask it in this chat the same turn. A hold or a note is not asking.
- On a scope correction, preserve valid results and reassess the affected work. Never carry approval over to materially changed work.

## Messages during a round

A round stays open until every step in **Close the round** is done. A new message does not end it, even one that interrupted a command. If the conversation was compacted, reread this file.

- **A question, comment, small change or other skill.** Answer it or do it, then return to the round in the same turn. Do not end the turn on the answer or ask whether to continue. After an interrupted command, check what it finished before repeating it. A question does not expand scope.
- **Dropping an item** removes only that item. Finish and close the rest.
- **A stop, pause or hold.** Stop the work, workers under your control and monitoring. List what is unfinished, including closing steps and temporary workspaces. Resume only when the user says so, then finish that list.

While the round waits for a worker or the user, end every reply, even a one-line answer to something else, with what it is waiting for and what remains. Repeat an unanswered question.

## Close the round

1. Compare each result with its acceptance criteria in the version now on the target. Open the files and rerun the smallest check that could fail. Do not rely on a worker's report or on memory of writing it. This is the round's normal check, so a separate `reconcile` is optional. Suggest one in a fresh chat when a mistake would be costly or reports conflict. Fix authorized gaps. Keep unresolved obligations open even when a worker finished.
2. Confirm that each merge is on the target branch, dependents are updated and the merge is recorded as [GitHub tracking](references/github-tracking.md) describes. Read saved updates back. Run the phase check again and fix what this round caused.
3. Apply [cleanup](../cleanup/SKILL.md) after each merge and at closeout where standing instructions authorize it. Otherwise report candidates without removal. Execution alone never grants deletion permission. Retain permitted evidence and close finished worker sessions.
4. Account for every temporary workspace by name. Say that it was removed, or why it stays, what happens next and who does it.
5. Report outcomes, evidence links, remaining limits and the next decision. Do not infer permission for another round, a release or a change in scientific scope.
