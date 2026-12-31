#!/usr/bin/env python3
"""Set up a project folder in the usual layout, or show how an existing one differs from it.

    new_project.py SLUG --category NAME                  preview, changes nothing
    new_project.py SLUG --category NAME --apply          create what is missing
    new_project.py SLUG --category NAME --vault-folders  also plan the project's Project Vault folders
    new_project.py SLUG --local-only                     a project with no place in Project Vault

It only adds what is absent. An existing file or folder is never changed, moved or replaced. Differences are listed for a
person to settle. It makes no GitHub repository and sends nothing anywhere.

Exit status: 0 nothing needs attention, 1 something existing differs from the layout, 2 stopped before or during setup.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
RECORDED = "target_recorded_no_cloud_publish"
VAULT_PLACE = re.compile(r"^project_vault:.*\n(?:[ \t].*\n|\n)*?[ \t]+(?:root|target): *[\"']?~?/", re.M)
PRIVATE = ("runtime/", "archive/", "manifest.yaml", "AGENTS.md", "CLAUDE.md", ".claude/worktrees/")
IGNORE = """\
.DS_Store

# Workspace files that stay on this computer
/runtime/
/archive/
/manifest.yaml
.claude/worktrees/

# Local agent instructions
AGENTS.md
CLAUDE.md
"""
RESEARCH = {"raw_data": "raw", "documents": "documents", "outputs": "outputs", "posters": "posters",
            "presentations": "presentations", "references": "references", "archive": "archive"}
OTHER = {"raw_data": "data/raw", "outputs": "outputs"}


class Stop(Exception):
    """Setup cannot go ahead."""


def git(folder, *arguments, check=True):
    # A surrounding Git command can export GIT_DIR and similar, which would point these calls at another repository.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") or k.startswith(("GIT_CONFIG", "GIT_AUTHOR",
                                                                                          "GIT_COMMITTER"))}
    done = subprocess.run(["git", "-C", str(folder), *arguments], capture_output=True, text=True, env=env,
                          stdin=subprocess.DEVNULL)
    if check and done.returncode:
        raise Stop(f"git {arguments[0]} failed in {folder}: {done.stderr.strip() or done.stdout.strip()}")
    return done


def child(parent, name):
    """The path of `name` in `parent`. Stops when only the capitals differ, because a Mac treats the two as one folder."""
    if parent.is_dir():
        for entry in os.listdir(parent):
            if entry != name and entry.casefold() == name.casefold():
                raise Stop(f"{parent} already has “{entry}”. Use that exact name or choose another.")
    return parent / name


def find_vault(given):
    if given:
        root = Path(given).expanduser()
        if not root.is_dir():
            raise Stop(f"There is no Project Vault folder at {root}.")
        return root.absolute()
    found = sorted(Path.home().glob("Library/CloudStorage/OneDrive*/Project Vault"))
    if len(found) != 1:
        raise Stop(f"Found {len(found)} Project Vault folders in OneDrive. Name one with --vault-root, or use --local-only.")
    return found[0]


def yaml_text(slug, folder, category, vault, status, places):
    quote = lambda value: json.dumps(str(value), ensure_ascii=False)  # a JSON string is also a YAML string
    lines = ["workspace:", f"  slug: {quote(slug)}", f"  repository: {quote(slug)}"]
    lines += [f"  category: {quote(category)}"] if category else []
    lines += [f"  canonical_root: {quote(folder)}", "", "paths:", "  source: .", "  runtime: runtime", "  archive: archive",
              "", "project_vault:"]
    if vault:
        lines += [f"  category: {quote(category)}", f"  root: {quote(vault)}"]
        lines += [f"  {key}: {place}" for key, place in places.items()]
    lines += [f"  status: {status}", "", "rules:", "  active_generation_stays_local: true"]
    lines += ["  project_vault_is_for_reviewed_durable_records: true"] if vault else []
    return "\n".join(lines) + "\n"


def rules_text(slug, vault, places):
    lines = [f"# {slug}", "", "## Layout", "",
             "- This folder is the Git repository. `runtime/` holds generated work and `archive/` holds inactive local history."]
    if vault:
        lines.append(f"- Project Vault: `{vault}`. It is for raw data and reviewed records.")
        if "raw_data" in places:
            lines.append(f"- Raw data belongs in `{places['raw_data']}/` there.")
    else:
        lines.append("- This project is local only and has no Project Vault folder.")
    return "\n".join(lines) + "\n"


def unignored(folder):
    """Private names that the project's own .gitignore leaves visible to Git."""
    with tempfile.TemporaryDirectory() as empty:  # asks Git itself, in a blank repository, before the project has one
        git(empty, "init", "-q")
        return [name for name in PRIVATE if git(
            folder, f"--git-dir={empty}/.git", f"--work-tree={folder}", "-c", f"core.excludesFile={os.devnull}",
            "check-ignore", "--no-index", "-q", name + "x" if name.endswith("/") else name, check=False).returncode]


