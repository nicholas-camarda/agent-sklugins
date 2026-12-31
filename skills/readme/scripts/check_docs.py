#!/usr/bin/env python3
"""Check a repository's public Markdown against its files. Read-only.

Reads README, CONTRIBUTING, CHANGELOG and SECURITY files and everything under docs/. Reports private
paths, links and anchors that do not resolve, and documented options that no code defines, as
`FILE:LINE: [kind] message`. Exits 1 when there are any.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Iterator
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_readme import Finding, check_links, check_private_paths, repo_files, split_lines  # noqa: E402

CODE_SUFFIXES = {".py", ".r", ".sh", ".bash", ".js", ".mjs", ".ts", ".jl", ".rb", ".pl", ".swift", ".go", ".rs"}
SETTINGS_SUFFIXES = {".yaml", ".yml", ".json", ".toml", ".cfg", ".ini"}
MARKDOWN = {".md", ".markdown"}
OTHER_DOC_SUFFIXES = {"", ".mdx", ".rst", ".txt", ".adoc", ".html"}
ROOT_DOCS = {"readme", "contributing", "changelog", "security"}
NOT_PUBLIC = {"archive", "internal", "private", "node_modules", "vendor", "test", "tests", "fixtures"}
OPTION = re.compile(r"(?<![\w-])--([A-Za-z][\w-]*)")
COMMAND_END = re.compile(r"[|;`]|&&")
# What may stand before a command: a prompt, a setting, an interpreter or runner, and its own options.
LEADING_WORD = re.compile(
    r"[>%]|\w+=.*|-.*|run|python[\d.]*|Rscript|bash|sh|zsh|node|deno|bun|ruby|perl|julia|uv|poetry|pipenv|pixi"
    r"|sudo|env|time|nohup|exec|source"
)
PASSED_ON = re.compile(r"\s--(?:\s|$)")
QUOTED_OR_COMMENT = re.compile(r"""("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|(?:^|(?<=\s))(?:#|//).*""")
# These libraries turn a function's arguments into options, so the option text is never written out.
ARGUMENT_LIBRARY = re.compile(r"^\s*(?:import|from)\s+(?:typer|fire|tyro|jsonargparse|cyclopts)\b", re.MULTILINE)
ARGUMENT = re.compile(r"\b([A-Za-z_]\w*)\s*[:=]")
ENTRY_POINTS = re.compile(r"^\[(?:project|tool\.poetry)\.scripts\]\s*\n((?:(?!\[).*\n?)*)", re.MULTILINE)
ENTRY_POINT = re.compile(r"^\s*[\"']?([\w.-]+)[\"']?\s*=", re.MULTILINE)


def is_public_doc(name: str) -> bool:
    """True for README-like files and for files under docs/, outside private, test and hidden folders."""
    path = PurePosixPath(name)
    folders = [part.lower() for part in path.parts[:-1]]
    if any(part in NOT_PUBLIC or (part.startswith(".") and part != ".github") for part in folders):
        return False
    if path.name.startswith(".") or ".local." in path.name:
        return False
    return path.stem.lower() in ROOT_DOCS or folders[:1] == ["docs"]


def is_test(name: str) -> bool:
    path = PurePosixPath(name)
    in_tests = any(part.lower() in {"test", "tests"} for part in path.parts[:-1])
    return in_tests or path.stem.startswith(("test_", "test-")) or path.stem.endswith(("_test", ".test", ".spec"))


def without_comments(text: str) -> str:
    """Drop comments but keep quoted text, where a # or // is ordinary."""
    return "\n".join(QUOTED_OR_COMMENT.sub(lambda hit: hit.group(1) or "", line) for line in text.splitlines())


