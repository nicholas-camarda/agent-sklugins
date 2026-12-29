#!/usr/bin/env python3
"""Ask live Claude Code or Codex sessions each prompt in tests/skill_triggers.tsv and see which skill they load.

This spends subscription usage and is never run by the tests. Every session starts in a throwaway
repository holding a made-up project, without a remote. Claude gets only the Skill tool; Codex gets a
read-only sandbox, no MCP servers and no connected apps. A session is stopped as soon as it loads a skill or tries to act.

The shared working-agreement skill, which global instructions load first, is not counted as a choice.
Prompts that name a skill in the client's own syntax (/name in Claude Code, $name in Codex) are left
out, because the client loads those itself.

Codex 0.180 shows its model only skill names unless `omit_skill_descriptions = false` is set under
[features] in its config.toml. --show-descriptions turns descriptions on for the test sessions, so a
wording change can be judged. Without it, the result shows what a default Codex session does.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLAUDE = ["claude", "-p", "--tools", "Skill", "--strict-mcp-config", "--no-session-persistence"]
CLAUDE += ["--output-format", "stream-json", "--verbose"]
CODEX = ["codex", "exec", "--json", "--ephemeral", "--sandbox", "read-only", "--ignore-user-config"]
CODEX += ["--disable", "apps"]
SHOW_DESCRIPTIONS = ["--disable", "omit_skill_descriptions"]
SHARED_SKILL = "working-agreement"
TYPED_COMMAND = {"claude": re.compile(r"^/[a-z]"), "codex": re.compile(r"^/[a-z]|\$[a-z]")}
PROJECT = {
    "README.md": "# Reaction times\n\nA made-up survival analysis. The plan and results so far are in PLAN.md.\n",
    "PLAN.md": (
        "# Plan\n\n1. Clean the synthetic data. Accept when no row is lost. Done: 200 of 200 rows kept.\n"
        "2. Fit the model. Accept when diagnostics are reported. Done: no diagnostics yet.\n"
    ),
}
SKILL_FILE = re.compile(r"skills/([a-z0-9-]+)/SKILL\.md")


def read_prompts(table: Path) -> list[tuple[str, str]]:
    """Return (prompt, expected skill or "none") rows."""
    rows = [line.split("\t") for line in table.read_text(encoding="utf-8").splitlines()[1:] if line.strip()]
    return [(prompt, expected) for prompt, expected in rows]


def claude_choice(event: dict) -> str | None:
    """Return the skill a Claude event loads."""
    if event.get("type") != "assistant":
        return None
    for block in event["message"].get("content", []):
        if block.get("type") == "tool_use" and block.get("name") == "Skill":
            name = str(block["input"].get("skill"))
            return None if name == SHARED_SKILL else name
    return None


def codex_choice(event: dict) -> str | None:
    """Return the skill whose instructions a Codex event reads, or the unexpected action it takes."""
    item = event.get("item", {})
    if item.get("type") == "command_execution":
        read = [name for name in SKILL_FILE.findall(item.get("command", "")) if name != SHARED_SKILL]
        return read[0] if read else None
    if item.get("type") in {"mcp_tool_call", "file_change", "collab_tool_call"}:
        return f"action:{item['type']}"
    return None


def events(stream: Iterator[str]) -> Iterator[dict]:
    for line in stream:
        if line.startswith("{"):
            yield json.loads(line)


def ask(client: str, options: list[str], prompt: str, seconds: int) -> str:
    """Return the first skill loaded, "none" when the session ends without one, or an error."""
    base, choose = (CLAUDE, claude_choice) if client == "claude" else (CODEX, codex_choice)
    command = [*base, *options, "--", prompt]
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(["git", "init", "-q", folder], check=True)
        for name, text in PROJECT.items():
            Path(folder, name).write_text(text, encoding="utf-8")
        proc = subprocess.Popen(
            command, cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True
        )
        timed_out = threading.Event()
        timer = threading.Timer(seconds, lambda: (timed_out.set(), proc.kill()))
        timer.start()
        try:
            chosen = next((name for name in map(choose, events(proc.stdout)) if name), None)
            if chosen:
                return chosen
            return "timeout" if timed_out.is_set() else "none" if proc.wait() == 0 else f"error:{proc.returncode}"
        finally:
            timer.cancel()
            proc.kill()
            proc.wait()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("client", choices=["claude", "codex"])
    parser.add_argument("--model", help="model to test (default: the client's own default)")
    parser.add_argument("--table", type=Path, default=ROOT / "tests" / "skill_triggers.tsv")
    parser.add_argument("--one-per-skill", action="store_true", help="test one prompt per skill plus every 'none' row")
    parser.add_argument("--show-descriptions", action="store_true", help="Codex only: show skill descriptions")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--seconds", type=int, default=90, help="time limit for each prompt")
    args = parser.parse_args()
    if args.show_descriptions and args.client != "codex":
        parser.error("--show-descriptions applies only to codex")
    options = [*(["--model", args.model] if args.model else []), *(SHOW_DESCRIPTIONS if args.show_descriptions else [])]
    rows = read_prompts(args.table)
    rows = [row for row in rows if not TYPED_COMMAND[args.client].search(row[0])]
    if args.one_per_skill:
        rows = [row for i, row in enumerate(rows) if row[1] == "none" or row[1] not in {r[1] for r in rows[:i]}]
    with ThreadPoolExecutor(args.workers) as pool:
        found = list(pool.map(lambda row: ask(args.client, options, row[0], args.seconds), rows))
    for (prompt, expected), actual in zip(rows, found):
        print(f"{'ok  ' if actual == expected else 'MISS'} expected={expected} got={actual} | {prompt}")
    matched = sum(actual == expected for (_, expected), actual in zip(rows, found))
    print(f"{matched} of {len(rows)} prompts matched")
    return 0 if matched == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
