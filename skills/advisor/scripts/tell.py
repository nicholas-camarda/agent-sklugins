#!/usr/bin/env python3
"""Send the project's director one message as the user's own words, then print its reply.

It finds the director the way look.py does and refuses a chat that is a worker or belongs to another project. With
--start it opens a new director chat instead, unless there already is one.

Exit status: 0 the message was taken, 1 there is no director or it is unclear which chat it is, 2 it was not sent or its fate is unknown.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from look import conversation, find_director, messages, orca, project_chats, short


def reply(chat, request, before, wait):
    """What the director said after the message, giving it up to `wait` seconds to finish."""
    try:
        ended = orca("agent", "wait", request, "--timeout", str(wait), timeout=wait + 15).get("status") == "done"
    except (ValueError, subprocess.SubprocessError):  # still running or queued when the time ran out
        ended = False
    said = conversation(messages(chat))[1]
    new = said[len(said) - said[::-1].index(before):] if before in said else said
    return ended, new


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
        head, _, said, others = find_director(project_chats(args.project), args.chat)
        if args.start:
            if head:
                raise ValueError(f"there already is a director chat, {head['orcaSessionId']}")
            opened = orca("agent", "launch", "--agent", args.start, "--worktree", args.workspace, "--surface", "chat",
                          "--prompt", text)
            print(f"Started a director chat · {opened['outcome'].get('sessionId')}")
            return 0
        if not head:
            print("Not sent: " + ("it is unclear which chat is the director. Ask the user, then use --chat."
                                  if others else "no director chat was found."), file=sys.stderr)
            return 1
        chat = head["orcaSessionId"]
        options = (["--now"] if args.now else []) + (["--retry-request", args.retry] if args.retry else [])
        sent = orca("agent", "send", f"orca_session_id:{chat}", text, *options)
        request = sent["receipt"]["requestId"]
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        reason = error if type(error) is ValueError else type(error).__name__
        print(f"Not confirmed: {reason}. Look at the director's chat before trying again.", file=sys.stderr)
        return 2
    print(f"Sent to {short(head['title'], 80)} · {chat} · request {request}")
    try:
        ended, new = reply(chat, request, said[-1] if said else None, max(1, min(args.wait, 600)))
    except (ValueError, KeyError, subprocess.SubprocessError, json.JSONDecodeError):
        print("The message was taken, but the chat could not be read afterwards.")
        return 0
    print("\nReply so far:" if new and not ended else "\nReply:" if new else "\nNo reply yet. It may still be busy.")
    print("\n".join(f"- {short(line, 1500)}" for line in new[-4:]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
