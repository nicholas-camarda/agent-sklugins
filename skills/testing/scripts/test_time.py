#!/usr/bin/env python3
"""Show where a test run spends its time, from JUnit XML files and XCTest logs. Read-only.

    test_time.py RESULTS... [--workers N] [--wall SECONDS]

Points to a group that may set the length of the run, a cost every test in a group may repeat, idle workers, and tests recorded more than once.
Times alone cannot prove a cause, so each finding says what to look at.
Exit status: 0 nothing met the limits, 1 something to look at, 2 some results are missing or could not be read.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
import xml.etree.ElementTree as ElementTree
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple

LEAST_SECONDS = 30  # a smaller saving is not worth a change
LEAST_TESTS = 5  # fewer tests do not show a repeated cost
MOST_WORKERS = 10_000
XCTEST_END = re.compile(r"Test Case '[^'\n]*' (?:passed|failed|skipped)")
XCTEST = re.compile(r"Test Case '(?:-\[([^\]\s]+) ([^\]\n]+)\]|([^'\s]+)\.([^'.\n]+))' (passed|failed|skipped) \((\d+(?:\.\d+)?) seconds\)")
SECONDS = re.compile(r"(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?(?:[eE][+-]?\d+)?")


class Timed(NamedTuple):
    group: str
    name: str
    seconds: float
    source: str = ""  # the suite and file, so that two tests with one name stay apart
    skipped: bool = False


def duration(text: str) -> float:
    """A time in seconds. A comma may only separate thousands, because 1,5 could mean two things."""
    if not SECONDS.fullmatch(text) or not math.isfinite(value := float(text.replace(",", ""))):
        raise ValueError(f"{text!r} is not a time in seconds")
    return value


def read_xctest(text: str) -> list[Timed]:
    found = [Timed(a or b, m or n, duration(seconds), skipped=end == "skipped") for a, m, b, n, end, seconds in XCTEST.findall(text)]
    if lost := len(XCTEST_END.findall(text)) - len(found):
        raise ValueError(f"{lost} finished tests have no readable time")
    return found


def read(path: Path) -> list[Timed]:
    """Every finished test in one results file. Raises ValueError rather than leave one out."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if not text.lstrip("\ufeff \n\r\t").startswith("<"):
        return read_xctest(text)
    root = ElementTree.fromstring(text.lstrip("\ufeff \n\r\t"))
    if root.tag not in ("testsuites", "testsuite"):
        raise ValueError(f"<{root.tag}> is not a JUnit report")
    found = []
    for suite in root.iter("testsuite"):
        for case in suite.findall("testcase"):
            group, name = case.get("classname") or case.get("file") or suite.get("name") or path.stem, case.get("name", "")
            skipped = case.find("skipped") is not None
            if not case.get("time") and not skipped:
                raise ValueError(f"{group} {name} has no time")
            found.append(Timed(group, name, duration(case.get("time") or "0"), f"{suite.get('name')} {case.get('file')}", skipped))
    if len(found) != sum(1 for _ in root.iter("testcase")):
        raise ValueError("some tests are outside a suite")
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
            found.append(f"MAY SET THE LENGTH  {name}: {spent:.0f} s. An even split over {workers} workers is {share:.0f} s. "
                         "Check whether one worker runs this whole group. If so, spread its tests or make them cheaper.")
        if len(seconds) >= LEAST_TESTS and floor >= 1 and floor * (len(seconds) - 1) >= LEAST_SECONDS:
            found.append(f"MAY REPEAT A COST   {name}: nearly all of its {len(seconds)} tests take at least {floor:.1f} s, about "
                         f"{floor * len(seconds):.0f} s in all. Check their setup. If they repeat the same step, do it once and share the result.")
    return found


def run_findings(tests: list[Timed], workers: int, wall: float | None) -> list[str]:
    found = []
    total = sum(test.seconds for test in tests)
    if wall and workers > 1 and wall - total / workers >= LEAST_SECONDS and total / wall < workers / 2:
        found.append(f"IDLE WORKERS        On average {total / wall:.1f} tests ran at once with {workers} workers. "
                     "Look for one long group, a lock, or setup outside the tests.")
    records: dict[tuple[str, str, str], list[float]] = defaultdict(list)
    for test in tests:
        if test.name and not test.skipped:
            records[test.source, test.group, test.name].append(test.seconds)
    again = [seconds for seconds in records.values() if len(seconds) > 1]
    extra = sum(sum(seconds) - max(seconds) for seconds in again)
    if extra >= LEAST_SECONDS:
        found.append(f"RECORDED AGAIN      {len(again)} tests have more than one result, at least {extra:.0f} s extra. Check whether "
                     "this is an unneeded rerun, a retry, a second setting, or one row for each assertion.")
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("results", type=Path, nargs="+")
    parser.add_argument("--workers", type=int, default=1, help="tests that could run at once")
    parser.add_argument("--wall", type=float, help="seconds the whole run took")
    args = parser.parse_args(argv)
    if not 1 <= args.workers <= MOST_WORKERS:
        parser.error(f"--workers must be from 1 to {MOST_WORKERS}")
    if args.wall is not None and not 0 < args.wall < math.inf:
        parser.error("--wall must be a number of seconds above 0")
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
    print(f"{len(tests)} results, {total:.0f} s of test time. An even split over {args.workers} workers is {total / args.workers:.0f} s.")
    print(f"Slowest test: {slowest.group} {slowest.name}, {slowest.seconds:.1f} s.")
    found = group_findings(tests, args.workers, args.wall) + run_findings(tests, args.workers, args.wall)
    print("\n".join(found) if found else "Nothing met the limits for a closer look.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
