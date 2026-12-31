#!/usr/bin/env python3
"""Show what a project's director is doing, read from its Orca chat. Read-only and local, except that --listen
saves this chat's ID in the project's Git folder.

The director is the chat in the workspace named Director that is titled as one, was started as one or has workers
reporting to it. Without such a chat it is the only one there that a person has talked to. Workers and the chat that runs
this script are left out. A cleared chat, or one too long to show how it began, could be the director too, so then none
is chosen. Use --chat to name one, or --read to see any one chat in the project.

Exit status: 0 a director chat was read, 1 there is none or it is unclear which one it is, 2 Orca or the project could not be read.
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
FROM_DIRECTOR = "From the director, not the user:"
MACHINE = re.compile(rf"\s*(?:<|# AGENTS\.md|─|{FROM_DIRECTOR})|.*(?:\[Agent mail|orca orchestration|dispatched worker)", re.S)
STARTED = re.compile(r"\s*(?:[$/]execute\s+)?[$/]director\b")
REPORT = re.compile(r"\((?:worker_done|escalation)\)")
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


def saved_advisor(project):
    """The local file that names the chat the director may write to. All checkouts of a project share it."""
    shared = run("git", "-C", str(project), "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    return Path(shared) / "info" / "advisor-chat"


def listen(project):
    """Save this chat as the one the director may write to. Failing only costs its news, never the reading."""
    mine = os.environ.get("ORCA_AGENT_SESSION_ID")
    problem = None if mine else "Orca did not name it"
    if mine:
        saved = saved_advisor(project)
        try:
            saved.parent.mkdir(exist_ok=True)
            saved.write_text(mine + "\n", encoding="utf-8")
        except OSError as error:
            problem = f"its name could not be saved ({type(error).__name__})"
    if problem:
        print(f"The director cannot write to this chat, because {problem}.\n")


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


def messages(chat):
    """(what was said lately, whether older messages were left out)"""
    found = orca("agent", "read", f"orca_session_id:{chat}", "--limit", "100")
    return [e for e in found["entries"] if e.get("text")], bool(found.get("limited"))


def conversation(said):
    """(the last thing a person said or None, everything the agent said lately)"""
    orders = [e["text"] for e in said if e.get("role") == "user" and not MACHINE.match(e["text"])]
    return (orders or [None])[-1], [e["text"] for e in said if e.get("role") == "assistant"]


def leads(row, said):
    """2 when a chat is titled as the director or has workers reporting to it, 1 when it only used the command, else 0."""
    heard = [e["text"] for e in said if e.get("role") == "user"]
    if re.match(r"\W*director\b", row["title"] or "", re.I) or any(map(REPORT.search, heard)):
        return 2
    return int(any(map(STARTED.match, heard)))


def find_director(chats, wanted=None):
    """(row or None, its last order, its replies, other rows that might be the director)

    Being the newest proves nothing, since the user may open a second chat in the same workspace. When more than one
    chat could be the director, none is chosen. An order sent to the wrong chat costs more than one question.
    """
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
    named, talked, blank, rest = [], [], [], []
    sure, hidden = False, False
    for row in rows:
        said, cut = messages(row["orcaSessionId"])
        found = (row, *conversation(said))
        sign = 2 if wanted else leads(row, said)
        if sign:
            named.append(found)
            sure = sure or sign == 2
        elif any("dispatched worker" in e["text"] for e in said if e.get("role") == "user"):
            continue
        elif not said:
            blank.append(found)  # new, or a director that was cleared
        elif found[1] or cut:
            talked.append(found)
            hidden = hidden or cut  # how this one began cannot be seen
        else:
            rest.append(found)
    pool = named or talked
    best = pool[0] if len(pool) == 1 and not blank and (sure or not (named and hidden)) else (None, None, [])
    return *best, [row for row, _, _ in named + talked + blank + rest if row is not best[0]]


def in_terminal(chats):
    """Agents in the director's workspace that run in a terminal, which these scripts cannot message."""
    return [row for row in chats if row["workspace"] == HEAD and row.get("kind", "chat") != "chat"]


def show(order, replies, count):
    print(f"\nLast order from a person: {short(order, 1500) if order else 'none seen in its recent messages'}")
    print("\nLatest replies, oldest first:")
    print("\n".join(f"- {short(text, 1500)}" for text in replies[-max(1, count):]) or "- none yet")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", type=Path, default=Path.cwd(), help="any folder in the repository")
    parser.add_argument("--chat", help="the director's chat ID, when it is not found by itself")
    parser.add_argument("--read", metavar="ID", help="show only this chat, such as a worker's")
    parser.add_argument("--listen", action="store_true", help="let the director send its news to the chat running this")
    parser.add_argument("--replies", type=int, default=4, help="how many of its replies to show (default 4)")
    args = parser.parse_args()
    try:
        if args.listen:
            listen(args.project)
        chats = project_chats(args.project)
        if args.read:
            wanted = args.read.removeprefix("orca_session_id:")
            if wanted not in {row["orcaSessionId"] for row in chats}:
                raise ValueError("that chat is not in this project")
            show(*conversation(messages(wanted)[0]), args.replies)
            return 0
        head, order, replies, others = find_director(chats, args.chat)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(f"Not read: {error if type(error) is ValueError else type(error).__name__}", file=sys.stderr)
        return 2
    if head:
        state = STATES.get(head["state"], head["state"])
        print(f"DIRECTOR · {head['agent']} · {state} · last active {when(head)}\nID: {head['orcaSessionId']}")
        if order or replies:
            show(order, replies, args.replies)
        else:
            print("\nThis chat is new or was cleared, so it says nothing yet. Use the project's own record.")
    else:
        print("It is unclear which chat is the director. Ask the user, then use --chat." if others else
              f"No director chat was found in a workspace named {HEAD}.")
    if others:
        print("\nOther chats in that workspace:")
        print("\n".join(f"- {short(row['title'], 80)} · {when(row)} · {row['orcaSessionId']}" for row in others))
    for row in in_terminal(chats):
        print(f"\nAn agent also runs in a terminal in that workspace, where it cannot be messaged: {short(row['title'], 80)}")
    working = [row for row in chats if row["state"] != "done" and row is not head]
    print(f"\nOther chats at work: {len(working)}")
    for row in working:
        print(f"- {row['workspace']} · {short(row['title'], 80)} · {STATES.get(row['state'], row['state'])}"
              f" · {row['orcaSessionId']}\n  {short(row['lastAssistantMessage'], 300)}")
    return 0 if head else 1


if __name__ == "__main__":
    sys.exit(main())
