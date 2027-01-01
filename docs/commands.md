# More examples and what each command may change

The [README](../README.md#use-the-commands) has the first examples and the main limits.

| Example | Result |
| --- | --- |
| `$director regroup` | Identify missing owners, bottlenecks and work that can proceed independently. |
| `$release Check the proposed package` | Show verified evidence, missing checks and the next owner. |
| `$horizon Which assumptions would most change our conclusion?` | Ranked questions and the smallest useful checks. |
| `$mobilize Revise the plan. What have we tried?` | Each task shows the earlier outcome, its source and what changes this time. |
| `$execute Set up GitHub tracking only.` | Verify or establish phases, issues and the pinned overview, plus a linked Project for parallel work, then stop. |
| `$execute Clean up the roadmap.` | Show where every item would go, wait for approval, move it and check that nothing was lost. |
| `$reconcile` | Check each finished result against its evidence. Say what is done, what should reopen and why. |
| `$testing Why does our full check take so long?` | The step or group that sets its length, a fix and proof that the same faults are still caught. |
| `$cleanup` | Recheck and remove eligible workspaces and local branches in this project in one step. Add `dry run` to see which could go, and why the rest stay, without changing anything. |

## What each command may change

Sitrep, horizon and mobilize are read-only, even when the same message asks them to act. They reply with the `execute` line to send. Questions and small changes during an `execute` round do not end it. Say stop or hold to pause it. Reconciliation writes only with authorization and leaves removals to `cleanup`. Cleanup preserves active work, unmerged commits, unique files, stashes and remote branches. It may close an unused shell once it verifies an empty prompt, no jobs and no unsaved work. After a verified squash merge it can remove a finished idle checkout and move an eligible branch into a recoverable local archive. With separate permission for idle unmerged work, it can also archive committed drafts after verifying their recorded findings and how to resume. The [archive checks](../skills/cleanup/references/eligibility.md) protect the original commits and any branch still in use. The [GitHub setup](../skills/execute/references/github-tracking.md) runs before approved execution rounds on GitHub projects. It needs access to the intended repository and Project. Existing issues remain the work records. A missing permission is reported separately from a missing tracker.
