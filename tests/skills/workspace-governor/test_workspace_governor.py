import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


WORKSPACE_ROOT = Path(__file__).resolve().parents[3]
ROOT = WORKSPACE_ROOT / "skills" / "workspace-governor"


def load_module():
    module_path = ROOT / "scripts" / "workspace_governor.py"
    spec = importlib.util.spec_from_file_location("workspace_governor_local", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["workspace_governor_local"] = module
    spec.loader.exec_module(module)
    return module


WORKSPACE_GOVERNOR = load_module()


class WorkspaceGovernorLocalTests(unittest.TestCase):
    def test_dry_run_honors_existing_split_workspace_registry_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            workspace_home = Path(tmpdir) / "Workspaces" / "split-fixture"
            repo_root = workspace_home / "source"
            repo_root.mkdir(parents=True)
            project_vault_home = (
                Path(tmpdir) / "Project Vault" / "Research" / "split-fixture"
            )
            (repo_root / "README.md").write_text("# Split Fixture\n", encoding="utf-8")
            (repo_root / "AGENTS.md").write_text("# Private path contract\n", encoding="utf-8")
            (repo_root / "analysis_registry.yaml").write_text(
                "\n".join(
                    [
                        "project_slug: split_fixture",
                        "repository_slug: split-fixture",
                        "project_type: research",
                        f"workspace_home: {workspace_home}",
                        f"source_home: {repo_root}",
                        f"runtime_home: {workspace_home / 'runtime'}",
                        f"results_home: {workspace_home / 'results'}",
                        f"project_vault_home: {project_vault_home}",
                        f"raw_home: {project_vault_home / 'Original Files'}",
                        f"publish_home: {project_vault_home / 'outputs'}",
                        "publish_root_name: outputs",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            profile = WORKSPACE_GOVERNOR.infer_project_profile(repo_root, repo_root.name)
            dry_run = WORKSPACE_GOVERNOR.build_dry_run_plan(repo_root, profile)

        self.assertTrue(dry_run["registry_review"]["supported"])
        self.assertIsNone(dry_run["proposed_destination"])
        self.assertEqual(dry_run["proposed_code_root"], str(repo_root))
        self.assertEqual(dry_run["proposed_runtime_root"], str(workspace_home / "runtime"))
        self.assertEqual(dry_run["proposed_cloud_home"], str(project_vault_home))
        self.assertEqual(dry_run["questions"], [])

    def test_flat_workspace_repo_is_its_own_code_root(self) -> None:
        """The project folder is the Git repo; runtime/ sits inside it, with no source/ subfolder."""
        with tempfile.TemporaryDirectory() as tmpdir:
            workspace_home = Path(tmpdir) / "Workspaces" / "flat-fixture"
            repo_root = workspace_home
            repo_root.mkdir(parents=True)
            project_vault_home = Path(tmpdir) / "Project Vault" / "Research" / "flat-fixture"
            (repo_root / "README.md").write_text("# Flat fixture\n", encoding="utf-8")
            (repo_root / "AGENTS.md").write_text("# Private path contract\n", encoding="utf-8")
            (repo_root / "analysis_registry.yaml").write_text(
                "\n".join(
                    [
                        "project_slug: flat-fixture",
                        "repository_slug: flat-fixture",
                        "project_type: research",
                        f"workspace_home: {workspace_home}",
                        f"project_vault_home: {project_vault_home}",
                        f"publish_home: {project_vault_home / 'outputs'}",
                        "publish_root_name: outputs",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            source_home, _ = WORKSPACE_GOVERNOR.configured_source_home(repo_root)
            profile = WORKSPACE_GOVERNOR.infer_project_profile(repo_root, repo_root.name)
            dry_run = WORKSPACE_GOVERNOR.build_dry_run_plan(repo_root, profile)

        self.assertEqual(source_home, workspace_home)
        self.assertIsNone(dry_run["proposed_destination"])
        self.assertEqual(dry_run["proposed_code_root"], str(repo_root))
        self.assertEqual(dry_run["proposed_runtime_root"], str(workspace_home / "runtime"))
        self.assertEqual(
            WORKSPACE_GOVERNOR.suggested_destination("flat-fixture", {"profile_guess": "research"}).name,
            "flat-fixture",
        )

    def test_assess_smoke_on_research_fixture(self) -> None:
        fixtures_root = WORKSPACE_ROOT / "tests" / "fixtures"
        repo_root = fixtures_root / "research_repo"
        payload = WORKSPACE_GOVERNOR.assess(
            argparse.Namespace(
                repo=str(repo_root),
                classify=[],
                kind=None,
                snapshot_id="local-smoke-001",
            )
        )
        self.assertEqual(payload["command"], "assess")
        self.assertEqual(payload["status"], "ok")

    def test_assess_cli_prints_summary_and_writes_full_report(self) -> None:
        fixtures_root = WORKSPACE_ROOT / "tests" / "fixtures"
        with tempfile.TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "assess.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "workspace_governor.py"),
                    "assess",
                    "--repo",
                    str(fixtures_root / "research_repo"),
                    "--output",
                    str(output),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            summary = json.loads(proc.stdout)
            full = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(summary["full_report"], str(output.resolve()))
        self.assertNotIn("dry_run", summary)
        self.assertIn("dry_run", full)
        self.assertEqual(summary["summary"], full["summary"])

    def run_cli(self, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
        script = ROOT / "scripts" / "workspace_governor.py"
        return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, env=env)

    def test_no_command_can_move_or_publish(self) -> None:
        for command in ("apply", "audit", "publish", "verify"):
            proc = self.run_cli(command)
            self.assertEqual(proc.returncode, 2, command)
            self.assertIn(f"invalid choice: '{command}'", proc.stderr)

    def test_every_command_leaves_all_projects_unchanged(self) -> None:
        """Old-layout neighbors, runtime files and docs with private paths must survive every command."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            files = {
                "Workspaces/demo/README.md": "# Demo\n\nRun `cd ~/Workspaces/demo`.\n",
                "Workspaces/demo/AGENTS.md": "project_type: research\n",
                "Workspaces/demo/runtime/run1/README.md": "See ~/Workspaces/demo/runtime\n",
                "legacy/alpha/README.md": "# Alpha\n",
                "legacy/network-analysis/notes.md": "x\n",
                "vault/keep.txt": "x\n",
            }
            for name, text in files.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(text, encoding="utf-8")
            env = dict(
                os.environ,
                CODEX_WORKSPACES_ROOT=str(root / "Workspaces"),
                CODEX_PROJECT_VAULT_ROOT=str(root / "vault"),
                CODEX_LEGACY_ROOT=str(root / "legacy"),
                TMPDIR=str(root / "tmp"),
                PYTHONDONTWRITEBYTECODE="1",
            )
            (root / "tmp").mkdir()
            for repo in ("Workspaces/demo", "legacy/alpha"):
                for command in ("assess", "dry-run", "publish-preview"):
                    extra = ["--kind", "research"] if command != "publish-preview" else []
                    target = str(root / repo / "README.md")
                    refused = self.run_cli(command, "--repo", str(root / repo), "--output", target, env=env)
                    self.assertNotEqual(refused.returncode, 0, command)
                    proc = self.run_cli(command, "--repo", str(root / repo), *extra, env=env)
                    if (repo, command) != ("legacy/alpha", "publish-preview"):  # no vault home: refuses
                        self.assertEqual(proc.returncode, 0, proc.stdout)
            left = {
                path.relative_to(root).as_posix(): path.read_text(encoding="utf-8")
                for path in root.rglob("*")
                if path.is_file() and "tmp" not in path.relative_to(root).parts
            }
        self.assertEqual(left, files)

    def test_preview_lists_diagnostics_and_skips_links_and_environments(self) -> None:
        from wg_core.publish import GLOBAL_PUBLISH_DENYLIST, iter_publish_candidates

        with tempfile.TemporaryDirectory() as tmpdir:
            runtime = Path(tmpdir) / "runtime"
            outside = Path(tmpdir) / "outside.csv"
            outside.write_text("x", encoding="utf-8")
            for name in ("goal1/supporting/diagnostics.xlsx", "goal1/table.xlsx", "venv/lib/site.py", "run.log"):
                (runtime / name).parent.mkdir(parents=True, exist_ok=True)
                (runtime / name).write_text("x", encoding="utf-8")
            (runtime / "link.csv").symlink_to(outside)
            (runtime / "linked-folder").symlink_to(Path(tmpdir))
            (runtime / "broken").symlink_to(Path(tmpdir) / "absent")
            report = iter_publish_candidates(runtime, GLOBAL_PUBLISH_DENYLIST)
            empty = iter_publish_candidates(Path(tmpdir) / "none", GLOBAL_PUBLISH_DENYLIST)
        listed = [item["relative_path"] for item in report["candidates"]]
        skipped = [item["relative_path"] for item in report["skipped"]]
        self.assertEqual(listed, ["goal1/supporting/diagnostics.xlsx", "goal1/table.xlsx"])
        self.assertEqual(skipped, ["broken", "link.csv", "linked-folder", "run.log", "venv/lib/site.py"])
        self.assertEqual((empty["candidates"], empty["skipped"]), ([], []))

    def test_preview_ignores_case_and_a_linked_runtime_folder(self) -> None:
        from wg_core.publish import GLOBAL_PUBLISH_DENYLIST, iter_publish_candidates

        with tempfile.TemporaryDirectory() as tmpdir:
            real = Path(tmpdir) / "elsewhere"
            (real / "Logs").mkdir(parents=True)
            for name in ("Logs/x.txt", "fit.RDS", "table.csv"):
                (real / name).write_text("x", encoding="utf-8")
            direct = iter_publish_candidates(real, GLOBAL_PUBLISH_DENYLIST)
            (Path(tmpdir) / "runtime").symlink_to(real)
            linked = iter_publish_candidates(Path(tmpdir) / "runtime", GLOBAL_PUBLISH_DENYLIST)
        self.assertEqual([item["relative_path"] for item in direct["candidates"]], ["table.csv"])
        self.assertEqual((linked["is_link"], linked["candidates"]), (True, []))

    def test_assess_output_must_be_a_new_file_outside_projects_and_vault(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = Path(tmpdir) / "repo"
            repo.mkdir()
            kept = Path(tmpdir) / "table.csv"
            kept.write_text("a,b\n", encoding="utf-8")
            other = Path(tmpdir) / "Workspaces" / "other" / "new.json"
            vault = Path(tmpdir) / "vault" / "new.json"
            env = dict(os.environ, CODEX_WORKSPACES_ROOT=str(other.parents[1]), CODEX_PROJECT_VAULT_ROOT=str(vault.parent))
            for target in (kept, repo / "new.json", Path(tmpdir), other, vault):
                refused = self.run_cli("assess", "--repo", str(repo), "--output", str(target), env=env)
                self.assertEqual(refused.returncode, 1, target)
            self.assertFalse(other.exists() or vault.exists())
            self.assertEqual(kept.read_text(encoding="utf-8"), "a,b\n")
            self.assertEqual(list(repo.iterdir()), [])
            fresh = Path(tmpdir) / "fresh.json"
            self.assertEqual(self.run_cli("assess", "--repo", str(repo), "--output", str(fresh)).returncode, 0)
            self.assertTrue(fresh.stat().st_size)

    def test_linked_worktree_uses_the_main_checkout_runtime(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir).resolve()
            main = root / "Workspaces" / "demo"
            (main / "runtime").mkdir(parents=True)
            (main / "runtime" / "table.csv").write_text("x", encoding="utf-8")
            (main / "analysis_registry.yaml").write_text("project_type: research\n", encoding="utf-8")
            (main / "README.md").write_text("# Demo\n", encoding="utf-8")
            task = main / ".claude" / "worktrees" / "task"
            identity = ["-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false"]
            for args in (
                ["init", "-q"],
                ["add", "analysis_registry.yaml", "README.md"],
                [*identity, "-c", f"core.hooksPath={os.devnull}", "commit", "-qm", "x"],
                ["worktree", "add", "-q", str(task), "-b", "task"],
            ):
                subprocess.run(["git", "-C", str(main), *args], check=True, capture_output=True)
            env = dict(os.environ, CODEX_WORKSPACES_ROOT=str(root / "Workspaces"), PYTHONDONTWRITEBYTECODE="1")
            env["CODEX_PROJECT_VAULT_ROOT"] = str(root / "vault")
            preview = json.loads(self.run_cli("publish-preview", "--repo", str(task), env=env).stdout)
            dry_run = json.loads(self.run_cli("dry-run", "--repo", str(task), env=env).stdout)
        self.assertEqual([i["relative_path"] for i in preview["publish_candidates"]["candidates"]], ["table.csv"])
        self.assertFalse(preview["approved"])
        self.assertEqual(dry_run["questions"], [])

    def test_private_paths_in_every_doc_format_and_unread_docs_need_review(self) -> None:
        private = "See ~/Workspaces/other/a/b\n".encode()
        cases = {"docs/a.rst": private, "docs/a.adoc": private, "docs/a.mdx": private, "docs/a:b.md": private}
        cases["docs/wide.md"] = "plain".encode("utf-16")
        for name, content in {**cases, "docs/clean.md": b"# Fine\n"}.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmpdir:
                repo = Path(tmpdir) / "repo"
                (repo / "docs").mkdir(parents=True)
                (repo / name).write_bytes(content)
                report = WORKSPACE_GOVERNOR.doc_policy_report(repo.resolve())
                self.assertEqual(report["requires_rewrite"], name in cases)
                self.assertEqual(len(report["unread_docs"]), int(name == "docs/wide.md"))

    def test_preview_status_says_when_no_runtime_folder_was_read(self) -> None:
        from wg_core.commands_publish import preview_status
        from wg_core.publish import iter_publish_candidates

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "real").mkdir()
            (root / "linked").symlink_to(root / "real")
            found = {
                name: preview_status({"publish_candidates": iter_publish_candidates(root / name, [])})
                for name in ("real", "linked", "absent")
            }
        self.assertEqual(
            found, {"real": "ok", "linked": "runtime-is-a-link", "absent": "runtime-not-found"}
        )

    def test_kind_help_names_only_accepted_kinds(self) -> None:
        from wg_core.classify import PROJECT_KINDS, parse_repo_kind

        help_text = " ".join(self.run_cli("dry-run", "--help").stdout.split())
        for kind in (*PROJECT_KINDS, "general"):
            self.assertIn(kind, help_text)
            self.assertEqual(parse_repo_kind(kind), kind)
        self.assertNotIn("sideproject", help_text)

    def test_default_publish_folder_is_outputs_and_skill_is_explicit_only(self) -> None:
        from wg_core.paths import DEFAULT_PUBLISH_ROOT_NAME

        self.assertEqual(DEFAULT_PUBLISH_ROOT_NAME, "outputs")
        skill_text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("disable-model-invocation: true", skill_text.split("---")[1])
        policy = (ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8")
        self.assertIn("allow_implicit_invocation: false", policy)


if __name__ == "__main__":
    unittest.main()
