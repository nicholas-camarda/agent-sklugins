#!/usr/bin/env python3
"""Show a GitHub project's phases from its milestones and list tracking problems. Read-only.

One milestone is one phase or release. Its description carries two parts:

    After: <earlier milestone title, or none>
    Finish when:
    1. <a condition someone can check>

A work issue sits in one milestone or carries the `unscheduled` label. A line such as
`Needed for: 2, because ...` in its body names the finish condition it serves. Steps are the checkboxes in the issues of
a phase. In a project with phases, merges from the last two weeks are listed when the issue they name never mentions
them. Only the 50 most recently updated merged pull requests are looked at.

An issue closed without being done in those two weeks, with steps still open, needs a comment that begins `Combined with
#N`, `Replaced by #N` or `Dropped:`. Each open issue it names must name it back, so that the steps can be found there.

Exit status: 0 everything read and no problems, 1 problems or unread parts listed, 2 the tracker was not read.
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
import re
import subprocess
import sys

WORD_LIMIT = 250
UNSCHEDULED = "unscheduled"
RECENT_DAYS = 14
NEARLY_FULL = 60000  # GitHub refuses a longer body than 65,536 characters. The same limit is in execute/scripts/moved.py
CLOSING = re.compile(r"(?i)[\W_]*(combined with|duplicate of|replaced by|dropped)\b")
FINISHED_COLUMNS = {"done", "closed", "complete", "completed"}
STEP = re.compile(r"(?m)^(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?(\S.*)$")
# “All other holds stay” names nothing, so nobody can tell what it stops or when it ends.
UNNAMED_HOLDS = re.compile(
    r"(?i)\b(?:all(?:\s+the)?|every|existing|current|(?<!the )(?<!each )other)\s+"
    r"(?:(?:other|existing|current|earlier|active|standing|production|safety|privacy|release|delivery|owner)\s+)*"
    r"holds?\b(?!\s+(?:on|for)\b)")
QUOTED = re.compile(r'"[^"\n]{1,80}"|“[^”\n]{1,80}”|`[^`\n]{1,80}`')  # naming the phrase is not using it
TASK = re.compile(r"(?m)^\s*(?:[-*+]|\d+[.)])\s+\[[ xX]\]")
FENCE = re.compile(r"(?ms)^[ \t]*(```|~~~)[^`\n]*\n.*?^[ \t]*\1[^\n]*$")
MARKS = r"[ \t>#*_-]*"  # Markdown that may surround a field name
HISTORY = re.compile(r"(?i)^(?:\w+\s+)?(?:log|history|changelog)(?:\s*(?:[^\w\s]|\d|since\b).*)?$")
QUERY = """query($owner:String!,$name:String!,$after:String){repository(owner:$owner,name:$name){
milestones(first:100){totalCount nodes{number title state description closedAt}}
%s
issues(first:100,after:$after,states:[OPEN,CLOSED]){pageInfo{hasNextPage endCursor}
nodes{number title state stateReason closedAt isPinned body milestone{number} labels(first:50){totalCount nodes{name}}
blockedBy(first:50){totalCount nodes{number state repository{nameWithOwner}}} %s}}}}"""
BOARDS = "projectsV2(first:20){totalCount nodes{number title closed}}"
MERGES = """query($owner:String!,$name:String!){repository(owner:$owner,name:$name){
pullRequests(first:50,states:MERGED,orderBy:{field:UPDATED_AT,direction:DESC}){nodes{number title body mergedAt
closingIssuesReferences(first:1){totalCount}
timelineItems(itemTypes:[CROSS_REFERENCED_EVENT],first:100){totalCount:filteredCount nodes{...on CrossReferencedEvent{
source{...on Issue{number repository{nameWithOwner}}}}}}}}}}"""
COLUMNS = """projectItems(first:20,includeArchived:false){totalCount nodes{project{number}
fieldValueByName(name:"Status"){...on ProjectV2ItemFieldSingleSelectValue{name}}}}"""


CLOSINGS = "query($owner:String!,$name:String!){repository(owner:$owner,name:$name){%s}}"
CLOSING_NOTES = "i%d:issue(number:%d){number comments(last:20){nodes{body}}}"


class Unreadable(Exception):
    """The tracker could not be read, so nothing can be said about its state."""


# --- Roadmap text -------------------------------------------------------------------------------

def plain(text):
    """Unix line endings, without comments or code blocks. GitHub's editor saves Windows line endings."""
    text = (text or "").replace("\r\n", "\n")
    return FENCE.sub("", re.sub(r"<!--.*?-->", "", text, flags=re.S))


