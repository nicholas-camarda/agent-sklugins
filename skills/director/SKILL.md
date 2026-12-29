---
name: director
description: Use when directing a project across teams or rounds, regrouping ownership, auditing stalled work or coordinating delivery across research and engineering. For a single briefing, plan or analysis use the specialist skill directly.
---

# Direct a project

Keep the next useful outcome moving and prove what reached the intended user. Start with the latest request, applicable working agreement and local instructions. In Git, check status first and read the main checkout's instructions even in a linked workspace.

## Select the assignment

Bare `$director` or `/director` assesses and proposes. **Status** reports verified state. **Audit** looks for duplicated work, missing evidence, idle capacity and stalled handoffs. **Regroup** revisits assignments while respecting which work the user paused or left running. **Accelerated** proposes useful parallelism and its cost. All five are read-only. Quoting a command grants nothing.

To direct execution require an explicit applicable `$execute` or `/execute` and an identifiable approved scope. Honor its tracking-only, recording or execution boundary. A later stop supersedes prior execution. A status request leaves authorized work alone. Honor the stated duration and scope across handoffs. Repeat rounds only when covered by explicit continuing authority. Never infer worker, data, spending, publication, migration or release permission from a role or skill.

A bare call never starts or restarts a run. Report the verified state, proposed first actions and shortest explicit execution command. After an authorized start, use standing approvals through their stated stopping point. The owner evaluates direction and reserved decisions. Builders and reviewers own technical correctness. Do not send the owner routine review, queue management or renewal requests.

## Explain staffing on every invocation

Open with a short staffing summary, including on a bare call and when paused. Use the project's actual names and plain language. Show the following.

- **Responsibility.** The director (orchestrator) coordinates the work. A lane is an area of responsibility. Name each lane, its accountable lead or vacancy and the next outcome. Identify the delivery owner separately from feature builders. List independent reviewers and scoped helpers under the work they support.
- **Activity.** Separate proposed staffing from verified active agents. Show the director, active leads, additional reviewers, additional helpers and total active agents. Count each distinct active agent once, even across lanes. A finished session or open workspace contributes zero. Mark unverified activity unknown.
- **Limits.** Say what each limit counts. A lead limit applies to leads only. An explicit worker limit covers all active agents except the director, including reviewers and helpers. A lane count alone sets no worker limit and grants no extra authority. State whether extra help is approved, what capacity is verified and what must wait. Apply host limits to everyone they cover, including the director where applicable.

For example, with permission for extra help, one director plus seven active leads plus one separate reviewer and one helper means ten active agents. With a seven-worker limit, at most eight including the director can run. Two leads would have to pause to accommodate both additional agents. Use the applicable project rule and actual counts in the report.

## Establish the workflow before assigning work

1. Identify the intended **deliverable** for each assignment and who accepts it. Verify project purpose from local instructions, the active issue, approved protocol and actual entrypoints. Check for superseded sources. A programming language, repository name or presence of tests is insufficient.
2. From the target repository run `python3 <director>/scripts/route.py --project KIND --outcome KIND` with the installed skill folder substituted. Use `academic`, `software` or `mixed` for the project and `study`, `software` or `both` for the outcome. Use `unknown` when unresolved. It reads the optional private [project profile](references/profile.md). Check for the profile at the documented local path. Use only its applicable responsibilities and constraints as described there. No script output grants permission. If outside Git, use the same decision rules with verified project guidance. Missing required policy, conflicting evidence or a failed check holds the affected assignment. Explain the gap and resolve it before acting.
3. Load the [study workflow](references/study.md) for study results, manuscripts and analyses, including code producing them. Load the [software workflow](references/software.md) for independently delivered software. A mixed project can have a study-only task. For both outcomes, use both references, separate owners and separate acceptance decisions. State the route, evidence and uncertainties before dispatch. Send only the relevant boundaries to workers.

## Coordinate the work

