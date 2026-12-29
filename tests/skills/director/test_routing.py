"""Exercise the installed routing procedure on synthetic project evidence."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "skills/director/scripts/route.py"


class Routing(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name)
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        self.profile = self.repo / ".git/info/director.json"
        self.profile.parent.mkdir(exist_ok=True)
        self.example = dict(version=1, project="mixed", roles={"Lead": "Plan"}, constraints=[])

    def route(self, project, outcome, expected):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--project", project, "--outcome", outcome],
            cwd=self.repo, text=True, capture_output=True,
        )
        if expected is None:
            self.assertEqual(proc.returncode, 1, proc)
            self.assertFalse(proc.stdout)
            self.assertNotIn("private_marker", proc.stderr)
            return
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["workflows"], expected)
        self.assertEqual(result["authority"], "none")
        return result["profile"]

    def test_paper_pipeline_with_software_files(self):
        (self.repo / "app").mkdir()
        (self.repo / "analysis.py").touch()
        self.assertIsNone(self.route("academic", "study", ["study"]))
        self.route("academic", "software", None)
        self.route("academic", "both", None)

    def test_software_and_unresolved(self):
        self.route("software", "software", ["software"])
        self.route("software", "study", None)
        self.route("software", "both", None)
        self.route("unknown", "software", None)
        self.route("mixed", "unknown", None)

    def test_profile_is_shared_by_git_common_directory(self):
        self.profile.write_text(json.dumps(self.example))
        # A separate gitdir pointer, like a linked checkout. No branch or commits needed.
        self.repo = self.repo / "linked"
        self.repo.mkdir()
        (self.repo / ".git").write_text(f"gitdir: {self.profile.parents[1]}\n")
        for outcome, expected in (("study", ["study"]), ("software", ["software"]),
                                  ("both", ["study", "software"])):
            self.assertEqual(self.route("mixed", outcome, expected), self.example)
        self.route("academic", "study", None)
        self.route("software", "software", None)

    def test_invalid_policy_holds_routing(self):
        for invalid in ("{", "[]", '{"project":"a","project":"b"}',
                        json.dumps(dict(self.example, version=True)),
                        json.dumps(dict(self.example, roles={})),
                        json.dumps(dict(self.example, grant="private_marker"))):
            self.profile.write_text(invalid)
            self.route("mixed", "both", None)
        self.profile.unlink()
        self.profile.symlink_to("missing")
        self.route("mixed", "both", None)

    def test_workflow_references_resolve(self):
        import re
        for name in ("director", "release"):
            for source in (ROOT / "skills" / name).rglob("*.md"):
                for link in re.findall(r"\]\(([^)]+)\)", source.read_text()):
                    self.assertTrue((source.parent / link).is_file(), (source, link))
