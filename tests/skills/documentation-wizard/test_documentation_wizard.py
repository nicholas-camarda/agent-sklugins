import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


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

    def write_repo(self, tmpdir: str, files: dict[str, str]) -> Path:
        repo = Path(tmpdir).resolve() / "demo"
        for name, text in files.items():
            (repo / name).parent.mkdir(parents=True, exist_ok=True)
            (repo / name).write_text(text, encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        return repo

    def test_rewrite_keeps_commands_links_and_sentences_intact(self) -> None:
        cloud = "~/Library/CloudStorage/OneDrive-Personal"
        cases = {
            "cd ~/Workspaces/demo && make": "cd /path/to/demo && make",
            "run.py --out /Users/alice/Workspaces/demo/runtime/run1": "run.py --out runtime/run1",
            "[guide](~/Workspaces/demo/docs/guide.md).": "[guide](docs/guide.md).",
            "[guide]: ~/Workspaces/demo/docs/guide.md": "[guide]: docs/guide.md",
            "(see ~/Workspaces/demo/docs/guide.md, then stop)": "(see docs/guide.md, then stop)",
            "Records sit in ~/Workspaces/other/a/b/c.": "Records sit in /path/to/b/c.",
            f'cp "{cloud}/Project Vault/Clinical and Residency/x/y.csv" .': 'cp "/path/to/x/y.csv" .',
            f"ls {cloud}/Project\\ Vault/Research/x/": "ls /path/to/Research/x/",
            f"ls {cloud}/Project\\ Vault": "ls /path/to/project-records",
            "Home is /Users/alice.": "Home is /path/to/home.",
            "Mail /Users/me.smith/data": "Mail /path/to/data",
            # Left as written: placeholders, similar names, and links with no target in the repo.
            "Replace /Users/you/data and /Users/you.": None,
            "~/WorkspacesOld/x and ~/Projects-old/x": None,
            "[notes](/Users/alice/Workspaces/demo/absent.md)": None,
            "[other](~/Workspaces/other/a.md)": None,
            "We sync with OneDrive.": None,
        }
        for line, expected in cases.items():
            with self.subTest(line=line), tempfile.TemporaryDirectory() as tmpdir:
                repo = self.write_repo(tmpdir, {"README.md": line + "\n", "docs/guide.md": "# Guide\n"})
                result = DOCUMENTATION_WIZARD.sanitize_public_docs(repo, write=True)
                self.assertEqual((repo / "README.md").read_text(encoding="utf-8"), (expected or line) + "\n")
                self.assertEqual(result["changed_files"], int(expected is not None))
                needs_person = line.startswith(("[notes]", "[other]", "We sync"))
                self.assertEqual(len(result["manual_edits"]), int(needs_person))

    def test_link_from_a_subfolder_is_relative_to_its_document(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = self.write_repo(tmpdir, {"docs/a/b.md": "[r](~/Workspaces/demo/README.md)\n", "README.md": "# D\n"})
            DOCUMENTATION_WIZARD.sanitize_public_docs(repo, write=True)
            self.assertEqual((repo / "docs/a/b.md").read_text(encoding="utf-8"), "[r](../../README.md)\n")

    def test_rewrite_never_touches_outputs_ignored_linked_or_undecodable_files(self) -> None:
        private = "See ~/Workspaces/demo/x\n"
        with tempfile.TemporaryDirectory() as tmpdir:
            files = {"runtime/run1/README.md": private, "local/README.md": private, ".gitignore": "/local/\n"}
            repo = self.write_repo(tmpdir, {**files, "docs/crlf.md": "x"})
            outside = Path(tmpdir) / "outside.md"
            outside.write_text(private, encoding="utf-8")
            (repo / "docs/linked.md").symlink_to(outside)
            latin = b"caf\xe9 ~/Workspaces/demo/x\r\n"
            (repo / "docs/latin.md").write_bytes(latin)
            (repo / "docs/crlf.md").write_bytes("caf\u00e9 ~/Workspaces/demo/x\r\nend".encode())
            result = DOCUMENTATION_WIZARD.sanitize_public_docs(repo, write=True)
            for name, text in files.items():
                self.assertEqual((repo / name).read_text(encoding="utf-8"), text, name)
            self.assertEqual(outside.read_text(encoding="utf-8"), private)
            self.assertEqual((repo / "docs/latin.md").read_bytes(), latin)
            self.assertEqual((repo / "docs/crlf.md").read_bytes(), "caf\u00e9 x\r\nend".encode())
        self.assertEqual([item["path"] for item in result["rewrites"]], ["docs/crlf.md"])
        self.assertEqual([item["path"] for item in result["skipped_files"]], ["docs/latin.md", "docs/linked.md"])

    def test_preview_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = self.write_repo(tmpdir, {"README.md": "~/Workspaces/demo/x\n"})
            self.assertEqual(DOCUMENTATION_WIZARD.sanitize_public_docs(repo)["changed_files"], 1)
            self.assertEqual((repo / "README.md").read_text(encoding="utf-8"), "~/Workspaces/demo/x\n")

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


if __name__ == "__main__":
    unittest.main()
