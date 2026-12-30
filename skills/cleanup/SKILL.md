---
name: cleanup
description: Use when the user explicitly invokes $cleanup or /cleanup to retire eligible local workspaces and branches in the current project. Also use for a read-only preview when the user asks which ones could be removed.
---

# Cleanup

Loading this skill grants no permission. Before acting, verify an explicit cleanup request or an applicable standing instruction. Otherwise stop here.

An explicit `$cleanup` or `/cleanup` on its own authorizes removal of eligible items in the current project. Apply any narrower scope the user specifies. Proceed without a prior preview or a second confirmation. A quote, example or question about the command grants no permission. If the user asks for a dry run, says to make no changes or only asks what could be removed, give the preview below and stop.

A standing instruction can independently authorize these steps at merge or task closeout. Apply it only within the stated project and triggers. Preview, read-only and stop requests always take precedence. Archiving unmerged work requires express permission covering idle unmerged work.

At an authorized merge closeout, first verify remote inclusion, updates to dependent branches and the issue record. Preserve what those dependencies still need. Check workspaces, branches and disposable files separately after each merge and at session closeout when covered. Never wait for an entire project to finish to retire eligible items.

Temporary files require a matching project instruction and verified ownership. Limit removal to named, reproducible artifacts of this assignment after saving and checking necessary evidence. Check for links, active use, shared folders, retained results and narrower holds. Keep anything uncertain. Never sweep a system temporary directory, follow a symlink for deletion or remove a session folder on exit. Record retained exceptions and measured space recovered where available.

Follow local instructions and check Git status first. Confirm the intended project. If the target is ambiguous, leave it untouched. Cleanup never authorizes merging, closing an agent or user session, deleting remote branches, touching stashes or sweeping unrelated directories.

Read and apply the [eligibility checks](references/eligibility.md) on every run. Keep anything you cannot verify, including when the checks are unavailable. A previous preview cannot establish current eligibility. A verified unused shell in an otherwise removable workspace is the only terminal an authorized cleanup may close. Follow the shared checks first.

## Preview

Change nothing, create no archives and close nothing. Report workspaces and branches separately, because one can go while the other stays. For each say remove, keep or unverified, with the reason. For a branch that would be archived name the destination. Mention any unused shell that would be closed. End with the `$cleanup` or `/cleanup` line to send. It checks everything again.

## Remove and confirm

- Protect designated permanent workspaces even when idle. For temporary ones, verify the assignment ended and any transfer is complete. For each retained exception identify the owner, remaining dependency and next check.
- Decide workspace removal separately from branch deletion. For each eligible item, immediately recheck the exact workspace identity, branch tip, target, activity and files. Skip that item if anything changed. Operate on one verified item at a time.
- Use the owning tool and its exact selector for a managed workspace. Require branch preservation during removal. For Orca, omit `--delete-branch` and `--force`. For an unmanaged Git worktree, use ordinary non-forced Git removal from a different checkout. Git refuses to remove a checkout with modified or untracked files, but **deletes ignored files without warning** (for example `runtime/`, `manifest.yaml` or `.env`). The ignored-file check is the only protection, so repeat it immediately before removal. If removal fails, preserve the branch. Never bypass a refusal, recursively erase a directory, bulk-prune or discard edits.
- Verify workspace removal in Git and the owning tool. Confirm the local branch remains at its original tip with no checkout. For an eligible squash or separately authorized idle branch, apply the archive checks below. Otherwise only delete a branch proven reachable from the current target. Use only `git branch -d -- "$branch"` from a checkout containing the verified target. For a branch without a workspace, apply the same checks. Retain it if Git refuses safe deletion.
- Verify deleted branches are absent and retained branches still resolve to their original tips. Report removed, archived, retained and unverified items separately, including the reason for each exception. Log the disposition in the existing work issue when authorized. Do not create a new tracker just for cleanup.

## Archive a local branch

After the [eligibility checks](references/eligibility.md) pass, set `archive_kind=cleanup` for a verified squash or `archive_kind=idle` for authorized idle work. Repeat the applicable proof and recheck exclusive access immediately before this transaction. Set `branch` to the exact short name and `tip` to the verified full commit ID. Move the name into the local archive atomically. A changed tip or an existing destination must abort the move.

```sh
set -eu
test -n "$tip" && test -n "$branch" || exit 1
test "$(git check-ref-format --branch "$branch")" = "$branch"
source_ref="refs/heads/$branch"
case "${archive_kind:-cleanup}" in
  cleanup|idle) kind=${archive_kind:-cleanup} ;;
  *) exit 1 ;;
esac
archive="refs/archive/$kind/$tip/$branch"
test "$(git rev-parse --verify "$source_ref^{commit}")" = "$tip"
usage=$(git for-each-ref --format='%(symref)%(worktreepath)' "$source_ref")
test -z "$usage"
# Preserve earlier drafts, including pre-rebase tips outside the current history.
log=$(git rev-parse --git-path "logs/$source_ref")
test -s "$log"
test "$(awk 'END {print $2}' "$log")" = "$tip"
umask 077
backup=$(git rev-parse --git-path "idle-history/$tip/$branch")
mkdir -p "$(dirname "$backup")"
snapshot=$(mktemp -d "$backup.XXXXXXXX")
cp "$log" "$snapshot/log"
awk '{print $1; print $2}' "$snapshot/log" > "$snapshot/ids"
sort -u "$snapshot/ids" > "$snapshot/unique"
printf 'start\ncreate %s %s\n' "$archive" "$tip" > "$snapshot/transaction"
while read -r oid; do
  case "$oid" in ''|*[!0-9a-f]*) exit 1 ;; esac
  test "${#oid}" = "${#tip}"
  case "$oid" in *[1-9a-f]*) ;; *) continue ;; esac
  test "$(git rev-parse --verify "$oid^{commit}")" = "$oid"
  if git merge-base --is-ancestor "$oid" "$tip"; then continue; else test "$?" = 1; fi
  printf 'create refs/archive/%s-history/%s/%s/%s %s\n' "$kind" "$tip" "$branch" "$oid" "$oid" >> "$snapshot/transaction"
done < "$snapshot/unique"
printf 'delete %s %s\nprepare\ncommit\n' "$source_ref" "$tip" >> "$snapshot/transaction"
sed '/^0*$/d' "$snapshot/unique" > "$snapshot/commits"
git rev-list --objects --missing=error --stdin < "$snapshot/commits" >/dev/null
cmp "$log" "$snapshot/log"
usage=$(git for-each-ref --format='%(symref)%(worktreepath)' "$source_ref")
test -z "$usage"
git update-ref --no-deref --stdin < "$snapshot/transaction"
test "$(git rev-parse --verify "$archive^{commit}")" = "$tip"
remaining=$(git for-each-ref --format='%(refname)' "$source_ref")
test -z "$remaining"
while read -r action ref oid; do
  test "$action" = create || continue
  test "$(git rev-parse --verify "$ref^{commit}")" = "$oid"
done < "$snapshot/transaction"
```

On any failure stop for this item and inspect both names. Verify the original commit and its history are readable from the archive and the workspace is absent. Record the archive reference and private log snapshot path locally. Verify restoration in disposable Git storage. Treat a missing or unreadable file-based reflog as a reason to keep the branch. Restore when requested with `git branch -- "$branch" "$archive"` after confirming the name is free. Keep the archive. Never push it or use forced deletion.
