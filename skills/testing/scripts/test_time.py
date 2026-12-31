#!/usr/bin/env python3
"""Show where a test run spends its time, from JUnit XML files and XCTest logs. Read-only.

    test_time.py RESULTS... [--workers N] [--wall SECONDS]

Names a group that sets the length of the run, a cost every test in a group repeats, idle workers, and tests that ran more than once.
Exit status: 0 nothing found, 1 something to fix, 2 the results could not be read.
"""

from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ElementTree
from collections import Counter, defaultdict
from pathlib import Path
from typing import NamedTuple

LEAST_SECONDS = 30  # a smaller saving is not worth a change
LEAST_TESTS = 5  # fewer tests do not show a repeated cost
XCTEST = re.compile(r"Test Case '-\[(?:\w+\.)?(\w+) (\w+)\]' (?:passed|failed|skipped) \(([\d.]+) seconds\)")


class Timed(NamedTuple):
    group: str
    name: str
    seconds: float


def read(path: Path) -> list[Timed]:
    """Every finished test in one results file."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if not text.lstrip("\ufeff \n\r\t").startswith("<"):
        return [Timed(group, name, float(seconds)) for group, name, seconds in XCTEST.findall(text)]
    found = []
    for case in ElementTree.fromstring(text.lstrip("\ufeff \n\r\t")).iter("testcase"):
        group = case.get("classname") or case.get("file") or path.stem
        found.append(Timed(group, case.get("name", ""), float((case.get("time") or "0").replace(",", ""))))
    return found


def repeated(seconds: list[float]) -> float:
    """What nearly every test in a group costs: the time that nine in ten of them reach."""
    return sorted(seconds)[len(seconds) // 10]


def group_findings(tests: list[Timed], workers: int, wall: float | None) -> list[str]:
    groups: dict[str, list[float]] = defaultdict(list)
    for test in tests:
        groups[test.group].append(test.seconds)
    share = sum(test.seconds for test in tests) / workers
    found = []
    for name, seconds in sorted(groups.items(), key=lambda item: -sum(item[1])):
        spent, floor = sum(seconds), repeated(seconds)
        spread = wall is not None and spent > wall  # one worker alone cannot do more than the run lasted
        if workers > 1 and not spread and spent - share >= LEAST_SECONDS:
            found.append(f"SETS THE LENGTH  {name}: {spent:.0f} s. An even split over {workers} workers is {share:.0f} s. "
                         "If one worker runs this group, spread its tests or make them cheaper.")
        if len(seconds) >= LEAST_TESTS and floor >= 1 and floor * (len(seconds) - 1) >= LEAST_SECONDS:
            found.append(f"REPEATED COST    {name}: nearly all of its {len(seconds)} tests take at least {floor:.1f} s, about "
                         f"{floor * len(seconds):.0f} s in all. If they repeat the same step, do it once and share the result.")
    return found


def run_findings(tests: list[Timed], workers: int, wall: float | None) -> list[str]:
    found = []
    total = sum(test.seconds for test in tests)
    if wall and workers > 1 and wall - total / workers >= LEAST_SECONDS and total / wall < workers / 2:
        found.append(f"IDLE WORKERS     On average {total / wall:.1f} tests ran at once with {workers} workers. "
                     "Look for one long group, a lock, or setup outside the tests.")
    times = Counter((test.group, test.name) for test in tests)
    again = sum(test.seconds for test in tests) - sum({(test.group, test.name): test.seconds for test in tests}.values())
    if again >= LEAST_SECONDS:
        found.append(f"RAN AGAIN        {sum(count > 1 for count in times.values())} tests ran more than once, {again:.0f} s in all. "
                     "Keep a repeat only if it checks something else.")
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("results", type=Path, nargs="+")
    parser.add_argument("--workers", type=int, default=1, help="tests that could run at once")
    parser.add_argument("--wall", type=float, help="seconds the whole run took")
    args = parser.parse_args(argv)
    if args.workers < 1:
        parser.error("--workers must be at least 1")
    try:
        each = {path: read(path) for path in args.results}
    except (OSError, ValueError, ElementTree.ParseError) as error:
        print(f"Could not read the results: {error}", file=sys.stderr)
        return 2
    if empty := [str(path) for path, tests in each.items() if not tests]:
        print(f"No finished test in: {', '.join(empty)}", file=sys.stderr)
        return 2
    tests = [test for found in each.values() for test in found]
    total = sum(test.seconds for test in tests)
    slowest = max(tests, key=lambda test: test.seconds)
    print(f"{len(tests)} tests, {total:.0f} s of test time. An even split over {args.workers} workers is {total / args.workers:.0f} s.")
    print(f"Slowest test: {slowest.group} {slowest.name}, {slowest.seconds:.1f} s.")
    found = group_findings(tests, args.workers, args.wall) + run_findings(tests, args.workers, args.wall)
    print("\n".join(found) if found else "No group sets the length of the run, and no large repeated cost was found.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