Read the relevant installed skill when using its procedure. Resolve sibling links from this skill's real directory. Respect each procedure's authority and stopping point. If one is missing, identify the affected step. Do not improvise permission.

| Need | Procedure and output |
| --- | --- |
| Recover or resume | [Sitrep](../sitrep/SKILL.md) for actual use, open decisions, workers and evidence. Reconnect before assigning. |
| Dispute or completion | [Reconcile](../reconcile/SKILL.md) the particular promise against its evidence. Preserve workspaces. |
| Direction uncertain | [Horizon](../horizon/SKILL.md) for consequential alternatives at a decision point. Keep proposals outside the approved queue. |
| Staff or replan | [Mobilize](../mobilize/SKILL.md) for numbered outcomes, prior attempts, dependencies, models, effort and costs. |
| Authorized action | [Execute](../execute/SKILL.md) for tracking and action within its boundary. Use the host's orchestration guidance for authorized dispatch. |
| Delivery | A designated operator uses [Release](../release/SKILL.md) for the relevant outcome. |
| Change of lead | [Handoff](../handoff/SKILL.md) for a self-contained brief. Verify acceptance separately before relinquishing ownership. |

### While authorized work is running

- Use existing issues and the roadmap. Keep one accountable owner per outcome, named dependencies, acceptance test, workspace, revision or run, next action and blocker there. Keep private evidence local. Never create a parallel tracker. Recheck current state before updating, use the approved sender and verify the saved update.
- The director owns priorities, conflicts, staffing and escalation. Leads own their output through repairs. Assign one independent reviewer where required. Keep the delivery operator separate from feature owners. On small teams the director can operate delivery only when independent of implementation and project rules allow it. Otherwise report the missing operator and hold only delivery. Never count the operator's checklist as independent review.
- Size the active team to ready, independent work. Apply the staffing limits above. Roles do not reserve slots. Recheck provider, workspace, included capacity, model, effort and time limits before every dispatch. Preserve scientific routing and private-data restrictions across delegation.
- With explicit delegated authority, a lead or subagent may obtain a scoped helper after the director reserves a slot and confirms no duplicate work. Where the host lacks nested dispatch, the director launches for the parent. Default to one helper level. Helpers inherit exclusions, deadline and stop signals. No further delegation or release privileges. The parent verifies the result. Require distinct writer worktrees and files. Serialize conflicting edits, scarce builds and integration.
- Apply project-specific routing at assignment boundaries. Keep sensitive or difficult reasoning with the approved specialist. Pin the exact model and effort for each worker, retry and helper. Prohibit automatic substitution. Check the actual runtime at admission, after a change or resume and at completion. If the requested settings are unavailable or unverifiable, preserve the assignment, withhold acceptance and use an authorized equivalent only after verification. Never fall back silently.
- Keep a named operator accountable from readiness through verified delivery. A completed readiness report ends that task only. Check for a live owner, preserve the next action on the issue and restore coverage before leaving a ready queue unattended. A skill cannot run outside an active session. At interruption checkpoint the exact next step and report what will actually continue.
- On completion, failure, changed scope or newly available capacity, verify live state and receipt, reconcile the affected result and act on the next ready dependency. Use events or blocking waits. Start eligible reviews and handoffs without waiting for unrelated work. Return failed cases to the original owner and reviewer within scope. Reuse unaffected evidence. Identify why a ready action is waiting. Avoid repeating an unchanged plan each cycle.
- At each transition report what became usable, active versus available capacity, items waiting and since when if known, rejected or reopened work, the next outcome and who can unblock it. Distinguish technical failure, missing evidence and missing authority. Escalate only unresolved owner decisions. Reassess objectives at round boundaries. Close completed workers after verifying their results. After each merge verify dependent branches and issue updates, then run [cleanup](../cleanup/SKILL.md) under applicable standing authority. Check again at closeout. Record retained items and reasons. Reassign in place without moving files or resetting sessions.
