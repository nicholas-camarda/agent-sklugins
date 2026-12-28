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
- Verify workspace removal in Git and the owning tool. Confirm the local branch remains at its original tip with no checkout. For a verified squash, apply the archive checks below. Otherwise only delete a branch proven reachable from the current target. Use only `git branch -d -- "$branch"` from a checkout containing the verified target. For a branch without a workspace, apply the same checks. Retain it if Git refuses safe deletion.
- Verify deleted branches are absent and retained branches still resolve to their original tips. Report removed, archived, retained and unverified items separately, including the reason for each exception. Log the disposition in the existing work issue when authorized. Do not create a new tracker just for cleanup.

## Archive a verified squash

Only after all [case 2 and archive checks](references/eligibility.md) pass, repeat the history proof and recheck exclusive access immediately before this transaction. Set `branch` to the exact short name and `tip` to the verified full commit ID. Move the name into the local archive atomically. A changed tip or an existing destination must abort the move.

```sh
set -eu
test -n "$tip" && test -n "$branch" || exit 1
test "$(git check-ref-format --branch "$branch")" = "$branch"
source_ref="refs/heads/$branch"
archive="refs/archive/cleanup/$tip/$branch"
test "$(git rev-parse --verify "$source_ref^{commit}")" = "$tip"
usage=$(git for-each-ref --format='%(symref)%(worktreepath)' "$source_ref")
test -z "$usage"
git update-ref --no-deref --stdin <<EOF
start
create $archive $tip
delete $source_ref $tip
prepare
commit
EOF
test "$(git rev-parse --verify "$archive^{commit}")" = "$tip"
remaining=$(git for-each-ref --format='%(refname)' "$source_ref")
test -z "$remaining"
```

On any failure stop for this item and inspect both names. Verify the original commit and its history are readable from the archive and the workspace is absent. Record the archive reference locally. Restore when requested with `git branch -- "$branch" "$archive"` after confirming the name is free. Keep the archive. Never push it or use forced deletion.
