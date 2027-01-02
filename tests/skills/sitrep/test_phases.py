"""Run the phase checker on invented trackers served by a stand-in for `gh`."""
from datetime import datetime, timedelta, timezone
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[3] / "skills/sitrep/scripts/phases.py"
spec = importlib.util.spec_from_file_location("phases", SCRIPT)
phases = importlib.util.module_from_spec(spec)
spec.loader.exec_module(phases)

REPO = "example/orchard"
GOOD = "Outcome.\n\nAfter: {}\n\nFinish when:\n1. It opens on a phone\n2. Totals match the desktop\n"
FAKE_GH = """#!{python}
import json, os, sys
log = open(os.environ["GH_LOG"], "a"); log.write(json.dumps(sys.argv[1:]) + "\\n")
pages = json.load(open(os.environ["GH_PAGES"]))
query = next(a for a in sys.argv if a.startswith("query="))
if "pullRequests" in query:
    print(json.dumps({{"data": {{"repository": {{"pullRequests": {{"nodes": pages["merges"]}}}}}}}})); sys.exit()
if "comments(" in query:
    notes = {{int(k): v for k, v in pages.get("closings", {{}}).items()}}
    asked = [int(part.split(")")[0]) for part in query.split("issue(number:")[1:]]
    print(json.dumps({{"data": {{"repository": {{f"i{{n}}": {{"number": n, "comments": {{"nodes": [
        {{"body": b}} for b in notes.get(n, [])]}}}} for n in asked}}}}}})); sys.exit()
if pages.get("scope_error") and "projectsV2" in query:
    sys.exit("gh: Your token has not been granted the required scopes: read:project")
if pages.get("error"):
    sys.exit(pages["error"])
if pages.get("raw"):
    print(pages["raw"]); sys.exit()
after = next((a[6:] for a in sys.argv if a.startswith("after=")), "0")
print(json.dumps({{"data": {{"repository": pages["pages"][int(after)]}}}}))
"""


def listed(items):
    nodes = list(items)
    return dict(totalCount=len(nodes), nodes=nodes)


def merge(number, text="", recorded=(), closes=0, days=1, cut=False):
    links = listed({"source": {"number": n, "repository": {"nameWithOwner": r}}} if n else {"source": {}} for n, r in recorded)
    links["totalCount"] += cut
    when = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return dict(number=number, title="Change", body=text, mergedAt=when, closingIssuesReferences={"totalCount": closes},
                timelineItems=links)


def milestone(number, title, after="none", state="OPEN", description=None):
    text = GOOD.format(after) if description is None else description
    closed = "2026-01-0%dT00:00:00Z" % number if state == "CLOSED" else None
    return dict(number=number, title=title, state=state, description=text, closedAt=closed)


def issue(number, phase=None, state="OPEN", reason=None, title="Work", body="Needed for: 1, 2", pinned=False,
          labels=(), blockers=(), column=None, days=1):
    reason = reason or ("COMPLETED" if state == "CLOSED" else None)
    items = [{"project": {"number": 1}, "fieldValueByName": {"name": column}}] if column else []
    closed = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ") if state == "CLOSED" else None
    return dict(
        number=number, title=title, state=state, stateReason=reason, closedAt=closed, isPinned=pinned, body=body,
        milestone=phase and {"number": phase}, labels=listed({"name": n} for n in labels),
        blockedBy=listed(dict(number=n, state=s, repository={"nameWithOwner": r}) for n, s, r in blockers),
        projectItems=listed(items),
    )


ROADMAP = issue(1, title="Orchard roadmap", body="Purpose and order.", pinned=True)


