---
name: cleanup
description: Use when the user explicitly invokes $cleanup or /cleanup to preview or remove completed, merged workspaces and local branches. Default to a read-only preview.
disable-model-invocation: true
---

# Cleanup

Start with a **read-only preview**. `$cleanup` alone, a request to check eligibility or an ambiguous request stops at the preview. Remove items only when the user explicitly requests removal, for example `$cleanup remove merged and finished work in this project`. An earlier preview is never proof that removal is still safe. Recheck immediately and act only within the requested scope.

Follow local instructions and check Git status first. Stay in the named project. Respect other owners. Cleanup never authorizes merging, closing another session, deleting remote branches, touching stashes or sweeping unrelated directories.

## Decide what can go

List local branches, linked checkouts and the owning tool's workspaces. Include local branches with no checkout. Match each candidate to the actual target branch, task and pull request. Check **all** the following before removal.

1. **Done.** The task is complete, its changes were merged into the intended target and no pending work or unique evidence depends on the workspace. A closed but unmerged request is insufficient. Identify any later commits. Confirm the current target from an up-to-date authoritative source. A branch's own upstream is not proof of integration.
2. **Disposable.** The current tip has no unique commits against that target. Check ancestry and commit counts. Retain divergent or uncertain histories, including squash or rebase cases where the original commits remain unique. Do not use force to make these disappear.
3. **Idle.** Verify no live or unverifiable workers, terminals, locks, other clients, pending jobs or dependent workspaces. Never remove the primary or current checkout, the default branch, protected or shared branches, or work under another owner's control. Retain active work until a later check confirms it is idle.
4. **Clean.** Inspect staged and unstaged changes, submodules, untracked and ignored files, nested repositories and relevant stashes. Preserve all stashes. Keep the workspace and branch if any unique files, local results, relevant stashes or uncertain artifacts remain. Ignore a cache only when verified reproducible and permitted to discard.

Read-only Git checks below supplement the project record and the workspace manager. Substitute verified values. Run file checks in each candidate checkout, including managed checkouts. A failed check means retain and explain.

```sh
git worktree list --porcelain
git branch --list --verbose --no-abbrev
git merge-base --is-ancestor "$tip" "$target"
git rev-list --count "$target..$tip"
git -C "$path" status --porcelain=v1 --untracked-files=all --ignore-submodules=none
git -C "$path" ls-files --others --ignored --exclude-standard
git stash list
```

## Remove and confirm

- Report eligible and retained items with reasons. For preview, stop here without changes. For removal, proceed only on items meeting every condition above.
- Immediately before acting, recheck the exact workspace identity, branch tip, target, activity and files. Stop on a change. Operate on one verified item at a time.
- Use the owning tool and its exact selector for a managed workspace. For an unmanaged Git worktree, use ordinary non-forced Git removal from a different checkout. If removal fails, preserve the branch. Never bypass a refusal, recursively erase a directory, bulk-prune or discard edits.
- After the workspace is gone, confirm the local branch is no longer checked out and its tip still matches. If the manager did not remove the branch, use only `git branch -d -- "$branch"` from a checkout containing the verified target. For a branch without a workspace, apply the same checks. Retain it if Git refuses safe deletion.
- Verify absence in Git and the owning tool. Report removed, retained and unverified items separately, including the reason for each exception. Log the disposition in the existing work issue when authorized. Do not create a new tracker just for cleanup.
