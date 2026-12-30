"""Find unanswered questions in invented chats saved the way Claude and Codex save them."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[3] / "skills/sitrep/scripts/waiting.py"
STAMP = "2026-01-02T03:04:05.000Z"


def claude(role, text, **extra):
    return dict(type=role, timestamp=STAMP, message=dict(role=role, content=[dict(type="text", text=text)]), **extra)


def codex(role, text):
    return dict(type="response_item", timestamp=STAMP,
                payload=dict(type="message", role=role, content=[dict(type="output_text", text=text)]))


class Waiting(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        self.main, self.side = self.home / "work/orchard", self.home / "work/side.task"
        self.main.mkdir(parents=True)
        identity = ["-c", "user.name=T", "-c", "user.email=t", "-c", "commit.gpgsign=false", "-c", "maintenance.auto=false"]
        for args in (["init", "-q"], [*identity, "-c", f"core.hooksPath={os.devnull}", "commit", "-qm", "x", "--allow-empty"],
                     ["worktree", "add", "-q", str(self.side), "-b", "side"]):
            subprocess.run(["git", "-C", str(self.main), *args], check=True, capture_output=True)

    def save(self, path, entries, tail=""):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(e) + "\n" for e in entries) + tail)
        return path

    def claude_chat(self, name, *entries, folder=None, tail=""):
        saved = re.sub(r"[^A-Za-z0-9]", "-", str(folder or self.side))
        return self.save(self.home / ".claude/projects" / saved / f"{name}.jsonl", entries, tail)

    def codex_chat(self, name, *entries, cwd=None, root=".codex", **about):
        first = dict(type="session_meta", payload=dict(dict(cwd=str(cwd or self.side), source="vscode", thread_source="user"), **about))
        return self.save(self.home / root / "sessions/2026/01/02" / f"{name}.jsonl", [first, *entries])

    def run_script(self, *args, project=None):
        env = {k: v for k, v in os.environ.items() if k != "CODEX_HOME"} | dict(HOME=str(self.home))
        return subprocess.run([sys.executable, str(SCRIPT), "--project", str(project or self.main), *args],
                              env=env, text=True, capture_output=True)

    def found(self, *args):
        proc = self.run_script(*args)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return [line[2:] for line in proc.stdout.splitlines() if line.startswith("- ")], proc.stdout

    def test_finds_a_question_buried_in_a_finished_worker_chat(self):
        self.claude_chat("a", claude("user", "Fix it"), claude("assistant", "The fix is done.\n\n**Decision needed from you:** may "
                         "the direct check stand in?\n\nI recommend yes."), tail='{"type": "assis')
        names, text = self.found()
        self.assertEqual(len(names), 1, text)
        self.assertTrue(names[0].startswith("side.task · Claude"))
        self.assertIn("may the direct check stand in?", text)
        self.assertNotIn("The fix is done", text)

    def test_finds_codex_questions_in_every_account(self):
        account = "Library/Application Support/orca/codex-accounts/one/home"
        self.codex_chat("a", codex("assistant", "Which harbour should I use?"), cwd=self.main)
        self.codex_chat("b", codex("assistant", "Owner decision needed: publish now or wait."), root=account)
        names, text = self.found()
        self.assertEqual(sorted(n.split(" · ")[0] for n in names), ["orchard", "side.task"], text)

    def test_agent_mail_is_not_an_answer_but_a_person_is(self):
        ask = claude("assistant", "Nothing else needs you. Shall I merge it?")
        mail = claude("user", "Hold this. [Reply: orca orchestration reply --id 1]")
        self.claude_chat("mail", ask, mail, claude("user", "<task-notification>done</task-notification>"),
                         claude("user", "Skill text?", isMeta=True))
        self.claude_chat("answered", ask, claude("user", "Yes. When will it be done?"))
        self.assertEqual(len(self.found()[0]), 1)

    def test_leaves_out_statements_background_reviews_and_other_projects(self):
        self.claude_chat("done", claude("assistant", "Merged. All tests pass.\nNothing is needed from you."))
        self.claude_chat("heading", claude("assistant", "## Could we build it?\nYes, in a week."))
        self.claude_chat("none", claude("assistant", "I found no decision that needs your approval."))
        self.claude_chat("helper", claude("assistant", "All set."), claude("assistant", "Which one?", isSidechain=True))
        self.codex_chat("review", codex("assistant", "Approve this?"), thread_source="guardian_review", source={"subagent": {}})
        self.codex_chat("other", codex("assistant", "Which one?"), cwd=self.home)
        self.claude_chat("elsewhere", claude("assistant", "Which one?"), folder=self.home / "work/other")
        self.assertEqual(self.found()[0], [])

    def test_old_chats_are_skipped_and_long_questions_shortened(self):
        old = self.claude_chat("old", claude("assistant", "Which one?"))
        older = self.codex_chat("old", codex("assistant", "Which one?"))
        os.utime(old, (0, 0))
        os.utime(older, (0, 0))
        self.claude_chat("long", claude("assistant", "word " * 400 + "ok?"))
        names, text = self.found()
        self.assertEqual(len(names), 1)
        self.assertLess(len(text), 900)
        self.assertEqual(len(self.found("--days", "100000")[0]), 3)

    def test_a_folder_outside_git_is_not_reported_as_nothing_waiting(self):
        proc = self.run_script(project=self.home)
        self.assertEqual((proc.returncode, proc.stdout), (2, ""))
        self.assertIn("Chats not read", proc.stderr)


if __name__ == "__main__":
    unittest.main()
