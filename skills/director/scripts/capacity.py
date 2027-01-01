"""Say how much more building and testing this Mac can take now. Read-only.

It samples the processor for a few seconds and lists the builds and tests already running. A job that has just started
still looks idle, so a job counts for the cores it asked for or the cores in use, whichever is more.

Exit status: 0 there is room, 1 the Mac is full, 2 the load could not be read.
"""
import argparse
from pathlib import PurePath
import re
import subprocess
import sys

KEPT_FREE = 2  # cores left for whoever is using the Mac
TOOLS = {"pytest", "swift-build", "swift-test", "xcodebuild", "xctest", "Rscript", "cargo", "ninja", "make"}
CHECK = re.compile(r"(check|test)[\w-]*\.sh$")
ASKED = re.compile(r"\s(?:-n|-j|-jobs|--jobs|--numprocesses)[ =]?(auto|\d+)(?=\s|$)")
LOW_PRIORITY = 10  # a job this nice gives way to ordinary work


def read(*command):
    done = subprocess.run(command, capture_output=True, text=True, timeout=60)
    if done.returncode:
        raise ValueError(f"{command[0]} failed")
    return done.stdout


def idle_share(text):
    """The last sample counts: the first one top prints covers the time since the Mac started."""
    samples = re.findall(r"CPU usage:.*?([\d.]+)% idle", text)
    if len(samples) < 2:
        raise ValueError("top gave no processor reading")
    return float(samples[-1]) / 100


def tool(command):
    """The build or test tool a process runs, or None. Text inside a shell's -c argument does not count."""
    words = command.split()
    if "-m" in words[1:4] and "pytest" in words[2:5]:
        return "pytest"
    for word in words[:2]:
        name = PurePath(word).name
        if name in TOOLS or CHECK.search(name):
            return name
    return None


def asked_cores(command, cores):
    found = ASKED.search(command)
    if not found:
        return None
    return cores if found[1] == "auto" else max(1, int(found[1]))


def running(text, cores):
    """[(tool, time running, low priority, cores asked for)] for each outermost job."""
    rows = {}
    for line in text.splitlines():
        pid, parent, nice, elapsed, command = line.split(None, 4)
        rows[pid] = (parent, int(nice), elapsed, command)

    def ancestors(pid):
        seen = {pid}
        while (pid := rows[pid][0]) in rows and pid not in seen:
            seen.add(pid)
            yield pid

    jobs = {pid: 0 for pid, row in rows.items() if tool(row[3]) and not any(tool(rows[a][3]) for a in ancestors(pid))}
    asked = {pid: asked_cores(row[3], cores) for pid, row in rows.items() if tool(row[3])}
    for pid, count in asked.items():
        above = list(ancestors(pid))
        # A test may start builds of its own. They share what the job around them asked for.
        if count and not any(asked.get(a) for a in above):
            jobs[next(p for p in [pid, *above] if p in jobs)] += count
    return [(tool(rows[pid][3]), rows[pid][2], rows[pid][1] >= LOW_PRIORITY, count or 1) for pid, count in jobs.items()]


def room(cores, idle, jobs, pressure):
    used = max(cores * (1 - idle), sum(job[3] for job in jobs))
    return 0 if pressure > 1 else max(0, int(cores - KEPT_FREE - used))


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    try:
        cores, pressure = map(int, read("sysctl", "-n", "hw.ncpu", "kern.memorystatus_vm_pressure_level").split())
        idle = idle_share(read("top", "-l", "2", "-s", "4", "-n", "0"))
        jobs = running(read("ps", "-axww", "-o", "pid=,ppid=,nice=,etime=,command="), cores)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"The load could not be read: {error}", file=sys.stderr)
        return 2
    free = room(cores, idle, jobs, pressure)
    print(f"Room for {free} more cores of work." if free else "The Mac is full. Start no build or test now.")
    print(f"Processor: {idle:.0%} idle of {cores} cores, {KEPT_FREE} kept free. "
          f"Memory: {'normal' if pressure == 1 else 'short'}.")
    for name, elapsed, low, count in jobs:
        print(f"- {name}, running {elapsed}, {count} {'core' if count == 1 else 'cores'}{', low priority' if low else ''}")
    return 0 if free else 1


if __name__ == "__main__":
    sys.exit(main())
