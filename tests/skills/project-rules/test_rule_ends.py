"""Labels on temporary rules. Made-up rules and a pretend GitHub only."""
import datetime
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[3] / "skills/project-rules/scripts/rule_ends.py"
sys.path.insert(0, str(SCRIPT.parent))
import rule_ends

TODAY = datetime.date(2030, 5, 10)


class RuleEnds(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name).resolve()
        self.project = self.home / "orchard"
        self.project.mkdir()
        patch = mock.patch.dict(os.environ, HOME=str(self.home))
        patch.start()
        self.addCleanup(patch.stop)

    def rules(self, text, path=None):
        path = path or self.project / "AGENTS.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def found(self, folder=None, **options):
        return rule_ends.ended(folder or self.project, today=TODAY, **options)

    def test_a_date_ends_after_that_day(self):
        for day, count in (("2030-05-09", 1), ("2030-05-10", 0), ("2030-05-11", 0)):
            with self.subTest(day):
                self.rules(f"# Rules\n\n- Use the spare ladder. [ends {day}]\n")
                self.assertEqual(len(self.found()), count)
        self.rules("# Rules\n\n- Use the spare ladder. [ends 2030-05-09]\n")
        self.assertIn("AGENTS.md:3 ended on 2030-05-09", self.found()[0])

    def test_an_issue_ends_only_when_known_to_be_closed(self):
        self.rules("- One picking test. [ends when #12 closes]\n")
        self.assertEqual(self.found(), [])
        self.assertEqual(self.found(closed=lambda n: False), [])
        self.assertIn("when #12 closed", self.found(closed=lambda n: n == 12)[0])

    def test_unreadable_labels_are_reported(self):
        for label in ("[ends soon]", "[ends 2030-13-40]", "[ends when the frost passes]", "[ends]"):
            with self.subTest(label):
                self.rules(f"- Rule. {label}\n")
                self.assertIn("cannot be read", self.found()[0])

    def test_ordinary_text_and_examples_are_left_alone(self):
        self.rules("The season [ended] in 2029-01-01. It ends 2029-01-01.\nWrite `[ends 2029-01-01]`.\n"
                   "```\n[ends 2029-01-01]\n```\nSee [endpoints](x.md).\n")
        self.assertEqual(self.found(), [])

    def test_two_labels_and_the_global_rules(self):
        self.rules("- A. [ends 2029-01-01] [ends 2029-02-01]\n")
        self.rules("- B. [ends 2029-03-01]\n", self.home / ".codex/AGENTS.md")
        self.assertEqual(len(self.found()), 3)

    def test_a_linked_checkout_reads_the_main_rules_once(self):
        git = ["git", "-C", str(self.project), "-c", "user.name=T", "-c", "user.email=t@example.invalid"]
        subprocess.run([*git, "init", "-q"], check=True)
        subprocess.run([*git, "commit", "-q", "--allow-empty", "--no-verify", "-m", "Start"], check=True)
        subprocess.run([*git, "worktree", "add", "-q", str(self.home / "linked")], check=True, capture_output=True)
        self.rules("- A. [ends 2029-01-01]\n")
        self.assertEqual(len(self.found(self.home / "linked")), 1)
        self.assertEqual(len(self.found()), 1)

    def test_a_link_to_the_same_file_counts_once(self):
        self.rules("- A. [ends 2029-01-01]\n")
        (self.project / "CLAUDE.md").symlink_to("AGENTS.md")
        self.assertEqual(len(self.found()), 1)

    def test_no_rule_files(self):
        self.assertEqual(self.found(), [])

    def test_command(self):
        fake = self.home / "bin/gh"
        fake.parent.mkdir()
        fake.write_text('#!/bin/sh\n[ -n "$STATE" ] || exit 1\necho "$STATE"\n')
        fake.chmod(0o755)
        self.rules("- One picking test. [ends when #12 closes]\n")
        for state, code, words in (("open", 0, "No labeled rule"), ("closed", 1, "#12 closed"), ("", 2, "Not checked: #12")):
            with self.subTest(state):
                env = dict(os.environ, STATE=state, PATH=f"{fake.parent}{os.pathsep}{os.environ['PATH']}")
                run = subprocess.run([sys.executable, str(SCRIPT), "--project", str(self.project), "--repo", "o/r"],
                                     env=env, capture_output=True, text=True)
                self.assertEqual(run.returncode, code, run.stderr)
                self.assertIn(words, run.stdout)


if __name__ == "__main__":
    unittest.main()
