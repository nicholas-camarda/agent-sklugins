"""Run the load check against made-up readings, so it needs no Mac and no real load."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[3] / "skills/director/scripts/capacity.py"
SHELL = "9 1 0 09:00 /bin/zsh -c cd app && python -m pytest -q -n 12"


class Capacity(unittest.TestCase):
    def check(self, idle, *processes, pressure=1, top=None):
        top = top or f"CPU usage: 1.0% user, 1.0% sys, 98.0% idle\nCPU usage: 9.9% user, 9.9% sys, {idle}% idle"
        with tempfile.TemporaryDirectory() as folder:
            for name, text in {"sysctl": f"18\n{pressure}", "top": top, "ps": "\n".join(["1 0 0 10-10:13:08 /sbin/launchd", *processes])}.items():
                file = Path(folder, name)
                file.write_text(f"#!/bin/sh\ncat <<'END'\n{text}\nEND\n")
                file.chmod(0o755)
            return subprocess.run([sys.executable, str(SCRIPT)], text=True, capture_output=True,
                                  env={**os.environ, "PATH": f"{folder}:{os.environ['PATH']}"})

    def assertRoom(self, cores, *args, **kwargs):
        result = self.check(*args, **kwargs)
        self.assertEqual(result.returncode, 0 if cores else 1, result.stderr)
        self.assertIn(f"Room for {cores} more" if cores else "The Mac is full", result.stdout)
        return result.stdout

    def test_idle_mac_keeps_two_cores_free_and_uses_the_second_sample(self):
        self.assertRoom(16, 100)
        self.assertRoom(7, 50)  # the first sample always says 98% idle
        self.assertRoom(0, 1)

    def test_jobs_that_just_started_count_for_what_they_asked(self):
        self.assertRoom(8, 100, "2 1 15 00:01 python -m pytest -q -n 4 tests/a.py", "3 1 0 00:01 /x/swift-test -j 4")
        self.assertRoom(0, 100, "2 1 0 00:01 python -m pytest -n auto")

    def test_measured_use_counts_when_it_is_more(self):
        self.assertRoom(7, 50, "2 1 0 00:09 python -m pytest -n 2")

    def test_a_full_check_is_one_job_and_its_nested_tests_are_not_added(self):
        out = self.assertRoom(4, 90, "2 1 0 05:56 bash ./scripts/check.sh", "3 2 0 01:37 python -m pytest -q -n 8 --part a",
                              "4 2 0 01:37 python -m pytest -q -n 4", "5 4 0 01:37 python -c worker",
                              "6 5 0 00:02 python -m pytest -n 12")
        self.assertIn("- check.sh, running 05:56, 12 cores\n", out)
        self.assertEqual(out.count("\n- "), 1)

    def test_a_shell_that_only_mentions_a_test_is_not_a_job(self):
        out = self.assertRoom(16, 100, SHELL)
        self.assertNotIn("pytest", out)

    def test_low_priority_is_named_and_serial_tests_take_one_core(self):
        out = self.assertRoom(15, 100, "2 1 20 00:09 python -m pytest -q -n 0 tests/a.py")
        self.assertIn("- pytest, running 00:09, 1 core, low priority", out)

    def test_short_memory_leaves_no_room(self):
        self.assertIn("Memory: short", self.assertRoom(0, 100, pressure=2))

    def test_an_unreadable_load_is_an_error_not_room(self):
        result = self.check(0, top="top: not permitted")
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertIn("could not be read", result.stderr)
