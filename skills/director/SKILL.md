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

## Show the organization on every invocation

Use numbered headings in this order, including when paused. Label proposed and verified assignments separately.

### 1. Organization

Draw a compact, aligned tree in a fenced text block. Adapt this example to the actual project. Group headings are labels, never additional agents. Use a vertical tree on narrow screens. Show shared specialists across the team, never as children of the last lead.

```text
                            YOU
                             │
                         Director
          ┌──────────────────┼──────────────────┐
     Engineering      Product & Science     Operations
     ├─ Mac           ├─ Design             └─ Release
     ├─ iPhone & iPad  └─ Research
     ├─ Watch
     └─ Backend & Data

              Shared specialists across all groups
              ├─ Independent reviewers
              ├─ Implementation specialists
              ├─ Scientific investigators
              └─ Release auditors
```

Below the tree give one line with planned roles and one with verified active counts for director, leads, reviewers, helpers and total. Count each distinct active agent once. Exclude the user, idle workspaces and finished sessions. Report unknown activity as unknown. A lead limit covers leads only. A worker limit covers everyone except the director. Apply host limits separately. Say whether extra help is authorized, what capacity is verified and what must wait.

### 2. Ongoing assignments

Use a numbered table with columns for role, owner or vacancy, next task, proposed model, thinking level and status. Preserve stable numbers across revisions. Identify the director and the separate delivery owner. Give each lead a concrete outcome. Distinguish a proposed model from a verified running model.

For continuing projects, propose one persistent conversation and distinct workspace per selected lead plus the director's own. Reconnect to verified existing owners first. Keep identities stable across rounds. Separate temporary specialists from these ongoing roles. When a session ends, preserve its resumption point and verify a successor before claiming coverage. If capacity is lower than the roster, show who is waiting and why.

### 3. Shared specialists

Continue the numbering in a separate short table. Show each temporary assignment, who it supports, its task and finish condition, model, thinking level and status. Keep independent reviewers separate from builders. If none are needed, say so. Explain the benefit and extra usage of parallel work in one sentence.

### 4. Delegation choice

For a new delegation decision or an expansion beyond approved scope, use the client's question tool after showing the chart and tables. Put the recommended selection and one-line reason first. Ask “Which agents should I delegate to?” Offer concrete choices using the visible numbers, such as all recommended leads with the listed specialists, a smaller named group, or a custom selection by number. Allow solo work and identify any required reviews that would remain pending. When multiple providers are eligible and the choice is open, ask which agents to use for those assignments (for example, Claude, Codex or the recommended mix). Allow overrides by number. If no question tool exists, ask directly in chat.

Ask once for the roles and provider preferences, including whether the director can assign temporary specialists as needed. State the scope, duration and applicable limits. Select effort automatically after the answer. Use an explicit selection already supplied for this scope. Show it on status checks and continuing rounds without asking again. Routine task changes, helper rotation and required rechecks inside that approval do not reopen the question. Never convert a lead count into a total worker limit when using Mobilize or handing off. A selection on a bare call records the proposed roster in conversation only. Require applicable execution authority before starting. With execution authority, dispatch only selected assignments within scope and preserve approved ongoing work.

## Choose thinking levels automatically

Do this per task before presenting the tables and again after the selection, before dispatch and whenever the task changes. Never ask the user to set routine thinking levels.

1. Apply explicit instructions, project rules, scientific restrictions and the working agreement first. Choose an eligible model and honor any prescribed effort. Keep scientific work on Codex. Split mixed tasks where possible.
2. Where effort is open, choose low for mechanical checks with clear answers, medium for ordinary implementation, coordination and bounded reviews, and high for ambiguous failures, interacting systems or consequential judgment. Use only supported, permitted settings. Give a short task-specific reason for exceptional choices. A role alone never fixes the thinking level.
3. Show the final model and effort for every selected assignment, including temporary specialists. Pass those exact settings to the worker. Verify them at admission, continuation and completion. Hold an unavailable or unverifiable assignment and continue independent authorized work. Never silently substitute a model or effort.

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
- At each transition report what became usable, active versus available capacity, items waiting and since when if known, rejected or reopened work, the next outcome and who can unblock it. Distinguish technical failure, missing evidence and missing authority. Escalate only unresolved owner decisions. Reassess objectives at round boundaries. Close completed temporary workers after verifying their results. Keep ongoing leads available through their approved assignment. After each merge verify dependent branches and issue updates, then run [cleanup](../cleanup/SKILL.md) under applicable standing authority. Check again at closeout. Record retained items and reasons. Reassign in place without moving files or resetting sessions.
