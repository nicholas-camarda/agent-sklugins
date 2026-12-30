#!/usr/bin/env python3
"""Show a GitHub project's phases from its milestones and list tracking problems. Read-only.

One milestone is one phase or release. Its description carries two parts:

    After: <earlier milestone title, or none>
    Finish when:
    1. <a condition someone can check>

A work issue sits in one milestone or carries the `unscheduled` label. A line such as
`Needed for: 2, because ...` in its body names the finish condition it serves.

Exit status: 0 no problems, 1 problems listed, 2 the tracker could not be read.
"""
import argparse
import json
import re
import subprocess
import sys

WORD_LIMIT = 250
UNSCHEDULED = "unscheduled"
FINISHED_COLUMNS = {"done", "closed", "complete", "completed"}
TASK = re.compile(r"(?m)^\s*(?:[-*+]|\d+[.)])\s+\[[ xX]\]")
HEADING = re.compile(r"(?m)^#{1,6}\s+(.+?)\s*#*$")
MARKS = r"[ \t>#*_-]*"  # Markdown that may surround a field name
HISTORY = re.compile(r"(?i)^(?:\w+\s+)?(?:log|history|changelog)\b")
QUERY = """query($owner:String!,$name:String!,$after:String){repository(owner:$owner,name:$name){
milestones(first:100){totalCount nodes{number title state description closedAt}}
%s
issues(first:100,after:$after,states:[OPEN,CLOSED]){pageInfo{hasNextPage endCursor}
nodes{number title state stateReason isPinned body milestone{number} labels(first:50){nodes{name}}
blockedBy(first:50){nodes{number state repository{nameWithOwner}}} %s}}}}"""
BOARDS = "projectsV2(first:20){nodes{number title closed}}"
COLUMNS = """projectItems(first:20,includeArchived:false){nodes{project{number}
fieldValueByName(name:"Status"){...on ProjectV2ItemFieldSingleSelectValue{name}}}}"""


class Unreadable(Exception):
    """The tracker could not be read, so nothing can be said about its state."""


# --- Roadmap text -------------------------------------------------------------------------------

def outside_decisions(body):
    """The body without its `Decisions needed` section, where checkboxes are allowed."""
    keep, level = [], 0
    for line in body.splitlines():
        match = re.match(r"(#{1,6})\s+(.*)", line)
        if match and level and len(match[1]) <= level:
            level = 0
        if match and match[2].lower().startswith("decisions needed"):
            level = len(match[1])
        if not level:
            keep.append(line)
    return "\n".join(keep)


def measure(body):
    """Words, task checkboxes and history headings. Link targets are not words."""
    text = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    prose = re.sub(r"\]\([^)]*\)", "]", text)
    words = sum(any(c.isalnum() for c in word) for word in TASK.sub("", prose).split())
    history = [h for h in HEADING.findall(text) if HISTORY.match(h)]
    return words, len(TASK.findall(outside_decisions(text))), history


def roadmap_problems(body, previous=""):
    """Problems in a roadmap. With `previous`, only those the edit adds or makes worse."""
    words, tasks, history = measure(body)
    old_words, old_tasks, old_history = measure(previous)
    found = []
    if words > max(WORD_LIMIT, old_words):
        found.append(f"it has {words} words; the limit is {WORD_LIMIT}")
    if tasks > old_tasks:
        found.append(f"it has {tasks} task checkboxes; tasks belong in work issues")
    if len(history) > len(old_history):
        found.append(f"it has a history section ({history[-1]}); history belongs in comments")
    return found


# --- Phases -------------------------------------------------------------------------------------

def read_phase(milestone):
    """Add the stated predecessors and finish conditions. `after` is None when unstated."""
    text = milestone.get("description") or ""
    after = re.search(rf"(?im)^{MARKS}after{MARKS}:{MARKS}(\S.*?)\s*$", text)
    finish = re.split(rf"(?im)^{MARKS}finish when{MARKS}:?{MARKS}$", text, maxsplit=1)
    conditions = []
    for line in finish[1].splitlines() if len(finish) > 1 else []:
        item = re.match(r"\s*(\d+)[.)]\s+\S", line)
        if item:
            conditions.append(int(item[1]))
        elif conditions and re.match(r"\S", line):
            break  # the list ended
    return dict(milestone, after=after and after[1].strip("*_ "), conditions=conditions)