def heading(line):
    """(level, title) of a Markdown heading or a line that is only bold text, else None."""
    match = re.match(r"(#{1,6})\s+(.+?)\s*#*$", line)
    if match:
        return len(match[1]), match[2].strip("* ")
    match = re.fullmatch(r"\s*\*\*([^*]+)\*\*:?\s*", line)
    return (7, match[1].strip(": ")) if match else None


def split_section(text, name):
    """(text without the sections whose heading starts with `name`, text of those sections)."""
    keep, inside, level = [], [], 0
    for line in text.splitlines():
        found = heading(line)
        if found and level and found[0] <= level:
            level = 0
        if found and found[1].lower().startswith(name):
            level = found[0]
        (inside if level else keep).append(line)
    return "\n".join(keep), "\n".join(inside)


def outside_decisions(text):
    """The text without its `Decisions needed` section, where checkboxes are allowed."""
    return split_section(text, "decisions needed")[0]


def approved_steps(text):
    """The steps the owner approved, in order, without their numbers and ticks."""
    return [" ".join(step.split()) for step in STEP.findall(split_section(plain(text), "approved steps")[1])]


def mentioned(text, repo=None):
    """Issue numbers written as #N and, for a named repository, as links to its issues."""
    links = rf"|github\.com/{re.escape(repo)}/issues/(\d+)" if repo else "|(?!)()"
    return {int(a or b) for a, b in re.findall(rf"(?i)(?<![\w/])#(\d+)\b{links}", plain(text))}


def measure(body):
    """Words, task checkboxes and history headings. Link targets and approved steps do not count."""
    rest, approved = split_section(plain(body), "approved steps")
    text = rest + "\n" + STEP.sub("", approved)
    prose = re.sub(r"\]\([^)]*\)", "]", text)
    words = sum(any(c.isalnum() for c in word) for word in TASK.sub("", prose).split())
    titles = [found[1] for found in map(heading, text.splitlines()) if found]
    history = [title for title in titles if HISTORY.match(title)]
    return words, len(TASK.findall(outside_decisions(text))), history


def roadmap_problems(body, previous="", steps_may_change=False):
    """Problems in a roadmap. With `previous`, only those the edit adds or makes worse.

    Approved steps may be ticked or added to. Losing, rewording or reordering one needs the owner.
    """
    words, tasks, history = measure(body)
    old_words, old_tasks, old_history = measure(previous)
    found = []
    if words > max(WORD_LIMIT, old_words):
        found.append(f"it has {words} words; the limit is {WORD_LIMIT}")
    if tasks > old_tasks:
        found.append(f"it has {tasks} task checkboxes; tasks belong in work issues")
    steps = iter(approved_steps(body))
    lost = [step for step in approved_steps(previous) if step not in steps]
    if lost and not steps_may_change:
        found.append(f"it drops, rewords or reorders a step the owner approved ({lost[0][:60]})")
    if len(history) > len(old_history):
        found.append(f"it has a history section ({history[-1]}); history belongs in comments")
    return found


def unnamed_holds(text):
    """Phrases that keep holds without saying which."""
    return UNNAMED_HOLDS.findall(QUOTED.sub("", plain(text)))


def text_problems(body, previous="", is_issue=False):
    """Why this text should not be posted. With `previous`, only what the edit adds, so an old fault never blocks a fix."""
    found, holds = [], unnamed_holds(body)
    if len(holds) > len(unnamed_holds(previous)):
        found.append(f"it says “{holds[-1]}” without naming them. Name each limit that affects this work and what ends it, "
                     "or leave the line out")
    size, before = (len((text or "").replace("\r\n", "\n").rstrip()) for text in (body, previous))
    if is_issue and size > max(NEARLY_FULL, before):
        found.append(f"the issue would have {size:,} characters and is too full to grow past {NEARLY_FULL:,}. Move part of it, "
                     "word for word, into its own issue first")
    return found


# --- Phases -------------------------------------------------------------------------------------

def read_phase(milestone):
    """Add the stated predecessors and finish conditions. `after` is None when unstated."""
    text = plain(milestone["description"])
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
            by_number = {p["number"]: p for p in phases}
            return placed + waiting, [p for p in waiting if p["number"] in ancestors(p["number"], by_number)]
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
    pattern = rf"(?im)^{MARKS}needed for{MARKS}:{MARKS}(?:conditions? )?(\d+(?:\s*(?:,\s*and|,|and|&|[-–])\s*\d+)*)"
    line = re.search(pattern, plain(issue["body"]))
    found = set()
    for first, last in re.findall(r"(\d+)(?:\s*[-–]\s*(\d+))?", line[1]) if line else []:
        found.update(range(int(first), min(int(last or first), int(first) + 50) + 1))
    return sorted(found)


