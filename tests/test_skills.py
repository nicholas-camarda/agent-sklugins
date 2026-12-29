import argparse
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tokenize
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = ROOT / "skills"


def load_module(name: str, relative_path: str):
    module_path = ROOT / relative_path
    spec = importlib.util.spec_from_file_location(name, module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def read_skill_description(skill_path: Path) -> str:
    text = skill_path.read_text(encoding="utf-8")
    in_frontmatter = False
    for line in text.splitlines():
        if line.strip() == "---":
            in_frontmatter = not in_frontmatter
            continue
        if in_frontmatter and line.startswith("description:"):
            return line.split(":", 1)[1].strip()
    return ""


RESEARCH_PARTNER = load_module(
    "research_partner_script",
    "skills/research-partner/scripts/research_partner.py",
)
WORKSPACE_GOVERNOR = load_module(
    "workspace_governor_script",
    "skills/workspace-governor/scripts/workspace_governor.py",
)
DOCUMENTATION_WIZARD = load_module(
    "documentation_wizard_script",
    "skills/documentation-wizard/scripts/documentation_wizard.py",
)
INSTALL_SKILLS = load_module(
    "install_skills_script",
    "scripts/install_skills.py",
)
from rp_core import workspace_roots as RESEARCH_PARTNER_ROOTS
from wg_core import roots as WORKSPACE_GOVERNOR_ROOTS
from wg_core.destination_questions_profile import profile_questions

FIXTURES_ROOT = ROOT / "tests" / "fixtures"


class SkillRegressionTests(unittest.TestCase):
    def test_skills_default_to_workspaces_and_project_vault_contract(self) -> None:
        self.assertEqual(WORKSPACE_GOVERNOR_ROOTS.WORKSPACES_ROOT, Path.home() / "Workspaces")
        self.assertEqual(
            WORKSPACE_GOVERNOR_ROOTS.PROJECT_VAULT_ROOT,
            WORKSPACE_GOVERNOR_ROOTS.ONEDRIVE_ROOT / "Project Vault",
        )
        self.assertIn(WORKSPACE_GOVERNOR_ROOTS.WORKSPACES_ROOT, WORKSPACE_GOVERNOR_ROOTS.DEFAULT_SCAN_ROOTS)
        self.assertIn(WORKSPACE_GOVERNOR_ROOTS.PROJECT_VAULT_ROOT, WORKSPACE_GOVERNOR_ROOTS.DEFAULT_SCAN_ROOTS)
        self.assertNotIn(WORKSPACE_GOVERNOR_ROOTS.RESEARCH_ROOT, WORKSPACE_GOVERNOR_ROOTS.DEFAULT_SCAN_ROOTS)
        self.assertNotIn(WORKSPACE_GOVERNOR_ROOTS.SIDEPROJECTS_ROOT, WORKSPACE_GOVERNOR_ROOTS.DEFAULT_SCAN_ROOTS)
        self.assertEqual(
            WORKSPACE_GOVERNOR_ROOTS.DEFAULT_BACKUP_ROOT,
            WORKSPACE_GOVERNOR_ROOTS.WORKSPACES_ROOT / "_system" / "workspace-governor" / "backups",
        )

        self.assertIn(RESEARCH_PARTNER_ROOTS.WORKSPACES_ROOT, RESEARCH_PARTNER_ROOTS.CANONICAL_ROOTS)
        self.assertIn(RESEARCH_PARTNER_ROOTS.PROJECT_VAULT_ROOT, RESEARCH_PARTNER_ROOTS.CANONICAL_ROOTS)
        self.assertNotIn(RESEARCH_PARTNER_ROOTS.RESEARCH_ROOT, RESEARCH_PARTNER_ROOTS.CANONICAL_ROOTS)
        self.assertNotIn(RESEARCH_PARTNER_ROOTS.SIDEPROJECTS_ROOT, RESEARCH_PARTNER_ROOTS.CANONICAL_ROOTS)

        self.assertEqual(
            WORKSPACE_GOVERNOR.suggested_destination(
                "research-fixture", {"profile_guess": "research"}
            ),
            WORKSPACE_GOVERNOR_ROOTS.WORKSPACES_ROOT / "research-fixture",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_root = Path(tmpdir) / "research-fixture"
            repo_root.mkdir()
            self.assertEqual(
                WORKSPACE_GOVERNOR.default_cloud_home(repo_root, "research"),
                WORKSPACE_GOVERNOR_ROOTS.PROJECT_VAULT_ROOT / "Research" / "research-fixture",
            )
            self.assertEqual(
                WORKSPACE_GOVERNOR.default_cloud_home(repo_root, "personal_project"),
                WORKSPACE_GOVERNOR_ROOTS.PROJECT_VAULT_ROOT
                / "Personal Projects"
                / "research-fixture",
            )
            self.assertIsNone(WORKSPACE_GOVERNOR.default_cloud_home(repo_root, "general"))

    def test_workspace_questions_use_project_vault_categories_not_old_cloud_roots(self) -> None:
        questions = profile_questions(
            {
                "metadata": {"registry_review": {"exists": False}},
                "profile_guess": "unknown",
                "has_legacy_paths": False,
            }
        )

        self.assertEqual(
            questions,
            ["Should this repo be classified under Research, Clinical and Residency, Personal Projects, Product and Hardware, Life Admin, Archive, or as unmanaged?"],
        )

    def stage_source_root(self, home_root: Path) -> Path:
        source_root = home_root / "source" / "agent-sklugins"
        source_root.mkdir(parents=True, exist_ok=True)
        shutil.copytree(ROOT / "skills", source_root / "skills", ignore=shutil.ignore_patterns("__pycache__"))
        return source_root

    def install_skills_for_test(self, home_root: Path) -> dict:
        source_root = self.stage_source_root(home_root)
        return INSTALL_SKILLS.install_skills(
            source_root=source_root,
            home_root=home_root,
            run_validate=True,
        )

    def run_installed_skill(self, home_root: Path, skill_name: str, *args: str) -> dict:
        script_name = skill_name.replace("-", "_") + ".py"
        script_path = home_root / ".agents" / "skills" / skill_name / "scripts" / script_name
        env = dict(os.environ)
        env["HOME"] = str(home_root)
        proc = subprocess.run(
            [sys.executable, str(script_path), *args],
            check=True,
            capture_output=True,
            text=True,
            env=env,
        )
        payload = json.loads(proc.stdout)
        self.assertIsInstance(payload, dict)
        return payload

    def test_every_skill_has_matching_frontmatter_and_trigger_language(self) -> None:
        skill_paths = sorted(SKILLS_ROOT.glob("*/SKILL.md"))
        self.assertGreater(len(skill_paths), 0)
        for skill_path in skill_paths:
            self.assertEqual(
                INSTALL_SKILLS.frontmatter_name(skill_path),
                skill_path.parent.name,
                f"{skill_path.relative_to(ROOT)} frontmatter name must equal its directory name",
            )
            description = read_skill_description(skill_path)
            self.assertTrue(
                description.startswith("Use when"),
                f"{skill_path.relative_to(ROOT)} description should start with 'Use when'",
            )

    def test_readme_links_each_skill_to_its_own_instructions_once(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        links = re.findall(r"^\| \[`([a-z0-9-]+)`\]\(([^)]+)\) \|", readme, re.MULTILINE)
        expected = [
            (path.parent.name, path.relative_to(ROOT).as_posix())
            for path in SKILLS_ROOT.glob("*/SKILL.md")
        ]
        self.assertCountEqual(links, expected)

    def test_script_skills_are_compact_and_reference_detailed_policy_files(self) -> None:
        expectations = {
            "documentation-wizard": ["references/documentation-policy.md"],
                        "workspace-governor": ["references/workspace-policy.md"],
        }
        for skill_name, reference_paths in expectations.items():
            skill_root = SKILLS_ROOT / skill_name
            skill_files = [skill_root / "SKILL.md"]
            combined = "\n".join(path.read_text(encoding="utf-8") for path in skill_files)
            for reference_path in reference_paths:
                self.assertTrue((skill_root / reference_path).exists(), reference_path)
                self.assertIn(reference_path, combined)
            for skill_file in skill_files:
                line_count = len(skill_file.read_text(encoding="utf-8").splitlines())
                self.assertLessEqual(line_count, 75, f"{skill_file.relative_to(ROOT)} is too long")

    def test_peer_skills_resolve_to_sibling_directories(self) -> None:
        self.assertEqual(
            RESEARCH_PARTNER.peer_skill_script("workspace-governor", "workspace_governor.py"),
            SKILLS_ROOT / "workspace-governor" / "scripts" / "workspace_governor.py",
        )
        self.assertEqual(
            WORKSPACE_GOVERNOR_ROOTS.DOC_WIZARD_SCRIPT,
            SKILLS_ROOT / "documentation-wizard" / "scripts" / "documentation_wizard.py",
        )

    def test_skill_validators_pass_in_the_source_tree(self) -> None:
        for module, skill_name in [
            (DOCUMENTATION_WIZARD, "documentation-wizard"),
            (RESEARCH_PARTNER, "research-partner"),
            (WORKSPACE_GOVERNOR, "workspace-governor"),
        ]:
            payload = module.validate_skill(SKILLS_ROOT / skill_name / "scripts")
            failed = [check["name"] for check in payload["checks"] if not check["passed"]]
            self.assertEqual(failed, [], skill_name)

    def test_parse_declared_path_finds_absolute_paths_inside_prose(self) -> None:
        line = (
            "Published artifacts are mirrored to "
            "`/Users/example/Library/CloudStorage/OneDrive-Personal/Research/project-alpha/results`, "
            "while runtime stays local."
        )

        resolved = RESEARCH_PARTNER.parse_declared_path(line)

        self.assertEqual(
            resolved,
            Path("/Users/example/Library/CloudStorage/OneDrive-Personal/Research/project-alpha/results"),
        )

    def test_inventory_repo_blocks_proceed_when_workspace_handoff_has_open_questions(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_root = Path(tmpdir) / "analysis-repo"
            repo_root.mkdir()
            (repo_root / "AGENTS.md").write_text("project_type: research\n", encoding="utf-8")
            (repo_root / "analysis_registry.yaml").write_text("project_type: research\n", encoding="utf-8")
            (repo_root / "scripts").mkdir()
            (repo_root / "scripts" / "analyze.py").write_text("print('ok')\n", encoding="utf-8")

            workspace_review = {
                "summary": RESEARCH_PARTNER.default_workspace_path_review("ok"),
                "status": "ok",
                "payload": {
                    "questions": ["Where should runtime artifacts live?"],
                    "doc_contract": {"passed": False},
                    "rewrite_candidates": [],
                },
            }

            with mock.patch.object(
                RESEARCH_PARTNER,
                "run_workspace_governor_dry_run",
                return_value=workspace_review,
            ):
                report = RESEARCH_PARTNER.inventory_repo(repo_root)

        self.assertNotIn("Proceed to specialist review lanes.", report["recommended_actions"])
        self.assertIn(
            "Review the workspace-governor dry-run questions before running specialist review lanes.",
            report["recommended_actions"],
        )
        finding_titles = {item["title"] for item in report["findings"]}
        self.assertIn("Workspace topology remains unresolved", finding_titles)
        self.assertIn("Public/private doc contract is incomplete", finding_titles)

    def test_publish_fails_before_copy_when_cloud_destination_exists(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            repo_root = tmp / "analysis-repo"
            runtime_root = tmp / "runtime"
            cloud_home = tmp / "cloud-home"
            repo_root.mkdir()
            runtime_root.mkdir()
            cloud_home.mkdir()

            (repo_root / "README.md").write_text("# Analysis Repo\n", encoding="utf-8")
            (repo_root / "AGENTS.md").write_text(
                "\n".join(
                    [
                        "project_type: research",
                        f"runtime_home: {runtime_root}",
                        f"cloud_home: {cloud_home}",
                        "publish_layout: split-data-flat-analysis-v1",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            source_path = runtime_root / "data" / "raw" / "season_datasets" / "slate.csv"
            source_path.parent.mkdir(parents=True)
            source_path.write_text("season,player\n2026,test\n", encoding="utf-8")

            existing_destination = cloud_home / "data" / "raw" / "season_datasets" / "slate.csv"
            existing_destination.parent.mkdir(parents=True)
            existing_destination.write_text("season,player\n2025,existing\n", encoding="utf-8")

            args = argparse.Namespace(
                repo=str(repo_root),
                snapshot_id="snapshot-001",
                output=None,
                approve_doc_review=False,
            )

            with mock.patch.object(
                WORKSPACE_GOVERNOR,
                "doc_policy_report",
                return_value={
                    "report": {},
                    "sanitize_preview": {"changed_files": 0, "rewrites": [], "write": False},
                    "private_infra_findings": [],
                    "requires_rewrite": False,
                },
            ):
                payload = WORKSPACE_GOVERNOR.publish(args)

        self.assertEqual(payload["status"], "failed")
        self.assertIn("would be overwritten", payload["error"])
        checks = payload["publish_destination_checks"]
        self.assertEqual(checks["existing_destination_count"], 1)
        self.assertEqual(checks["duplicate_destination_count"], 0)

    def test_documentation_wizard_iter_files_prunes_non_public_directories(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "docs" / "guide.md").parent.mkdir(parents=True)
            (root / "docs" / "guide.md").write_text("public\n", encoding="utf-8")
            (root / "docs" / "archive" / "old.md").parent.mkdir(parents=True)
            (root / "docs" / "archive" / "old.md").write_text("archived\n", encoding="utf-8")
            (root / "vendor" / "node_modules" / "pkg" / "readme.md").parent.mkdir(parents=True)
            (root / "vendor" / "node_modules" / "pkg" / "readme.md").write_text("ignored\n", encoding="utf-8")
            (root / ".history" / "notes.md").parent.mkdir(parents=True)
            (root / ".history" / "notes.md").write_text("hidden\n", encoding="utf-8")

            files = DOCUMENTATION_WIZARD.iter_files(root, {".md"})

        rel_paths = [path.relative_to(root).as_posix() for path in files]
        self.assertEqual(rel_paths, ["docs/guide.md"])

    def test_install_skills_links_every_skill_into_codex_and_claude_folders(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            home_root = Path(tmpdir) / "home"
            home_root.mkdir(parents=True)
            source_root = self.stage_source_root(home_root)

            payload = INSTALL_SKILLS.install_skills(source_root=source_root, home_root=home_root, run_validate=True)

            self.assertEqual(payload["status"], "ok")
            self.assertTrue(payload["all_validations_passed"])
            expected = sorted(path.parent.name for path in (source_root / "skills").glob("*/SKILL.md"))
            self.assertEqual(payload["skills"], expected)
            for folder in [Path(".agents") / "skills", Path(".claude") / "skills"]:
                for skill_name in expected:
                    link = home_root / folder / skill_name
                    self.assertTrue(link.is_symlink(), link)
                    self.assertEqual(link.resolve(), (source_root / "skills" / skill_name).resolve())

            again = INSTALL_SKILLS.install_skills(source_root=source_root, home_root=home_root, run_validate=False)
            for actions in again["actions"].values():
                self.assertEqual(set(actions.values()), {"already-linked"})

    def test_project_commands_install_selectively_and_remain_discoverable(self) -> None:
        names = {"sitrep", "horizon", "mobilize", "execute", "reconcile", "cleanup"}
        with tempfile.TemporaryDirectory() as tmpdir:
            home = Path(tmpdir)
            source = self.stage_source_root(home)
            target_dirs = [home / ".agents" / "skills", home / ".claude" / "skills"]
            options = dict(source_root=source, home_root=home, skill_names=sorted(names))
            preview = INSTALL_SKILLS.install_skills(**options, dry_run=True)
            self.assertEqual(set(preview["skills"]), names)
            self.assertFalse(any(folder.exists() for folder in target_dirs))

            installed = INSTALL_SKILLS.install_skills(**options)
            self.assertEqual(installed["actions"], preview["actions"])
            for folder in target_dirs:
                self.assertEqual({path.name for path in folder.iterdir()}, names)
                for name in names:
                    root = folder / name
                    self.assertEqual(root.resolve(), (source / "skills" / name).resolve())
                    content = (root / "SKILL.md").read_text(encoding="utf-8")
                    frontmatter = content.split("---", 2)[1]
                    policy = (root / "agents" / "openai.yaml").read_text(encoding="utf-8")
                    with self.subTest(client=folder.parent.name, skill=name, source="SKILL.md"):
                        self.assertNotRegex(frontmatter, r"(?im)^\s*disable-model-invocation:\s*true\b")
                    with self.subTest(client=folder.parent.name, skill=name, source="openai.yaml"):
                        self.assertNotRegex(policy, r"(?im)^\s*allow_implicit_invocation:\s*false\b")
                for name, reference in {
                    "execute": "references/github-tracking.md",
                    "cleanup": "references/eligibility.md",
                    "reconcile": "../cleanup/references/eligibility.md",
                }.items():
                    root = (folder / name).resolve()
                    instructions = (root / "SKILL.md").read_text(encoding="utf-8")
                    linked = re.findall(r"\]\(([^)]+)\)", instructions)
                    self.assertIn(reference, linked)
                    for relative in linked:
                        self.assertTrue((root / relative).is_file(), relative)

    def test_cleanup_distinguishes_a_squashed_checkout_from_its_branch(self) -> None:
        guide = (SKILLS_ROOT / "cleanup/references/eligibility.md").read_text()
        checks = re.findall(r"```sh\n(.*?)\n```", guide, flags=re.DOTALL)
        proof, = [block for block in checks if "landed" in block]
        with tempfile.TemporaryDirectory() as root:
            def git(*args):
                return subprocess.check_output(
                    ["git", "-c", "commit.gpgsign=false", *args], cwd=root, text=True,
                    stderr=subprocess.STDOUT,
                ).strip()

            git("init", "-b", "main")
            git("config", "user.name", "Test")
            git("config", "user.email", "test@example.invalid")
            git("config", "core.hooksPath", os.devnull)

            def commit(value):
                Path(root, "message").write_text(value)
                git("add", "message")
                git("commit", "-m", value)
                return git("rev-parse", "HEAD")

            base = commit("base")
            git("checkout", "-b", "topic")
            first = commit("first")
            head = commit("second")
            git("checkout", "main")
            git("merge", "--squash", "topic")
            landed = commit("second")
            target = commit("later main work")
            self.assertEqual(git("rev-list", "--count", f"{target}..topic"), "2")

            def verified(tip=head, target_tip=target, merged=landed):
                env = dict(os.environ, tip=tip, target=target_tip, pr_head=head, landed=merged)
                return subprocess.run(["sh", "-eu", "-c", proof], cwd=root, env=env).returncode == 0

            self.assertTrue(verified())
            self.assertTrue(verified(first))
            self.assertFalse(verified(target_tip=base))
            self.assertFalse(verified(merged=target))

            cleanup = (SKILLS_ROOT / "cleanup/SKILL.md").read_text()
            transaction, = re.findall(r"```sh\n(.*?)\n```", cleanup, flags=re.DOTALL)

            def archive(expected, kind="cleanup"):
                return subprocess.run(
                    ["sh", "-eu", "-c", transaction], cwd=root,
                    env=dict(os.environ, branch="topic", tip=expected, archive_kind=kind),
                    capture_output=True, text=True,
                ).returncode

            saved = f"refs/archive/cleanup/{head}/topic"
            self.assertNotEqual(archive(first), 0)
            self.assertEqual(git("rev-parse", "topic"), head)
            git("checkout", "topic")
            self.assertNotEqual(archive(head), 0)
            git("checkout", "main")
            self.assertEqual(archive(head), 0)
            self.assertEqual(git("branch", "--list", "topic"), "")
            self.assertEqual(git("rev-parse", saved), head)
            self.assertEqual(git("rev-parse", saved + "^"), first)
            git("branch", "--", "topic", saved)
            self.assertNotEqual(archive(head), 0)  # Existing archive must survive.
            self.assertEqual(git("rev-parse", "topic"), head)
            self.assertEqual(git("rev-parse", saved), head)
            git("checkout", "topic")
            self.assertFalse(verified(commit("unpublished")))
            self.assertFalse(verified(commit("second")))  # Same files, later commit.
            self.assertEqual(git("rev-parse", "main"), target)

            # An idle branch can contain a discarded draft outside its tip history.
            draft = commit("draft")
            Path(root, "message").write_text("final local work")
            git("add", "message")
            git("commit", "--amend", "-m", "final local work")
            head = git("rev-parse", "HEAD")
            git("checkout", "main")
            self.assertNotEqual(archive(head, "unknown"), 0)
            self.assertEqual(git("rev-parse", "topic"), head)
            self.assertNotEqual(archive(draft, "idle"), 0)
            self.assertEqual(archive(head, "idle"), 0)
            idle = f"refs/archive/idle/{head}/topic"
            self.assertEqual(git("rev-parse", idle), head)
            self.assertEqual(git("rev-parse", f"refs/archive/idle-history/{head}/topic/{draft}"), draft)
            git("branch", "--", "topic", idle)
            self.assertEqual(git("rev-parse", "topic"), head)
            self.assertNotEqual(archive(head, "idle"), 0)
            self.assertEqual(git("rev-parse", "topic"), head)
            self.assertEqual(git("rev-parse", "main"), target)


    def test_install_skills_refuses_worktree_source_and_changes_nothing_on_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            home_root = Path(tmpdir) / "home"
            home_root.mkdir(parents=True)
            source_root = self.stage_source_root(home_root)
            worktree_source = home_root / "repo" / ".claude" / "worktrees" / "task"
            shutil.copytree(source_root / "skills", worktree_source / "skills")
            with self.assertRaises(ValueError):
                INSTALL_SKILLS.install_skills(source_root=worktree_source, home_root=home_root, run_validate=False)

            conflict = home_root / ".claude" / "skills" / "research-partner"
            conflict.mkdir(parents=True)
            (conflict / "SKILL.md").write_text("local edit\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                INSTALL_SKILLS.install_skills(source_root=source_root, home_root=home_root, run_validate=False)
            self.assertFalse((home_root / ".agents" / "skills").exists())

    def test_install_skills_refuses_a_linked_worktree_in_any_folder(self) -> None:
        """A checkout such as ~/orca/workspaces/<task> is temporary too; its main checkout still installs."""
        with tempfile.TemporaryDirectory() as tmpdir:
            home_root = Path(tmpdir) / "home"
            home_root.mkdir()
            main = self.stage_source_root(Path(tmpdir))
            linked = Path(tmpdir) / "orca" / "workspaces" / "task"
            identity = ["-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false"]
            for args in (
                ["init", "-q"],
                ["add", "skills"],
                [*identity, "-c", f"core.hooksPath={os.devnull}", "commit", "-qm", "skills"],
                ["worktree", "add", "-q", str(linked), "-b", "task"],
            ):
                subprocess.run(["git", "-C", str(main), *args], check=True, capture_output=True)
            with self.assertRaisesRegex(ValueError, "temporary worktree"):
                INSTALL_SKILLS.install_skills(source_root=linked, home_root=home_root, run_validate=False)
            self.assertEqual(list(home_root.iterdir()), [])
            INSTALL_SKILLS.install_skills(source_root=main, home_root=home_root, run_validate=False)
            self.assertEqual(
                (home_root / ".claude" / "skills" / "cleanup").resolve(), (main / "skills" / "cleanup").resolve()
            )

    def test_install_skills_removes_links_to_deleted_repo_skills_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            home_root = Path(tmpdir) / "home"
            home_root.mkdir(parents=True)
            source_root = self.stage_source_root(home_root)
            claude_dir = home_root / ".claude" / "skills"
            claude_dir.mkdir(parents=True)
            (claude_dir / "deleted-skill").symlink_to(source_root / "skills" / "deleted-skill", target_is_directory=True)
            other = home_root / "elsewhere" / "other-skill"
            other.mkdir(parents=True)
            (claude_dir / "other-skill").symlink_to(other, target_is_directory=True)

            preview = INSTALL_SKILLS.install_skills(source_root=source_root, home_root=home_root, run_validate=False, dry_run=True)
            self.assertEqual(preview["actions"][str(claude_dir.resolve())]["deleted-skill"], "removed-stale-link")
            self.assertTrue((claude_dir / "deleted-skill").is_symlink())

            INSTALL_SKILLS.install_skills(source_root=source_root, home_root=home_root, run_validate=False)
            self.assertFalse((claude_dir / "deleted-skill").is_symlink())
            self.assertTrue((claude_dir / "other-skill").is_symlink())

    def test_install_skills_repoints_old_claude_link_that_chains_through_shared_folder(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            home_root = Path(tmpdir) / "home"
            home_root.mkdir(parents=True)
            source_root = self.stage_source_root(home_root)
            shared = home_root / ".agents" / "skills" / "handoff"
            shutil.copytree(source_root / "skills" / "handoff", shared)
            claude = home_root / ".claude" / "skills"
            claude.mkdir(parents=True)
            (claude / "handoff").symlink_to(shared.resolve(), target_is_directory=True)

            payload = INSTALL_SKILLS.install_skills(
                source_root=source_root, home_root=home_root, skill_names=["handoff"], run_validate=False
            )

            self.assertEqual(payload["actions"][str(home_root.resolve() / ".claude" / "skills")]["handoff"], "relinked-from-chain")
            self.assertEqual(os.readlink(claude / "handoff"), str((source_root / "skills" / "handoff").resolve()))

    def test_install_skills_replaces_identical_copy_but_refuses_edited_copy(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            home_root = Path(tmpdir) / "home"
            home_root.mkdir(parents=True)
            source_root = self.stage_source_root(home_root)
            installed = home_root / ".agents" / "skills" / "handoff"
            shutil.copytree(source_root / "skills" / "handoff", installed)

            payload = INSTALL_SKILLS.install_skills(
                source_root=source_root, home_root=home_root, skill_names=["handoff"], run_validate=False
            )
            self.assertEqual(
                payload["actions"][str(home_root.resolve() / ".agents" / "skills")]["handoff"],
                "replaced-identical-copy",
            )
            self.assertTrue(installed.is_symlink())

            installed.unlink()
            shutil.copytree(source_root / "skills" / "handoff", installed)
            (installed / "SKILL.md").write_text("local edit\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                INSTALL_SKILLS.install_skills(
                    source_root=source_root, home_root=home_root, skill_names=["handoff"], run_validate=False
                )
            self.assertEqual((installed / "SKILL.md").read_text(encoding="utf-8"), "local edit\n")

    def test_documentation_wizard_report_smoke_on_generic_fixture(self) -> None:
        report = DOCUMENTATION_WIZARD.build_report(FIXTURES_ROOT / "generic_python_repo")

        self.assertEqual(report["scope"], "documentation-drift-audit")
        self.assertIsInstance(report["findings"], list)
        finding_kinds = {item["kind"] for item in report["findings"]}
        self.assertNotIn("stale-cli-flag", finding_kinds)
        self.assertNotIn("stale-config-key", finding_kinds)

    def test_documentation_wizard_reports_stale_cli_flag_with_source_refs(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_root = Path(tmpdir) / "cli-doc-drift"
            (repo_root / "scripts").mkdir(parents=True)
            (repo_root / "docs").mkdir()
            (repo_root / "README.md").write_text(
                "# CLI\n\nRun `python scripts/tool.py --old-flag`.\n",
                encoding="utf-8",
            )
            (repo_root / "scripts" / "tool.py").write_text(
                "\n".join(
                    [
                        "import argparse",
                        "parser = argparse.ArgumentParser()",
                        "parser.add_argument('--new-flag', action='store_true')",
                        "if __name__ == '__main__':",
                        "    parser.parse_args()",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            report = DOCUMENTATION_WIZARD.build_report(repo_root)

        stale_flags = [item for item in report["findings"] if item.get("kind") == "stale-cli-flag"]
        self.assertEqual(len(stale_flags), 1)
        self.assertEqual(stale_flags[0]["doc_ref"], "README.md:3")
        self.assertEqual(stale_flags[0]["source_ref"], "scripts/tool.py:3")
        self.assertIn("--old-flag", stale_flags[0]["message"])
        self.assertIn("--new-flag", stale_flags[0]["patch_direction"])

    def test_documentation_wizard_sanitize_public_docs_preserves_agents_path_truth(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_root = Path(tmpdir) / "sanitize-fixture"
            repo_root.mkdir()
            public_path = repo_root / "README.md"
            agents_path = repo_root / "AGENTS.md"
            public_path.write_text(
                "Artifacts live at /Users/example/Library/CloudStorage/OneDrive-Personal/Research/project/output/result.csv\n"
                "Artifacts live at /Users/example/Library/CloudStorage/OneDrive-Personal/Project Vault/Research/project/results/result.csv\n"
                "Source lives at /Users/example/Workspaces/project/source\n",
                encoding="utf-8",
            )
            agents_path.write_text(
                "runtime_home: /Users/example/ProjectsRuntime/project\n",
                encoding="utf-8",
            )

            preview = DOCUMENTATION_WIZARD.sanitize_public_docs(repo_root, write=True)
            public_text = public_path.read_text(encoding="utf-8")
            agents_text = agents_path.read_text(encoding="utf-8")

        self.assertGreaterEqual(preview["changed_files"], 1)
        self.assertIn("output/result.csv", public_text)
        self.assertIn("results/result.csv", public_text)
        self.assertNotIn("/Users/example/Library/CloudStorage/OneDrive-Personal", public_text)
        self.assertNotIn("/Users/example/Workspaces", public_text)
        self.assertIn("/Users/example/ProjectsRuntime/project", agents_text)

    def test_workspace_governor_assess_smoke_on_research_fixture(self) -> None:
        repo_root = FIXTURES_ROOT / "research_repo"
        payload = WORKSPACE_GOVERNOR.assess(
            argparse.Namespace(
                repo=str(repo_root),
                classify=[],
                kind=None,
                roots=[str(FIXTURES_ROOT)],
                snapshot_id="smoke-001",
                output=None,
            )
        )

        self.assertEqual(payload["command"], "assess")
        self.assertEqual(payload["status"], "ok")
        self.assertIn("summary", payload)
        self.assertIn("assessment_outcome", payload["summary"])

    def test_research_partner_inventory_smoke_on_minimal_fixture(self) -> None:
        report = RESEARCH_PARTNER.inventory_repo(FIXTURES_ROOT / "minimal_repo")

        self.assertEqual(report["scope"], "analysis-review-preflight")
        self.assertIsInstance(report["findings"], list)
        self.assertIsInstance(report["recommended_actions"], list)
        self.assertIn("stats", report["lanes"])





    def test_research_partner_keeps_generic_repo_topology_low_confidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_root = Path(tmpdir) / "generic_python_repo"
            shutil.copytree(FIXTURES_ROOT / "generic_python_repo", repo_root)
            report = RESEARCH_PARTNER.inventory_repo(repo_root)

        workspace_review = report["artifact_map"]["workspace_path_review"]
        self.assertEqual(workspace_review["status"], "not-needed")
        self.assertEqual(workspace_review["source"], "generic-repo heuristic")
        self.assertEqual(workspace_review["topology_mode"], "generic-repo")
        self.assertEqual(workspace_review["topology_confidence"], "low")
        self.assertIsNone(workspace_review["proposed_code_root"])
        self.assertEqual(report["recommended_actions"], ["Proceed to specialist review lanes."])

    def test_workspace_governor_accepts_general_project_type_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_root = Path(tmpdir) / "general-repo"
            repo_root.mkdir()
            (repo_root / "README.md").write_text("# General Repo\n", encoding="utf-8")
            (repo_root / "AGENTS.md").write_text("project_type: general\n", encoding="utf-8")
            (repo_root / "pyproject.toml").write_text("[project]\nname='general-repo'\n", encoding="utf-8")

            profile = WORKSPACE_GOVERNOR.infer_project_profile(repo_root, repo_root.name)
            dry_run = WORKSPACE_GOVERNOR.build_dry_run_plan(repo_root, profile)

        self.assertEqual(profile["profile_guess"], "general")
        self.assertTrue(profile["general_mode"])
        self.assertIsNone(dry_run["proposed_destination"])
        self.assertFalse(dry_run["doc_contract"]["required"])
        self.assertEqual(dry_run["doc_contract"]["message"], "Dual-doc contract is advisory for general software repos.")

    def test_workspace_governor_publish_candidate_split_layout_maps_manifest_with_year(self) -> None:
        candidate = WORKSPACE_GOVERNOR.map_publish_candidate(
            "data/raw/source_manifest.json",
            "split-data-flat-analysis-v1",
            2026,
        )

        self.assertEqual(
            candidate,
            {
                "destination_scope": "cloud_home",
                "destination_relative_path": "data/raw/manifests/source_manifest_2026.json",
            },
        )

    def test_workspace_governor_general_repo_assessment_has_no_move_plan(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_root = Path(tmpdir) / "general-tool"
            repo_root.mkdir()
            (repo_root / "README.md").write_text("# General Tool\n", encoding="utf-8")
            (repo_root / "pyproject.toml").write_text("[project]\nname = 'general-tool'\n", encoding="utf-8")

            payload = WORKSPACE_GOVERNOR.assess(
                argparse.Namespace(
                    repo=str(repo_root),
                    classify=[],
                    kind=None,
                    roots=[str(repo_root.parent)],
                    snapshot_id="golden-001",
                    output=None,
                )
            )

        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["dry_run"]["profile_guess"], "general")
        self.assertEqual(payload["audit"]["plan"], [])

    def test_documentation_wizard_extracts_click_and_typer_flags(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_root = Path(tmpdir)
            (repo_root / "README.md").write_text("# CLI Fixture\n", encoding="utf-8")
            (repo_root / "scripts").mkdir()
            (repo_root / "scripts" / "click_cli.py").write_text(
                "\n".join(
                    [
                        "import click",
                        "",
                        "@click.command()",
                        "@click.option('--alpha', is_flag=True)",
                        "def main(alpha: bool) -> None:",
                        "    pass",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            (repo_root / "scripts" / "typer_cli.py").write_text(
                "\n".join(
                    [
                        "import typer",
                        "",
                        "def main(beta: bool = typer.Option(False, '--beta')) -> None:",
                        "    pass",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            interfaces = DOCUMENTATION_WIZARD.extract_interfaces(repo_root)

        flags = {item["flag"] for item in interfaces["cli_flags"]}
        self.assertIn("--alpha", flags)
        self.assertIn("--beta", flags)

    def test_linked_documentation_wizard_executes_on_generic_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            home_root = Path(tmpdir) / "home"
            home_root.mkdir(parents=True)
            payload = self.install_skills_for_test(home_root)
            self.assertEqual(payload["status"], "ok")

            report = self.run_installed_skill(
                home_root,
                "documentation-wizard",
                "report",
                "--repo",
                str(FIXTURES_ROOT / "generic_python_repo"),
            )

        self.assertEqual(report["scope"], "documentation-drift-audit")
        self.assertNotIn("findings", report)
        self.assertNotIn("stale-cli-flag", report["counts_by_kind"])
        self.assertNotIn("stale-config-key", report["counts_by_kind"])

    def test_linked_research_partner_executes_on_minimal_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            home_root = Path(tmpdir) / "home"
            home_root.mkdir(parents=True)
            payload = self.install_skills_for_test(home_root)
            self.assertEqual(payload["status"], "ok")

            report = self.run_installed_skill(
                home_root,
                "research-partner",
                "inventory",
                "--repo",
                str(FIXTURES_ROOT / "minimal_repo"),
            )

        self.assertEqual(report["scope"], "analysis-review-preflight")
        self.assertIn("stats", report["lanes"])
        self.assertIsInstance(report["recommended_actions"], list)


    def test_linked_workspace_governor_executes_on_research_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            home_root = Path(tmpdir) / "home"
            home_root.mkdir(parents=True)
            payload = self.install_skills_for_test(home_root)
            self.assertEqual(payload["status"], "ok")

            report = self.run_installed_skill(
                home_root,
                "workspace-governor",
                "assess",
                "--repo",
                str(FIXTURES_ROOT / "research_repo"),
                "--roots",
                str(FIXTURES_ROOT),
                "--snapshot-id",
                "installed-smoke-001",
            )

        self.assertEqual(report["command"], "assess")
        self.assertEqual(report["status"], "ok")
        self.assertIn("summary", report)


SCRIPT_SKILLS = ["documentation-wizard", "research-partner", "workspace-governor"]
DECISION_WORDS = {"if", "elif", "for", "while", "except", "and", "or"}
MAX_FILE_COMPLEXITY = 18


def file_complexity(source: str) -> int:
    """Count decision keywords in code. Comments and strings do not count."""
    tokens = tokenize.generate_tokens(io.StringIO(source).readline)
    return 1 + sum(token.type == tokenize.NAME and token.string in DECISION_WORDS for token in tokens)


class ScriptQualityTests(unittest.TestCase):
    def test_complexity_counts_whole_decision_words(self) -> None:
        self.assertEqual(file_complexity("# this and that\nif a and b:\n    notify('x or y', order)\n"), 3)

    def test_skill_scripts_have_no_long_lines_and_bounded_complexity(self) -> None:
        for skill_name in SCRIPT_SKILLS:
            for path in sorted((SKILLS_ROOT / skill_name / "scripts").rglob("*.py")):
                text = path.read_text(encoding="utf-8")
                long_lines = [n for n, line in enumerate(text.splitlines(), 1) if len(line) > 120]
                self.assertEqual(long_lines, [], f"{path.relative_to(ROOT)} has lines over 120 characters")
                self.assertLess(
                    file_complexity(text), MAX_FILE_COMPLEXITY, f"{path.relative_to(ROOT)} is too complex"
                )

    def test_coverage_generation_writes_only_to_project_runtime(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            # Flat layout: the project folder is the repo and runtime/ sits at its root.
            source_root = Path(tmpdir) / "workspace"
            runtime_root = source_root / "runtime"
            source_root.mkdir(parents=True)
            shutil.copy2(ROOT / ".coveragerc", source_root / ".coveragerc")
            shutil.copytree(
                ROOT / "skills",
                source_root / "skills",
                ignore=shutil.ignore_patterns("coverage.xml", "__pycache__"),
            )
            shutil.copytree(ROOT / "tests", source_root / "tests")
            (source_root / "scripts").mkdir()
            for name in ["generate_skill_coverage.py", "runtime_paths.py"]:
                shutil.copy2(ROOT / "scripts" / name, source_root / "scripts" / name)
            script = source_root / "scripts" / "generate_skill_coverage.py"

            unsafe = subprocess.run(
                [sys.executable, str(script), "--runtime-root", str(source_root / "generated")],
                cwd=source_root,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(unsafe.returncode, 0)
            self.assertIn("must not be inside the repo except its runtime/ folder", unsafe.stderr)

            completed = subprocess.run(
                [sys.executable, str(script)], cwd=source_root, capture_output=True, text=True, check=False
            )

            self.assertEqual(completed.returncode, 0, completed.stderr)
            for skill_name in SCRIPT_SKILLS:
                self.assertTrue(runtime_root.joinpath("skill-coverage", skill_name, "coverage.xml").exists())
                self.assertFalse(source_root.joinpath("skills", skill_name, "coverage.xml").exists())
            self.assertFalse((source_root / ".coverage").exists())


class SkillConventionTests(unittest.TestCase):
    def test_handoff_prints_only_and_writes_no_file(self) -> None:
        text = (SKILLS_ROOT / "handoff" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Write no file", text)
        self.assertNotIn("docs/handoff", text)
        self.assertNotIn("source/", text)

    def test_workbook_sheet_list_has_one_home(self) -> None:
        sheets = ["Specification_Coding", "Denominators_Flow", "Warnings_Limitations", "Artifacts_Provenance", "Record_Issues"]
        workbook = (SKILLS_ROOT / "diagnostics-workbook" / "SKILL.md").read_text(encoding="utf-8")
        for sheet in sheets:
            self.assertIn(sheet, workbook)
        for path in SKILLS_ROOT.glob("*/**/*.md"):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("Assumptions_Diagnostics", text, path)
            if path.parent.name != "diagnostics-workbook":
                self.assertNotIn("Specification_Coding", text, f"{path} restates the workbook sheet list")

    def test_trigger_table_covers_every_skill_and_names_real_ones(self) -> None:
        rows = (ROOT / "tests" / "skill_triggers.tsv").read_text(encoding="utf-8").splitlines()[1:]
        expected = {line.split("\t")[1] for line in rows if line.strip()}
        skills = {path.parent.name for path in SKILLS_ROOT.glob("*/SKILL.md")}
        self.assertEqual(expected - {"none"} - skills, set(), "table names a skill that does not exist")
        self.assertEqual(skills - expected, set(), "every skill needs at least one trigger prompt")
        self.assertIn("none", expected)
