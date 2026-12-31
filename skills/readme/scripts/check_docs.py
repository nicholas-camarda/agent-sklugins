#!/usr/bin/env python3
"""Check a repository's README and docs/ against its files. Read-only.

Reports private paths, links and anchors that do not resolve, and documented options that no code
defines, as `FILE:LINE: [kind] message`. Exits 1 when there are any.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_readme import Finding, check_links, check_private_paths, split_lines  # noqa: E402

CODE_SUFFIXES = {".py", ".r", ".sh", ".js", ".mjs", ".ts", ".jl", ".rb", ".pl", ".swift", ".go", ".rs"}
OTHER_DOC_SUFFIXES = {".mdx", ".rst", ".txt", ".adoc", ".html"}
NOT_PUBLIC = {"archive", "internal", "private", "node_modules"}
SCRIPT = re.compile(r"(?<![\w./-])[\w./-]+\.(?:py|R|r|sh|js|mjs|ts|jl|rb|pl)(?![\w/])")
OPTION = re.compile(r"(?<![\w-])--([a-z][\w-]*)", re.IGNORECASE)
COMMAND_END = re.compile(r"[|;`]|&&")


def repo_files(root: Path) -> list[str]:
    """Return tracked files and new files that Git does not ignore."""
    command = ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    listed = subprocess.run(command, check=True, capture_output=True, text=True).stdout.split("\0")
    return sorted({name for name in listed if name and (root / name).is_file()})


def is_public_doc(name: str) -> bool:
    """True for the root README and for files under docs/ outside private and hidden folders."""
    path = PurePosixPath(name)
    if name == "README.md":
        return True
    hidden = any(part.startswith(".") or part.lower() in NOT_PUBLIC for part in path.parts)
    return path.parts[0] == "docs" and not hidden and ".local." not in path.name


def check_options(rows: list[tuple[int, str, str | None]], scripts: set[str], code: str) -> list[Finding]:
    """Flag options given to one of this repository's scripts that appear nowhere in its code.

    Options of outside tools are never judged. An option defined by another script here passes.
    """
    findings = []
    for number, line, _ in rows:
        for script in SCRIPT.finditer(line):
            if PurePosixPath(script.group(0)).name not in scripts:
                continue
            command = COMMAND_END.split(line[script.end() :], maxsplit=1)[0]
            for option in OPTION.findall(command):
                # Some libraries build --dry-run from a dry_run argument, and --no-x from x.
                names = {option, option.replace("-", "_"), option.removeprefix("no-")}
                if option != "help" and not any(re.search(rf"(?<!\w){re.escape(n)}(?![\w-])", code) for n in names):
                    message = f"--{option} is not defined in this repository's code"
                    findings.append(Finding(number, "unknown-option", message))
    return findings


def check_docs(root: Path) -> list[tuple[str, Finding]]:
    """Return (file, finding) for every problem in the public Markdown documentation."""
    files = repo_files(root)
    code_files = [name for name in files if PurePosixPath(name).suffix.lower() in CODE_SUFFIXES]
    scripts = {PurePosixPath(name).name for name in code_files}
    code = "\n".join((root / name).read_text(encoding="utf-8", errors="replace") for name in code_files)
    found: list[tuple[str, Finding]] = []
    for name in filter(is_public_doc, files):
        suffix = PurePosixPath(name).suffix.lower()
        content = (root / name).read_bytes() if suffix == ".md" else b""
        if suffix in OTHER_DOC_SUFFIXES or b"\0" in content:
            found.append((name, Finding(1, "not-checked", "read this file by hand; only UTF-8 Markdown is checked")))
        if suffix != ".md" or b"\0" in content:
            continue
        rows = split_lines(content.decode("utf-8", errors="replace"))
        problems = check_private_paths(rows) + check_links(rows, root / name) + check_options(rows, scripts, code)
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
        print(f"{name}:{finding.line}: [{finding.kind}] {finding.message}")
    print(f"{len(found)} finding(s) in the README and docs/ of {root}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