def steps(issues):
    """(finished, all) checkboxes in these issues, leaving out decisions for the owner."""
    boxes = [box for issue in issues for box in TASK.findall(outside_decisions(plain(issue["body"])))]
    return sum("[ ]" not in box for box in boxes), len(boxes)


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
        steps=steps(i for i in mine if i not in dropped),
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
    silent = [i for i in kept if not serves(i)]
    if kept and bare and not unstated:
        gap = f"{title}: no issue covers finish condition {', '.join(map(str, bare))}"
        found.append(gap + (f", unless closed work does without saying so: {numbers(silent)}" if silent else ""))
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


def recent(when):
    return datetime.fromisoformat(when.replace("Z", "+00:00")) >= datetime.now(timezone.utc) - timedelta(days=RECENT_DAYS)


def left_open(issues):
    """Issues closed lately without being done while some of their steps were still open."""
    unfinished = [i for i in issues if i["state"] == "CLOSED" and i["stateReason"] in ("NOT_PLANNED", "DUPLICATE")]
    return [i for i in unfinished if recent(i["closedAt"]) and steps([i])[0] < steps([i])[1]]


def transfer_problems(issues, closings, repo):
    """Open steps of a closed issue that the issue said to hold them does not mention."""
    known, lost = {i["number"]: i for i in issues}, []
    for issue in left_open(issues):
        number = issue["number"]
        note = next((c for c in reversed(closings[number]) if CLOSING.match(c)), "")
        homes = sorted((mentioned(note, repo) - {number}) & set(known))
        silent = [f"#{n}" for n in homes
                  if known[n]["state"] == "OPEN" and number not in mentioned(known[n]["body"], repo)]
        if silent:
            lost.append(f"#{number} (not mentioned in {', '.join(silent)})")
        elif not homes and not re.match(r"(?i)[\W_]*dropped", note):
            lost.append(f"#{number} (no comment says where they went)")
    return [f"Closed with open steps that were not carried over: {', '.join(lost)}"] if lost else []


def placement_problems(issues, roadmap, phases, repo):
    """Work the roadmap names that no phase counts, and issues with no room for more."""
    named = mentioned(outside_decisions(plain(roadmap["body"])), repo) if roadmap and phases else set()
    live = [i for i in issues if i["state"] == "OPEN"]
    groups = {
        f"On the roadmap but marked {UNSCHEDULED}, so no phase counts it":
            [i for i in live if i["number"] in named and i["phase"] is None and UNSCHEDULED in i["labels"]],
        "Nearly full, so new steps need another issue": [i for i in live if len(i["body"] or "") > NEARLY_FULL],
        "Keeps holds without naming them, so name each limit or remove the line":
            [i for i in live if unnamed_holds(i["body"])],
    }
    return [f"{label}: {numbers(found)}" for label, found in groups.items() if found]


def merge_problems(merges, issues, roadmap):
    """Recent merges missing from the work issues they name, or from every work issue if they name none."""
    since = datetime.now(timezone.utc) - timedelta(days=RECENT_DAYS)
    work, lost = {i["number"] for i in issues} - {roadmap and roadmap["number"]}, []
    for merge in merges:
        named = merge["named"] & work
        if merge["merged"] >= since and not merge["closes"] and not merge["recorded"] & (named or work):
            home = f" (belongs on {', '.join(f'#{n}' for n in sorted(named))})" if named else ""
            lost.append(f"#{merge['number']}{home}")
    return [f"Merged but not recorded on its work issue: {', '.join(lost)}"] if lost else []


def roadmap_check(issues, has_phases):
    """(roadmap issue or None, problems). One pinned work issue may serve a project without phases."""
    live = [i for i in issues if i["state"] == "OPEN"]
    pinned = [i for i in live if i["isPinned"]]
    named = [i for i in pinned if "roadmap" in i["title"].lower()]
    if len(named) > 1:
        return None, [f"More than one pinned roadmap: {numbers(named)}"]
    if named:
        return named[0], [f"Roadmap #{named[0]['number']}: {p}" for p in roadmap_problems(named[0]["body"] or "")]
    return None, ["No pinned roadmap issue"] if len(live) > 1 and (has_phases or not pinned) else []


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
    roadmap, problems = roadmap_check(issues, bool(phases))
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
    problems += merge_problems(data["merges"], issues, roadmap)
    problems += placement_problems(issues, roadmap, phases, data["repo"])
    problems += transfer_problems(issues, data["closings"], data["repo"])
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
    reply = json.loads(proc.stdout)
    if reply.get("errors") or not reply["data"]["repository"]:
        raise Unreadable("GitHub returned an incomplete answer")
    return reply["data"]["repository"]


