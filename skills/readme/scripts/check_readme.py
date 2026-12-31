#!/usr/bin/env python3
"""Mechanical checks for a repository README.

Reports findings as `README.md:LINE: [kind] message` and exits 1 when there are
any. The checks are prompts for a reviewer, not proof that a README is good.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

MAX_LINES = 120

PRIVATE_PATHS = [
    (re.compile(r"/(?:Users|home)/(?!you/|me/|username/|user/)[A-Za-z0-9._-]+"), "home-directory path"),
    (re.compile(r"[A-Za-z]:\\Users\\"), "home-directory path"),
    (re.compile(r"~/(?:Workspaces|Projects|ProjectsRuntime|Research|SideProjects)(?![\w-])"), "personal work folder"),
    (re.compile(r"OneDrive|CloudStorage|Project Vault"), "private storage location"),
]
JARGON = re.compile(
    r"\b(canonical|source of truth|currently|legacy|contracts?|surfaces?|fail(?:s|ed)?[ -]closed|intentionally)\b",
    re.IGNORECASE,
)
HISTORY = re.compile(
    r"\b(now supports?|now supported|no longer|previously|formerly|recently|work in progress|roadmap|"
    r"(?:has|have) been (?:renamed|moved|migrated|replaced)|migrat(?:ed|ion))\b",
    re.IGNORECASE,
)
WORKING_NOTES = re.compile(
    r"\b(?:HANDOFF|TASKS|TODO|NOTES|AGENTS|CLAUDE)\.md\b|docs/superpowers|openspec", re.IGNORECASE
)
MD_LINK = re.compile(
    r"\]\(\s*(?:<([^<>]*)>|((?:[^()\s]|\([^()\s]*\))+))(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)"
)
LINK_DEFINITION = re.compile(r"^ {0,3}\[[^\]^][^\]]*\]:\s*(?:<([^<>]*)>|(\S+))")
# GitHub serves these from the repository's web address, so they are not files.
GITHUB_PAGE = re.compile(r"^(?:\.\./)+(?:issues|pulls?|actions|releases|wiki|discussions|security|projects|milestones?)\b")
WEB_ADDRESS = re.compile(r"https?://[^\s)>\]\"'`]+", re.IGNORECASE)
UNDERLINE = re.compile(r"^ {0,3}(?:=+|-+)\s*$")
HTML_ANCHOR = re.compile(r"<[a-z][^<>]*?\s(?:id|name)=[\"']([^\"']+)[\"']", re.IGNORECASE)
HTML_SRC = re.compile(r"<(?:img|a)\b[^<>]*?(?:src|href)=[\"']([^\"']+)[\"']", re.IGNORECASE)
FENCE = re.compile(r"^\s*(```+|~~~+)\s*([A-Za-z0-9_+-]*)")
FENCE_END = re.compile(r"^\s*(```+|~~~+)\s*$")
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
EMPHASIS = re.compile(r"(?<![\w`])_([^_]+)_(?!\w)")
LINE_NUMBER = re.compile(r"l\d+(?:-l\d+)?")
INLINE_CODE = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)")
COMMAND_FENCES = {"sh", "bash", "shell", "zsh", "console", "r", "powershell"}


@dataclass(frozen=True)
class Finding:
    """One problem found at a line of the README."""

    line: int
    kind: str
    message: str


def split_lines(text: str) -> list[tuple[int, str, str | None]]:
    """Return (line number, text, fence language or None when the line is prose)."""
    rows = []
    fence_marker = None
    language = None
    for number, line in enumerate(text.splitlines(), 1):
        match = FENCE.match(line)
        if fence_marker is None and match:
            fence_marker, language = match.group(1), match.group(2).lower()
            continue
        end = FENCE_END.match(line)
        if fence_marker is not None and end and end.group(1).startswith(fence_marker):
            fence_marker = None
            continue
        rows.append((number, line, language if fence_marker else None))
    return rows


def read_doc(path: Path) -> str:
    """Return a file's text without the invisible mark some editors put first."""
    return path.read_text(encoding="utf-8-sig", errors="replace")


