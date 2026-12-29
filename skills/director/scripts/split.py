"""Plan a Claude/Codex headcount. Never launch agents or infer permission."""
import argparse
from fractions import Fraction
import json


def split(share, total, codex_only, claude_only=0):
    if not 0 <= share <= 1 or min(total, codex_only, claude_only) < 0:
        raise ValueError("Use a share from 0 to 1 and nonnegative counts.")
    if codex_only + claude_only > total:
        raise ValueError("Fixed assignments exceed the roster.")
    # Nearest headcount, with exact ties favoring Codex.
    target = share * total
    whole, remainder = divmod(target, 1)
    requested = whole + (remainder > Fraction(1, 2))
    claude = max(claude_only, min(requested, total - codex_only))
    return {"requested_claude": requested, "claude": claude, "codex": total - claude}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--claude-share", type=Fraction, required=True, help="e.g. 3/4 or 0.75")
    parser.add_argument("--total", type=int, required=True)
    parser.add_argument("--codex-only", type=int, required=True)
    parser.add_argument("--claude-only", type=int, default=0)
    args = parser.parse_args()
    try:
        print(json.dumps(split(args.claude_share, args.total, args.codex_only, args.claude_only)))
    except ValueError as error:
        parser.error(str(error))
