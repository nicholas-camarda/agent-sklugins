---
name: mobilize
description: Use when the user requests a proposed or revised execution plan, a prerequisite audit before starting, or a breakdown of parallel work with owners, models and effort. Plan only.
---

# Mobilize

Answer **“If I said go, what would you start first?”** Work from the latest scope, existing decisions and project instructions. Check Git status first where applicable.

For Git rounds, lead with a [consolidation plan](../reconcile/references/consolidation.md). Assign unfinished work first and justify any additional workspace. Stay read-only.

## Check prior work before suggesting a task

Check **every candidate** before recommending it, even in a question, a later round, a revision or an idea outside the tracker. This check is part of planning and needs no separate reconciliation request.

1. Search by goal, method, inputs and success criteria, including earlier names. Use prior discussions and available memory as leads. Check relevant open and closed issues, comments, reviews and Git history. Follow transfers and verify claims against code, tests and permitted reports, including work that never landed.
2. Distinguish discussion, implementation, testing and demonstrated results. Reuse valid evidence and explain important exclusions. Omit unchanged repeats, including failed attempts, unless a specific replication question justifies one. Respect holds and deferrals.
3. Beside **each proposed assignment**, state **what was tried** with a link or precise source, **the outcome** and **what changes this time**. Identify the gap or decision the new work would resolve. Share a short note across numbered assignments only when the evidence and rationale match.

If no match turns up, name the sources checked and limit the claim to that search. If evidence is missing or conflicting, mark the outcome unknown and identify the smallest check needed before repeating work.

Trace each material prerequisite to the original requirement. Check for partial coverage and changes since testing or review. Plan a remedy and a completion test for each gap. Block only the dependent work.

When a planned repair resembles two or more recent ones, look for a shared cause before planning another separate fix. If the evidence supports one, plan a single repair at that cause. If not, say why the faults are separate.

## Present the proposal in this order

Open with the project's goal in one sentence, from the roadmap or the user's own words. If none is recorded, state your reading as an assumption to confirm. Say how each phase brings the goal closer. Point out any phase or assignment that does not and suggest dropping or deferring it.

1. **First round.** State the objective and number the assignments. For each, show readiness, owner, concrete output and how completion will be verified. Plan that check with [Testing](../testing/SKILL.md), including its expected duration and what can run at the same time. Size each so that one or two changes can finish it. Split larger ones. Group independent work and call out shared files, inputs or decisions that require sequencing.
2. **Next rounds.** Lay out the whole plan as named phases in order. Reuse the project's existing milestones and names. For each phase give its outcome, what it comes after and numbered finish conditions that someone can check. Put each assignment in the earliest phase that cannot finish without it and name the condition it serves. If the phase could finish without it, move it later or leave it unscheduled. Keep the same staffing detail. Give the result or decision that unlocks each step, including what would justify simplifying, changing or stopping the plan.
3. **Progress record.** Link the existing record. Show the issue and phase for each assignment, chosen as [issue placement](../execute/references/issue-placement.md) describes, and distinguish what is already there from what exists only in this conversation. Identify any missing issue, project or other tracking setup. If GitHub setup is needed, propose it as the first administrative step under explicit execution.
4. **Foundations.** Summarize prerequisite evidence, transfers, gaps and remedies with links. Separate a completed assignment from proof that its intended outcome was achieved.
5. **Coordination.** Identify what belongs here, what another owner controls, which evidence can be reused and when to coordinate. Explain any decision only the user can make, recommend an option and state its consequence.
6. **What we may be missing.** End a full plan with one or two ideas that could change it, such as an untested assumption or a simpler route. Give the reason and the smallest check for each. Draw them from what you read for the plan and check that they are not already scheduled. Mark them as ideas. Give them no assignment number and leave them out of the staffing and the approval example. If nothing stands out, say so. For a narrow request skip this section. The one exception is an idea that could make the task unnecessary or change how it should be done. Put that in one sentence before the plan, then plan the task as asked. Suggest `$horizon` or `/horizon` only when a deeper look is worth its cost.

## Staff the work proportionately

Plan solo. For substantial work, recommend the smallest effective team in the first round. Proactively identify where parallel work would materially improve speed, coverage or quality. Compare the useful options briefly, using the same assignment numbers throughout.

- **Economical** uses the coordinator alone for routine work and identifies any required independent review.
- **Balanced** uses a small team for independent tasks, often two workers.
- **Accelerated** uses more workers, for example four, only when enough independent work justifies the extra usage.

These sizes are examples. For each viable option, give the peak concurrent worker count excluding the coordinator, expected benefit and relative subscription usage. Explain where extra workers stop helping. Respect solo requests, budgets and concurrency caps. Avoid duplicate investigations and repeated context. If only one option makes sense, say why.

Show which readers, reviewers and implementers could run together after approval. Give each writer distinct files and a separate worktree. Sequence conflicting edits, exclusive resources, dependent decisions and integration. Keep required reviews visible even when delegation is unavailable.

When planning workers, specify a proposed model and effort for **each** agent in every round, including independent review when required. Follow the applicable working agreement. Match capabilities to the work and reserve expert judgment for the tasks that need it. Check availability when possible and flag uncertainty. Distinguish useful parallel assignments from simultaneous capacity and permitted writers. Keep legitimate solo work with the coordinator.

For continuing projects separate persistent responsibility from simultaneous worker count. Show the actual ceiling, who is active, how helper and review slots rotate, and who owns each supported target through delivery. Check provider preferences, model restrictions and deadlines. Replan only affected work if capacity changes. A release assessment is an intermediate result when the requested outcome is delivery.

Before sending, remove any proposed task that lacks a supported reason to do it. When revising a proposal, retain stable assignment numbers, settled decisions and valid evidence. Show changes and reasons. Never transfer approval to materially changed work.

End with a concise approval example naming the scope, staffing option, worker limit and each limit that affects this work. Never write “keep all other holds”. A plan or “proceed” alone grants no worker permission. If the same message also asks you to start, that does not authorize it here. Finish the plan, change nothing, and give the exact `$execute` or `/execute` line to send, with its scope. Reuse explicit worker approval within its stated scope. State what remains unstarted. Planning grants no authority to publish, contact others, inspect reserved records, implement fixes or dispatch workers. Respect holds even when the user also wants urgent prerequisites fixed.
