#!/usr/bin/env python3
"""Send the project's director one message as the user's own words, then print its reply.

It finds the director the way look.py does and refuses a chat that is a worker or belongs to another project. With
--start it opens a new director chat instead, unless there already is one.

Exit status: 0 the message was taken, 1 there is no director or it is unclear which chat it is, 2 it was not sent, was
refused or its fate is unknown.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "sitrep" / "scripts"))

from look import conversation, find_director, in_terminal, messages, orca, project_chats, short
from phases import text_problems  # one rule, shared with the tracker check and the GitHub sender

SEND_TIMEOUT = 120  # a send cut short leaves no request ID to replay it with
LOST = {"refused": "The director's chat refused the message, so it was not read.",
        "fenced": "The director's chat was cleared or replaced before it read the message."}


def fate(request, wait):
    """(status, outcome) of the turn that took the message. Orca exits nonzero for every status except done."""
    command = [os.environ.get("ORCA_CLI_COMMAND") or "orca", "agent", "wait", request, "--timeout", str(wait), "--json"]
    done = subprocess.run(command, capture_output=True, text=True, timeout=wait + 15)
    result = json.loads(done.stdout)["result"]
    return result["status"], result.get("outcome")


def copies(said, text):
    """Where this exact message appears."""
    return [i for i, e in enumerate(said) if e.get("role") == "user" and e["text"].split() == text.split()]


def replies(chat, text, before):
    """What the director said after this message, or None when no copy beyond the `before` earlier ones is in view."""
    said, _ = messages(chat)
    same = copies(said, text)
    return conversation(said[same[-1] + 1:])[1] if len(same) > before else None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", type=Path, default=Path.cwd(), help="any folder in the repository")
    parser.add_argument("--file", type=Path, required=True, help="text file that holds the message")
    parser.add_argument("--chat", help="the director's chat ID, when it is not found by itself")
    parser.add_argument("--now", action="store_true", help="interrupt its current turn")
    parser.add_argument("--retry", metavar="REQUEST", help="replay a send whose answer was lost. Never sends twice")
    parser.add_argument("--start", metavar="AGENT", help="open a director chat with this agent: codex or claude")
    parser.add_argument("--workspace", default="name:Director", help="where --start opens it (default name:Director)")
    parser.add_argument("--wait", type=int, default=45, help="seconds to wait for a reply (default 45)")
    args = parser.parse_args()
    try:
        text = args.file.read_text(encoding="utf-8").strip()
        if not text:
            raise ValueError("the message is empty")
        problems = text_problems(text)
        if problems:
            print(f"Not sent: {problems[0]}.", file=sys.stderr)
            return 2
        chats = project_chats(args.project)
        head, _, _, others = find_director(chats, args.chat)
        if args.start:
            if head:
                raise ValueError(f"there already is a director chat, {head['orcaSessionId']}")
            if others:
                raise ValueError("a chat in the Director workspace may already be the director. Ask the user which")
            if in_terminal(chats):
                raise ValueError("an agent already runs in a terminal in the Director workspace. Ask the user about it")
            opened = orca("agent", "launch", "--agent", args.start, "--worktree", args.workspace, "--surface", "chat",
                          f"--prompt={text}", timeout=SEND_TIMEOUT)
            print(f"Started a director chat · {opened['outcome'].get('sessionId')}")
            return 0
        if not head:
            print("Not sent: " + ("it is unclear which chat is the director. Ask the user, then use --chat."
                                  if others else "no director chat was found."), file=sys.stderr)
            return 1
        chat = head["orcaSessionId"]
        options = (["--now"] if args.now else []) + (["--retry-request", args.retry] if args.retry else [])
        before = 0 if args.retry else len(copies(messages(chat)[0], text))
        # As --text=, so that a message starting with -- is not read as an option.
        sent = orca("agent", "send", f"orca_session_id:{chat}", f"--text={text}", *options, timeout=SEND_TIMEOUT)
        request = sent["receipt"]["requestId"]
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        reason = error if type(error) is ValueError else type(error).__name__
        print(f"Not confirmed: {reason}. Look at the director's chat before trying again.", file=sys.stderr)
        return 2
    print(f"Sent to {short(head['title'], 80)} · {chat} · request {request}")
    try:
        status, outcome = fate(request, max(1, min(args.wait, 600)))
        if status not in ("done", "shared", "timed_out"):
            print(LOST.get(status, "Orca cannot tell what became of the message. Look at the chat before trying again."),
                  file=sys.stderr)
            return 2
        new = replies(chat, text, before)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        print("The message was taken, but the chat could not be read afterwards.")
        return 0
    if status == "done":
        heading = "Reply:" if outcome == "success" else f"Its turn ended without a full answer ({outcome or 'no outcome given'})."
    elif status == "shared":
        heading = "The message joined a turn already under way. Said since then, perhaps about other work:"
    else:
        heading = "It has not finished with the message, or not started. Said since then, perhaps about earlier work:"
    print(f"\n{heading}")
    if new is None:
        print("The message is not in the chat's recent history, so no reply can be shown. Use look.py to read the chat.")
    else:
        print("\n".join(f"- {short(line, 1500)}" for line in new[-4:]) or "- nothing yet")
    return 0


if __name__ == "__main__":
    sys.exit(main())