def repo_files(root: Path) -> set[str]:
    """Return the files a fresh copy would hold: tracked ones and new ones that Git does not ignore."""
    if not (root / ".git").exists():
        return {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}
    command = ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    listed = os.fsdecode(subprocess.run(command, check=True, capture_output=True).stdout).split("\0")
    return {name for name in listed if name and os.path.lexists(root / name)}


def visible_prose(rows: list[tuple[int, str, str | None]]) -> list[tuple[int, str]]:
    """Return prose lines without inline code and HTML comments, which hold no working links."""
    lines = []
    in_comment = False
    for number, line, language in rows:
        if language is not None:
            continue
        rest, shown = INLINE_CODE.sub("", line), ""
        while rest:
            before, mark, rest = rest.partition("-->" if in_comment else "<!--")
            shown += "" if in_comment else before
            in_comment = in_comment != bool(mark)
        lines.append((number, shown))
    return lines


def parse_heading(line: str) -> tuple[int, str] | None:
    """Return a heading's level and its text without closing # signs."""
    match = HEADING.match(line)
    if not match:
        return None
    title = match.group(2).rstrip()
    unclosed = title.rstrip("#")
    return len(match.group(1)), unclosed.rstrip() if not unclosed or unclosed[-1].isspace() else title


def heading_slug(title: str) -> str:
    """Approximate GitHub's anchor for a heading."""
    title = EMPHASIS.sub(r"\1", title)
    title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title)
    return re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")


def anchors(rows: list[tuple[int, str, str | None]]) -> set[str]:
    """Return the anchors a Markdown file offers: headings, numbered when repeated, and HTML ids."""
    found: set[str] = set()
    above = ""
    for _, line, language in rows:
        if language is not None:
            above = ""
            continue
        found.update(name.lower() for name in HTML_ANCHOR.findall(line))
        heading = parse_heading(line)
        title = heading[1] if heading else above if UNDERLINE.match(line) else ""
        above = "" if heading else line.strip()
        if not title:
            continue
        slug = base = heading_slug(title)
        repeat = 0
        while slug in found:
            repeat += 1
            slug = f"{base}-{repeat}"
        found.add(slug)
    return found


def is_title_case(title: str) -> bool:
    """True when every word of four or more letters after the first is capitalized."""
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z'-]*", INLINE_CODE.sub("", title))[1:] if len(w) >= 4]
    return len(words) >= 1 and all(w[0].isupper() and not w.isupper() for w in words)


def check_private_paths(rows: list[tuple[int, str, str | None]]) -> list[Finding]:
    """Flag paths and storage names that belong to one person's machine, in prose and in code."""
    findings = []
    for number, line, _ in rows:
        text = WEB_ADDRESS.sub("", line)
        for pattern, label in PRIVATE_PATHS:
            hits = list(dict.fromkeys(hit.group(0) for hit in pattern.finditer(text)))
            # One storage path can name several of these places, so report only the first.
            for hit in hits[:1] if label == "private storage location" else hits:
                findings.append(Finding(number, "private-path", f"{label}: {hit}"))
    return findings


def check_wording(rows: list[tuple[int, str, str | None]]) -> list[Finding]:
    """Flag jargon, history and working-note mentions in prose."""
    findings = []
    for number, line, language in rows:
        if language is not None:
            continue
        notes = WORKING_NOTES.search(line)
        if notes:
            findings.append(Finding(number, "working-notes", f"mentions {notes.group(0)}"))
        prose = INLINE_CODE.sub("", line)
        for kind, pattern in (("wording", JARGON), ("history", HISTORY)):
            for hit in pattern.finditer(prose):
                findings.append(Finding(number, kind, f'"{hit.group(0)}"'))
    return findings


def check_headings(rows: list[tuple[int, str, str | None]]) -> list[Finding]:
    """Flag title-case headings and a missing opening paragraph."""
    findings = []
    headings = []
    for number, line, language in rows:
        heading = parse_heading(line) if language is None else None
        if heading:
            headings.append((number, *heading))
    for number, level, title in headings:
        if level > 1 and is_title_case(title):
            findings.append(Finding(number, "heading-case", f'use sentence case: "{title}"'))
    if not headings or headings[0][1] != 1:
        findings.append(Finding(1, "structure", "the README should start with one # title"))
    elif len(headings) > 1:
        between = [text for n, text, lang in rows if headings[0][0] < n < headings[1][0] and lang is None]
        if not any(t.strip() and not t.lstrip().startswith(("[!", "!", "<")) for t in between):
            findings.append(Finding(headings[0][0], "structure", "no opening paragraph under the title"))
    return findings