class Project:
    """What exists, what to add and what needs a person. Building it changes nothing."""

    def __init__(self, slug, category=None, local_only=False, vault_folders=False, workspaces="~/Workspaces",
                 vault_root=None, guard="~/.config/git/hooks/workspace-guard"):
        if not SLUG.fullmatch(slug):
            raise Stop("Use a short name in lowercase letters, numbers and single hyphens, such as apple-orchard.")
        home = Path(workspaces).expanduser()
        if not home.is_dir():
            raise Stop(f"There is no workspaces folder at {home}.")
        self.slug, self.steps, self.kept, self.attention = slug, [], [], []
        self.conflicts = []  # where the request and the existing project disagree, so nothing may be added
        self.folder = child(home.absolute(), slug)
        self.guard = Path(guard).expanduser().absolute()
        if not os.access(self.guard, os.X_OK) or not self.guard.is_file():
            raise Stop(f"The shared commit check is missing or cannot run: {self.guard}")
        if local_only and (category or vault_folders or vault_root):
            raise Stop("--local-only means no Project Vault, so it cannot be combined with a category or vault option.")

        self.vault, self.places, status = None, {}, "local_only"
        manifest = self.folder / "manifest.yaml"
        self.manifest = manifest.read_text(encoding="utf-8", errors="replace") if manifest.is_file() else None
        if local_only and VAULT_PLACE.search(self.manifest or ""):
            self.conflicts.append(f"{manifest} names a Project Vault folder, so this project is not local only.")
        if not local_only:
            status = self.plan_vault(find_vault(vault_root), category, vault_folders)
        self.plan_folder(self.folder)
        self.plan_folder(self.folder / "runtime")
        self.plan_folder(self.folder / "archive")
        self.plan_file("manifest.yaml", yaml_text(slug, self.folder, category, self.vault, status, self.places))
        self.plan_file("AGENTS.md", rules_text(slug, self.vault, self.places))
        self.plan_file("CLAUDE.md", "@AGENTS.md\n")
        self.plan_git()

    def add(self, text, action):
        self.steps.append((text, action))

    def plan_folder(self, path):
        if path.is_dir():
            self.kept.append(str(path))
        elif os.path.lexists(path):
            raise Stop(f"{path} exists but is not a folder.")
        else:
            self.add(f"folder {path}", path.mkdir)

    def plan_file(self, name, text):
        path = self.folder / name
        if path.is_file():
            self.kept.append(str(path))
        elif os.path.lexists(path):
            raise Stop(f"{path} exists but is not a file.")
        else:
            def write():
                with open(path, "x", encoding="utf-8") as out:
                    out.write(text)
            self.add(f"file {path}", write)

    def plan_vault(self, root, category, wanted):
        categories = sorted(e.name for e in root.iterdir() if e.is_dir() and not e.name.startswith("."))
        if category not in categories:
            raise Stop(f"Choose a --category that Project Vault already has: {', '.join(categories) or 'none found'}.")
        self.vault = child(root / category, self.slug)
        self.places = usual = RESEARCH if category == "Research" else OTHER
        named = re.search(re.escape(str(self.vault)) + r"(?![\w.-])", self.manifest or "")
        for other in categories:
            if not named and other != category and (root / other / self.slug).is_dir():
                self.conflicts.append(f"Project Vault also has this project under “{other}”. Check the category.")
        if self.manifest is not None and not named:
            self.conflicts.append(f"{self.folder / 'manifest.yaml'} does not name {self.vault}.")

        if os.path.lexists(self.vault) and not self.vault.is_dir():
            raise Stop(f"{self.vault} exists but is not a folder.")
        entries = [e for e in self.vault.iterdir() if not e.name.startswith(".")] if self.vault.is_dir() else []
        # Only folders are named. A file name in Project Vault could identify a person.
        present = sorted(e.name for e in entries if e.is_dir())
        if RECORDED in (self.manifest or "") and (wanted or present):
            self.attention.append(f"{self.folder / 'manifest.yaml'} says the Project Vault folders were not created. "
                                  "Change its status to folders_created once they are.")
        if set(present) - {place.split("/")[0] for place in usual.values()}:
            # Someone already filed things here in their own way. Record what matches and leave the rest to them.
            self.places = {key: place for key, place in usual.items() if (self.vault / place).is_dir()}
            self.kept.append(str(self.vault))
            absent = [place for place in usual.values() if place not in self.places.values()]
            if absent:
                self.attention.append(f"{self.vault} has its own arrangement, so nothing is added to it. It holds: "
                                      f"{', '.join(present)}. Usual folders it lacks: {', '.join(absent)}.")
            return "existing_folder_in_use"
        if not wanted:
            return "existing_folder_in_use" if entries else RECORDED
        self.plan_folder(self.vault)
        for place in usual.values():
            parts = place.split("/")
            for depth in range(len(parts)):
                self.plan_folder(self.vault.joinpath(*parts[:depth + 1]))
        return "folders_created"

    def plan_git(self):
        folder, repository, started = self.folder, False, False
        if folder.is_dir() and os.path.lexists(folder / ".git"):
            if not (folder / ".git").is_dir():
                raise Stop(f"{folder} is a linked checkout, not a project's main folder.")
            top = git(folder, "rev-parse", "--show-toplevel").stdout.strip()
            if Path(top).resolve() != folder.resolve():
                raise Stop(f"Git reports a different main folder for {folder}: {top}")
            repository = True
            started = git(folder, "rev-parse", "--verify", "-q", "HEAD", check=False).returncode == 0
        if repository:
            self.kept.append(f"{folder} is a Git repository")
        else:
            self.add("Git repository", lambda: git(folder, "init", "-q"))

        ignore = folder / ".gitignore"
        if ignore.is_file():
            self.kept.append(str(ignore))
            visible = unignored(folder)
            if visible:
                self.attention.append(f"{ignore} does not cover: {', '.join(visible)}")
        elif started:
            self.attention.append(f"{ignore} is missing. The project already has commits, so add it as an ordinary change.")
        else:
            self.plan_file(".gitignore", IGNORE)
        tracked = git(folder, "ls-files", "--", *PRIVATE).stdout.split("\n") if repository else []
        if any(tracked):
            self.attention.append(f"Git already tracks files that usually stay local, such as {tracked[0]}")

        self.plan_guard(repository)
        if not started:
            self.add("first commit, holding only .gitignore", self.first_commit)

    def plan_guard(self, repository):
        where = self.folder if repository else self.folder.parent
        custom = git(where, "config", "--get", "core.hooksPath", check=False).stdout.strip()
        if custom:
            self.attention.append(f"Git runs its checks from {custom} here, so the shared commit check was not linked.")
            return
        hook = self.folder / ".git/hooks/pre-commit"
        if os.path.lexists(hook):
            if hook.resolve() == self.guard.resolve():
                self.kept.append(f"{hook} runs the shared commit check")
            else:
                self.attention.append(f"{hook} is a different check, or a link to one that is gone. It was left alone.")
            return

        def link():
            hook.parent.mkdir(exist_ok=True)
            hook.symlink_to(self.guard)
        self.add(f"link {hook} to the shared commit check", link)

    def first_commit(self):
        git(self.folder, "add", "--", ".gitignore")
        git(self.folder, "commit", "-q", "-m", "Start the project", "--", ".gitignore")

    def apply(self):
        """Carry out the plan in order. Stops at the first failure, and running it again continues from there."""
        for number, (text, action) in enumerate(self.steps):
            try:
                action()
            except (OSError, Stop) as error:
                made = "; ".join(step for step, _ in self.steps[:number]) or "nothing"
                raise Stop(f"Could not create {text}: {error}\nCreated before that: {made}\nRun it again to continue.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("slug", help="the project's folder name, such as apple-orchard")
    parser.add_argument("--category", help="a folder that already exists at the top of Project Vault")
    parser.add_argument("--local-only", action="store_true", help="the project has no place in Project Vault")
    parser.add_argument("--vault-folders", action="store_true", help="create the project's Project Vault folders too")
    parser.add_argument("--apply", action="store_true", help="create what is missing instead of previewing it")
    parser.add_argument("--workspaces", default="~/Workspaces", help="the folder that holds every project")
    parser.add_argument("--vault-root", help="the Project Vault folder, when it cannot be found in OneDrive")
    parser.add_argument("--guard", default="~/.config/git/hooks/workspace-guard", help="the shared commit check")
    options = vars(parser.parse_args(argv))
    apply = options.pop("apply")
    try:
        project = Project(**options)
        if apply and project.conflicts:
            raise Stop("Nothing was changed. " + " ".join(project.conflicts))
        if apply:
            project.apply()
    except (OSError, Stop) as error:
        print(f"Stopped. {error}", file=sys.stderr)
        return 2
    for title, lines in (("Created" if apply else "Would create", [text for text, _ in project.steps]),
                         ("Already there, unchanged", project.kept), ("Needs your attention", project.conflicts + project.attention)):
        if lines:
            print(f"{title}:\n" + "\n".join(f"  - {line}" for line in lines).replace(f"{Path.home()}/", "~/"))
    if not apply and project.steps:
        print("Nothing was changed. Add --apply to create these.")
    return 1 if project.conflicts or project.attention else 0


if __name__ == "__main__":
    sys.exit(main())
