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

- For a GitHub project, run the [phase check](../sitrep/scripts/phases.py) with `--repo OWNER/REPO` before new assignments and again at closeout. Within scope, fix problems that affect this round. Report the rest. Exit status 2 means the tracker was not read, so its state is unknown.
- Before new assignments in a Git round, apply the [consolidation plan](../reconcile/references/consolidation.md) within scope. Reuse verified decisions. Handle eligible cleanup under its own authority.
- Reuse current evidence. Resolve in-scope foundations before dependent work. Continue independent authorized work through blockers. Confirm ownership before touching shared resources. Only contact other people or coordinators when authorized. Give them the specific overlap, reusable evidence and action needed.
- Work solo unless delegation is authorized. For workers, follow the available orchestration procedure and routing rules. Verify workspace, permitted provider, included capacity, model and effort before dispatch or retry. Give each worker a distinct assignment, output, exclusions and acceptance test. Respect writer limits and independent review rules.
- Match each launch to a live worker or verified completion, actual settings and assignment. Investigate uncertain starts before retrying to avoid duplicates. Supervise through the agreed stopping point. On a scope correction, preserve valid results and reassess the affected work. Never carry approval over to materially changed work.
- Label each temporary workspace when creating it with its job and what ends it, for example `Temporary · test repair for #12 · remove once merged`. In Orca use `--comment`. Otherwise record it on the work issue.
- When a worker needs a decision from the user, ask it in this chat the same turn. Do not leave it in the worker's chat or record it only as a hold.
- A progress question does not expand scope. Respect time limits. On an explicit stop, stop the work, workers under your control and monitoring. Wait for authorization before resuming.

## Close the round

Compare each result with its acceptance criteria and the version actually checked. Fix authorized gaps. Keep unresolved obligations open even when a worker finished. Verify saved updates, retain permitted evidence and close finished worker sessions. After each merge, verify dependents and issue updates before applying [cleanup](../cleanup/SKILL.md) where standing instructions authorize it. Repeat the eligibility check at closeout under the same authority. Otherwise report candidates without removal. Execution alone never grants deletion permission. Account for every temporary workspace by name. Say whether it was removed, or why it stays, what happens next and who does it. If one waits on the user, ask now. Report outcomes, evidence links, remaining limits and the next decision. Do not infer permission for another round, a release or a change in scientific scope.