class Code:
    """The commands a repository offers and every option its code defines."""

    def __init__(self, root: Path, files: set[str]) -> None:
        self.scripts: set[str] = set()
        self.entry_points: set[str] = set()
        self.options: set[str] = set()
        for name in files:
            suffix = PurePosixPath(name).suffix.lower()
            if is_test(name) or not (root / name).is_file() or suffix not in {"", *CODE_SUFFIXES, *SETTINGS_SUFFIXES}:
                continue
            text = (root / name).read_text(encoding="utf-8", errors="replace")
            if suffix == "" and not text.startswith("#!"):
                continue
            if suffix not in SETTINGS_SUFFIXES:
                self.scripts.add(name)
            self.options.update(OPTION.findall(without_comments(text)))
            if ARGUMENT_LIBRARY.search(text):
                self.options.update(argument.replace("_", "-") for argument in ARGUMENT.findall(text))
            if name.endswith("pyproject.toml"):
                self.entry_points.update(n for part in ENTRY_POINTS.findall(text) for n in ENTRY_POINT.findall(part))

    def is_command(self, words: list[str]) -> bool:
        """True when the last word names one of this repository's commands."""
        word = words[-1]
        if len(words) > 1 and words[-2] == "-m":
            module = word.replace(".", "/")
            endings = (f"{module}.py", f"{module}/__main__.py")
        else:
            endings = (re.sub(r"^(?:\.{1,2}/)+", "", word),)
        if word in self.entry_points:
            return True
        return any(name == end or name.endswith(f"/{end}") for end in endings if end for name in self.scripts)

    def defines(self, option: str) -> bool:
        names = {option, option.replace("_", "-"), option.removeprefix("no-")}
        return option in {"help", "version"} or bool(names & self.options)


def own_command_text(line: str, continued: bool, code: Code) -> Iterator[tuple[str, bool]]:
    """Yield the text after each of the repository's commands, and whether it runs on to the next line.

    A command counts only when it is what runs. A script that another tool reads or edits does not.
    """
    for part in COMMAND_END.split(line):
        words = list(re.finditer(r"[^\s\"'()$]+", part))
        start = 0 if continued else None
        first = next((i for i, word in enumerate(words) if not LEADING_WORD.fullmatch(word.group(0))), None)
        if start is None and first is not None:
            if code.is_command([word.group(0) for word in words[max(0, first - 1) : first + 1]]):
                start = words[first].end()
        continued = False
        if start is not None:
            own = PASSED_ON.split(part[start:], maxsplit=1)[0]
            yield own, part.rstrip().endswith("\\") and line.endswith(part)


def check_options(rows: list[tuple[int, str, str | None]], code: Code) -> list[Finding]:
    """Flag options given to this repository's own commands that its code never defines.

    Options of outside tools are never judged. An option defined by another command here passes.
    """
    findings = []
    continued = False
    for number, line, language in rows:
        line = line if language is None else without_comments(line)
        texts = list(own_command_text(line, continued, code)) if continued or "--" in line or line.endswith("\\") else []
        continued = bool(texts) and texts[-1][1]
        for option in dict.fromkeys(option for text, _ in texts for option in OPTION.findall(text)):
            if not code.defines(option):
                findings.append(Finding(number, "unknown-option", f"--{option} is not defined in this repository's code"))
    return findings


def read_markdown(path: Path) -> str | None:
    """Return the text, or None when this check cannot read the file as it stands."""
    if path.is_symlink() or path.suffix.lower() not in MARKDOWN:
        return None
    try:
        content = path.read_bytes()
    except OSError:
        return None
    return None if b"\0" in content else content.decode("utf-8-sig", errors="replace")


def check_docs(root: Path) -> list[tuple[str, Finding]]:
    """Return (file, finding) for every problem in the public documentation."""
    files = repo_files(root)
    code = Code(root, files)
    found: list[tuple[str, Finding]] = []
    for name in sorted(filter(is_public_doc, files)):
        text = read_markdown(root / name)
        if text is None:
            if (root / name).is_symlink() or PurePosixPath(name).suffix.lower() in MARKDOWN | OTHER_DOC_SUFFIXES:
                message = "check this one by hand; only readable UTF-8 Markdown that is not a link is checked"
                found.append((name, Finding(1, "not-checked", message)))
            continue
        rows = split_lines(text)
        problems = check_private_paths(rows) + check_links(rows, root / name, root, files) + check_options(rows, code)
        found += [(name, problem) for problem in sorted(problems, key=lambda f: (f.line, f.kind))]
    return found


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("repo", type=Path, help="root folder of a Git repository")
    root = parser.parse_args(argv).repo.expanduser().resolve()
    if not (root / ".git").exists():
        parser.error(f"not the root of a Git repository: {root}")
    found = check_docs(root)
    for name, finding in found:
        print(f"{name!r}" if "\n" in name else name, f"{finding.line}: [{finding.kind}] {finding.message}", sep=":")
    print(f"{len(found)} finding(s) in the public documentation of {root}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