class Tracker(unittest.TestCase):
    def run_script(self, milestones=(), issues=(), boards=(), pages=1, args=(), merges=(), **extra):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        folder = Path(temporary.name)
        gh = folder / "gh"
        gh.write_text(FAKE_GH.format(python=sys.executable))
        gh.chmod(0o755)
        size = -(-len(issues) // pages) or 1
        served = [
            dict(
                milestones=dict(totalCount=len(milestones), nodes=list(milestones)),
                projectsV2=listed(boards),
                issues=dict(nodes=list(issues)[n * size:(n + 1) * size],
                            pageInfo=dict(hasNextPage=n + 1 < pages, endCursor=str(n + 1))),
            ) for n in range(pages)
        ]
        (folder / "pages.json").write_text(json.dumps(dict(pages=served, merges=list(merges), **extra)))
        env = dict(os.environ, PATH=f"{folder}{os.pathsep}{os.environ['PATH']}",
                   GH_LOG=str(folder / "log"), GH_PAGES=str(folder / "pages.json"))
        proc = subprocess.run([sys.executable, str(SCRIPT), "--repo", REPO, *args],
                              env=env, text=True, capture_output=True)
        for line in (folder / "log").read_text().splitlines():
            self.assertNotIn("mutation", line)
        return proc

    def problems(self, *args, **kwargs):
        proc = self.run_script(*args, **kwargs)
        self.assertIn(proc.returncode, (0, 1), proc.stderr)
        listed = [line[2:] for line in proc.stdout.splitlines() if line.startswith("- ")]
        self.assertEqual(proc.returncode, int(bool(listed)), proc.stdout)
        return listed

    def test_clean_plan_shows_order_and_real_progress(self):
        # The later phase was created first, and a dropped issue is not progress.
        milestones = [milestone(1, "Launch", "Beta"), milestone(2, "Beta", "Base"), milestone(3, "Base", state="CLOSED")]
        issues = [ROADMAP, issue(2, 3, "CLOSED"), issue(3, 2, "CLOSED"), issue(4, 2), issue(5, 2, "CLOSED", "NOT_PLANNED"),
                  issue(6, 1), issue(7, labels=["Unscheduled"])]
        proc = self.run_script(milestones, issues)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        rows = [line.split() for line in proc.stdout.splitlines() if "closed" in line]
        self.assertEqual([r[:5] for r in rows], [["✓", "1", "Base", "1/1", "closed"], ["▶", "2", "Beta", "1/2", "closed"],
                                                 ["○", "3", "Launch", "0/1", "closed"]])
        self.assertIn("1 dropped", proc.stdout)
        self.assertIn("starts after Beta", proc.stdout)
        self.assertIn("Unscheduled: #7", proc.stdout)

    def test_every_page_is_counted(self):
        issues = [ROADMAP] + [issue(n, 1, "CLOSED" if n % 2 else "OPEN") for n in range(2, 12)]
        self.assertIn("5/10 closed", self.run_script([milestone(1, "Beta")], issues, pages=3).stdout)

    def test_missing_phase_order_and_conditions(self):
        found = self.problems([milestone(1, "Beta", description="Ship it. Do this after: lunch.")],
                              [ROADMAP, issue(2, 1), issue(3)])
        self.assertEqual(len(found), 3, found)
        self.assertIn("counts are incomplete: #3", found[0])
        self.assertIn("order is unknown: Beta", found[1])
        self.assertIn("`Finish when` conditions: Beta", found[2])
        proc = self.run_script([milestone(1, "Beta", description="")], [ROADMAP, issue(2, 1)])
        self.assertIn("? 1 Beta", proc.stdout)

    def test_finished_phase_left_open_and_closed_phase_with_open_work(self):
        found = self.problems([milestone(1, "Base"), milestone(2, "Old", state="CLOSED")],
                              [ROADMAP, issue(2, 1, "CLOSED"), issue(3, 2)])
        self.assertEqual(found, ["Old is closed but has open issues: #3",
                                 "Base has no open issues left. Verify its finish conditions, then close it"])

    def test_wrong_phase_signals(self):
        milestones = [milestone(1, "Beta"), milestone(2, "Launch", "Beta"), milestone(3, "Side")]
        blockers = [(4, "OPEN", REPO), (5, "OPEN", REPO), (6, "OPEN", "example/other"), (7, "CLOSED", REPO)]
        issues = [ROADMAP, issue(2, 1, blockers=blockers), issue(3, 2, blockers=[(2, "OPEN", REPO)]), issue(4, 2),
                  issue(5, 3), issue(6, 2), issue(7, 2, "CLOSED")]
        # Only #4 sits in a phase that comes later. #5 is parallel, #6 is another repository and #7 is finished.
        self.assertEqual(self.problems(milestones, issues), ["#2 waits on #4 in the later phase Launch"])
        parked = [ROADMAP, issue(2, 1, blockers=[(3, "OPEN", REPO)]), issue(3, labels=["unscheduled"])]
        self.assertEqual(self.problems([milestone(1, "Beta")], parked),
                         ["#2 is scheduled but waits on #3, which has no phase"])

    def test_finish_conditions_match_the_work(self):
        def found(*bodies):
            return self.problems([milestone(1, "Beta")], [ROADMAP] + [issue(n, 1, body=b) for n, b in enumerate(bodies, 2)])
        self.assertEqual(found("**Needed for:** 1, because 2 screens crash", "Needed for: condition 2"), [])
        self.assertEqual(found("Needed for: 1"), ["Beta: no issue covers finish condition 2"])
        closed = [ROADMAP, issue(2, 1, body="Needed for: 1"), issue(3, 1, "CLOSED", body="Old work")]
        self.assertEqual(self.problems([milestone(1, "Beta")], closed),
                         ["Beta: no issue covers finish condition 2, unless closed work does without saying so: #3"])
        self.assertIn("does not exist: #2", found("Needed for: 1, 2 and 9")[0])
        self.assertIn("cannot be checked: #3", found("Needed for: 1", "Needed for 2 people")[0])

    def test_only_the_finish_list_counts_as_conditions(self):
        text = GOOD.format("none") + "\nNotes:\n1. a\n2. b\n3. An aside\n"
        self.assertEqual(phases.read_phase(milestone(1, "Beta", description=text))["conditions"], [1, 2])

    def test_steps_show_progress_inside_open_phases(self):
        body = "Needed for: 1, 2\n- [x] a\n1. [X] b\n- [ ] c\n## Decisions needed\n- [ ] colour\n## Log\n```\n- [ ] sample\n```"
        issues = [ROADMAP, issue(2, 1, body=body), issue(3, 1, "CLOSED", body="Needed for: 1\n- [x] d"),
                  issue(4, 1, "CLOSED", "NOT_PLANNED", body="- [ ] dropped", days=90), issue(5, 2, "CLOSED", body="- [x] e"),
                  issue(6, 3)]
        phases_ = [milestone(1, "Beta"), milestone(2, "Old", state="CLOSED"), milestone(3, "Plain")]
        rows = {line.split()[2]: line for line in self.run_script(phases_, issues).stdout.splitlines() if "closed" in line}
        self.assertIn("1/2 closed  3/4 steps  1 dropped", rows["Beta"])
        self.assertNotIn("steps", rows["Old"])
        self.assertNotIn("steps", rows["Plain"])

    def test_merges_missing_from_their_issue(self):
        plan, work = [milestone(1, "Beta")], [ROADMAP, issue(2, 1), issue(3, 1)]
        def lost(*merges, milestones=plan):
            return self.problems(milestones, work, merges=merges)
        # Recorded where it belongs, closed by the merge, old, or named nowhere but recorded somewhere.
        self.assertEqual(lost(merge(10, "Part of #2", [(2, REPO)]), merge(11, "Closes #3", closes=1),
                              merge(12, "Part of #2", days=20), merge(13, "Tidy", [(3, REPO)]),
                              merge(14, "Part of #2 and #3", [(0, ""), (3, REPO)])), [])
        found = lost(merge(20, "Part of #2"), merge(21, "Part of #2", [(3, REPO)]), merge(22, "Tidy"),
                     merge(23, "Tidy", [(1, REPO)]), merge(24, "Part of #2", [(2, "example/other")]),
                     merge(25, "See #1 and example/other#3", [(1, REPO)]))
        self.assertEqual(found, ["Merged but not recorded on its work issue: #20 (belongs on #2), #21 (belongs on #2), "
                                 "#22, #23, #24 (belongs on #2), #25"])
        self.assertEqual(self.problems([], [issue(2)], merges=[merge(30, "Part of #2")]), [], "no phases, no demand")
        proc = self.run_script(plan, work, merges=[merge(31, "Part of #2", [(2, REPO)], cut=True)])
        self.assertEqual((proc.returncode, proc.stdout), (2, ""))

    def test_open_steps_of_a_closed_issue_must_be_found_where_it_points(self):
        def lost(note, steps="- [x] a\n- [ ] b", reason="NOT_PLANNED", days=1, home="Needed for: 1, 2\nFrom #9:\n- [ ] b"):
            issues = [ROADMAP, issue(2, 1, body=home), issue(3, 1), issue(4, 1, "CLOSED"),
                      issue(9, None, "CLOSED", reason, body=steps, days=days)]
            return self.problems([milestone(1, "Beta")], issues, closings={9: note})
        label = "Closed with open steps that were not carried over: #9 "
        link = f"Needed for: 1, 2\n[Old work](https://github.com/{REPO}/issues/9)"
        for clean in (lost(["Combined with #2."]), lost(["**Replaced by** #2.", "Thanks."]), lost(["Dropped: no longer useful."]),
                      lost(["Combined with #2."], home=link), lost(["Combined with #4, now finished."]),
                      lost([], days=20), lost([], steps="- [x] a"), lost([], reason="COMPLETED"),
                      lost([], steps="## Decisions needed\n- [ ] colour")):
            self.assertEqual(clean, [])
        self.assertEqual(lost(["Combined with #2 and #3."]), [label + "(not mentioned in #3)"])
        self.assertEqual(lost(["Combined with #2."], home="Needed for: 1, 2, see #99 and example/other#9"),
                         [label + "(not mentioned in #2)"])
        # The newest closing note decides, and an unknown number is not a home.
        self.assertEqual(lost(["Combined with #2.", "Combined with #3."], reason="DUPLICATE"), [label + "(not mentioned in #3)"])
        for silent in ([], ["Closing this."], ["Combined with the redesign."], ["Combined with #77."]):
            self.assertEqual(lost(silent), [label + "(no comment says where they went)"], silent)

    def test_every_closed_issue_is_asked_about_when_there_are_many(self):
        closed = [issue(n, None, "CLOSED", "NOT_PLANNED", body="- [ ] a") for n in range(100, 160)]
        notes = {n: ["Dropped: old."] for n in range(100, 160) if n != 159}
        found = self.problems([milestone(1, "Beta")], [ROADMAP, issue(2, 1)] + closed, closings=notes)
        self.assertEqual(found, ["Closed with open steps that were not carried over: #159 (no comment says where they went)"])

    def test_work_on_the_roadmap_needs_a_phase(self):
        def found(body, milestones=(milestone(1, "Beta"),)):
            work = [issue(2, 1), issue(3, labels=["unscheduled"]), issue(4, None, "CLOSED", labels=["unscheduled"])]
            return self.problems(milestones, [dict(ROADMAP, body=body)] + work)
        label = "On the roadmap but marked unscheduled, so no phase counts it: #3"
        self.assertEqual(found("Now #2, #3 and #4."), [label])
        self.assertEqual(found(f"Now [the design](https://github.com/{REPO}/issues/3)."), [label])
        self.assertEqual(found("Now #2.\n## Decisions needed\n- [ ] Start #3?"), [])
        self.assertEqual(found("Now #30 and example/other#3."), [])
        self.assertEqual(found("Now #3.", milestones=()), [], "without phases there is none to join")

    def test_an_issue_with_no_room_is_named(self):
        start = "Needed for: 1, 2\n"
        def found(size):
            return self.problems([milestone(1, "Beta")], [ROADMAP, issue(2, 1, body=start.ljust(size, "x"))])
        self.assertEqual(found(60000), [])
        self.assertEqual(found(60001), ["Nearly full, so new steps need another issue: #2"])
        moved = (SCRIPT.parents[2] / "execute/scripts/moved.py").read_text()
        self.assertIn(f"\nNEARLY_FULL = {phases.NEARLY_FULL}\n", moved, "both checks use one limit")

    def test_order_errors_are_reported_without_hanging(self):
        loop = self.problems([milestone(1, "A", "B"), milestone(2, "B", "A")], [ROADMAP, issue(2, 1), issue(3, 2)])
        self.assertIn("These phases wait on each other: A, B", loop)
        after = self.problems([milestone(1, "A", "B"), milestone(2, "B", "A"), milestone(3, "C", "A")],
                              [ROADMAP, issue(2, 1), issue(3, 2), issue(4, 3)])
        self.assertIn("These phases wait on each other: A, B", after)
        missing = self.problems([milestone(1, "A", "Z")], [ROADMAP, issue(2, 1)])
        self.assertEqual(missing, ["A comes after a milestone that does not exist: Z"])
        comma = [milestone(1, "Fix, then ship", state="CLOSED"), milestone(2, "B", "Fix, then ship")]
        self.assertEqual(self.problems(comma, [ROADMAP, issue(2, 1, "CLOSED"), issue(3, 2)]), [])

    def test_board_disagreements(self):
        board = [dict(number=1, title="Orchard", closed=False)]
        milestones = [milestone(1, "Beta"), milestone(2, "Launch", "Beta")]
        issues = [ROADMAP, issue(2, 1, "CLOSED", column="Review"), issue(3, 1, column="Done"), issue(4, 1),
                  issue(5, 2, column="In Progress"), issue(6, 1, "CLOSED", column="Done"), issue(7, 1, column="Todo")]
        self.assertEqual(self.problems(milestones, issues, board), [
            "Launch is waiting on Beta but is underway: #5",
            "Closed but not in a finished board column: #2",
            "Open but in a finished board column: #3",
            "Scheduled but missing from the board: #4",
        ])

    def test_small_or_finished_projects_need_no_phases(self):
        self.assertEqual(self.problems([], [issue(1), issue(2, state="CLOSED")]), [])
        self.assertEqual(self.problems(), [])
        self.assertIn("No pinned roadmap issue", self.problems([milestone(1, "Beta")], [issue(2, 1, pinned=True), issue(3, 1)]))
        self.assertEqual(self.problems([], [ROADMAP, issue(2), issue(3)]), ["No phases recorded for 2 open issues"])

    def test_unread_is_never_reported_as_clean(self):
        proc = self.run_script(error="HTTP 502")
        self.assertEqual((proc.returncode, proc.stdout), (2, ""))
        self.assertIn("Tracker not read", proc.stderr)
        proc = self.run_script([milestone(1, "Beta")], [ROADMAP, issue(2, 1)], scope_error=True)
        self.assertEqual(proc.returncode, 1, "a partial read must not look clean")
        self.assertIn("Not checked: project boards", proc.stdout)

    def test_cut_short_or_odd_answers_are_not_read(self):
        def cut(field):
            entry = issue(2, 1)
            entry[field] = dict(totalCount=51, nodes=entry[field]["nodes"])
            return dict(milestones=[milestone(1, "Beta")], issues=[ROADMAP, entry])
        partial = json.dumps(dict(data=dict(repository=None), errors=[dict(message="timeout")]))
        cases = [cut("labels"), cut("blockedBy"), cut("projectItems"), dict(issues=[ROADMAP, None]),
                 dict(raw="<html>"), dict(raw=partial), dict(raw="{}")]
        for case in cases:
            proc = self.run_script(**case)
            self.assertEqual((proc.returncode, proc.stdout), (2, ""), case)
            self.assertIn("Tracker not read", proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)

    def test_windows_line_endings_read_the_same(self):
        windows = GOOD.format("none").replace("\n", "\r\n")
        work = issue(2, 1, body="Why.\r\n\r\nNeeded for: 1, 2, and 3\r\n")
        found = self.problems([milestone(1, "Beta", description=windows)], [ROADMAP, work])
        self.assertEqual(found, ["Beta: `Needed for` names a condition that does not exist: #2"])
        self.assertEqual(phases.serves(dict(body="Needed for: 1-3")), [1, 2, 3])

    def test_holds_that_name_nothing_are_reported(self):
        def found(text):
            return self.problems([milestone(1, "Beta")], [ROADMAP, issue(2, 1, body=f"Needed for: 1, 2\n{text}")])
        label = "Keeps holds without naming them, so name each limit or remove the line: #2"
        for text in ("Preserve all other holds.", "All existing holds stay.", "Keep all holds", "All production holds remain",
                     "Existing holds and pauses stay.", "All existing safety holds remain.",
                     "All the other holds stay."):
            self.assertEqual(found(text), [label], text)
        for text in ("All holds on the export are listed here.", "The folder holds all files.", "Hold the import until #3 closes.",
                     "Every folder holds a copy.", "One runs it and the other holds the state.", "Remove the “all other holds” line.", "`Existing holds` is gone."):
            self.assertEqual(found(text), [], text)


class PostedText(unittest.TestCase):
    def test_an_edit_may_keep_or_fix_an_old_unnamed_hold_but_not_add_one(self):
        old = "Preserve all other holds.\nWork."
        self.assertIn("“all other holds”", phases.text_problems(old)[0])
        self.assertEqual(phases.text_problems(old + " More.", old), [])
        self.assertEqual(phases.text_problems("Work.", old), [])
        self.assertEqual(len(phases.text_problems(old + "\nExisting holds stay.", old)), 1)

    def test_a_full_issue_can_shrink_or_be_ticked_but_not_grow(self):
        full = "- [ ] a\n" + "x" * phases.NEARLY_FULL
        self.assertEqual(phases.text_problems("x" * phases.NEARLY_FULL, is_issue=True), [])
        for body, previous in ((full, ""), (full + "x", full), (full, "x" * phases.NEARLY_FULL)):
            self.assertIn("too full", " ".join(phases.text_problems(body, previous, is_issue=True)))
        for body in (full.replace("[ ]", "[x]"), full[:-1], full + "\n", full.replace("\n", "\r\n")):
            self.assertEqual(phases.text_problems(body, full, is_issue=True), [])
        self.assertEqual(phases.text_problems(full), [], "only an issue body has this limit")


class RoadmapText(unittest.TestCase):
    def test_approved_steps_can_be_ticked_but_not_lost(self):
        old = "Purpose.\n## Approved steps\n1. [ ] Map callers\n2. [ ] Move the phone\n3. [ ] Move the watch\n## Later\nMore.\n"
        self.assertEqual(phases.roadmap_problems(old), [], "its boxes are not loose tasks")
        for fine in (old.replace("1. [ ]", "1. [x]"), old.replace("## Later", "4. [ ] Move the desktop\n## Later"),
                     old.replace("More.", "Other."), old.replace("\n", "\r\n")):
            self.assertEqual(phases.roadmap_problems(fine, old), [], fine)
        for bad in (old.replace("2. [ ] Move the phone\n", ""), old.replace("Move the phone", "Review the phone"),
                    old.replace("Map callers", "X").replace("Move the phone", "Map callers").replace("X", "Move the phone"),
                    old.replace("## Approved steps", "## Now"), "Purpose."):
            self.assertIn("step the owner approved", " ".join(phases.roadmap_problems(bad, old)), bad)
            self.assertNotIn("step the owner approved", " ".join(phases.roadmap_problems(bad, old, steps_may_change=True)))
        long = old.replace("Map callers", "word " * 300)
        self.assertEqual(phases.roadmap_problems(long), [], "approved steps never have to be cut to fit")
        self.assertIn("words", phases.roadmap_problems(old + "word " * 300)[0])

    def test_limits(self):
        links = "[Beta](https://example.org/a/b)\n" * 250
        self.assertEqual(phases.roadmap_problems(links), [])
        self.assertIn("251 words", phases.roadmap_problems(links + "more")[0])
        self.assertIn("1 task", phases.roadmap_problems("## Now\n- [ ] Fix it")[0])
        self.assertIn("(Status log)", phases.roadmap_problems("## Status log\nMerged.")[0])
        for title in ("Log 2026-12-29", "History since May", "Change log 12/29", "Log · December"):
            self.assertIn("history section", phases.roadmap_problems(f"## {title}\nMerged.")[0], title)
        self.assertIn("1 task", phases.roadmap_problems("```a``` note\n- [ ] Fix\n```\ncode\n```")[0])
        self.assertIn("(Log)", phases.roadmap_problems("**Log**\nMerged.")[0])
        self.assertEqual(phases.roadmap_problems("## Login screen\n## Log in flow\n```\n# log\n- [ ] x\n```"), [])

    def test_decision_checkboxes_are_allowed_only_in_their_section(self):
        body = "## Decisions needed\n- [ ] Name\n### Later\n- [ ] Colour\n"
        self.assertEqual(phases.roadmap_problems(body), [])
        self.assertEqual(phases.roadmap_problems("**Decisions needed**\r\n- [ ] Name"), [])
        self.assertIn("1 task", phases.roadmap_problems("**Decisions needed**\n- [ ] Name\n**Now**\n- [ ] Fix"[:-1])[0])
        self.assertIn("1 task", phases.roadmap_problems(body + "## Now\n- [ ] Fix it")[0])

    def test_an_oversized_roadmap_can_shrink_but_not_grow(self):
        old = "## Log\n" + "word " * 400 + "\n- [ ] a\n- [ ] b"
        self.assertEqual(phases.roadmap_problems(old.replace("[ ] a", "[x] a"), old), [])
        self.assertEqual(phases.roadmap_problems(old.replace("word ", "", 100), old), [])
        self.assertEqual(len(phases.roadmap_problems(old + "\n- [ ] c", old)), 2)


if __name__ == "__main__":
    unittest.main()
