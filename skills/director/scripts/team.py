"""Draw the saved team as it stands in Orca and list what does not match. Read-only.

The leads are the role names in the project profile. Each must equal its Orca workspace name. Only names are printed,
never the profile's descriptions. Work that landed by squash or rebase still counts as unmerged.

Exit status: 0 everything matches, 1 something needs attention, 2 the team or Orca could not be read.
"""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import re
import subprocess
import sys

from route import profile_for

HEAD = "Director"
STATES = {"working": "working", "permission": "waiting for an approval"}
UNDER_HEAD = re.compile(r"\b(audit|independent|required review|no lead)", re.I)  # labels that belong there


def git(folder, *args):
    done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True)
    if done.returncode:
        raise ValueError(f"git {args[0]} failed")
    return done.stdout


def orca(*args):
    done = subprocess.run(["orca", *args, "--json"], capture_output=True, text=True, timeout=60)
    if done.returncode:
        raise ValueError("Orca did not answer")
    result = json.loads(done.stdout)["result"]
    if result.get("truncated"):
        raise ValueError("Orca returned only part of its list")
    return result["worktrees"]


def workspaces(project):
    """This repository's Orca workspaces, without the main checkout: {id: row}."""
    lines = git(project, "worktree", "list", "--porcelain").splitlines()
    folders = [line[9:] for line in lines if line.startswith("worktree ")]
    mine = {row["id"]: row for row in orca("worktree", "list", "--limit", "500") if row["path"] in folders[1:]}
    live = {row["worktreeId"]: row for row in orca("worktree", "ps", "--limit", "500")}
    for key, row in mine.items():
        now = live.get(key, {})
        row["comment"] = " ".join((row.get("comment") or "").split())[:140]
        row["state"] = STATES.get(now.get("status"), "idle" if now else "unknown")
        row["ended"] = bool(now.get("agents")) and all(a.get("state") == "done" for a in now["agents"])
    return mine


def own_work(row, target):
    """({commit: files}, unsaved files) that this workspace holds beyond the target branch."""
    commits, current = {}, None
    # Both lists use exact names, whole files and both sides of a rename, so the same file always matches.
    log = git(row["path"], "log", "--no-merges", "--name-only", "--no-renames", "-z", "--format=commit %H",
              f"{target}..HEAD")
    for entry in log.split("\0"):
        entry = entry.removeprefix("\n")
        if entry.startswith("commit "):
            current = commits.setdefault(entry[7:], set())
        elif entry:
            current.add(entry)
    changed = git(row["path"], "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all").split("\0")
    return commits, {entry[3:] for entry in changed if entry}


def overlaps(rows, work):
    for a, b in combinations(rows, 2):
        (first, unsaved_a), (second, unsaved_b) = work[a["id"]], work[b["id"]]
        # Commits both hold came from a common base, so only work done since then can collide.
        left = unsaved_a.union(*(files for key, files in first.items() if key not in second))
        right = unsaved_b.union(*(files for key, files in second.items() if key not in first))
        shared = sorted(name for name in left & right if not name.endswith(".md"))  # wording conflicts are easy to settle
        if shared:
            yield a["displayName"], b["displayName"], shared


def report(leads, rows, work):
    """(chart lines, problems) for the saved leads and the live workspaces."""
    names = Counter(row["displayName"] for row in rows.values())
    head = next((r for r in rows.values() if r["displayName"] == HEAD), None)
    problems = [f"{name}: two workspaces share this name." for name in [HEAD, *leads] if names[name] > 1]
    problems += [f"{name}: no workspace has this name. It is missing or was renamed." for name in [HEAD, *leads]
                 if not names[name]]
    jobs = [row for row in rows.values() if row["displayName"] not in (HEAD, *leads)]
    chart = ["You", f"└─ {HEAD} · {head['state'] if head else 'missing'}"]

    def children(parent):
        return [job for job in jobs if parent and job["parentWorktreeId"] == parent["id"]]

    def draw(row, indent, seen):
        for job in children(row):
            if job["id"] not in seen:
                seen.add(job["id"])
                chart.append(f"{indent}└─ {job['displayName']} · {job['state']} · {job['comment'] or 'NO LABEL'}")
                draw(job, indent + "   ", seen)

    seen = set()
    for name in leads:
        row = next((r for r in rows.values() if r["displayName"] == name), None)
        chart.append(f"   ├─ {name} · {row['state'] if row else 'missing'}")
        if row:
            if head and row["parentWorktreeId"] != head["id"]:
                problems.append(f"{name}: not directly under {HEAD}.")
            draw(row, "   │  ", seen)
    chart.append("   └─ Audits and jobs no lead owns" + ("" if children(head) else " · none"))
    draw(head, "      ", seen)

    for job in jobs:
        name = job["displayName"]
        if job["id"] not in seen:
            problems.append(f"{name}: outside the team. Put it under the lead that owns it, or remove it if finished.")
        if not job["comment"]:
            problems.append(f"{name}: no label. Record the job, its issue and what ends it.")
        under_head = head and job["parentWorktreeId"] == head["id"]
        if leads and under_head and not UNDER_HEAD.search(f"{name} {job['comment']}"):
            problems.append(f"{name}: directly under {HEAD}. Move it under the lead that owns it, or add \"no lead\" to its"
                            " label if none does.")
        if job["ended"] and job["id"] in work and not work[job["id"]][0] and not work[job["id"]][1]:
            problems.append(f"{name}: its agent ended and it holds no unmerged work. Check that its result is recorded,"
                            " then clean up.")
    # An idle lead's old commits are not a collision, but its unsaved edits are still in the way.
    # Keep the commit names, so a job built on that lead's branch is not blamed for them.
    current = {key: ({commit: set() for commit in held[0]}, held[1])
               if rows[key] not in jobs and rows[key]["state"] == "idle" else held for key, held in work.items()}
    for a, b, files in overlaps(rows.values(), current):
        more = f" and {len(files) - 3} more" if len(files) > 3 else ""
        problems.append(f"{a} and {b} both change {', '.join(files[:3])}{more}. Agree on the order before either merges.")
    return chart, problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", type=Path, default=Path.cwd(), help="any folder in the repository")
    parser.add_argument("--target", default="origin/HEAD", help="branch that finished work lands on")
    args = parser.parse_args()
    try:
        common = git(args.project, "rev-parse", "--path-format=absolute", "--git-common-dir").rstrip("\n")
        profile = profile_for(Path(common))
        if profile is None:
            raise ValueError("no team is saved for this project")
        leads = [name for name in profile["roles"] if name != HEAD]
        rows = workspaces(args.project)
        work = {key: own_work(row, args.target) for key, row in rows.items()}
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        reason = error if type(error) is ValueError else type(error).__name__
        print(f"Team not checked: {reason}", file=sys.stderr)
        return 2
    chart, problems = report(leads, rows, work)
    print("\n".join(chart))
    print(f"\nNeeds attention: {len(problems) or 'nothing'}")
    print("\n".join(f"- {problem}" for problem in problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
