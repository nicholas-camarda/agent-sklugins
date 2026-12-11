import importlib.util
import json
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


if __name__ == "__main__":
    unittest.main()
