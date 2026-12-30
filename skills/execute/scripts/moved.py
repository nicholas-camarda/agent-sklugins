#!/usr/bin/env python3
"""Check that every open item of an old roadmap now lives in an open issue. Read-only.

    moved.py --repo OWNER/REPO --roadmap NUMBER --before old-roadmap.md [--also comment.md]

Items are compared word for word, ignoring spacing and line endings. `--also` names a saved copy of a comment that
now holds some of them, such as the standing instructions. Text outside checkboxes is not compared.

Exit status: 0 every open item was found once, 1 something needs attention, 2 the issues were not read.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import subprocess
import sys

BODY_LIMIT = 65536  # characters GitHub accepts in one issue body or comment
NEARLY_FULL = 60000
TASK = re.compile(r"\s*(?:[-*+]|\d+[.)])\s+\[([ xX])\]\s+(.*)")
BULLET = re.compile(r"\s*(?:[-*+]|\d+[.)])\s")


def items(text):
    """(ticked, words) for each checkbox, including its indented continuation lines."""
    found, inside = [], False
    for line in (text or "").replace("\r\n", "\n").split("\n"):
        task = TASK.match(line)
        if task:
            found.append([task[1] != " ", task[2]])
            inside = True
        elif inside and line[:1].isspace() and line.strip() and not BULLET.match(line):
            found[-1][1] += " " + line
        else:
            inside = False
    return [(ticked, " ".join(words.split())) for ticked, words in found]


def compare(before, roadmap, issues, also=()):
    """Problems, given the old text, the roadmap number, {number: body} of open issues and other saved texts."""
    wanted = Counter(words for ticked, words in items(before) if not ticked)
    homes, ticked_at = defaultdict(list), defaultdict(list)
    places = [(f"#{n}", body) for n, body in sorted(issues.items()) if n != roadmap]
    for place, body in places + [(f"saved comment {i}", text) for i, text in enumerate(also, 1)]:
        for ticked, words in items(body):
            (ticked_at if ticked else homes)[words].append(place)
    left = {words for ticked, words in items(issues.get(roadmap)) if not ticked}
    problems = []
    for words, count in wanted.items():
        found, label = len(homes[words]), words if len(words) <= 90 else words[:87] + "..."
        if words in left:
            problems.append(f"Still in the roadmap: {label}")
        if found < count and ticked_at[words]:
            problems.append(f"Ticked in {', '.join(ticked_at[words])}. Confirm it is really done: {label}")
        elif found < count:
            problems.append(f"Missing: {label}")
        elif found > count:
            problems.append(f"In more than one place ({', '.join(homes[words])}): {label}")
    return sum(wanted.values()), problems


def read_issues(repo):
    command = ["gh", "issue", "list", "--repo", repo, "--state", "open", "--limit", "1000", "--json", "number,body"]
    try:
        reply = subprocess.run(command, capture_output=True, text=True, timeout=60)
        if reply.returncode:
            raise ValueError(reply.stderr.strip() or "GitHub returned an error")
        issues = {issue["number"]: issue["body"] or "" for issue in json.loads(reply.stdout)}
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError) as error:
        raise ValueError(f"Issues not read: {error}") from None
    if len(issues) >= 1000:
        raise ValueError("Issues not read: there are more than this check can list")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", required=True, metavar="OWNER/REPO")
    parser.add_argument("--roadmap", required=True, type=int, metavar="NUMBER")
    parser.add_argument("--before", required=True, type=Path, help="saved copy of the old roadmap")
    parser.add_argument("--also", action="append", default=[], type=Path, help="saved copy of a comment holding items")
    args = parser.parse_args()
    try:
        before, also = args.before.read_text(encoding="utf-8"), [p.read_text(encoding="utf-8") for p in args.also]
        issues = read_issues(args.repo)
        if args.roadmap not in issues:
            raise ValueError(f"Issues not read: #{args.roadmap} is not an open issue")
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2
    total, problems = compare(before, args.roadmap, issues, also)
    print(f"Open items in the old roadmap: {total}")
    print(f"Needing attention: {len(problems)}")
    for problem in problems:
        print(f"- {problem}")
    for number, body in sorted(issues.items()):
        if len(body) > NEARLY_FULL:
            print(f"Nearly full: #{number} has {BODY_LIMIT - len(body)} of {BODY_LIMIT} characters left")
    if not total:
        print("The old roadmap has no open checkboxes, so this check proves nothing.")
    return 1 if problems or not total else 0


if __name__ == "__main__":
    sys.exit(main())
