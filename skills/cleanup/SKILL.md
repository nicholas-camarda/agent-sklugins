---
name: cleanup
description: Use when the user explicitly invokes $cleanup or /cleanup to remove finished, merged local workspaces and branches in the current project.
disable-model-invocation: true
---

# Cleanup

An explicit `$cleanup` or `/cleanup` on its own authorizes removal of eligible items in the current project. Apply any narrower scope the user specifies. Proceed without a prior preview or a second confirmation. A quote, example or question about the command grants no permission. If the user asks for a dry run or says to make no changes, report eligibility and stop.

Follow local instructions and check Git status first. Confirm the intended project. If the target is ambiguous, leave it untouched. Cleanup never authorizes merging, closing an agent or user session, deleting remote branches, touching stashes or sweeping unrelated directories.

Read and apply the [eligibility checks](references/eligibility.md) on every run. Keep anything you cannot verify, including when the checks are unavailable. A previous preview cannot establish current eligibility. A verified unused shell in an otherwise removable workspace is the only terminal an explicit cleanup may close. Follow the shared checks first.

## Remove and confirm

- Decide workspace removal separately from branch deletion. For each eligible item, immediately recheck the exact workspace identity, branch tip, target, activity and files. Skip that item if anything changed. Operate on one verified item at a time.
- Use the owning tool and its exact selector for a managed workspace. Require branch preservation during removal. For Orca, omit `--delete-branch` and `--force`. For an unmanaged Git worktree, use ordinary non-forced Git removal from a different checkout. If removal fails, preserve the branch. Never bypass a refusal, recursively erase a directory, bulk-prune or discard edits.
- Verify workspace removal in Git and the owning tool. Confirm the local branch remains at its original tip with no checkout. **For a verified squash with unique commits, keep the branch and continue to the next item.** Only delete a branch proven reachable from the current target. Use only `git branch -d -- "$branch"` from a checkout containing the verified target. For a branch without a workspace, apply the same checks. Retain it if Git refuses safe deletion.
- Verify deleted branches are absent and retained branches still resolve to their original tips. Report removed, retained and unverified items separately, including the reason for each exception. Log the disposition in the existing work issue when authorized. Do not create a new tracker just for cleanup.
