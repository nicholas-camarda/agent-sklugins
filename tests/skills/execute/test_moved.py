"""Check the roadmap move checker on invented issues served by a stand-in for `gh`."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[3] / "skills/execute/scripts/moved.py"
OLD = "## Now\n- [ ] #2 · Fix the totals\n  on both screens\n- [x] Old work\n- [ ] Draw the icon\n1. [ ] Test it\n"
MOVED = {1: "Short.", 2: "Why.\n- [ ] #2 · Fix the  totals on both screens", 3: "* [ ] Draw the icon\r\n* [ ] Test it\r\n"}


class Moved(unittest.TestCase):
    def check(self, issues=MOVED, before=OLD, also=None, reply=None, code=0, roadmap="1"):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        home = Path(folder.name)
        served = json.dumps([dict(number=n, body=b) for n, b in issues.items()]) if reply is None else reply
        (home / "reply").write_text(served)
        (home / "gh").write_text(
            f"#!{sys.executable}\nimport sys\nfrom pathlib import Path\nassert sys.argv[1:3] == ['issue', 'list'], sys.argv\n"
            f"print(Path({str(home / 'reply')!r}).read_text())\nsys.exit({code})\n")
        (home / "gh").chmod(0o755)
        (home / "before.md").write_text(before)
        args = [sys.executable, str(SCRIPT), "--repo", "example/orchard", "--roadmap", roadmap,
                "--before", str(home / "before.md")]
        if also is not None:
            (home / "also.md").write_text(also)
            args += ["--also", str(home / "also.md")]
        env = dict(os.environ, PATH=f"{home}{os.pathsep}{os.environ['PATH']}")
        return subprocess.run(args, env=env, text=True, capture_output=True)

    def problems(self, **kwargs):
        proc = self.check(**kwargs)
        found = [line[2:] for line in proc.stdout.splitlines() if line.startswith("- ")]
        self.assertEqual(proc.returncode, int(bool(found)), proc.stdout + proc.stderr)
        return found

    def test_complete_move_ignores_layout(self):
        proc = self.check()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("Open items in the old roadmap: 3", proc.stdout)

    def test_same_count_does_not_hide_a_lost_item(self):
        swapped = (MOVED | {3: "- [ ] Draw the icon\n- [ ] Draw the icon"})
        self.assertEqual(self.problems(issues=swapped),
                         ["In more than one place (#3, #3): Draw the icon", "Missing: Test it"])

    def test_reworded_shortened_and_plain_text_items_are_missing(self):
        for body in ("- [ ] Draw an icon\n- [ ] Test it", "- [ ] Draw the icon soon\n- [ ] Test it",
                     "Draw the icon\n- [ ] Test it"):
            self.assertEqual(self.problems(issues=(MOVED | {3: body})), ["Missing: Draw the icon"], body)
        cut = (MOVED | {2: "- [ ] #2 · Fix the totals"})
        self.assertEqual(len(self.problems(issues=cut)), 1)

    def test_ticked_or_not_yet_removed_items_are_reported(self):
        ticked = (MOVED | {3: "- [x] Draw the icon\n- [ ] Test it"})
        self.assertEqual(self.problems(issues=ticked), ["Ticked in #3. Confirm it is really done: Draw the icon"])
        self.assertEqual(len(self.problems(issues=(MOVED | {1: OLD}))), 3)

    def test_repeated_items_need_as_many_homes(self):
        twice = OLD + "- [ ] Test it\n"
        self.assertEqual(self.problems(before=twice), ["Missing: Test it"])
        self.assertEqual(self.problems(before=twice, also="- [ ] Test it"), [])

    def test_unread_or_empty_is_never_a_pass(self):
        for case in (dict(reply="<html>"), dict(code=1), dict(roadmap="9"), dict(reply='[{"number": 1}]')):
            proc = self.check(**case)
            self.assertEqual((proc.returncode, proc.stdout), (2, ""), case)
            self.assertNotIn("Traceback", proc.stderr)
        proc = self.check(before="No boxes here.")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("proves nothing", proc.stdout)

    def test_nearly_full_issues_are_named(self):
        proc = self.check(issues=(MOVED | {4: "x" * 65505}))
        self.assertEqual(proc.returncode, 0)
        self.assertIn("Nearly full: #4 has 31 of 65536", proc.stdout)


if __name__ == "__main__":
    unittest.main()
