#!/usr/bin/env python3
"""Read-only check of agent guidance files across workspace projects.

For every Git repository directly under the workspaces root it reports:

- paths named in ``AGENTS.md`` that do not exist;
- ``manifest.yaml`` paths that do not exist;
- a guidance file (``AGENTS.md`` or ``CLAUDE.md``) tracked in Git;
- a guidance file over the word budget;
- sentences repeated word for word from the global guidance file;
- untracked, unignored items at the project root;
- whether the project was edited within the recent window.

It never edits anything. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

GUIDANCE_NAMES = ("AGENTS.md", "CLAUDE.md")
# Characters that mark a token as a placeholder, glob, command or code, not a literal path.
NOT_A_PATH = re.compile(r"[<>*$|{}=()\[\]\"',;]|\s|\.\.\.|…")
URL = re.compile(r"^[a-z]+://|^www\.|^[\w.-]+@[\w.-]+$|^[\w-]+(\.[\w-]+)+/")
HOME_PATH = re.compile(r"(?:~|/Users/[^/\s`]+)/[^`\n]*")
MANIFEST_SKIP_BLOCKS = ("old_aliases",)
# A vault folder with one of these statuses is a recorded target that is not expected to exist yet.
VAULT_NOT_CREATED = re.compile(r"absent|no_cloud|pending|none_selected")
# A line that says a path is absent names it on purpose.
NEGATIVE_MENTION = re.compile(r"there is no|do not create|does not exist|no longer exists|not yet", re.IGNORECASE)
SEARCH_DEPTH = 5
MIN_REPEAT_WORDS = 8


@dataclass
class ProjectReport:
    """Findings for one project."""

    name: str
    edited_recently: bool = False
    guidance_words: int | None = None
    missing_paths: list[str] = field(default_factory=list)
    missing_manifest_paths: list[str] = field(default_factory=list)
    tracked_guidance: list[str] = field(default_factory=list)
    over_budget: bool = False
    repeats_global: list[str] = field(default_factory=list)
    stray_root_items: list[str] = field(default_factory=list)

    @property
    def flagged(self) -> bool:
        """True when any check found something."""
        return bool(
            self.missing_paths
            or self.missing_manifest_paths
            or self.tracked_guidance
            or self.over_budget
            or self.repeats_global
            or self.stray_root_items
        )


def git(repo: Path, *args: str) -> str:
    """Run a read-only git command in ``repo`` and return its stdout ('' on failure)."""
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=False)
    return done.stdout if done.returncode == 0 else ""


def known_relative_paths(repo: Path, extra_roots: list[Path]) -> set[str]:
    """Return relative paths (files and their parent folders) a guidance file may name.

    Covers tracked files, plus a bounded walk of the ignored working folders and
    any extra roots (the project's vault folder), so output paths are recognized.
    """
    found: set[str] = set()

    def add(relative: str) -> None:
        parts = relative.strip("/").split("/")
        for start in range(len(parts)):
            for end in range(start + 1, len(parts) + 1):
                found.add("/".join(parts[start:end]))

    for line in git(repo, "ls-files").splitlines():
        add(line)
    for root in [repo / "runtime", repo / "archive", repo / "docs", *extra_roots]:
        if not root.is_dir():
            continue
        base_depth = len(root.parts)
        stack = [root]
        while stack:
            current = stack.pop()
            try:
                children = list(current.iterdir())
            except OSError:
                continue
            for child in children:
                add("/".join(child.parts[base_depth - 1:]))
                if child.is_dir() and not child.is_symlink() and len(child.parts) - base_depth < SEARCH_DEPTH:
                    stack.append(child)
    return found


def home_path_exists(text: str) -> bool:
    """True when ``text`` or a prefix of it cut at a space names an existing path.

    Prose paths may contain spaces and run into the following words, so every
    cut at a word boundary is tried.
    """
    words = text.split(" ")
    for count in range(len(words), 0, -1):
        candidate = " ".join(words[:count]).rstrip(".,;:)")
        if candidate and Path(candidate).expanduser().exists():
            return True
    return False


def missing_guidance_paths(repo: Path, text: str, extra_roots: list[Path]) -> list[str]:
    """Return paths named in guidance ``text`` that cannot be found.

    Checked: home-anchored paths anywhere in the text, and backticked relative
    paths that contain a slash. Placeholders, globs, commands and bare file
    names are not checked, and neither is a line saying that a path is absent.
    """
    known: set[str] | None = None
    missing: list[str] = []
    seen: set[str] = set()
    lines = [line for line in text.splitlines() if not NEGATIVE_MENTION.search(line)]

    for line in lines:
        for match in HOME_PATH.finditer(line):
            raw = match.group(0).strip()
            if raw in seen or "<" in raw or "*" in raw or "$" in raw:
                continue
            seen.add(raw)
            if not home_path_exists(raw):
                missing.append(raw.split(" ")[0].rstrip(".,;:)"))

        for token in re.findall(r"`([^`\n]+)`", line):
            token = token.strip()
            if token in seen or token.startswith(("~", "/", "-", "@", "#")):
                continue
            if NOT_A_PATH.search(token) or URL.search(token) or "/" not in token:
                continue
            seen.add(token)
            relative = token.strip("/").removeprefix("./")
            if (repo / relative).exists():
                continue
            if known is None:
                known = known_relative_paths(repo, extra_roots)
            if relative not in known:
                missing.append(token)
    return missing


def manifest_paths(manifest: Path) -> tuple[list[str], Path | None]:
    """Return (missing absolute paths, vault root) from a ``manifest.yaml`` read line by line.

    Former locations listed under ``old_aliases`` are not checked. A vault
    folder whose ``project_vault.status`` says it has not been created is not
    reported as missing.
    """
    missing: list[str] = []
    vault_root: Path | None = None
    vault_status = ""
    vault_paths: set[Path] = set()
    block: list[tuple[int, str]] = []
    for line in manifest.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        while block and block[-1][0] >= indent:
            block.pop()
        body = line.strip()
        item = body[2:].strip() if body.startswith("- ") else None
        key, _, value = body.partition(":") if item is None else ("", "", item)
        key, value = key.strip(), value.strip().strip("\"'")
        if item is None and not value:
            block.append((indent, key))
            continue
        parents = [name for _, name in block]
        if any(name in MANIFEST_SKIP_BLOCKS for name in parents):
            continue
        in_vault = parents[-1:] == ["project_vault"]
        if in_vault and key == "status":
            vault_status = value
        if value.startswith(("/", "~/")) and " - " not in value:
            path = Path(value).expanduser()
            if in_vault:
                vault_paths.add(path)
                if key == "root":
                    vault_root = path
            if not path.exists():
                missing.append(value)
    if VAULT_NOT_CREATED.search(vault_status):
        missing = [value for value in missing if Path(value).expanduser() not in vault_paths]
    return missing, vault_root


def sentences(text: str) -> set[str]:
    """Return normalized sentences of at least ``MIN_REPEAT_WORDS`` words."""
    plain = re.sub(r"[`*_#>|-]", " ", text)
    result = set()
    for sentence in re.split(r"(?<=[.;:])\s+|\n", plain):
        words = sentence.lower().split()
        if len(words) >= MIN_REPEAT_WORDS:
            result.add(" ".join(words).rstrip(".;:"))
    return result


def is_ignored(repo: Path, name: str) -> bool:
    """True when Git ignores the root entry ``name``."""
    done = subprocess.run(["git", "-C", str(repo), "check-ignore", "-q", "--", name], capture_output=True, check=False)
    return done.returncode == 0


def stray_root_items(repo: Path) -> list[str]:
    """Return root entries with untracked, unignored content, and empty root folders.

    Names starting with a dot belong to tools and are not reported.
    """
    stray = set()
    for line in git(repo, "ls-files", "--others", "--exclude-standard", "--directory").splitlines():
        if "/" in line.rstrip("/"):
            continue  # nested in a tracked folder, not a root entry
        # Git lists a folder here even when every file in it is ignored; require a real untracked file.
        if line.endswith("/") and not git(repo, "ls-files", "--others", "--exclude-standard", "--", line).strip():
            continue
        stray.add(line)
    for entry in repo.iterdir():
        if entry.is_dir() and not entry.is_symlink() and not any(entry.iterdir()) and not is_ignored(repo, entry.name):
            stray.add(entry.name + "/")
    return sorted(name for name in stray if not name.startswith("."))


def edited_recently(repo: Path, days: int, now: float) -> bool:
    """True when the repo has a commit, or a guidance file change, within ``days``."""
    stamp = git(repo, "log", "-1", "--all", "--format=%ct").strip()
    newest = float(stamp) if stamp else 0.0
    for name in GUIDANCE_NAMES:
        if (repo / name).is_file():
            newest = max(newest, (repo / name).stat().st_mtime)
    return now - newest <= days * 86400


def remote_owner(repo: Path) -> str | None:
    """Return the account that owns the repo's ``origin`` remote, or None when there is no remote."""
    url = git(repo, "remote", "get-url", "origin").strip()
    match = re.search(r"[:/]([^/:]+)/[^/]+?(?:\.git)?/?$", url)
    return match.group(1) if match else None


def skip_reason(repo: Path, exclude: list[str], owner: str | None) -> str | None:
    """Return why ``repo`` is left out of the check, or None when it is checked.

    A repo is skipped when it is named in ``exclude``, or when ``owner`` is given
    and its origin belongs to another account. A repo with no remote is checked.
    """
    if repo.name in exclude:
        return "excluded by name"
    found = remote_owner(repo)
    if owner and found and found.lower() != owner.lower():
        return f"origin owned by {found}"
    return None


def check_project(repo: Path, global_sentences: set[str], days: int, word_budget: int, now: float) -> ProjectReport:
    """Run every check on one project and return its report."""
    report = ProjectReport(name=repo.name, edited_recently=edited_recently(repo, days, now))
    report.tracked_guidance = git(repo, "ls-files", "--", *GUIDANCE_NAMES).split()
    report.stray_root_items = stray_root_items(repo)

    extra_roots: list[Path] = []
    manifest = repo / "manifest.yaml"
    if manifest.is_file():
        report.missing_manifest_paths, vault_root = manifest_paths(manifest)
        if vault_root is not None and vault_root.is_dir():
            extra_roots.append(vault_root)

    guidance = repo / "AGENTS.md"
    if guidance.is_file():
        text = guidance.read_text(encoding="utf-8", errors="replace")
        report.guidance_words = len(text.split())
        report.over_budget = report.guidance_words > word_budget
        report.missing_paths = missing_guidance_paths(repo, text, extra_roots)
        report.repeats_global = sorted(sentences(text) & global_sentences)
    return report


def render(reports: list[ProjectReport], days: int, today: date, skipped: dict[str, str] | None = None) -> str:
    """Return the Markdown report."""
    flagged = [r for r in reports if r.flagged]
    lines = [
        f"# Guidance check, {today.isoformat()}",
        "",
        f"{len(reports)} projects checked; {len(flagged)} flagged; "
        f"{sum(r.edited_recently for r in reports)} edited in the last {days} days.",
        *([f"Skipped: {', '.join(f'{name} ({why})' for name, why in skipped.items())}."] if skipped else []),
        "",
        "| Project | Edited recently | Guidance words | Findings |",
        "|---|---|---|---|",
    ]
    for r in reports:
        count = (
            len(r.missing_paths) + len(r.missing_manifest_paths) + len(r.tracked_guidance)
            + len(r.repeats_global) + len(r.stray_root_items) + int(r.over_budget)
        )
        words = "none" if r.guidance_words is None else str(r.guidance_words)
        lines.append(f"| {r.name} | {'yes' if r.edited_recently else 'no'} | {words} | {count} |")
    labels = [
        ("missing_paths", "Paths named in AGENTS.md that were not found"),
        ("missing_manifest_paths", "manifest.yaml paths that do not exist"),
        ("tracked_guidance", "Guidance files tracked in Git"),
        ("repeats_global", "Sentences repeated from the global guidance file"),
        ("stray_root_items", "Untracked, unignored items at the project root"),
    ]
    for r in flagged:
        lines += ["", f"## {r.name}" + (" (edited recently)" if r.edited_recently else "")]
        if r.over_budget:
            lines.append(f"- Guidance file is {r.guidance_words} words, over the budget.")
        for attribute, label in labels:
            values = getattr(r, attribute)
            if values:
                lines.append(f"- {label}:")
                lines += [f"    - `{value}`" for value in values]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    """Parse arguments, check every project and print or write the report."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--workspaces-root", type=Path, default=Path.home() / "Workspaces")
    parser.add_argument("--global-file", type=Path, default=Path.home() / ".codex" / "AGENTS.md")
    parser.add_argument("--days", type=int, default=30, help="window for 'edited recently'")
    parser.add_argument("--word-budget", type=int, default=2000)
    parser.add_argument("--exclude", action="append", default=[], metavar="NAME", help="project folder to skip; repeatable")
    parser.add_argument("--owner", help="skip repos whose origin remote belongs to another account")
    parser.add_argument("--report-dir", type=Path, help="also write guidance-check-<date>.md here")
    parser.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    args = parser.parse_args(argv)

    global_sentences = set()
    if args.global_file.is_file():
        global_sentences = sentences(args.global_file.read_text(encoding="utf-8", errors="replace"))
    now = time.time()
    repos = sorted(p for p in args.workspaces_root.iterdir() if (p / ".git").exists())
    skipped = {repo.name: why for repo in repos if (why := skip_reason(repo, args.exclude, args.owner))}
    repos = [repo for repo in repos if repo.name not in skipped]
    reports = [check_project(repo, global_sentences, args.days, args.word_budget, now) for repo in repos]

    today = date.today()
    markdown = render(reports, args.days, today, skipped)
    if args.report_dir:
        args.report_dir.mkdir(parents=True, exist_ok=True)
        (args.report_dir / f"guidance-check-{today.isoformat()}.md").write_text(markdown, encoding="utf-8")
    if args.json:
        print(json.dumps([{**asdict(r), "flagged": r.flagged} for r in reports], indent=2))
    else:
        print(markdown, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