def parents(phase, by_title):
    """(known predecessor numbers, unknown titles)."""
    stated = phase["after"]
    if not stated or stated.lower().rstrip(".") == "none":
        return [], []
    names = [stated] if stated.lower() in by_title else [n.strip() for n in stated.split(",") if n.strip()]
    known = [by_title[n.lower()] for n in names if n.lower() in by_title]
    return known, [n for n in names if n.lower() not in by_title]


def in_order(phases):
    """Phases after their predecessors, finished ones first, plus those caught in a loop."""
    waiting = sorted(phases, key=lambda p: (p["state"] == "OPEN", p.get("closedAt") or "", p["number"]))
    placed = []
    while waiting:
        done = {p["number"] for p in placed}
        ready = next((p for p in waiting if set(p["parents"]) <= done), None)
        if ready is None:
            return placed + waiting, waiting
        waiting.remove(ready)
        placed.append(ready)
    return placed, []


def ancestors(number, by_number):
    seen, queue = set(), list(by_number[number]["parents"])
    while queue:
        n = queue.pop()
        if n not in seen:
            seen.add(n)
            queue.extend(by_number[n]["parents"])
    return seen


def serves(issue):
    """Finish-condition numbers named by the issue's `Needed for:` line."""
    pattern = rf"(?im)^{MARKS}needed for{MARKS}:{MARKS}(?:conditions? )?(\d+(?:\s*(?:,|and)\s*\d+)*)"
    line = re.search(pattern, issue["body"] or "")
    return [int(n) for n in re.findall(r"\d+", line[1])] if line else []


def summarize(phase, issues, by_number):
    mine = [i for i in issues if i["phase"] == phase["number"]]
    dropped = [i for i in mine if i["state"] == "CLOSED" and i["stateReason"] in ("NOT_PLANNED", "DUPLICATE")]
    still_open = [i for i in mine if i["state"] == "OPEN"]
    waits_on = [by_number[n]["title"] for n in phase["parents"] if by_number[n]["state"] == "OPEN"]
    if phase["state"] == "CLOSED":
        status = "done"
    else:
        ordered = phase["after"] is not None and not phase["unknown"]
        status = "waiting" if waits_on else "current" if ordered else "unordered"
    return dict(
        phase, issues=mine, open=still_open, dropped=len(dropped), total=len(mine) - len(dropped),
        completed=len(mine) - len(dropped) - len(still_open), status=status, waits_on=waits_on,
        blocked=[i for i in still_open if any(b["state"] == "OPEN" for b in i["blockers"])],
    )


# --- Problems -----------------------------------------------------------------------------------

def numbers(issues):
    shown = ", ".join(f"#{i['number']}" for i in issues[:12])
    return shown + (f" and {len(issues) - 12} more" if len(issues) > 12 else "")


def phase_problems(phase):
    title, still_open = phase["title"], phase["open"]
    if phase["state"] == "CLOSED":
        return [f"{title} is closed but has open issues: {numbers(still_open)}"] if still_open else []
    found = [f"{title} comes after a milestone that does not exist: {name}" for name in phase["unknown"]]
    if phase["status"] == "current" and not phase["total"]:
        found.append(f"{title} is next but has no work issues")
    if phase["completed"] and not still_open:
        found.append(f"{title} has no open issues left. Verify its finish conditions, then close it")
    return found + fit_problems(phase)


def fit_problems(phase):
    """Signs that an issue is in the wrong phase, or that a condition has no work behind it."""
    title, known = phase["title"], set(phase["conditions"])
    if not known:
        return []
    found = []
    unstated = [i for i in phase["open"] if not serves(i)]
    wrong = [i for i in phase["open"] if set(serves(i)) - known]
    if unstated:
        found.append(f"{title}: no `Needed for` line, so the phase cannot be checked: {numbers(unstated)}")
    if wrong:
        found.append(f"{title}: `Needed for` names a condition that does not exist: {numbers(wrong)}")
    kept = [i for i in phase["issues"] if i["state"] == "OPEN" or i["stateReason"] not in ("NOT_PLANNED", "DUPLICATE")]
    bare = sorted(known - {n for i in kept for n in serves(i)})
    if phase["total"] and all(serves(i) for i in kept) and bare:
        found.append(f"{title}: no issue covers finish condition {', '.join(map(str, bare))}")
    return found


