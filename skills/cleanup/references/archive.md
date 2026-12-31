# Archive a local branch

Only for cases 2 and 3 of the [eligibility checks](eligibility.md). A branch already in the target history needs none of this.

## Check first

Require a verified squash or independent idle-work authorization and evidence. Identical files alone, a matching patch or inclusion in another local branch is insufficient. Apply every protection above, including explicit retention requests. Require exclusive access, a direct local branch with no checkout, no linked review or other consumer still using it, and an intact original history. Check branch configuration, reflog-only work, tracking dependencies and repository policy. Keep the branch if anything could be lost or the archive could be published by a mirror or broad push.

The archive destination is `refs/archive/cleanup/<full-tip>/<branch>` for case 2 or `refs/archive/idle/<full-tip>/<branch>` for case 3 in this repository. It preserves the original name and commits locally. Preview the destination without creating it. Check the local branch log for earlier tips. Preserve those outside the tip history under `refs/archive/<kind>-history/<full-tip>/<branch>/<earlier-tip>` in the same transaction. Keep private log snapshots local. Skip collisions. Before ordinary deletion, keep any branch with otherwise unreachable log history. During authorized cleanup, recheck the evidence and use the archive transaction below. Never substitute this for a refused ordinary deletion.

## Move it

After the [eligibility checks](eligibility.md) pass, set `archive_kind=cleanup` for a verified squash or `archive_kind=idle` for authorized idle work. Repeat the applicable proof and recheck exclusive access immediately before this transaction. Set `branch` to the exact short name and `tip` to the verified full commit ID. Move the name into the local archive atomically. A changed tip or an existing destination must abort the move.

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
