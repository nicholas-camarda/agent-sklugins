"""Synthetic tests for the live trigger check. No client is started."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_triggers", ROOT / "scripts" / "check_triggers.py")
check_triggers = importlib.util.module_from_spec(spec)
sys.modules["check_triggers"] = check_triggers
spec.loader.exec_module(check_triggers)


def skill_event(name: str) -> dict:
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": name}}]}}


def command_event(command: str) -> dict:
    return {"type": "item.started", "item": {"type": "command_execution", "command": command}}


class CheckTriggersTests(unittest.TestCase):
    def test_claude_choice_skips_the_shared_skill_and_other_events(self) -> None:
        self.assertEqual(check_triggers.claude_choice(skill_event("sitrep")), "sitrep")
        for event in (skill_event("working-agreement"), {"type": "system"}, {"type": "assistant", "message": {}}):
            self.assertIsNone(check_triggers.claude_choice(event))

    def test_codex_choice_reads_skill_files_and_flags_actions(self) -> None:
        shared = "/x/skills/working-agreement/SKILL.md"
        self.assertEqual(check_triggers.codex_choice(command_event(f"cat {shared} /x/skills/readme/SKILL.md")), "readme")
        self.assertIsNone(check_triggers.codex_choice(command_event(f"cat {shared}")))
        self.assertIsNone(check_triggers.codex_choice(command_event("git status")))
        self.assertEqual(check_triggers.codex_choice({"item": {"type": "file_change"}}), "action:file_change")

    def test_typed_commands_are_left_out_and_a_miss_fails(self) -> None:
        asked = []
        used = []

        def fake(client: str, options: list[str], prompt: str, seconds: int) -> str:
            asked.append(prompt)
            used.append(options)
            return "sitrep"

        with tempfile.TemporaryDirectory() as tmpdir, contextlib.redirect_stdout(io.StringIO()):
            table = Path(tmpdir) / "table.tsv"
            table.write_text("prompt\texpected\n/sitrep\tsitrep\nWhere are we?\tsitrep\nUse $sitrep\tsitrep\n", encoding="utf-8")
            for client, expected in (("claude", ["Where are we?", "Use $sitrep"]), ("codex", ["Where are we?"])):
                asked.clear()
                argv = ["check_triggers.py", client, "--table", str(table), "--workers", "1"]
                with mock.patch.object(check_triggers, "ask", fake), mock.patch.object(sys, "argv", argv):
                    self.assertEqual(check_triggers.main(), 0)
                self.assertEqual(asked, expected)
            shown = [*argv, "--model", "m", "--show-descriptions"]
            with mock.patch.object(check_triggers, "ask", fake), mock.patch.object(sys, "argv", shown):
                check_triggers.main()
            self.assertEqual(used[-1], ["--model", "m", "--disable", "omit_skill_descriptions"])
            table.write_text("prompt\texpected\nHello\tnone\n", encoding="utf-8")
            with mock.patch.object(check_triggers, "ask", fake), mock.patch.object(sys, "argv", argv):
                self.assertEqual(check_triggers.main(), 1)


if __name__ == "__main__":
    unittest.main()