def link_targets(line: str) -> list[str]:
    """Return every address a prose line links to, including link definitions and HTML."""
    pairs = MD_LINK.findall(line) + LINK_DEFINITION.findall(line)
    return [angled or plain for angled, plain in pairs] + HTML_SRC.findall(line)


def check_links(rows: list[tuple[int, str, str | None]], doc: Path, root: Path, files: set[str]) -> list[Finding]:
    """Flag links and anchors that would not work in a fresh copy of the repository.

    `files` comes from repo_files, so an ignored file or a name in the wrong case counts as missing.
    """
    findings = []
    slugs = anchors(rows)
    folders = {parent.as_posix() for name in files for parent in PurePosixPath(name).parents}
    for number, line in visible_prose(rows):
        for target in link_targets(line):
            if re.match(r"^[a-z][a-z0-9+.-]*:|//", target, re.IGNORECASE) or GITHUB_PAGE.match(target):
                continue
            path_part, _, anchor = target.partition("#")
            path_part, anchor = unquote(path_part.split("?", 1)[0]), unquote(anchor).lower()
            if not path_part:
                if anchor and anchor not in slugs:
                    findings.append(Finding(number, "broken-anchor", f"no heading for #{anchor}"))
                continue
            start = root if path_part.startswith("/") else doc.parent
            linked = os.path.relpath(os.path.normpath(start / path_part.lstrip("/")), root)
            is_folder = linked in folders
            if not is_folder and (linked not in files or path_part.endswith("/")):
                findings.append(Finding(number, "broken-link", f"not in the repository: {path_part}"))
            elif anchor and not LINE_NUMBER.fullmatch(anchor) and linked in files and linked.lower().endswith((".md", ".markdown")):
                if anchor not in anchors(split_lines(read_doc(root / linked))):
                    findings.append(Finding(number, "broken-anchor", f"no heading for #{anchor} in {path_part}"))
    return findings


def check_commands(rows: list[tuple[int, str, str | None]]) -> list[Finding]:
    """Flag a command line that appears in more than one place."""
    findings = []
    first_seen: dict[str, int] = {}
    for number, line, language in rows:
        command = line.strip()
        if language not in COMMAND_FENCES or len(command) < 12 or command.startswith("#"):
            continue
        if command in first_seen:
            findings.append(Finding(number, "duplicate-command", f"also at line {first_seen[command]}: {command[:60]}"))
        else:
            first_seen[command] = number
    return findings


def check_readme(readme: Path, max_lines: int = MAX_LINES) -> list[Finding]:
    """Run every check on one README file and return findings in line order."""
    readme = readme.resolve()
    root = next((folder for folder in readme.parents if (folder / ".git").exists()), readme.parent)
    text = read_doc(readme)
    rows = split_lines(text)
    findings = []
    total = len(text.splitlines())
    if total > max_lines:
        message = f"{total} lines; budget is {max_lines}. Move reference material to docs/"
        findings.append(Finding(total, "length", message))
    findings += check_headings(rows) + check_private_paths(rows) + check_wording(rows)
    findings += check_links(rows, readme, root, repo_files(root)) + check_commands(rows)
    return sorted(findings, key=lambda f: (f.line, f.kind))


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", type=Path, help="README file, or a repository folder containing README.md")
    parser.add_argument("--max-lines", type=int, default=MAX_LINES, help=f"line budget (default {MAX_LINES})")
    args = parser.parse_args(argv)
    readme = args.path / "README.md" if args.path.is_dir() else args.path
    if not readme.is_file():
        parser.error(f"no README found at {readme}")
    findings = check_readme(readme, args.max_lines)
    for finding in findings:
        print(f"{readme.name}:{finding.line}: [{finding.kind}] {finding.message}")
    print(f"{len(findings)} finding(s) in {readme}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
