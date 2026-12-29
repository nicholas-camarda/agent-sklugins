"""Exercise the actual planning command without accounts or dispatch."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).resolve().parents[3] / "skills/director/scripts/split.py"


class ProviderSplit(unittest.TestCase):
    def test_rosters(self):
        for share, total, codex, claude, expected in [
            ("1/2", 8, 2, 0, (4, 4, 4)),
            ("3/4", 7, 1, 0, (5, 5, 2)),
            ("0.75", 8, 3, 0, (6, 5, 3)),  # two reserved plus a reassignment
            ("1/2", 7, 0, 0, (3, 3, 4)),
            ("1", 4, 4, 0, (4, 0, 4)),
            ("0", 4, 0, 1, (0, 1, 3)),
            ("1/2", 0, 0, 0, (0, 0, 0)),
            ("3/4", 2, 2, 1, None),
            ("3/2", 2, 0, 0, None),
            ("1/2", 2, -1, 0, None),
        ]:
            with self.subTest(share=share, total=total, codex=codex, claude=claude):
                result = subprocess.run(
                    [sys.executable, str(SCRIPT), "--claude-share", share,
                     "--total", str(total), "--codex-only", str(codex),
                     "--claude-only", str(claude)], text=True, capture_output=True)
                if expected is None:
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("error:", result.stderr)
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout), dict(zip(
                        ("requested_claude", "claude", "codex"), expected)))
