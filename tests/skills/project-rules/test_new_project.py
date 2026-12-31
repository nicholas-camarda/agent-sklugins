"""Setting up a project folder. Every path is in a temporary home, with a made-up project and shared commit check."""
import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[3] / "skills/project-rules/scripts/new_project.py"
sys.path.insert(0, str(SCRIPT.parent))
import new_project

RESEARCH = ["archive", "documents", "outputs", "posters", "presentations", "raw", "references"]


class NewProject(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name).resolve()
        self.vault = self.home / "Library/CloudStorage/OneDrive-Made Up/Project Vault"
        for category in ("Research", "Personal Projects"):
            (self.vault / category).mkdir(parents=True)
        self.project = self.home / "Workspaces/orchard"
        self.project.parent.mkdir()
        self.guard = self.home / ".config/git/hooks/workspace-guard"
        self.guard.parent.mkdir(parents=True)
        self.guard.write_text("#!/bin/sh\ngit diff --cached --name-only | grep -q '^secret' && exit 1\nexit 0\n")
        self.guard.chmod(0o755)
        (self.home / ".gitconfig").write_text("[user]\n name = Tester\n email = tester\n[init]\n defaultBranch = trunk\n")
        (self.guard.parents[1] / "ignore").write_text("/runtime/\n/archive/\n/manifest.yaml\nAGENTS.md\nCLAUDE.md\n")
        clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k != "XDG_CONFIG_HOME"}
        patch = mock.patch.dict(os.environ, {**clean, "HOME": str(self.home), "GIT_CONFIG_NOSYSTEM": "1"}, clear=True)
        patch.start()
        self.addCleanup(patch.stop)

    def run_it(self, *options, slug="orchard"):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = new_project.main([slug, *options])
        return code, out.getvalue()

    def git(self, *arguments, folder=None):
        return subprocess.run(["git", "-C", str(folder or self.project), *arguments], capture_output=True, text=True)

    def everything(self):
        """Every path with its content and link target, so any change at all shows."""
        return {str(p.relative_to(self.home)): os.readlink(p) if p.is_symlink() else p.read_bytes() if p.is_file() else None
                for p in self.home.rglob("*")}

    def stops(self, message, *options, slug="orchard"):
        before = self.everything()
        code, out = self.run_it(*options, "--apply", slug=slug)
        self.assertEqual(code, 2, out)
        self.assertIn(message, out)
        self.assertEqual(self.everything(), before)

    def test_a_preview_changes_nothing(self):
        before = self.everything()
        code, out = self.run_it("--category", "Research", "--vault-folders")
        self.assertEqual((code, self.everything()), (0, before))
        self.assertIn("Nothing was changed", out)

    def test_a_research_project_gets_the_whole_layout(self):
        code, out = self.run_it("--category", "Research", "--vault-folders", "--apply")
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(os.listdir(self.vault / "Research/orchard")), RESEARCH)
        self.assertEqual(sorted(os.listdir(self.project)),
                         [".git", ".gitignore", "AGENTS.md", "CLAUDE.md", "archive", "manifest.yaml", "runtime"])
        self.assertEqual(self.git("ls-files").stdout, ".gitignore\n")
        self.assertEqual(self.git("symbolic-ref", "--short", "HEAD").stdout, "trunk\n")
        (self.project / "runtime/result.txt").write_text("x")
        self.assertEqual(self.git("status", "--porcelain").stdout, "")
        self.assertEqual((self.project / "CLAUDE.md").read_text(), "@AGENTS.md\n")
        for name in ("manifest.yaml", "AGENTS.md"):
            self.assertIn(str(self.vault / "Research/orchard"), (self.project / name).read_text())

    def test_the_shared_check_blocks_a_bad_commit(self):
        self.run_it("--local-only", "--apply")
        for name, blocked in (("secret.txt", True), ("plain.txt", False)):
            with self.subTest(name):
                (self.project / name).write_text("x")
                self.git("add", name)
                self.assertEqual(self.git("commit", "-m", "Try").returncode != 0, blocked)
                self.git("rm", "-q", "--cached", name)

    def test_vault_folders_are_made_only_on_request(self):
        code, _ = self.run_it("--category", "Personal Projects", "--apply")
        self.assertEqual((code, os.listdir(self.vault / "Personal Projects")), (0, []))
        self.assertIn("status: target_recorded_no_cloud_publish", (self.project / "manifest.yaml").read_text())
        code, out = self.run_it("--category", "Personal Projects", "--vault-folders", "--apply")
        self.assertEqual(code, 1)
        self.assertIn("Change its status to folders_created", out)
        folder = self.vault / "Personal Projects/orchard"
        self.assertEqual(sorted(str(p.relative_to(folder)) for p in folder.rglob("*")), ["data", "data/raw", "outputs"])

    def test_a_local_project_needs_no_vault(self):
        os.rename(self.vault, self.home / "gone")
        self.stops("Found 0 Project Vault", "--category", "Research")
        self.assertEqual(self.run_it("--local-only", "--apply")[0], 0)
        self.assertIn("status: local_only", (self.project / "manifest.yaml").read_text())
        self.assertNotIn("root:", (self.project / "manifest.yaml").read_text().split("project_vault")[1])

    def test_a_second_run_changes_nothing(self):
        options = ("--category", "Research", "--vault-folders", "--apply")
        self.run_it(*options)
        before = self.everything()
        code, out = self.run_it(*options)
        self.assertEqual((code, self.everything()), (0, before), out)
        self.assertNotIn("Created", out)

    def test_an_interrupted_setup_finishes_on_the_next_run(self):
        options = dict(category="Research", vault_folders=True)
        total = len(new_project.Project("orchard", **options).steps)
        for stop_after in range(total):
            slug = f"orchard-{stop_after}"
            with self.subTest(stop_after):
                project = new_project.Project(slug, **options)
                self.assertEqual(len(project.steps), total)
                for _, action in project.steps[:stop_after]:
                    action()
                again = new_project.Project(slug, **options)
                self.assertEqual(again.attention, [])
                self.assertEqual(len(again.steps), total - stop_after)
                again.apply()
                done = new_project.Project(slug, **options)
                self.assertEqual((done.steps, done.attention), ([], []))
                self.assertIn("status: folders_created", (project.folder / "manifest.yaml").read_text())

    def test_a_failure_says_what_was_made(self):
        (self.home / ".gitconfig").write_text("[user]\n useConfigOnly = true\n")
        code, out = self.run_it("--local-only", "--apply")
        self.assertEqual(code, 2)
        self.assertIn("Could not create first commit", out)
        self.assertIn("Git repository", out.split("Created before that:")[1])

    def test_existing_files_are_never_changed(self):
        self.project.mkdir()
        own = {"AGENTS.md": "mine\n", "CLAUDE.md": "", "manifest.yaml": "a: 1\n", ".gitignore": "*.tmp\n", "notes.csv": "1,2\n"}
        for name, text in own.items():
            (self.project / name).write_text(text)
        code, out = self.run_it("--local-only", "--apply")
        self.assertEqual(code, 1)
        self.assertEqual({name: (self.project / name).read_text() for name in own}, own)
        self.assertIn("does not cover: runtime/, archive/, manifest.yaml, AGENTS.md, CLAUDE.md, .claude/worktrees/", out)
        self.assertEqual(self.git("ls-files").stdout, ".gitignore\n")

    def test_ignore_lines_are_judged_by_their_effect(self):
        self.project.mkdir()
        for text, missing in (("runtime\narchive/*\n*.yaml\n*.md\n.claude/\n", None), (new_project.IGNORE + "!/manifest.yaml\n",
                              "does not cover: manifest.yaml"), ("# runtime/\n" + new_project.IGNORE.replace("/runtime/", ""),
                              "does not cover: runtime/")):
            with self.subTest(text):
                (self.project / ".gitignore").write_text(text)
                out = self.run_it("--local-only")[1]
                self.assertEqual("does not cover" in out, bool(missing))
                self.assertIn(missing or "", out)

    def test_a_project_with_history_gets_no_new_commit(self):
        self.project.mkdir()
        self.git("init", "-q")
        (self.project / "AGENTS.md").write_text("mine")
        self.git("add", "-f", "AGENTS.md")
        self.git("commit", "-qm", "Mine")
        head = self.git("rev-parse", "HEAD").stdout
        code, out = self.run_it("--local-only", "--apply")
        self.assertEqual((code, self.git("rev-parse", "HEAD").stdout), (1, head))
        self.assertFalse((self.project / ".gitignore").exists())
        self.assertIn(".gitignore is missing", out)
        self.assertIn("already tracks files that usually stay local, such as AGENTS.md", out)

    def test_staged_work_stays_out_of_the_first_commit(self):
        self.project.mkdir()
        self.git("init", "-q")
        (self.project / "draft.txt").write_text("x")
        self.git("add", "draft.txt")
        self.assertEqual(self.run_it("--local-only", "--apply")[0], 0)
        self.assertEqual(self.git("show", "--name-only", "--format=").stdout, ".gitignore\n")
        self.assertEqual(self.git("status", "--porcelain").stdout, "A  draft.txt\n")

    def test_another_commit_check_is_left_alone(self):
        self.run_it("--local-only", "--apply")
        hook = self.project / ".git/hooks/pre-commit"
        self.assertEqual(hook.resolve(), self.guard)
        for make in (lambda: hook.write_text("#!/bin/sh\n"), lambda: hook.symlink_to(self.home / "nowhere")):
            hook.unlink()
            make()
            before = self.everything()
            code, out = self.run_it("--local-only", "--apply")
            self.assertEqual((code, self.everything()), (1, before))
            self.assertIn("different check", out)

    def test_a_custom_checks_folder_is_reported(self):
        self.git("config", "--global", "core.hooksPath", str(self.home / "elsewhere"), folder=self.home)
        code, out = self.run_it("--local-only", "--apply")
        self.assertEqual(code, 1)
        self.assertIn("elsewhere", out)
        self.assertFalse(os.path.lexists(self.project / ".git/hooks/pre-commit"))

    def test_a_vault_folder_with_its_own_arrangement_is_left_alone(self):
        folder = self.vault / "Research/orchard"
        (folder / "Original Files").mkdir(parents=True)
        (folder / "outputs").mkdir()
        (folder / "Jane Example scan.txt").write_text("made up")
        code, out = self.run_it("--category", "Research", "--vault-folders", "--apply")
        self.assertEqual((code, sorted(os.listdir(folder))), (1, ["Jane Example scan.txt", "Original Files", "outputs"]))
        self.assertNotIn("Jane", out)
        self.assertIn("It holds: Original Files, outputs", out)
        manifest = (self.project / "manifest.yaml").read_text()
        self.assertIn("outputs: outputs", manifest)
        self.assertNotIn("raw_data", manifest)
        self.assertNotIn("Raw data", (self.project / "AGENTS.md").read_text())

    def test_folders_already_in_the_vault_are_recorded_and_kept(self):
        raw = self.vault / "Research/orchard/raw"
        raw.mkdir(parents=True)
        (raw / "trees.csv").write_text("1")
        self.assertEqual(self.run_it("--category", "Research", "--apply")[0], 0)
        self.assertIn("status: existing_folder_in_use", (self.project / "manifest.yaml").read_text())
        self.assertEqual(os.listdir(raw.parent), ["raw"])
        self.assertEqual(self.run_it("--category", "Research", "--vault-folders", "--apply")[0], 0)
        self.assertEqual((sorted(os.listdir(raw.parent)), (raw / "trees.csv").read_text()), (RESEARCH, "1"))

    def test_the_wrong_category_is_noticed(self):
        self.run_it("--category", "Research", "--vault-folders", "--apply")
        code, out = self.run_it("--category", "Personal Projects")
        self.assertEqual(code, 1)
        self.assertIn("also has this project under “Research”", out)
        self.assertIn("manifest.yaml does not name", out)
        (self.project / "AGENTS.md").unlink()
        self.stops("also has this project under “Research”", "--category", "Personal Projects", "--vault-folders")
        self.stops("names a Project Vault folder", "--local-only")
        (self.project / "manifest.yaml").unlink()
        self.stops("also has this project under “Research”", "--category", "Personal Projects", "--vault-folders")

    def test_a_manifest_that_names_another_place_stops_changes(self):
        self.run_it("--category", "Research", "--apply")
        (self.project / "AGENTS.md").unlink()
        self.stops("manifest.yaml does not name", "--category", "Personal Projects", "--vault-folders")
        self.stops("names a Project Vault folder", "--local-only")
        self.assertEqual(self.run_it("--category", "Research", "--apply")[0], 0)

    def test_the_manifest_settles_which_of_two_categories_is_right(self):
        self.run_it("--category", "Research", "--vault-folders", "--apply")
        (self.vault / "Personal Projects/orchard").mkdir()
        (self.project / "CLAUDE.md").unlink()
        code, out = self.run_it("--category", "Research", "--apply")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.project / "CLAUDE.md").is_file())
        self.stops("does not name", "--category", "Personal Projects")

    def test_a_longer_name_in_the_manifest_is_another_place(self):
        self.project.mkdir()
        place = self.vault / "Research/orchard"
        for ending, named in (("", True), ("/raw", True), ('"', True), ("-old", False), ("2", False), (".old", False)):
            with self.subTest(ending):
                (self.project / "manifest.yaml").write_text(f"project_vault:\n  root: {place}{ending}\n")
                self.assertEqual("does not name" not in self.run_it("--category", "Research")[1], named)

    def test_only_a_real_path_contradicts_local_only(self):
        self.project.mkdir()
        for value, stops in (("root: /v/orchard", True), ("target: '~/v/orchard'", True), ('root: "/v/orchard"', True),
                             ("target: null", False), ("target: ~", False), ("target:", False), ("status: none", False)):
            with self.subTest(value):
                (self.project / "manifest.yaml").write_text(f"project_vault:\n  category: A B\n  {value}\nnotes:\n  root: /x\n")
                self.assertEqual("not local only" in self.run_it("--local-only")[1], stops)

    def test_loose_files_in_the_vault_count_as_in_use(self):
        folder = self.vault / "Research/orchard"
        folder.mkdir()
        (folder / ".DS_Store").write_text("x")
        self.run_it("--category", "Research", "--apply")
        self.assertIn("status: target_recorded_no_cloud_publish", (self.project / "manifest.yaml").read_text())
        (self.project / "manifest.yaml").unlink()
        (folder / "Jane Example.csv").write_text("made up")
        code, out = self.run_it("--category", "Research", "--apply")
        self.assertIn("status: existing_folder_in_use", (self.project / "manifest.yaml").read_text())
        self.assertNotIn("Jane", out)

    def test_a_relative_shared_check_still_works(self):
        before = os.getcwd()
        self.addCleanup(os.chdir, before)
        os.chdir(self.guard.parent)
        self.assertEqual(self.run_it("--local-only", "--guard", self.guard.name, "--apply")[0], 0)
        self.assertEqual((self.project / ".git/hooks/pre-commit").resolve(), self.guard)

    def test_bad_names_and_choices_stop_before_any_change(self):
        for slug in ("", ".", "..", "../orchard", "/tmp/orchard", "Orchard", "my orchard", "orchard\n", "a--b", "-a", "a-", "órchard"):
            with self.subTest(slug):
                if slug.startswith("-"):
                    with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                        new_project.main([slug, "--local-only", "--apply"])
                else:
                    self.stops("Use a short name", "--local-only", slug=slug)
        for category in ("research", "Reserch", "", ".", "..", "Research/x"):
            with self.subTest(category):
                self.stops("Personal Projects, Research", "--category", category)
        self.stops("Choose a --category")
        self.stops("cannot be combined", "--local-only", "--category", "Research")
        self.stops("cannot be combined", "--local-only", "--vault-folders")

    def test_two_vaults_need_a_choice(self):
        other = self.home / "Library/CloudStorage/OneDrive-Work/Project Vault"
        (other / "Research").mkdir(parents=True)
        self.stops("Found 2 Project Vault", "--category", "Research")
        self.stops("no Project Vault folder", "--category", "Research", "--vault-root", str(self.home / "typo"))
        self.assertEqual(self.run_it("--category", "Research", "--vault-folders", "--vault-root", str(other), "--apply")[0], 0)
        self.assertEqual((os.listdir(other / "Research"), os.listdir(self.vault / "Research")), (["orchard"], []))

    def test_a_name_that_differs_only_in_capitals_stops(self):
        (self.vault / "Research/Orchard").mkdir()
        self.stops("already has “Orchard”", "--category", "Research")
        (self.project.parent / "ORCHARD").mkdir()
        self.stops("already has “ORCHARD”", "--local-only")

    def test_something_in_the_way_stops_before_any_change(self):
        ways = {"file": lambda p: p.write_text("x"), "dead link": lambda p: p.symlink_to(self.home / "nowhere")}
        for kind, block in ways.items():
            with self.subTest(kind):
                block(self.project)
                self.stops("is not a folder", "--local-only")
                self.project.unlink()
                self.project.mkdir()
                for name in ("runtime", "archive"):
                    block(self.project / name)
                    self.stops("is not a folder", "--local-only")
                    (self.project / name).unlink()
                self.project.rmdir()
                block(self.vault / "Research/orchard")
                self.stops("is not a folder", "--category", "Research")
                (self.vault / "Research/orchard").unlink()
        self.project.mkdir()
        for name in ("manifest.yaml", "AGENTS.md", "CLAUDE.md", ".gitignore"):
            (self.project / name).mkdir()
            self.stops("is not a file", "--local-only")
            (self.project / name).rmdir()

    def test_a_linked_checkout_is_refused(self):
        self.run_it("--local-only", "--apply", slug="main-folder")
        self.git("worktree", "add", "-q", str(self.project), folder=self.project.parent / "main-folder")
        self.stops("linked checkout", "--local-only")

    def test_a_repository_that_manages_another_folder_is_refused(self):
        self.run_it("--local-only", "--apply")
        self.git("config", "core.worktree", str(self.home / "Workspaces"))
        self.stops("different main folder", "--local-only")

    def test_a_missing_or_dead_shared_check_stops(self):
        self.guard.chmod(0o644)
        self.stops("shared commit check", "--local-only")
        self.guard.unlink()
        self.stops("shared commit check", "--local-only")
        self.guard.mkdir()
        self.stops("shared commit check", "--local-only")

    def test_a_surrounding_git_command_cannot_redirect_it(self):
        self.run_it("--local-only", "--apply", slug="other")
        other = self.project.parent / "other"
        before = self.git("rev-parse", "HEAD", folder=other).stdout
        with mock.patch.dict(os.environ, GIT_DIR=str(other / ".git"), GIT_WORK_TREE=str(other)):
            self.assertEqual(self.run_it("--local-only", "--apply")[0], 0)
        self.assertEqual(self.git("rev-parse", "HEAD", folder=other).stdout, before)
        self.assertTrue((self.project / ".git/HEAD").is_file())

    def test_a_project_inside_another_repository_gets_its_own(self):
        self.git("init", "-q", folder=self.project.parent)
        self.assertEqual(self.run_it("--local-only", "--apply")[0], 0)
        self.assertEqual(Path(self.git("rev-parse", "--show-toplevel").stdout.strip()), self.project)

    def test_a_file_that_appears_meanwhile_is_kept(self):
        project = new_project.Project("orchard", local_only=True)
        self.project.mkdir()
        with self.assertRaises(new_project.Stop):
            project.apply()
        project = new_project.Project("orchard", local_only=True)
        (self.project / "AGENTS.md").write_text("theirs")
        with self.assertRaises(new_project.Stop):
            project.apply()
        self.assertEqual((self.project / "AGENTS.md").read_text(), "theirs")

    def test_names_that_yaml_would_misread_stay_text(self):
        for slug in ("no", "null", "2048", "1e5"):
            with self.subTest(slug):
                self.run_it("--local-only", "--apply", slug=slug)
                self.assertIn(f'  slug: "{slug}"\n', (self.project.parent / slug / "manifest.yaml").read_text())


if __name__ == "__main__":
    unittest.main()