def whole(connection, what):
    """The items of a GitHub list. A list cut short must never look complete."""
    nodes = connection["nodes"]
    if connection["totalCount"] > len(nodes) or None in nodes:
        raise Unreadable(f"GitHub returned only part of the {what}")
    return nodes


def shape(node, repo):
    items = whole(node["projectItems"], f"boards of #{node['number']}") if "projectItems" in node else []
    blockers = [
        dict(number=b["number"], state=b["state"], local=b["repository"]["nameWithOwner"].lower() == repo.lower())
        for b in whole(node["blockedBy"], f"blockers of #{node['number']}")
    ]
    return dict(
        {k: node[k] for k in ("number", "title", "state", "stateReason", "closedAt", "isPinned", "body")},
        phase=node["milestone"] and node["milestone"]["number"], blockers=blockers,
        labels=[n["name"].lower() for n in whole(node["labels"], f"labels of #{node['number']}")],
        boards=[n["project"]["number"] for n in items],
        columns=[n["fieldValueByName"]["name"] for n in items if n.get("fieldValueByName")],
    )


def fetch_merges(repo):
    owner, _, name = repo.partition("/")
    found = []
    for node in ask(MERGES, owner=owner, name=name)["pullRequests"]["nodes"]:
        sources = [e.get("source") or {} for e in whole(node["timelineItems"], f"links to #{node['number']}")]
        found.append(dict(
            number=node["number"], closes=node["closingIssuesReferences"]["totalCount"],
            merged=datetime.fromisoformat(node["mergedAt"].replace("Z", "+00:00")),
            named=mentioned(f"{node['title']} {plain(node['body'])}"),
            recorded={s["number"] for s in sources if s and s["repository"]["nameWithOwner"].lower() == repo.lower()},
        ))
    return found


def fetch_closings(repo, issues):
    """{number: latest comments} of the issues whose open steps need a stated home."""
    wanted = [i["number"] for i in left_open(issues)]
    owner, _, name = repo.partition("/")
    found = {}
    for start in range(0, len(wanted), 25):
        query = CLOSINGS % " ".join(CLOSING_NOTES % (n, n) for n in wanted[start:start + 25])
        for node in ask(query, owner=owner, name=name).values():
            found[node["number"]] = [comment["body"] for comment in node["comments"]["nodes"]]
    return found


def fetch(repo):
    owner, _, name = repo.partition("/")
    query, notes, cursor, issues = QUERY % (BOARDS, COLUMNS), [], {}, []
    while True:
        try:
            page = ask(query, owner=owner, name=name, **cursor)
        except Unreadable as error:
            if notes or "scope" not in str(error).lower():
                raise
            notes.append("project boards, because this GitHub login lacks permission to read them")
            query = QUERY % ("", "")
            continue
        issues += [shape(node, repo) for node in page["issues"]["nodes"]]
        if not page["issues"]["pageInfo"]["hasNextPage"]:
            break
        cursor = {"after": page["issues"]["pageInfo"]["endCursor"]}
    boards = [b for b in whole(page["projectsV2"], "boards") if not b["closed"]] if "projectsV2" in page else []
    milestones = whole(page["milestones"], "milestones")
    merges = fetch_merges(repo) if any(m["state"] == "OPEN" for m in milestones) else []
    return dict(repo=repo, milestones=milestones, issues=issues, boards=boards, notes=notes, merges=merges,
                closings=fetch_closings(repo, issues))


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
        if p["state"] == "OPEN" and p["steps"][1]:
            extra.insert(0, "{}/{} steps".format(*p["steps"]))
        extra += ["order not stated"] if p["status"] == "unordered" else []
        lines.append(f"{marks[p['status']]} {position} {p['title']:<{width}}  {'  '.join([count, *extra])}")
    if not phases:
        lines.append("No phases recorded.")
    if result["unscheduled"]:
        lines.append(f"  Unscheduled: {numbers(result['unscheduled'])}")
    lines += ["", f"Problems: {len(result['problems'])}"] + [f"- {p}" for p in result["problems"]]
    return "\n".join(lines + [f"Not checked: {n}" for n in result["notes"]])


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
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        print(f"Tracker not read: GitHub's answer had an unexpected form ({type(error).__name__})", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=1) if args.json else render(result))
    return 1 if result["problems"] or result["notes"] else 0


if __name__ == "__main__":
    sys.exit(main())
