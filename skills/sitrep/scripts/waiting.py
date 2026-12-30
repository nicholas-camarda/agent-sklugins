#!/usr/bin/env python3
"""List chats in this project's workspaces that ended with a question for the user. Read-only and local.

Looks at saved Claude and Codex chats for the main checkout and every linked one. A chat is listed when the agent spoke
last and its closing message seems to ask for a decision. Each result is a lead to confirm, not proof: the question may
have been answered elsewhere. Background reviews and chats a person has since replied to are left out.

Exit status: 0 the chats were read, 2 the project or its chats could not be read.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ASK = re.compile(
    r"\?[\s*_)\"”]*$|\bowner decision needed\b|\b(?:decision|approval|permission)s? (?:is |are )?(?:still )?needed\b"
    r"|\bneeds? (?:your|you to)\b|\bneed(?:ed)? from you\b|\bwaiting (?:on|for) you\b"
    r"|\bfor you to (?:decide|approve|choose)\b"
    r"|\bdecisions? for you\b|\byour (?:decision|approval|permission|go-ahead)\b", re.I)
NOTHING = re.compile(
    r"\b(?:nothing|no (?:decision|approval|action)s?)\b[^.?]*\b(?:needs?|needed|waiting|required)\b", re.I)
AGENT_MAIL = re.compile(r"orca orchestration|\[Agent mail")
EXCERPT = 500


def workspaces(project):
    """Every checkout of this repository, the main one first."""
    command = ["git", "-C", str(project), "worktree", "list", "--porcelain"]
    listed = subprocess.run(command, capture_output=True, text=True)
    if listed.returncode:
        raise ValueError("this folder is not in a Git repository")
    return [Path(line[9:]) for line in listed.stdout.splitlines() if line.startswith("worktree ")]


def spoken(content):
    if isinstance(content, str):
        return content
    kinds = (None, "text", "input_text", "output_text")
    parts = [part for part in content or [] if isinstance(part, dict) and part.get("type") in kinds]
    return "\n".join(part.get("text", "") for part in parts)


def entries(path):
    with path.open(encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                entry = json.loads(line)
            except ValueError:
                continue  # a chat still being written can end in half a line
            if isinstance(entry, dict):
                yield entry


def message(entry):
    """(speaker, text) for something said in either app's chat, else None."""
    body = entry.get("payload") if entry.get("type") == "response_item" else entry.get("message")
    if entry.get("isMeta") or entry.get("isSidechain") or not isinstance(body, dict):
        return None
    if body.get("role") not in ("user", "assistant"):
        return None
    text = spoken(body.get("content")).strip()
    machine = body["role"] == "user" and (text.startswith("<") or AGENT_MAIL.search(text))
    return None if not text or machine else (body["role"], text)


def question(path):
    """(time, excerpt) when the chat's last words ask the user something."""
    last = None
    for entry in entries(path):
        said = message(entry)
        if said:
            last = (*said, entry.get("timestamp", ""))
    if not last or last[0] != "assistant":
        return None
    lines = [line.strip() for line in last[1].split("\n") if not line.startswith("#")]  # headings pose, not ask
    asks = [line for line in lines if ASK.search(line) and (line.endswith("?") or not NOTHING.search(line))]
    excerpt = " / ".join(asks)
    return (last[2], excerpt if len(excerpt) <= EXCERPT else "..." + excerpt[-EXCERPT:]) if asks else None


def chats(folders, since):
    """(folder, app, file) for each recent chat a person can open."""
    home = Path.home()
    for folder in folders:
        saved = home / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(folder))
        yield from ((folder, "Claude", f) for f in saved.glob("*.jsonl") if f.stat().st_mtime >= since)
    roots = [Path(os.environ.get("CODEX_HOME", home / ".codex")) / "sessions", home / ".codex/sessions"]
    roots += (home / "Library/Application Support/orca/codex-accounts").glob("*/home/sessions")
    known, seen = {str(f) for f in folders}, set()
    for path in (p.resolve() for root in roots for p in root.rglob("*.jsonl")):
        if path in seen or path.stat().st_mtime < since:
            continue
        seen.add(path)
        about = next(entries(path), {}).get("payload") or {}
        background = about.get("thread_source", "user") != "user" or isinstance(about.get("source"), dict)
        if about.get("cwd") in known and not background:
            yield Path(about["cwd"]), "Codex", path


def when(stamp):
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone()
    except ValueError:
        return datetime.fromtimestamp(0, timezone.utc).astimezone()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", type=Path, default=Path.cwd(), help="any folder in the repository")
    parser.add_argument("--days", type=float, default=7, help="ignore chats untouched for longer (default 7)")
    args = parser.parse_args()
    try:
        folders = workspaces(args.project)
        read, found = 0, []
        for folder, app, path in chats(folders, time.time() - args.days * 86400):
            read += 1
            asked = question(path)
            if asked:
                found.append((when(asked[0]), folder.name, app, asked[1]))
    except (OSError, ValueError) as error:
        print(f"Chats not read: {error}", file=sys.stderr)
        return 2
    print(f"Workspaces: {len(folders)}. Chats from the last {args.days:g} days: {read}.")
    print(f"Possible questions: {len(found)}")
    for asked_at, name, app, excerpt in sorted(found, reverse=True):
        print(f"\n- {name} · {app} · {asked_at:%d %b %H:%M}\n  {excerpt}")
    print("\nNot covered: chats on other computers, deleted chats and removed workspaces.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
