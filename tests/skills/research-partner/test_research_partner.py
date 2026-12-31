import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path


WORKSPACE_ROOT = Path(__file__).resolve().parents[3]
ROOT = WORKSPACE_ROOT / "skills" / "research-partner"


def load_module():
    module_path = ROOT / "scripts" / "research_partner.py"
    spec = importlib.util.spec_from_file_location("research_partner_local", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["research_partner_local"] = module
    spec.loader.exec_module(module)
    return module


RESEARCH_PARTNER = load_module()


class ResearchPartnerLocalTests(unittest.TestCase):
    def test_inventory_smoke_on_minimal_fixture(self) -> None:
        report = RESEARCH_PARTNER.inventory_repo(WORKSPACE_ROOT / "tests" / "fixtures" / "minimal_repo")
        self.assertEqual(report["scope"], "analysis-review-preflight")
        self.assertIn("stats", report["lanes"])

    def test_inventory_ignores_placeholder_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = Path(tmpdir) / "repo"
            repo.mkdir()
            (repo / "AGENTS.md").write_text(
                "Skills live in /Users/example/skills/<skill-name>/SKILL.md\n"
                "Missing: /Users/example/does-not-exist/file.txt\n",
                encoding="utf-8",
            )
            report = RESEARCH_PARTNER.inventory_repo(repo)
        titles = [finding["title"] for finding in report["findings"]]
        self.assertTrue(any("does-not-exist" in title for title in titles))
        self.assertNotIn("Proceed to specialist review lanes.", report["recommended_actions"])
        self.assertFalse(any("<skill-name>" in title for title in titles))

    def test_declared_paths_with_spaces_and_prose_slashes(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            vault = Path(tmpdir) / "Project Vault" / "Life Admin" / "x"
            vault.mkdir(parents=True)
            repo = Path(tmpdir) / "repo"
            repo.mkdir()
            (repo / "AGENTS.md").write_text(
                f"- Vault: {vault}\n"
                f"- Records live in `{vault}`, and outputs stay local.\n"
                f"- See {vault} for the records.\n"
                f"- Gone: {tmpdir}/Project Vault/Research/gone and more words\n"
                "- Use train and/or test data; run /research-partner first.\n"
                "- Docs: https://example.org/a/b\n"
                "runtime_home:/srv/absent/runtime\n",
                encoding="utf-8",
            )
            report = RESEARCH_PARTNER.inventory_repo(repo)
        missing = [f["title"] for f in report["findings"] if f["title"].startswith("Declared path missing")]
        expected = [f"{tmpdir}/Project Vault/Research/gone", "/srv/absent/runtime"]
        self.assertCountEqual(missing, [f"Declared path missing: {path}" for path in expected])


if __name__ == "__main__":
    unittest.main()
