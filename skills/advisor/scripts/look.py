#!/usr/bin/env python3
"""Show what a project's director is doing, read from its Orca chat. Read-only and local.

The director is the chat in the workspace named Director that a person last gave an order. Active workers and the chat
that runs this script are left out. Use --chat to name another one, or --read to see any one chat in the project.

Exit status: 0 a director chat was read, 1 there is none, 2 Orca or the project could not be read.
"""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HEAD = "Director"
MACHINE = re.compile(r"\s*(?:<|# AGENTS\.md|─)|.*(?:\[Agent mail|orca orchestration|dispatched worker)", re.S)
STATES = {"done": "between replies (its workers may still be running)", "permission": "waiting for an approval"}


def run(*command, timeout=45):
    done = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    if done.returncode:
        what = f"{Path(command[0]).name} {' '.join(command[1:3])}"
        raise ValueError(f"{what} failed: {short(done.stderr or done.stdout, 500)}")
    return done.stdout


def orca(*args, timeout=45):
    command = os.environ.get("ORCA_CLI_COMMAND") or "orca"
    return json.loads(run(command, *args, "--json", timeout=timeout))["result"]


def short(text, limit):
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[:limit] + " [...]"


def when(row):
    return f"{datetime.fromtimestamp(int(row['updatedAt']) / 1000):%d %b %H:%M}"


def project_chats(project):
    """Chats in this repository's checkouts, newest first, without the one asking."""
    listed = run("git", "-C", str(project), "worktree", "list", "--porcelain").splitlines()
    folders = {line[9:] for line in listed if line.startswith("worktree ")}
    found = orca("agent", "list")
    if found.get("truncated"):
        raise ValueError("Orca returned only part of its list")
    mine = os.environ.get("ORCA_AGENT_SESSION_ID")
    rows = [row for row in found["agents"]
            if row["worktreeId"].partition("::")[2] in folders and row["orcaSessionId"] != mine]
    return sorted(rows, key=lambda row: int(row["updatedAt"]), reverse=True)


def active_workers():
    """Chat IDs that a coordinator is supervising now."""
    found = orca("orchestration", "worker-list", "--terminal-state", "active", "--full", "--limit", "100")
    return {str((worker.get("resource") or {}).get("endpointIncarnation")).partition(":")[2]
            for worker in found["workers"]}


def conversation(chat):
    """(the last thing a person said or None, everything the agent said lately)"""
    said = [e for e in orca("agent", "read", f"orca_session_id:{chat}", "--limit", "100")["entries"] if e.get("text")]
    orders = [e["text"] for e in said if e.get("role") == "user" and not MACHINE.match(e["text"])]
    return (orders or [None])[-1], [e["text"] for e in said if e.get("role") == "assistant"]


def find_director(chats, wanted=None):
    """(row or None, its last order, its replies, other possible rows)"""
    if wanted:
        rows = [row for row in chats if row["orcaSessionId"] == wanted.removeprefix("orca_session_id:")]
        if not rows:
            raise ValueError("that chat is not in this project")
    else:
        rows = [row for row in chats if row["workspace"] == HEAD and row.get("kind", "chat") == "chat"]
    workers = active_workers() if rows else set()
    rows = [row for row in rows if row["orcaSessionId"] not in workers]
    if wanted and not rows:
        raise ValueError("that chat is a worker, not the director")
    read = [(row, *conversation(row["orcaSessionId"])) for row in rows[:5]]
    read = [found for found in read if found[1] or found[2]]  # a cleared chat holds nothing
    best = next((found for found in read if found[1]), read[0] if read else (None, None, []))
    return *best, [row for row, _, _ in read if row is not best[0]]


def show(order, replies, count):
    print(f"\nLast order from a person: {short(order, 1500) if order else 'none seen in its recent messages'}")
    print("\nLatest replies, oldest first:")
    print("\n".join(f"- {short(text, 1500)}" for text in replies[-max(1, count):]) or "- none yet")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", type=Path, default=Path.cwd(), help="any folder in the repository")
    parser.add_argument("--chat", help="the director's chat ID, when it is not found by itself")
    parser.add_argument("--read", metavar="ID", help="show only this chat, such as a worker's")
    parser.add_argument("--replies", type=int, default=4, help="how many of its replies to show (default 4)")
    args = parser.parse_args()
    try:
        chats = project_chats(args.project)
        if args.read:
            wanted = args.read.removeprefix("orca_session_id:")
            if wanted not in {row["orcaSessionId"] for row in chats}:
                raise ValueError("that chat is not in this project")
            show(*conversation(wanted), args.replies)
            return 0
        head, order, replies, others = find_director(chats, args.chat)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(f"Not read: {error if type(error) is ValueError else type(error).__name__}", file=sys.stderr)
        return 2
    if head:
        state = STATES.get(head["state"], head["state"])
        print(f"DIRECTOR · {head['agent']} · {state} · last active {when(head)}\nID: {head['orcaSessionId']}")
        show(order, replies, args.replies)
    else:
        print(f"No director chat was found in a workspace named {HEAD}.")
    if others:
        print("\nOther chats in that workspace. If one of these is the real director, use --chat:")
        print("\n".join(f"- {short(row['title'], 80)} · {when(row)} · {row['orcaSessionId']}" for row in others))
    working = [row for row in chats if row["state"] != "done" and row is not head]
    print(f"\nOther chats at work: {len(working)}")
    for row in working:
        print(f"- {row['workspace']} · {short(row['title'], 80)} · {STATES.get(row['state'], row['state'])}"
              f" · {row['orcaSessionId']}\n  {short(row['lastAssistantMessage'], 300)}")
    return 0 if head else 1


if __name__ == "__main__":
    sys.exit(main())
