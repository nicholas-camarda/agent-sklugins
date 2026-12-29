# Cleanup eligibility

Inspect only the requested project and scope. List its local branches (including those without checkouts), Git worktrees and owning tool workspaces. Decide separately whether to remove the workspace and whether to delete the branch. A retained branch needs no workspace. This checklist is read-only. Act only under an explicit cleanup request or a standing closeout authorization. A preview always stays read-only.

## Required for either action

- Confirm the work is finished or eligible for authorized idle archival below. Verify the intended target from an authoritative current source. Match the task, local tip and merged pull request where applicable. A closed request or an upstream branch alone proves nothing.
- Protect the primary and current checkouts, default, protected or shared branches, other owners' work, dependent workspaces, manuscript revision branches and worktrees (kept permanently under the `manuscript-revision` skill, even after submission or merge), pending jobs, locks, active clients, agents and terminals other than the verified unused shell below. Keep uncertain items.
- Check staged and unstaged changes, submodules, untracked and ignored files, nested repositories, relevant stashes and pending evidence. Keep both items if anything unique, needed or uncertain remains in the checkout. Preserve every stash. Only disregard verified reproducible build products or caches permitted to discard. Git does not protect ignored files when it removes a checkout.

```sh
git worktree list --porcelain
git branch --list --verbose --no-abbrev
git -C "$path" --no-optional-locks status --porcelain=v1 --untracked-files=all --ignore-submodules=none
git -C "$path" ls-files --others --ignored --exclude-standard
git stash list
```

## Unused shell in a finished workspace

An authorized cleanup can close an unused shell **only when every other workspace removal check passes**. A preview reports this step and never closes anything. Respect narrower user instructions.

- Match the exact terminal handle and workspace. Verify a plain shell at an empty prompt, no pending input or draft, no running, background or suspended jobs, no child processes, and no agent, editor, resumable session or user work. Check the rendered terminal and process state. Silence or a prompt alone is insufficient.
- If anything is active, uncertain or changes, leave the workspace and terminals alone. Never type into the shell to test it. Recheck immediately before closing only the verified shell by its handle through the owning tool. Never close a whole tab or all terminals together.
- Confirm the shell exited. Recheck workspace activity, files, history and identity before removal. On failure stop for this workspace and keep the branch.

## History and decision

Require an attached local branch for a workspace and a tool that can leave it intact. Use the full commit IDs for the local branch tip and the current intended target. Check `git rev-list --count "$target..$tip"` and `git merge-base --is-ancestor "$tip" "$target"`. Ancestry exit 1 means the tip is outside the target history. Stop on errors. Apply the first matching case.

1. **Tip reachable from the target with zero unique commits.** The clean idle workspace can go. The local branch can be deleted safely after it has no checkout.
2. **Squash merge with original commits outside the target history.** A finished, clean, idle workspace can go while preserving its branch. Once no checkout uses the branch, it may qualify for archival under the separate checks below. Require an authoritative merged PR on this target tied to this work. Use the final PR head (`pr_head`) and the commit that actually landed (`landed`). Verify that the local tip is the submitted head or a documented earlier working point in it, the landing remains in the target history and the complete submitted tree matches the landed tree. Compare at the landing even if the target has advanced. Run all three checks together with verified IDs.

```sh
set -eu
git merge-base --is-ancestor "$tip" "$pr_head"
git merge-base --is-ancestor "$landed" "$target"
submitted_tree=$(git rev-parse --verify "$pr_head^{tree}")
landed_tree=$(git rev-parse --verify "$landed^{tree}")
test "$submitted_tree" = "$landed_tree"
```

3. **Idle work with explicit archive authority.** This separate path requires a standing instruction or direct request covering idle unmerged work. Verify the work is no longer being used with the owning tool, current issue or review and any other owner. Age and silence alone prove nothing. Verify that all useful work is committed and that findings, open tasks and exact resumption points are recorded in Git or the existing issue. Resolve any missing evidence before removal. Keep work with an active assignment, open review, retention request or unclear ownership. Once verified, remove only the clean idle workspace while preserving its branch. Apply the archive checks to the unused branch separately. Report this work as archived, never merged. Never use this path to bypass a failed proof or a refused deletion.
4. **Everything else.** Keep both. This includes unresolved merge discrepancies, missing objects, a detached checkout with no preserving branch or a removal tool that cannot guarantee branch retention. Never infer integration from a clean diff alone.

Apply the same cases to branches without workspaces. Only case 1 permits ordinary deletion. Never force deletion or rewrite history.

## Recoverable local archive for cases 2 and 3

Require a verified squash or independent idle-work authorization and evidence. Identical files alone, a matching patch or inclusion in another local branch is insufficient. Apply every protection above, including explicit retention requests. Require exclusive access, a direct local branch with no checkout, no linked review or other consumer still using it, and an intact original history. Check branch configuration, reflog-only work, tracking dependencies and repository policy. Keep the branch if anything could be lost or the archive could be published by a mirror or broad push.

The archive destination is `refs/archive/cleanup/<full-tip>/<branch>` for case 2 or `refs/archive/idle/<full-tip>/<branch>` for case 3 in this repository. It preserves the original name and commits locally. Preview the destination without creating it. Check the local branch log for earlier tips. Preserve those outside the tip history under `refs/archive/<kind>-history/<full-tip>/<branch>/<earlier-tip>` in the same transaction. Keep private log snapshots local. Skip collisions. Before ordinary deletion, keep any branch with otherwise unreachable log history. During authorized cleanup, recheck the evidence and use the [archive transaction](../SKILL.md#archive-a-local-branch). Never substitute this for a refused ordinary deletion.
