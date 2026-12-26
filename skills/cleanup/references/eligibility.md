# Cleanup eligibility

Inspect only the requested project. These checks are read-only. List local branches, linked checkouts and the owning tool's workspaces. Include local branches with no checkout. Match each candidate to the actual target branch, task and pull request. Check **all** the following before marking an item eligible.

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
git -C "$path" --no-optional-locks status --porcelain=v1 --untracked-files=all --ignore-submodules=none
git -C "$path" ls-files --others --ignored --exclude-standard
git stash list
```