def order_problems(phases, issues, by_number):
    """Work placed before something it depends on, or started before its phase."""
    where = {i["number"]: i for i in issues}
    found = []
    for issue in (i for p in phases for i in p["open"]):
        for blocker in issue["blockers"]:
            other = where.get(blocker["number"])
            if not blocker["local"] or not other or other["state"] != "OPEN":
                continue
            if other["phase"] is None:
                found.append(f"#{issue['number']} is scheduled but waits on #{other['number']}, which has no phase")
            elif issue["phase"] in ancestors(other["phase"], by_number):
                later = by_number[other["phase"]]["title"]
                found.append(f"#{issue['number']} waits on #{other['number']} in the later phase {later}")
    for phase in (p for p in phases if p["status"] == "waiting"):
        early = [i for i in phase["open"] if any(re.search("progress|review", c, re.I) for c in i["columns"])]
        if early:
            first = ", ".join(phase["waits_on"])
            found.append(f"{phase['title']} is waiting on {first} but is underway: {numbers(early)}")
    return found


def board_problems(issues, boards):
    if not boards:
        return []
    def finished(issue):
        return any(c.lower() in FINISHED_COLUMNS for c in issue["columns"])
    groups = {
        "Closed but not in a finished board column":
            [i for i in issues if i["state"] == "CLOSED" and i["columns"] and not finished(i)],
        "Open but in a finished board column": [i for i in issues if i["state"] == "OPEN" and finished(i)],
        "Scheduled but missing from the board":
            [i for i in issues if i["state"] == "OPEN" and i["phase"] and not i["boards"]],
    }
    return [f"{label}: {numbers(found)}" for label, found in groups.items() if found]


def roadmap_check(issues):
    """(roadmap issue or None, problems). One pinned work issue may serve a small project."""
    live = [i for i in issues if i["state"] == "OPEN"]
    pinned = [i for i in live if i["isPinned"]]
    named = [i for i in pinned if "roadmap" in i["title"].lower()]
    if len(named) > 1:
        return None, [f"More than one pinned roadmap: {numbers(named)}"]
    if named:
        return named[0], [f"Roadmap #{named[0]['number']}: {p}" for p in roadmap_problems(named[0]["body"] or "")]
    return None, ["No pinned roadmap issue"] if len(live) > 1 and not pinned else []


def assess(data):
    """Everything the briefing needs, from one fetched snapshot."""
    issues = data["issues"]
    phases = [read_phase(m) for m in data["milestones"]]
    by_title = {p["title"].lower(): p["number"] for p in phases}
    for phase in phases:
        phase["parents"], phase["unknown"] = parents(phase, by_title)
    phases, loop = in_order(phases)
    by_number = {p["number"]: p for p in phases}
    phases = [summarize(p, issues, by_number) for p in phases]
    roadmap, problems = roadmap_check(issues)
    if loop:
        problems.append("These phases wait on each other: " + ", ".join(p["title"] for p in loop))
    loose = [
        i for i in issues
        if i["state"] == "OPEN" and i["phase"] is None and i is not roadmap and UNSCHEDULED not in i["labels"]
    ]
    if phases and loose:
        problems.append(f"No phase and not marked {UNSCHEDULED}, so the counts are incomplete: {numbers(loose)}")
    if not phases and len(loose) > 1:
        problems.append(f"No phases recorded for {len(loose)} open issues")
    live = [p for p in phases if p["state"] == "OPEN"]
    for label, gaps in (
        ("No `After:` line, so the order is unknown", [p["title"] for p in live if p["after"] is None]),
        ("No numbered `Finish when` conditions", [p["title"] for p in live if not p["conditions"]]),
    ):
        problems += [f"{label}: {', '.join(gaps)}"] if gaps else []
    for phase in phases:
        problems += phase_problems(phase)
    problems += order_problems(phases, issues, by_number) + board_problems(issues, data["boards"])
    parked = [i for i in issues if i["state"] == "OPEN" and i["phase"] is None and UNSCHEDULED in i["labels"]]
    return dict(repo=data["repo"], phases=phases, roadmap=roadmap, problems=problems, notes=data["notes"],
                unscheduled=parked, loose=loose)


