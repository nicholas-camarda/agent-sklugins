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
INSTALL_SKILLS = load_module(
    "install_skills_script",
    "scripts/install_skills.py",
)
from rp_core.inventory_declared import parse_declared_path

FIXTURES_ROOT = ROOT / "tests" / "fixtures"


class SkillRegressionTests(unittest.TestCase):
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

    def test_skill_validators_pass_in_the_source_tree(self) -> None:
        for module, skill_name in [
            (RESEARCH_PARTNER, "research-partner"),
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

        resolved = parse_declared_path(line)

        self.assertEqual(
            resolved,
            Path("/Users/example/Library/CloudStorage/OneDrive-Personal/Research/project-alpha/results"),
        )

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
        names = {
            "advisor", "director", "release", "sitrep", "horizon", "mobilize", "execute", "reconcile", "cleanup", "testing",
        }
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
                # Both clients must find one shared procedure through every round entry point.
                procedure = (folder / "reconcile/references/consolidation.md").resolve()
                for name in ("director", "mobilize", "reconcile", "execute"):
                    root = (folder / name).resolve()
                    guide = (root / "SKILL.md").read_text(encoding="utf-8")
                    targets = {(root / link).resolve() for link in re.findall(r"\]\(([^)]+)\)", guide)}
                    self.assertIn(procedure, targets, name)
                self.assertTrue(procedure.is_file())
                for name, reference in {
                    "director": "references/study.md",
                    "release": "references/software.md",
                    "execute": "references/github-tracking.md",
                    "cleanup": "references/eligibility.md",
                    "reconcile": "references/consolidation.md",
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

            cleanup = (SKILLS_ROOT / "cleanup/references/archive.md").read_text()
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
            # Git's background upkeep after a commit can still be writing when the temporary folder is removed.
            identity += ["-c", "maintenance.auto=false"]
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

    def test_research_partner_inventory_smoke_on_minimal_fixture(self) -> None:
        report = RESEARCH_PARTNER.inventory_repo(FIXTURES_ROOT / "minimal_repo")

        self.assertEqual(report["scope"], "analysis-review-preflight")
        self.assertIsInstance(report["findings"], list)
        self.assertIsInstance(report["recommended_actions"], list)
        self.assertIn("stats", report["lanes"])


    def test_research_partner_inventory_proceeds_on_a_repo_without_declared_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_root = Path(tmpdir) / "generic_python_repo"
            shutil.copytree(FIXTURES_ROOT / "generic_python_repo", repo_root)
            report = RESEARCH_PARTNER.inventory_repo(repo_root)

        self.assertEqual(report["findings"], [])
        self.assertEqual(report["recommended_actions"], ["Proceed to specialist review lanes."])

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


SCRIPT_SKILLS = ["research-partner"]  # small-module limits apply here
COVERAGE_SKILLS = ["readme", "research-partner"]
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
            for skill_name in COVERAGE_SKILLS:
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

    def test_every_relative_link_in_a_skill_leads_to_a_file(self) -> None:
        checked = 0
        for path in SKILLS_ROOT.glob("**/*.md"):
            prose = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
            for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", prose):
                if re.match(r"[a-z]+:", target):
                    continue
                checked += 1
                self.assertTrue((path.parent / target).exists(), f"{path.relative_to(ROOT)} links to {target}")
        self.assertGreater(checked, 30)

    def test_skill_map_shows_every_skill_and_no_removed_one(self) -> None:
        text = (ROOT / "docs" / "skill-map.md").read_text(encoding="utf-8")
        maps = "\n".join(re.findall(r"```mermaid\n(.*?)```", text, re.S))
        skills = {path.parent.name for path in SKILLS_ROOT.glob("*/SKILL.md")}
        labelled = set(re.findall(r'\["?([a-z-]+)(?:<br/>|"?\])', maps))
        self.assertEqual(labelled - skills, set(), "the map names a skill that does not exist")
        self.assertEqual({name for name in skills if not re.search(rf"(?<![\w-]){name}(?![\w-])", maps)}, set(), "the map leaves out a skill")

    def test_skills_stay_short_enough_to_load(self) -> None:
        """Every word is read each time the skill is used. Move rarely needed text to references before raising a limit."""
        longer = {"advisor": 2650}
        for path in SKILLS_ROOT.glob("*/SKILL.md"):
            words, limit = len(path.read_text(encoding="utf-8").split()), longer.get(path.parent.name, 1500)
            self.assertLessEqual(words, limit, f"{path.parent.name} has {words} words")

    def test_trigger_table_covers_every_skill_and_names_real_ones(self) -> None:
        rows = (ROOT / "tests" / "skill_triggers.tsv").read_text(encoding="utf-8").splitlines()[1:]
        expected = {line.split("\t")[1] for line in rows if line.strip()}
        skills = {path.parent.name for path in SKILLS_ROOT.glob("*/SKILL.md")}
        self.assertEqual(expected - {"none"} - skills, set(), "table names a skill that does not exist")
        self.assertEqual(skills - expected, set(), "every skill needs at least one trigger prompt")
        self.assertIn("none", expected)
