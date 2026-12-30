"""Check the saved team against a made-up Orca and real linked checkouts."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[3] / "skills/director/scripts/team.py"
FAKE = """#!{python}
import json, os, sys
data = json.load(open(os.environ["FAKE_ORCA"]))
if data.get("down"): sys.exit(1)
print(json.dumps({{"result": {{"worktrees": data[sys.argv[2]], "truncated": data.get("cut", False)}}}}))
"""


class Team(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.repo = self.root / "main"
        self.repo.mkdir()
        self.git("init", "-qb", "main")
        for name in ("one.py", "two.py", "notes.md"):
            (self.repo / name).write_text("start\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "Start")
        self.rows, self.live, self.extra = [], [], {}
        self.save({"Director": "secret_text", "Watch": "secret_text", "Phone": "secret_text"})
        self.space("Director", None)
        self.space("Watch", "Director")
        self.space("Phone", "Director")
        (self.root / "bin").mkdir()
        fake = self.root / "bin/orca"
        fake.write_text(FAKE.format(python=sys.executable))
        fake.chmod(0o755)

    def git(self, *args, at=None):
        subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false", "-c", "user.name=T",
                        "-c", "user.email=test", *args], cwd=at or self.repo, check=True, capture_output=True)

    def save(self, roles):
        path = self.repo / ".git/info/director.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(dict(version=1, project="software", roles=roles, constraints=[])))

    def space(self, name, parent, label="", status="inactive", agents=("done",), base="main"):
        path = self.root / f"w{len(self.live)}"
        self.git("worktree", "add", "-q", "-b", path.name, str(path), base)
        self.rows.append(dict(id=name, path=str(path), displayName=name, parentWorktreeId=parent, comment=label))
        self.live.append(dict(worktreeId=name, status=status, agents=[{"state": a} for a in agents]))
        return path

    def change(self, path, name, commit=True):
        (path / name).write_text((path / name).read_text() + f"changed by {path.name}\n")
        if commit:
            self.git("commit", "-qam", "Change", at=path)

    def check(self, code):
        data = self.root / "orca.json"
        data.write_text(json.dumps({"list": self.rows, "ps": self.live, **self.extra}))
        done = subprocess.run([sys.executable, str(SCRIPT), "--target", "main"], cwd=self.repo, text=True,
                              capture_output=True, env={**os.environ, "FAKE_ORCA": str(data),
                                                        "PATH": f"{self.root / 'bin'}:{os.environ['PATH']}"})
        self.assertEqual(done.returncode, code, done)
        self.assertNotIn("secret_text", done.stdout + done.stderr)
        return done.stdout + done.stderr

    def test_matching_team_is_quiet_and_repeatable(self):
        job = self.space("fix-12", "Watch", "Temporary · fix · #12 · remove once merged", "working", ["working"])
        self.change(job, "one.py")
        audit = "Temporary · independent audit · #15 · remove once recorded"
        self.space("audit-15", "Director", audit, "permission", ["waiting"])
        self.rows.reverse()
        first = self.check(0)
        self.rows.reverse()
        self.assertEqual(first, self.check(0))
        self.assertIn("├─ Watch · idle\n   │  └─ fix-12 · working · Temporary", first)
        self.assertIn("no lead owns\n      └─ audit-15 · waiting for an approval", first)
        self.assertIn("Needs attention: nothing", first)
        self.assertLess(first.index("Watch"), first.index("Phone"))

    def test_missing_renamed_and_doubled_leads(self):
        self.rows[1]["displayName"] = "Watch developer"
        self.space("Phone 2", "Director")
        self.rows[-1]["displayName"] = "Phone"
        shown = self.check(1)
        self.assertIn("Watch: no workspace has this name", shown)
        self.assertIn("Phone: two workspaces share this name", shown)

    def test_misplaced_and_unlabeled_jobs(self):
        self.space("loose", None, "Temporary · x", agents=())
        self.space("beside", "Director", "Temporary · y", agents=())
        self.space("bare", "Phone", agents=())
        self.rows[2]["parentWorktreeId"] = "Watch"
        shown = self.check(1)
        for expected in ("loose: outside the team", "beside: directly under Director", "bare: no label",
                         "Phone: not directly under Director"):
            self.assertIn(expected, shown)
        self.assertIn("Needs attention: 4", shown)

    def test_finished_job_is_named_but_unsaved_or_unmerged_work_is_not(self):
        self.space("ended", "Watch", "Temporary · a")
        self.change(self.space("unsaved", "Watch", "Temporary · b"), "one.py", commit=False)
        self.change(self.space("unmerged", "Watch", "Temporary · c"), "two.py")
        self.space("running", "Watch", "Temporary · d", "working", ["done", "working"])
        shown = self.check(1)
        self.assertIn("- ended: its agent ended", shown)
        self.assertIn("Needs attention: 1", shown)

    def test_two_jobs_on_the_same_file(self):
        base = self.space("base", "Watch", "Temporary · a", "working", ["working"])
        self.change(base, "one.py")
        # Built on the first job: holding its commit is not a collision.
        stacked = self.space("stacked", "Phone", "Temporary · b", "working", ["working"], base=base.name)
        self.assertIn("nothing", self.check(0))
        self.change(stacked, "one.py")
        self.assertIn("nothing", self.check(0))
        self.change(stacked, "two.py")
        self.change(base, "notes.md")
        self.change(stacked, "notes.md")
        self.assertIn("nothing", self.check(0))
        self.change(base, "two.py", commit=False)
        self.assertIn("base and stacked both change two.py", self.check(1))

    def test_idle_lead_with_old_work_is_not_a_collision(self):
        self.change(self.root / "w1", "one.py")
        self.change(self.space("job", "Phone", "Temporary · a", "working", ["working"]), "one.py")
        self.assertIn("nothing", self.check(0))
        self.live[1]["status"] = "working"
        self.assertIn("both change one.py", self.check(1))

    def test_renamed_accented_and_new_files_are_compared_by_real_name(self):
        first = self.space("first", "Watch", "Temporary · a", "working", ["working"])
        second = self.space("second", "Phone", "Temporary · b", "working", ["working"])
        for path in (first, second):
            (path / "new").mkdir()
            (path / "new" / f"{path.name}.py").write_text("x\n")
        self.assertIn("nothing", self.check(0))  # same new folder, different files
        (first / "new/é.md").write_text("a\n")
        self.git("add", "-A", at=first)
        self.git("mv", "one.py", "uno.py", at=first)
        self.git("commit", "-qm", "Rename", at=first)
        (second / "new/é.md").write_text("b\n")
        self.git("add", "-A", at=second)
        self.git("commit", "-qm", "Add", at=second)
        self.assertIn("nothing", self.check(0))
        self.change(second, "one.py")
        self.assertIn("both change one.py.", self.check(1))
        (first / "new/é.py").write_text("a\n")
        self.git("add", "-A", at=first)
        self.git("commit", "-qm", "Add", at=first)
        (second / "new/é.py").write_text("b\n")
        self.assertIn("both change new/é.py, one.py.", self.check(1))

    def test_idle_lead_with_unsaved_work_is_a_collision(self):
        self.change(self.root / "w1", "one.py", commit=False)
        self.change(self.space("job", "Phone", "Temporary · a", "working", ["working"]), "one.py")
        self.assertIn("Watch and job both change one.py", self.check(1))

    def test_job_built_on_an_idle_leads_branch_is_not_a_collision(self):
        lead = self.root / "w1"
        self.change(lead, "one.py")
        job = self.space("job", "Watch", "Temporary · a", "working", ["working"], base=lead.name)
        self.change(lead, "one.py", commit=False)
        self.assertIn("nothing", self.check(0))
        self.change(job, "one.py")
        self.assertIn("Watch and job both change one.py", self.check(1))

    def test_jobs_that_belong_under_the_director(self):
        self.space("ci", "Director", "Temporary · CI cleanup · no lead · #20", agents=())
        self.space("check", "Director", "Temporary · required review · #15", agents=())
        self.assertIn("nothing", self.check(0))
        self.space("fix", "Director", "Temporary · fix review comments", agents=())
        self.assertIn("fix: directly under Director", self.check(1))

    def test_team_without_leads(self):
        self.save({"Director": "secret_text"})
        self.rows[1:] = []
        self.space("job", "Director", "Temporary · a", agents=())
        self.assertIn("nothing", self.check(0))

    def test_unreadable_team_or_orca_is_never_reported_as_fine(self):
        self.extra = {"cut": True}
        self.assertIn("only part", self.check(2))
        self.extra = {"down": True}
        self.assertIn("Orca did not answer", self.check(2))
        self.extra = {}
        (self.repo / ".git/info/director.json").write_text("{")
        self.assertIn("Team not checked", self.check(2))
        (self.repo / ".git/info/director.json").unlink()
        self.assertIn("no team is saved", self.check(2))


if __name__ == "__main__":
    unittest.main()