# --- Reading GitHub -----------------------------------------------------------------------------

def ask(query, **variables):
    cmd = ["gh", "api", "graphql", "-f", "query=" + query]
    for key, value in variables.items():
        cmd += ["-f", f"{key}={value}"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Unreadable(f"GitHub could not be reached: {type(error).__name__}") from None
    if proc.returncode:
        raise Unreadable(proc.stderr.strip() or "GitHub returned an error")
    repo = json.loads(proc.stdout)["data"]["repository"]
    if repo is None:
        raise Unreadable("repository not found")
    return repo


def shape(node, repo):
    items = [n for n in node.get("projectItems", {}).get("nodes", []) if n]
    blockers = [
        dict(number=b["number"], state=b["state"], local=b["repository"]["nameWithOwner"].lower() == repo.lower())
        for b in node["blockedBy"]["nodes"] if b
    ]
    return dict(
        {k: node[k] for k in ("number", "title", "state", "stateReason", "isPinned", "body")},
        phase=node["milestone"] and node["milestone"]["number"], blockers=blockers,
        labels=[n["name"].lower() for n in node["labels"]["nodes"]],
        boards=[n["project"]["number"] for n in items],
        columns=[n["fieldValueByName"]["name"] for n in items if n.get("fieldValueByName")],
    )


def fetch(repo):
    owner, _, name = repo.partition("/")
    query, notes, cursor, issues = QUERY % (BOARDS, COLUMNS), [], {}, []
    while True:
        try:
            page = ask(query, owner=owner, name=name, **cursor)
        except Unreadable as error:
            if notes or "scope" not in str(error).lower():
                raise
            notes.append("Project boards were not checked: this GitHub login lacks permission to read them")
            query = QUERY % ("", "")
            continue
        issues += [shape(node, repo) for node in page["issues"]["nodes"]]
        if not page["issues"]["pageInfo"]["hasNextPage"]:
            break
        cursor = {"after": page["issues"]["pageInfo"]["endCursor"]}
    if page["milestones"]["totalCount"] > 100:
        raise Unreadable("more than 100 milestones")
    boards = [b for b in page.get("projectsV2", {}).get("nodes", []) if b and not b["closed"]]
    return dict(repo=repo, milestones=page["milestones"]["nodes"], issues=issues, boards=boards, notes=notes)


# --- Output -------------------------------------------------------------------------------------

def render(result):
    phases = result["phases"]
    marks = {"done": "✓", "current": "▶", "waiting": "○", "unordered": "?"}
    width = max((len(p["title"]) for p in phases), default=0)
    lines = [result["repo"], ""]
    for position, p in enumerate(phases, 1):
        extra = [f"{p['dropped']} dropped"] if p["dropped"] else []
        extra += [f"{len(p['blocked'])} blocked"] if p["blocked"] else []
        extra += [f"starts after {', '.join(p['waits_on'])}"] if p["status"] == "waiting" else []
        count = f"{p['completed']}/{p['total']} closed"
        extra += ["order not stated"] if p["status"] == "unordered" else []
        lines.append(f"{marks[p['status']]} {position} {p['title']:<{width}}  {'  '.join([count, *extra])}")
    if not phases:
        lines.append("No phases recorded.")
    if result["unscheduled"]:
        lines.append(f"  Unscheduled: {numbers(result['unscheduled'])}")
    lines += ["", f"Problems: {len(result['problems'])}"] + [f"- {p}" for p in result["problems"]]
    return "\n".join(lines + [f"Note: {n}" for n in result["notes"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", required=True, metavar="OWNER/REPO")
    parser.add_argument("--json", action="store_true", help="print the full snapshot, including issue text")
    args = parser.parse_args()
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", args.repo):
        parser.error("name the repository as OWNER/REPO")
    try:
        result = assess(fetch(args.repo))
    except Unreadable as error:
        print(f"Tracker not read: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=1) if args.json else render(result))
    return 1 if result["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
