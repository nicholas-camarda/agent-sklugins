#!/usr/bin/env python3
"""List temporary rules that have ended. Read-only.

A temporary line in a rule file carries one label:

    [ends 2026-12-29]            it applies through that day
    [ends when #943 closes]      it applies until that issue or pull request closes

Labels inside `code` are examples and are skipped. The project's AGENTS.md and CLAUDE.md are read from its main checkout,
because linked checkouts often lack them, and the global rules are read from ~/.codex/AGENTS.md. Dates need no network.
Issues are looked up only with --repo.

Exit status: 0 nothing has ended, 1 something has ended or has an unreadable label, 2 an issue could not be checked.
"""
import argparse
import datetime
import re
import subprocess
import sys
from pathlib import Path

LABEL = re.compile(r"\[ends\b([^\]]*)\]", re.I)
ISSUE = re.compile(r"when #(\d+) closes", re.I)


def labels(text):
    """(line number, end) for each label. The end is a date, an issue number, or None when it cannot be read."""
    found, fenced = [], False
    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        for label in [] if fenced else LABEL.findall(re.sub(r"`[^`]*`", "", line)):
            issue = ISSUE.fullmatch(label.strip())
            try:
                end = int(issue[1]) if issue else datetime.date.fromisoformat(label.strip())
            except ValueError:
                end = None
            found.append((number, end))
    return found


def rule_files(folder):
    """The rule files that apply in this folder, each once."""
    folder = Path(folder)
    git = subprocess.run(["git", "-C", str(folder), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                         capture_output=True, text=True)
    main = Path(git.stdout.strip()).parent if git.returncode == 0 else folder
    paths = [root / name for root in (main, folder) for name in ("AGENTS.md", "CLAUDE.md")]
    paths.append(Path.home() / ".codex/AGENTS.md")
    return list({p.resolve(): p for p in paths if p.is_file()}.values())


def ended(folder, today=None, closed=None):
    """One sentence per label that has ended or cannot be read. `closed` answers whether an issue is closed."""
    today, found = today or datetime.date.today(), []
    for path in rule_files(folder):
        for line, end in labels(path.read_text(encoding="utf-8")):
            where = f"{path}:{line}"
            if end is None:
                found.append(f"{where} has a label that cannot be read. Use [ends YYYY-MM-DD] or [ends when #N closes]")
            elif isinstance(end, int):
                if closed and closed(end):
                    found.append(f"{where} ended when #{end} closed")
            elif end < today:
                found.append(f"{where} ended on {end}")
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", required=True, metavar="FOLDER")
    parser.add_argument("--repo", metavar="OWNER/REPO", help="also look up the issues that labels name")
    args = parser.parse_args()
    if not Path(args.project).is_dir():
        parser.error("name an existing project folder")
    unknown = []

    def closed(number):
        asked = subprocess.run(["gh", "api", f"repos/{args.repo}/issues/{number}", "--jq", ".state"],
                               capture_output=True, text=True)
        if asked.returncode or asked.stdout.strip() not in ("open", "closed"):
            unknown.append(number)
        return asked.stdout.strip() == "closed"

    found = ended(args.project, closed=closed if args.repo else None)
    print("\n".join(found) or "No labeled rule is known to have ended.")
    if unknown:
        print("Not checked: " + ", ".join(f"#{n}" for n in unknown))
    return 2 if unknown else bool(found)


if __name__ == "__main__":
    sys.exit(main())
