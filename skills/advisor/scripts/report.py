#!/usr/bin/env python3
"""Send the project's advisor chat one message from the director, for the advisor to pass on to the user.

The advisor chat is the one that last ran look.py --listen for this project. The message is marked as the director's and
names the project, so that it is never taken for the user's own words or for another project's news. It also says where
the user answers questions, because a chat that was cleared still gets these messages but has lost the advisor skill.

Exit status: 0 the message was taken, 1 no advisor chat is listening, 2 it was not sent or its fate is unknown. The
director's own chat remains the place for the user's questions, whatever this returns.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys

from look import FROM_DIRECTOR, orca, saved_advisor
from tell import SEND_TIMEOUT

HOW_TO_READ = (
    "How to handle this: use the advisor skill, and load it first if this chat was cleared. The user answers any question "
    "above in the director's chat, not in this one. Tell them at once that it is waiting there, then give short "
    "background on it. Do not ask it again. If they answer here anyway, send their answer to the director at once, "
    "as that skill describes."
)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", type=Path, default=Path.cwd(), help="any folder in the repository")
    parser.add_argument("--file", type=Path, required=True, help="text file that holds the message")
    parser.add_argument("--retry", metavar="REQUEST", help="replay a send whose answer was lost. Never sends twice")
    args = parser.parse_args()
    try:
        text = args.file.read_text(encoding="utf-8").strip()
        if not text:
            raise ValueError("the message is empty")
        saved = saved_advisor(args.project)
        chat = saved.read_text(encoding="utf-8").strip() if saved.exists() else ""
        if chat and chat == os.environ.get("ORCA_AGENT_SESSION_ID"):
            raise ValueError("this chat is the advisor")
        found = orca("agent", "list")
        open_chats = {row["orcaSessionId"] for row in found["agents"] if row.get("kind", "chat") == "chat"}
        if chat not in open_chats:
            if found.get("truncated"):
                raise ValueError("Orca returned only part of its list")
            if args.retry:
                raise ValueError("the advisor chat has closed, and the first message may have arrived")
            print("Not sent: no advisor chat is listening.", file=sys.stderr)
            return 1
        options = ["--retry-request", args.retry] if args.retry else []
        message = f"{FROM_DIRECTOR}\nProject: {saved.parents[2].name}\n\n{text}\n\n{HOW_TO_READ}"
        sent = orca("agent", "send", f"orca_session_id:{chat}", f"--text={message}", *options, timeout=SEND_TIMEOUT)
        print(f"Sent to the advisor · {chat} · request {sent['receipt']['requestId']}")
        return 0
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(f"Not confirmed: {error if type(error) is ValueError else type(error).__name__}.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
