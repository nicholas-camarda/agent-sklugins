#!/usr/bin/env python3
"""Mechanical checks for a repository README.

Reports findings as `README.md:LINE: [kind] message` and exits 1 when there are
any. The checks are prompts for a reviewer, not proof that a README is good.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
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
MD_LINK = re.compile(r"\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
HTML_ANCHOR = re.compile(r"<[a-z][^>]*?\s(?:id|name)=[\"']([^\"']+)[\"']", re.IGNORECASE)
HTML_SRC = re.compile(r"<(?:img|a)\b[^>]*?(?:src|href)=[\"']([^\"']+)[\"']", re.IGNORECASE)
FENCE = re.compile(r"^\s*(```+|~~~+)\s*([A-Za-z0-9_+-]*)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
INLINE_CODE = re.compile(r"`[^`]*`")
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
            fence_marker, language = match.group(1)[:3], match.group(2).lower()
            continue
        if fence_marker is not None and line.strip().startswith(fence_marker):
            fence_marker = None
            continue
        rows.append((number, line, language if fence_marker else None))
    return rows


def heading_slug(title: str) -> str:
    """Approximate GitHub's anchor for a heading."""
    title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title)
    return re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")


def anchors(rows: list[tuple[int, str, str | None]]) -> set[str]:
    """Return the anchors a Markdown file offers: headings, numbered when repeated, and HTML ids."""
    found: set[str] = set()
    for _, line, language in rows:
        if language is not None:
            continue
        found.update(name.lower() for name in HTML_ANCHOR.findall(line))
        match = HEADING.match(line)
        if not match:
            continue
        slug = base = heading_slug(match.group(2))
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
        for pattern, label in PRIVATE_PATHS:
            hit = pattern.search(line)
            if hit:
                findings.append(Finding(number, "private-path", f"{label}: {hit.group(0)}"))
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
        match = HEADING.match(line) if language is None else None
        if match:
            headings.append((number, len(match.group(1)), match.group(2)))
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


def check_links(rows: list[tuple[int, str, str | None]], readme: Path) -> list[Finding]:
    """Flag relative links, and anchors in this or a linked Markdown file, that do not resolve."""
    findings = []
    slugs = anchors(rows)
    for number, line, language in rows:
        if language is not None:
            continue
        for target in MD_LINK.findall(INLINE_CODE.sub("", line)) + HTML_SRC.findall(line):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.IGNORECASE) or target.startswith("//"):
                continue
            path_part, _, anchor = target.partition("#")
            path_part = unquote(path_part.split("?", 1)[0])
            if not path_part:
                if anchor and anchor.lower() not in slugs:
                    findings.append(Finding(number, "broken-anchor", f"no heading for #{anchor}"))
                continue
            linked = readme.parent / path_part
            if not linked.exists():
                findings.append(Finding(number, "broken-link", f"missing file: {path_part}"))
            elif anchor and linked.is_file() and linked.suffix.lower() == ".md":
                if anchor.lower() not in anchors(split_lines(linked.read_text(encoding="utf-8", errors="replace"))):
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
    text = readme.read_text(encoding="utf-8")
    rows = split_lines(text)
    findings = []
    total = len(text.splitlines())
    if total > max_lines:
        message = f"{total} lines; budget is {max_lines}. Move reference material to docs/"
        findings.append(Finding(total, "length", message))
    findings += check_headings(rows) + check_private_paths(rows) + check_wording(rows)
    findings += check_links(rows, readme) + check_commands(rows)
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
