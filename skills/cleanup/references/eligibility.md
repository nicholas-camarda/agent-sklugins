# Cleanup eligibility

Inspect only the requested project and scope. List its local branches (including those without checkouts), Git worktrees and owning tool workspaces. Decide separately whether to remove the workspace and whether to delete the branch. A retained branch needs no workspace. This checklist is read-only. Only an explicitly requested cleanup can act on its results.

## Required for either action

- Confirm the task is finished and the intended target from an authoritative current source. Match the task, local tip and merged pull request where applicable. A closed request or an upstream branch alone proves nothing.
- Protect the primary and current checkouts, default, protected or shared branches, other owners' work, dependent workspaces, pending jobs, locks, active clients, agents and terminals. Keep uncertain items. An open terminal can be an idle shell. If explicitly authorized to close unused shells, verify an empty prompt, no pending input or session to resume, no child processes, jobs or other activity and no user work. Recheck before closing only that shell by its exact handle, then verify inactivity. A preview never closes anything.
- Check staged and unstaged changes, submodules, untracked and ignored files, nested repositories, relevant stashes and pending evidence. Keep both items if anything unique, needed or uncertain remains in the checkout. Preserve every stash. Only disregard verified reproducible build products or caches permitted to discard.

```sh
git worktree list --porcelain
git branch --list --verbose --no-abbrev
git -C "$path" --no-optional-locks status --porcelain=v1 --untracked-files=all --ignore-submodules=none
git -C "$path" ls-files --others --ignored --exclude-standard
git stash list
```

## History and decision

Require an attached local branch for a workspace and a tool that can leave it intact. Use the full commit IDs for the local branch tip and the current intended target. Check `git rev-list --count "$target..$tip"` and `git merge-base --is-ancestor "$tip" "$target"`. Ancestry exit 1 means the tip is outside the target history. Stop on errors. Apply the first matching case.

1. **Tip reachable from the target with zero unique commits.** The clean idle workspace can go. The local branch can be deleted safely after it has no checkout.
2. **Squash merge with original commits outside the target history.** Remove the workspace only. Keep the local branch at its exact tip. Require an authoritative merged PR on this target tied to this work. Use the final PR head (`pr_head`) and the commit that actually landed (`landed`). Verify that the local tip is the submitted head or a documented earlier working point in it, the landing remains in the target history and the complete submitted tree matches the landed tree. Compare at the landing even if the target has advanced. Run all three checks together with verified IDs.

```sh
set -eu
git merge-base --is-ancestor "$tip" "$pr_head"
git merge-base --is-ancestor "$landed" "$target"
submitted_tree=$(git rev-parse --verify "$pr_head^{tree}")
landed_tree=$(git rev-parse --verify "$landed^{tree}")
test "$submitted_tree" = "$landed_tree"
```

3. **Everything else.** Keep both. This includes later local commits even with identical files, an unknown merge, missing objects, mismatched trees, a detached checkout with no preserving branch or a removal tool that cannot guarantee branch retention. Never infer integration from a clean diff alone.

For a branch without a workspace, only case 1 permits deletion. Never force deletion or alter history to pass a check.
