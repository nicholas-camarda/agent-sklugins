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

    def check_lines(self, cases: dict[str, str | None], doc: str = "README.md") -> None:
        """Rewrite each line. None means it must stay as written and be reported for a person."""
        for line, expected in cases.items():
            with self.subTest(line=line), tempfile.TemporaryDirectory() as tmpdir:
                files = {"docs/guide.md": "# Guide\n", "setup.sh": "x\n", doc: line + "\n"}
                repo = self.write_repo(tmpdir, files)
                (repo.parent / "other").mkdir()
                (repo.parent / "other" / "a.md").write_text("x", encoding="utf-8")
                result = DOCUMENTATION_WIZARD.sanitize_public_docs(repo, write=True)
                self.assertEqual((repo / doc).read_text(encoding="utf-8"), (expected or line) + "\n")
                self.assertEqual(result["changed_files"], int(expected is not None))
                self.assertEqual(bool(result["manual_edits"]), expected is None)

    def test_standalone_paths_and_repo_links_are_rewritten(self) -> None:
        cloud = "~/Library/CloudStorage/OneDrive-Personal"
        self.check_lines(
            {
                "[guide](~/Workspaces/demo/docs/guide.md).": "[guide](docs/guide.md).",
                "[g](/Users/alice/Workspaces/demo/docs/guide.md#top \"t\")": "[g](docs/guide.md#top \"t\")",
                "![g](<~/Workspaces/demo/docs/guide.md>)": "![g](<docs/guide.md>)",
                "[guide]: ~/Workspaces/demo/docs/guide.md": "[guide]: docs/guide.md",
                "<a href=\"~/Workspaces/demo/docs/guide.md\">g</a>": "<a href=\"docs/guide.md\">g</a>",
                "(see ~/Workspaces/demo/docs/guide.md, then stop)": "(see docs/guide.md, then stop)",
                "Run `~/Workspaces/demo/setup.sh`.": "Run `./setup.sh`.",
                "| ~/Workspaces/demo | x |": "| /path/to/demo | x |",
                "Records sit in ~/Workspaces/other/a/b/c.": "Records sit in /path/to/b/c.",
                f"In {cloud}/Project Vault/Life Admin/x/y.csv.": "In /path/to/x/y.csv.",
                f"In `{cloud}/Project Vault/`.": "In `/path/to/project-records/`.",
                "Home is /Users/alice.": "Home is /path/to/home.",
                "Both ~/Workspaces/a and `~/Projects/b`.": "Both /path/to/a and `/path/to/b`.",
            }
        )

    def test_anything_uncertain_is_left_for_a_person(self) -> None:
        self.check_lines(
            dict.fromkeys(
                [
                    # Commands and code
                    "Run `cd ~/Workspaces/demo && make`.",
                    "    cd ~/Workspaces/demo",
                    "```sh\ncd ~/Workspaces/demo\n```",
                    "- ~~~\n  cd ~/Workspaces/demo\n  ~~~",
                    "````\n```\n~/Workspaces/demo/x\n```\n````",
                    "<pre>\ncd ~/Workspaces/demo\n</pre>",
                    "docker -v /Users/alice/data:/Users/alice/data img",
                    "PATH=/Users/alice/Workspaces/a/bin:/Users/alice/Workspaces/b/bin:$PATH",
                    "X=/Users/alice/${A:-b/c/d}/e",
                    "ls /Users/alice/x/{a/b/c,d}",
                    # Paths that are not plain
                    "/Users/alice/Workspaces/demo/../secret/x",
                    "~/Workspaces/demo//docs//a.md",
                    "\"/Users/alice/Workspaces/secret client/deep/a/x.md\"",
                    "See /Users/alice/Workspaces/secret client/deep/a/x.md",
                    "/Users/alice/a?f=/Users/alice",
                    "/Users/alice/x/alice/y",
                    "foo/Users/alice/x",
                    # Links without a safe target
                    "[notes](/Users/alice/Workspaces/demo/absent.md)",
                    "[other](~/Workspaces/other/a.md)",
                    "[up](~/Workspaces/demo/../other/a.md)",
                    "[a](file:///Users/alice/Workspaces/demo/docs/guide.md)",
                    "[a](vscode://file/Users/alice/Workspaces/demo/docs/guide.md)",
                    "<a href=/Users/alice/Workspaces/demo/docs/guide.md>g</a>",
                    "> [r]: ~/Workspaces/demo/docs/none.md",
                    "We sync with OneDrive.",
                ]
            )
        )
        self.check_lines({"image::/Users/alice/pics/x.png[]": None}, doc="docs/page.adoc")

    def test_placeholders_similar_names_and_web_links_are_not_private(self) -> None:
        lines = (
            "Replace /Users/you/data and /Users/you.\n~/WorkspacesOld/x and ~/data\n"
            "[a](https://example.com/Users/alice/x)\n"
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = self.write_repo(tmpdir, {"README.md": lines})
            result = DOCUMENTATION_WIZARD.sanitize_public_docs(repo, write=True)
            self.assertEqual((repo / "README.md").read_text(encoding="utf-8"), lines)
        self.assertEqual((result["changed_files"], result["manual_edits"]), (0, []))

    def test_links_and_paths_follow_the_real_location_of_the_repo(self) -> None:
        """Covers a document in a subfolder, a folder inside a repo, and a repo outside ~/Workspaces."""
        with tempfile.TemporaryDirectory() as tmpdir:
            text = "[r](~/Workspaces/mono/pkg/README.md) in ~/Workspaces/pkg/a/b\n"
            mono = self.write_repo(tmpdir, {"pkg/docs/a/b.md": text, "pkg/README.md": "# P\n"}, name="mono")
            DOCUMENTATION_WIZARD.sanitize_public_docs(mono / "pkg", write=True)
            self.assertEqual(
                (mono / "pkg/docs/a/b.md").read_text(encoding="utf-8"), "[r](../../README.md) in /path/to/a/b\n"
            )
            other = self.write_repo(tmpdir, {"README.md": "See /Users/alice/code/tool/docs/x.md\n"}, name="../code/tool")
            DOCUMENTATION_WIZARD.sanitize_public_docs(other.resolve(), write=True)
            self.assertEqual((other / "README.md").read_text(encoding="utf-8"), "See docs/x.md\n")

    def test_rewrite_only_touches_the_repos_own_readable_documents(self) -> None:
        private = "See ~/Workspaces/demo/a/x\n"
        with tempfile.TemporaryDirectory() as tmpdir:
            files = {
                "runtime/run1/README.md": private,
                "local/README.md": private,
                "lib/README.md": private,
                ".gitignore": "/local/\n",
            }
            repo = self.write_repo(tmpdir, {**files, "docs/crlf.md": "x"})
            subprocess.run(["git", "init", "-q", str(repo / "lib")], check=True)  # a repo inside the repo
            outside = Path(tmpdir) / "outside.md"
            outside.write_text(private, encoding="utf-8")
            (repo / "docs/linked.md").symlink_to(outside)
            latin = b"caf\xe9 ~/Workspaces/demo/a/x\r\n"
            (repo / "docs/latin.md").write_bytes(latin)
            (repo / "docs/crlf.md").write_bytes("\ufeffcaf\u00e9 ~/Workspaces/demo/a/x\r\nend".encode())
            result = DOCUMENTATION_WIZARD.sanitize_public_docs(repo, write=True)
            for name, text in files.items():
                self.assertEqual((repo / name).read_text(encoding="utf-8"), text, name)
            self.assertEqual(outside.read_text(encoding="utf-8"), private)
            self.assertEqual((repo / "docs/latin.md").read_bytes(), latin)
            self.assertEqual((repo / "docs/crlf.md").read_bytes(), "\ufeffcaf\u00e9 a/x\r\nend".encode())
        self.assertEqual([item["path"] for item in result["rewrites"]], ["docs/crlf.md"])
        self.assertEqual([item["path"] for item in result["skipped_files"]], ["docs/latin.md", "docs/linked.md"])

    def test_report_never_replaces_a_file_and_still_reads_code_in_runtime(self) -> None:
        source = "import argparse\np = argparse.ArgumentParser()\np.add_argument('--fast')\n"
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = self.write_repo(tmpdir, {"README.md": "Run `python runtime/cli.py --fast`.\n", "runtime/cli.py": source})
            report = DOCUMENTATION_WIZARD.build_report(repo)
            with self.assertRaises(FileExistsError):
                SUMMARY.write_report(report, repo / "README.md")
            self.assertIn("--fast", (repo / "README.md").read_text(encoding="utf-8"))
        self.assertNotIn("stale-cli-flag", [item["kind"] for item in report["findings"]])

    def test_preview_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = self.write_repo(tmpdir, {"README.md": "~/Workspaces/demo/a/x\n"})
            self.assertEqual(DOCUMENTATION_WIZARD.sanitize_public_docs(repo)["changed_files"], 1)
            self.assertEqual((repo / "README.md").read_text(encoding="utf-8"), "~/Workspaces/demo/a/x\n")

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
