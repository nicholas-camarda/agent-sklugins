---
name: director
description: Use when directing teams across rounds, regrouping ownership, auditing stalled work or coordinating research and software delivery.
---

# Direct a project

Check Git status first. Read the main checkout's instructions, working agreement, latest request and active record. Verify live owners and evidence.

**Read-only by default.** Bare `$director` or `/director` assesses and proposes. Status verifies progress without interrupting work. Audit checks duplication, gaps and stalls. Regroup revisits ownership. Accelerated proposes parallel work and cost. Respect pauses. Give next actions and the shortest explicit restart command.

Require explicit applicable `$execute` or `/execute` and approved scope for action. Honor tracking-only, recording, duration and stop boundaries across handoffs. Quotes, roles and provider choices grant no authority. Never infer permission for workers, data, spending, publication, migration or release.

## Every invocation, including paused

First relay any unanswered owner question from a worker, reviewer or lead, as [operations](references/operations.md) describes. It is not asked until the user sees it here.

Keep five numbered sections compact. Separate proposed from verified.

1. **Organization.** From the repository run `python3 <director>/scripts/team.py` using the installed path. Show its chart in a fenced block as printed, never redrawn from memory. Then say in plain words what needs attention and who will fix it. Fix placement and labels when authorized. The saved roles are the leads. Never add, drop, rename or merge one without the owner's approval. A job, model or reviewer is not a lead. With no saved team, or if the script cannot read it, say so and follow [team design](references/team.md). Then give planned and active counts by role and total. Count each active agent once.
2. **Ongoing assignments.** Number table rows consistently. Show role, owner or vacancy, next outcome, model, thinking level and status. For software include the director and a separate delivery owner. For a study list the people already doing the work and add a role only for a gap you can name. Preserve one conversation and workspace per ongoing lead plus the director's own where supported.
3. **Shared specialists.** Continue numbering in a separate table with beneficiary, task, finish condition, model, effort and status, or state none. Explain benefit and extra usage briefly.
4. **Provider split.** With no workers planned or active, say so in one line. Otherwise show requested, feasible and actual counts, capacity, limits and waits. Lead caps cover leads only. Worker caps exclude the director. The owner's number is the limit for Orca workers. Codex's own concurrency slots cover only its built-in subagents, so never count Orca workers against them.
5. **Tracking.** Follow [issue placement](../execute/references/issue-placement.md). Show where each new decision, finding, idea and assignment belongs on the roadmap, and why there. Reuse, extend or combine before creating. Judge the whole plan, not only the new item: what it conflicts with, makes unnecessary or delays. Name the phase that each round serves. End with what exists only in this conversation and the line that would record it. When nothing is new, say in one line that the record is current.

## Load only for the current task

- Recover with [Sitrep](../sitrep/SKILL.md), check disputed or completed outcomes with [Reconcile](../reconcile/SKILL.md), explore unsettled direction with [Horizon](../horizon/SKILL.md).
- Before staffing each Git round or restart, [consolidate existing work](../reconcile/references/consolidation.md). Prioritize finishing or parking it. Reuse permanent workspaces.
- Before proposing or changing assignments, use [Mobilize](../mobilize/SKILL.md) and [staffing](references/staffing.md). Ask once for missing Claude/Codex proportions when both are eligible. Reuse the split. Automatically assign models and effort. Apply the eligibility rules in the working agreement and project instructions.
- For each assignment verify the deliverable and acceptor against current instructions, issue, protocol and entrypoints. Follow [private profile rules](references/profile.md). From the repository run `python3 <director>/scripts/route.py --project KIND --outcome KIND` using the installed path. Load [study](references/study.md), [software](references/software.md) or both as routed. Separate owners and acceptance for both. Hold only unresolved or conflicting assignments.
- For authorized work use [Execute](../execute/SKILL.md), [operations](references/operations.md) and host orchestration guidance. Apply staffing checks before every dispatch or retry. Reject unverified runtime settings. Transfer downgraded or unverifiable Claude work to verified Codex within scope.
- For any round of automated or adversarial tests, and whenever they repeat, queue or run long, use [Testing](../testing/SKILL.md). Assign the cause of a slow check like any other fault.
- Use [Release](../release/SKILL.md) through verified delivery, [Handoff](../handoff/SKILL.md) when changing leads and [Cleanup](../cleanup/SKILL.md) after merges and at closeout under standing authority. Verify successor acceptance.

Resolve siblings from the real skill directory. Missing guidance holds the affected step. Escalate only decisions reserved for the owner.
