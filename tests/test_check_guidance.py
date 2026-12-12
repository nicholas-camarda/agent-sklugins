"""Synthetic tests for scripts/check_guidance.py: each check has a case that fails if the check is removed."""

import importlib.util
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_guidance.py"
spec = importlib.util.spec_from_file_location("check_guidance", SCRIPT)
check_guidance = importlib.util.module_from_spec(spec)
sys.modules["check_guidance"] = check_guidance
spec.loader.exec_module(check_guidance)

GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.com",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
}


def run_git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=GIT_ENV)


class GuidanceCheckTests(unittest.TestCase):
    def setUp(self):
        self._saved_env = dict(os.environ)
        os.environ.update({"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull})
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name).resolve()
        os.environ["HOME"] = str(self.root)  # guidance text names home-anchored paths as ~/...
        self.repo = self.root / "workspaces" / "demo"
        (self.repo / "scripts").mkdir(parents=True)
        (self.repo / "scripts" / "main.R").write_text("1\n")
        (self.repo / ".gitignore").write_text("AGENTS.md\nCLAUDE.md\n/runtime/\n/manifest.yaml\n")
        run_git(self.repo, "init", "-q")
        run_git(self.repo, "add", ".")
        run_git(self.repo, "commit", "-q", "-m", "init")

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._saved_env)
        self._tmp.cleanup()

    def report(self, global_text="", days=30, budget=2000, now=None):
        sentences = check_guidance.sentences(global_text)
        return check_guidance.check_project(self.repo, sentences, days, budget, now or time.time())

    def test_clean_project_is_not_flagged(self):
        (self.repo / "runtime" / "out").mkdir(parents=True)
        (self.repo / "AGENTS.md").write_text(
            "Entry point `scripts/main.R`; outputs in `runtime/out/`; runs in `runtime/<run id>/`.\n"
            "Checkout: ~/workspaces/demo; see `Rscript scripts/main.R` and `*.png`.\n"
        )
        report = self.report()
        self.assertFalse(report.flagged, report)
        self.assertTrue(report.edited_recently)

    def test_missing_relative_and_home_paths_are_reported(self):
        (self.repo / "AGENTS.md").write_text(
            "Tests live in `tests/old_suite/`.\nRaw data: ~/old home/project\nLegacy root `~/nowhere`.\n"
        )
        self.assertEqual(sorted(self.report().missing_paths), ["tests/old_suite/", "~/nowhere", "~/old"])

    def test_prose_path_with_spaces_is_found(self):
        vault = self.root / "Project Vault" / "demo"
        vault.mkdir(parents=True)
        (self.repo / "AGENTS.md").write_text("Vault: ~/Project Vault/demo holds the durable records.\n")
        self.assertEqual(self.report().missing_paths, [])

    def test_line_saying_a_path_is_absent_is_skipped(self):
        (self.repo / "AGENTS.md").write_text("There is no `docs/methods.md`.\nDo not create `outputs/extra/` yet.\n")
        self.assertEqual(self.report().missing_paths, [])

    def test_output_path_inside_a_run_folder_is_found(self):
        (self.repo / "runtime" / "analysis" / "run1" / "00_General").mkdir(parents=True)
        (self.repo / "runtime" / "analysis" / "run1" / "00_General" / "results.md").write_text("x\n")
        (self.repo / "AGENTS.md").write_text("`00_General/results.md` answers each goal; `01_Other/results.md` too.\n")
        self.assertEqual(self.report().missing_paths, ["01_Other/results.md"])

    def test_manifest_paths(self):
        (self.repo / "manifest.yaml").write_text(
            "workspace:\n"
            f"  canonical_root: {self.repo}\n"
            "  old_aliases:\n"
            f"    - {self.root}/former-name\n"
            f"cloud_home: {self.root}/vault/demo\n"
            "project_vault:\n"
            f"  root: {self.root}/vault/demo\n"
            "  status: canonical_record_tree_active\n"
            "legacy_roots:\n"
            f"  source: {self.root}/legacy\n"
        )
        missing = self.report().missing_manifest_paths
        self.assertEqual(sorted(missing), sorted([f"{self.root}/vault/demo"] * 2 + [f"{self.root}/legacy"]))

    def test_vault_recorded_but_not_created_is_not_reported(self):
        (self.repo / "manifest.yaml").write_text(
            "project_vault:\n"
            f"    target: {self.root}/vault/demo\n"
            "    status: target_recorded_no_cloud_publish\n"
        )
        self.assertEqual(self.report().missing_manifest_paths, [])

    def test_tracked_guidance_is_reported(self):
        (self.repo / "AGENTS.md").write_text("Guidance.\n")
        run_git(self.repo, "add", "-f", "AGENTS.md")
        run_git(self.repo, "commit", "-q", "-m", "track guidance")
        self.assertEqual(self.report().tracked_guidance, ["AGENTS.md"])

    def test_word_budget(self):
        (self.repo / "AGENTS.md").write_text("word " * 50)
        self.assertTrue(self.report(budget=40).over_budget)
        self.assertFalse(self.report(budget=60).over_budget)

    def test_sentence_repeated_from_global_file(self):
        shared = "Never add fallback or compatibility hacks to save a failing feature."
        (self.repo / "AGENTS.md").write_text(f"- {shared}\n- This project uses R 4.4 with renv for everything.\n")
        repeats = self.report(global_text=f"## Rules\n\n{shared} Use one correct implementation.\n").repeats_global
        self.assertEqual(len(repeats), 1, repeats)

    def test_stray_root_items(self):
        (self.repo / "results 11.35.25").mkdir()
        (self.repo / "notes.txt").write_text("x\n")
        (self.repo / "runtime").mkdir()
        (self.repo / ".tooling").mkdir()
        (self.repo / "scripts" / "scratch.R").write_text("1\n")
        (self.repo / "cache").mkdir()
        (self.repo / "cache" / "blob.bin").write_text("x\n")
        (self.repo / ".gitignore").write_text("AGENTS.md\nCLAUDE.md\n/runtime/\n/manifest.yaml\ncache/*\n")
        (self.repo / "drafts").mkdir()
        (self.repo / "drafts" / "idea.md").write_text("x\n")
        self.assertEqual(self.report().stray_root_items, ["drafts/", "notes.txt", "results 11.35.25/"])

    def test_edited_recently_uses_the_window(self):
        later = time.time() + 40 * 86400
        self.assertFalse(self.report(now=later).edited_recently)
        self.assertTrue(self.report(days=60, now=later).edited_recently)

    def test_main_writes_report_and_changes_nothing(self):
        (self.repo / "AGENTS.md").write_text("Tests live in `tests/old_suite/`.\n")
        before = subprocess.run(["git", "-C", str(self.repo), "status", "--porcelain", "--ignored"],
                                capture_output=True, text=True, env=GIT_ENV).stdout
        report_dir = self.root / "reports"
        done = subprocess.run(
            ["python3", str(SCRIPT), "--workspaces-root", str(self.repo.parent), "--global-file",
             str(self.root / "none.md"), "--report-dir", str(report_dir)],
            capture_output=True, text=True, env=GIT_ENV,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("1 projects checked; 1 flagged", done.stdout)
        self.assertIn("tests/old_suite/", done.stdout)
        self.assertEqual(len(list(report_dir.glob("guidance-check-*.md"))), 1)
        after = subprocess.run(["git", "-C", str(self.repo), "status", "--porcelain", "--ignored"],
                               capture_output=True, text=True, env=GIT_ENV).stdout
        self.assertEqual(before, after)

    def run_script(self, *extra):
        done = subprocess.run(
            ["python3", str(SCRIPT), "--workspaces-root", str(self.repo.parent), "--global-file",
             str(self.root / "none.md"), *extra],
            capture_output=True, text=True, env=GIT_ENV,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_exclude_skips_a_project_by_name(self):
        (self.repo / "AGENTS.md").write_text("Tests live in `tests/old_suite/`.\n")
        self.assertIn("1 projects checked; 1 flagged", self.run_script())
        output = self.run_script("--exclude", "demo")
        self.assertIn("0 projects checked; 0 flagged", output)
        self.assertIn("Skipped: demo (excluded by name).", output)

    def test_owner_skips_repos_from_another_account_only(self):
        (self.repo / "AGENTS.md").write_text("Tests live in `tests/old_suite/`.\n")
        self.assertIn("1 projects checked", self.run_script("--owner", "me"))  # no remote: still checked
        run_git(self.repo, "remote", "add", "origin", "https://example.com/Me/demo.git")
        self.assertIn("1 projects checked", self.run_script("--owner", "me"))
        run_git(self.repo, "remote", "set-url", "origin", "git@example.com:upstream-lab/demo.git")
        output = self.run_script("--owner", "me")
        self.assertIn("0 projects checked", output)
        self.assertIn("Skipped: demo (origin owned by upstream-lab).", output)


if __name__ == "__main__":
    unittest.main()
