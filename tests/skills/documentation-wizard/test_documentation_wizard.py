import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


WORKSPACE_ROOT = Path(__file__).resolve().parents[3]
ROOT = WORKSPACE_ROOT / "skills" / "documentation-wizard"


def load_module():
    module_path = ROOT / "scripts" / "documentation_wizard.py"
    spec = importlib.util.spec_from_file_location("documentation_wizard_local", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["documentation_wizard_local"] = module
    spec.loader.exec_module(module)
    return module


DOCUMENTATION_WIZARD = load_module()
SUMMARY = sys.modules["dw_core.report_summary"]


class DocumentationWizardLocalTests(unittest.TestCase):
    def test_report_smoke_on_generic_fixture(self) -> None:
        report = DOCUMENTATION_WIZARD.build_report(WORKSPACE_ROOT / "tests" / "fixtures" / "generic_python_repo")
        self.assertEqual(report["scope"], "documentation-drift-audit")
        self.assertIsInstance(report["findings"], list)

    def test_iter_files_prunes_non_public_directories(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "docs" / "guide.md").parent.mkdir(parents=True)
            (root / "docs" / "guide.md").write_text("public\n", encoding="utf-8")
            (root / "docs" / "archive" / "old.md").parent.mkdir(parents=True)
            (root / "docs" / "archive" / "old.md").write_text("archived\n", encoding="utf-8")
            files = DOCUMENTATION_WIZARD.iter_files(root, {".md"})
        self.assertEqual([path.relative_to(root).as_posix() for path in files], ["docs/guide.md"])

    def test_stale_cli_flag_golden(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_root = Path(tmpdir) / "cli-doc-drift"
            (repo_root / "scripts").mkdir(parents=True)
            (repo_root / "README.md").write_text(
                "# CLI\n\nRun `python scripts/tool.py --old-flag`.\n",
                encoding="utf-8",
            )
            (repo_root / "scripts" / "tool.py").write_text(
                "import argparse\nparser = argparse.ArgumentParser()\nparser.add_argument('--new-flag')\n",
                encoding="utf-8",
            )
            report = DOCUMENTATION_WIZARD.build_report(repo_root)
        self.assertIn("stale-cli-flag", [item["kind"] for item in report["findings"]])


    def test_report_summary_points_to_full_report_and_stays_small(self) -> None:
        repo = WORKSPACE_ROOT / "tests" / "fixtures" / "research_repo"
        report = DOCUMENTATION_WIZARD.build_report(repo)
        report["findings"] = [
            {"kind": "broken-referenced-path", "severity": "P1", "doc_ref": f"README.md:{line}",
             "message": "x" * 500, "patch_direction": "fix"}
            for line in range(200)
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "nested" / "report.json"
            SUMMARY.write_report(report, output)
            summary = SUMMARY.summarize_report(report, output)
            full = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(len(full["findings"]), 200)
        self.assertEqual(summary["finding_count"], 200)
        self.assertEqual(summary["counts_by_kind"], {"broken-referenced-path": 200})
        self.assertEqual(len(summary["top_findings"]), SUMMARY.TOP_FINDINGS)
        self.assertLess(len(json.dumps(summary)), 10_000)

    def write_repo(self, tmpdir: str, files: dict[str, str], name: str = "demo") -> Path:
        """Create <tmpdir>/Workspaces/<name> as a Git repo, with tmpdir as the home folder."""
        home = mock.patch.dict(os.environ, HOME=str(Path(tmpdir).resolve()))
        home.start()
        self.addCleanup(home.stop)
        repo = Path(tmpdir).resolve() / "Workspaces" / name
        for path, text in files.items():
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text, encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        return repo

    def suggestions(self, repo: Path) -> dict[str, str | None]:
        """Map the private text in each finding to its suggestion."""
        found = DOCUMENTATION_WIZARD.find_private_paths(repo)
        return {item["message"].split("`")[1]: item["suggested_replacement"] for item in found}

    def test_private_paths_are_found_in_prose_links_commands_and_other_formats(self) -> None:
        cloud = "~/Library/CloudStorage/OneDrive-Personal"
        home = "/Users/alice/Workspaces/demo"
        cases = {
            "[guide](~/Workspaces/demo/docs/guide.md).": {"~/Workspaces/demo/docs/guide.md": "docs/guide.md"},
            "```sh\ncd /tmp && python ~/Workspaces/demo/run.py\n```": {"~/Workspaces/demo/run.py": "run.py"},
            "Records: ~/Workspaces/other/a/b/c.": {"~/Workspaces/other/a/b/c": "/path/to/b/c"},
            f"In {cloud}/Project Vault/x/y.csv.": {f"{cloud}/Project Vault/x/y.csv": "/path/to/x/y.csv"},
            "Both ~/Research/a and `~/SideProjects/b`.": {"~/Research/a": "/path/to/a", "~/SideProjects/b": "/path/to/b"},
            "|https://x.com|/Users/alice/kept|": {"/Users/alice/kept": "/path/to/kept"},
            # No safe suggestion, but still found
            "Home is /Users/alice.": {"/Users/alice": None},
            "/Users/alice/Documents/alice-notes/x.md": {"/Users/alice/Documents/alice-notes/x.md": None},
            f"docker -v {home}/a:/data img": {f"{home}/a:/data": None},
            f"{home}/../kept/x": {f"{home}/../kept/x": None},
            "[a](file:///Users/alice/x)": {"/Users/alice/x": "/path/to/x"},
            "We sync with OneDrive.": {"OneDrive.": None},
        }
        for text, expected in cases.items():
            for doc in ("README.md", "docs/page.adoc"):
                with self.subTest(text=text, doc=doc), tempfile.TemporaryDirectory() as tmpdir:
                    self.assertEqual(self.suggestions(self.write_repo(tmpdir, {doc: text + "\n"})), expected)

    def test_no_suggestion_shows_an_account_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            lines = "~/Workspaces/client/alice/x\n~/Workspaces/zz/alice-notes/x.md\n/Users/bob.smith/smith/y\n~/Workspaces/a/b\n"
            repo = self.write_repo(tmpdir, {"README.md": lines})
            home = Path(tmpdir).resolve() / "alice"
            home.mkdir()
            with mock.patch.dict(os.environ, HOME=str(home)):
                found = self.suggestions(repo)
        self.assertEqual(found.pop("~/Workspaces/a/b"), "/path/to/a/b")
        self.assertEqual((len(found), set(found.values())), (3, {None}))

    @unittest.skipIf(os.geteuid() == 0, "root can read every folder")
    def test_unreadable_folder_stops_the_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = self.write_repo(tmpdir, {"README.md": "x\n", "docs/shut/a.md": "~/Workspaces/a/b\n"})
            (repo / "docs/shut").chmod(0)
            try:
                with self.assertRaises(PermissionError):
                    DOCUMENTATION_WIZARD.find_private_paths(repo)
            finally:
                (repo / "docs/shut").chmod(0o755)

    def test_docs_that_cannot_be_checked_are_reported_and_fail_the_regression_check(self) -> None:
        script_path = ROOT / "scripts" / "documentation_wizard.py"
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")

        def run(repo: Path, command: str, *extra: str) -> dict:
            argv = [sys.executable, str(script_path), command, "--repo", str(repo), *extra]
            return json.loads(subprocess.run(argv, check=True, capture_output=True, text=True, env=env).stdout)

        with tempfile.TemporaryDirectory() as tmpdir:
            repo = self.write_repo(tmpdir, {"docs/ok.md": "# Fine\n", ".gitignore": "/docs/local\n"})
            outside = Path(tmpdir) / "shared"
            outside.mkdir()
            script = run(repo, "regression-check", "--kind", "private-infra")["script"]
            self.assertEqual(subprocess.run(["bash", "-c", script], capture_output=True, env=env).returncode, 0)
            for name in ("docs/linked", "docs/local", "data"):  # only the first is a public doc folder
                (repo / name).symlink_to(outside)
            (repo / "docs/wide.md").write_bytes("~/Workspaces/a/b".encode("utf-16"))
            unread = run(repo, "private-paths")["unread"]
            failed = subprocess.run(["bash", "-c", script], capture_output=True, text=True, env=env)
        self.assertEqual([message.split("`")[1] for message in unread], ["docs/linked", "docs/wide.md"])
        self.assertEqual(failed.returncode, 1)
        self.assertIn("docs/wide.md", failed.stdout)

    def test_placeholders_similar_names_and_web_links_are_not_private(self) -> None:
        text = "Use /Users/you/data or /Users/you.\n~/WorkspacesOld/x ~/data\n[a](https://example.com/Users/alice/x)\n"
        with tempfile.TemporaryDirectory() as tmpdir:
            self.assertEqual(self.suggestions(self.write_repo(tmpdir, {"README.md": text})), {})

    def test_private_paths_command_changes_no_file(self) -> None:
        private = "See ~/Workspaces/demo/a/x\n"
        files = {
            "README.md": private,
            "docs/a.rst": private,
            "runtime/run1/README.md": private,
            "local/README.md": private,
            ".gitignore": "/local/\n",
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = self.write_repo(tmpdir, files)
            (repo / "docs/latin.md").write_bytes(b"caf\xe9 ~/Workspaces/demo/b/x\r\n")
            (repo / "docs/broken.md").symlink_to(repo / "absent.md")
            command = [sys.executable, str(ROOT / "scripts" / "documentation_wizard.py"), "private-paths"]
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
            proc = subprocess.run([*command, "--repo", str(repo)], capture_output=True, text=True, env=env, check=True)
            refused = subprocess.run([*command, "--repo", str(repo), "--write"], capture_output=True, env=env)
            for name, text in files.items():
                self.assertEqual((repo / name).read_text(encoding="utf-8"), text, name)
            self.assertEqual((repo / "docs/latin.md").read_bytes(), b"caf\xe9 ~/Workspaces/demo/b/x\r\n")
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["count"], 3)
        self.assertEqual(
            [item["doc_ref"] for item in payload["private_paths"]], ["README.md:1", "docs/a.rst:1", "docs/latin.md:1"]
        )
        self.assertEqual(refused.returncode, 2)

    def test_suggestions_follow_the_real_location_of_the_repo(self) -> None:
        """Covers a folder inside a repo and a repo outside ~/Workspaces."""
        with tempfile.TemporaryDirectory() as tmpdir:
            text = "~/Workspaces/mono/pkg/docs/x.md and ~/Workspaces/pkg/a/b\n"
            mono = self.write_repo(tmpdir, {"pkg/README.md": text}, name="mono")
            self.assertEqual(
                self.suggestions(mono / "pkg"),
                {"~/Workspaces/mono/pkg/docs/x.md": "docs/x.md", "~/Workspaces/pkg/a/b": "/path/to/a/b"},
            )
            tool = self.write_repo(tmpdir, {"README.md": "See /Users/alice/code/tool/docs/x.md\n"}, name="../code/tool")
            self.assertEqual(self.suggestions(tool), {"/Users/alice/code/tool/docs/x.md": "docs/x.md"})

    def test_report_never_replaces_a_file_and_still_reads_code_in_runtime(self) -> None:
        source = "import argparse\np = argparse.ArgumentParser()\np.add_argument('--fast')\n"
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = self.write_repo(tmpdir, {"README.md": "Run `python runtime/cli.py --fast`.\n", "runtime/cli.py": source})
            report = DOCUMENTATION_WIZARD.build_report(repo)
            for inside in ("README.md", "docs/new.json", "runtime/new.json"):
                with self.assertRaises(ValueError):
                    SUMMARY.write_report(report, repo / inside)
            kept = Path(tmpdir) / "table.csv"
            kept.write_text("a,b\n", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                SUMMARY.write_report(report, kept)
            self.assertEqual(kept.read_text(encoding="utf-8"), "a,b\n")
            self.assertFalse((repo / "docs").exists() or (repo / "runtime/new.json").exists())
            self.assertIn("--fast", (repo / "README.md").read_text(encoding="utf-8"))
        self.assertNotIn("stale-cli-flag", [item["kind"] for item in report["findings"]])

    def test_generated_regression_check_fails_until_the_problem_is_fixed(self) -> None:
        """Run the generated scripts, with more findings than the printed summary shows."""
        script_path = ROOT / "scripts" / "documentation_wizard.py"
        source = "import argparse\np = argparse.ArgumentParser()\np.add_argument('--out')\n"
        many = "".join(f"~/Workspaces/other/{number}\n\n" for number in range(20))
        bad = {"private-infra": many, "cli-flags": many + "Run `python run.py --gone`.\n"}
        for kind, readme in bad.items():
            with self.subTest(kind=kind), tempfile.TemporaryDirectory(prefix="has space ") as tmpdir:
                repo = self.write_repo(tmpdir, {"README.md": readme, "run.py": source})
                proc = subprocess.run(
                    [sys.executable, str(script_path), "regression-check", "--repo", str(repo), "--kind", kind],
                    check=True, capture_output=True, text=True,
                )
                script = json.loads(proc.stdout)["script"]
                env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
                failed = subprocess.run(["bash", "-c", script], capture_output=True, text=True, env=env)
                self.assertEqual(failed.returncode, 1, failed.stderr)
                self.assertIn("README.md:", failed.stdout)
                (repo / "README.md").write_text("Run `python run.py --out x`.\n", encoding="utf-8")
                fixed = subprocess.run(["bash", "-c", script], capture_output=True, text=True, env=env)
                self.assertEqual((fixed.returncode, fixed.stdout), (0, ""), fixed.stderr)
                shutil.rmtree(repo)
                gone = subprocess.run(["bash", "-c", script], capture_output=True, text=True, env=env)
                self.assertNotEqual(gone.returncode, 0, "a check that read nothing must not pass")


if __name__ == "__main__":
    unittest.main()
