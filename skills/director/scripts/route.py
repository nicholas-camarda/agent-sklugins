"""Check declared project and outcome evidence. Never infer authority or perform work."""

import argparse
import json
from pathlib import Path
import subprocess
import sys


ROUTES = {
    "academic": {"study": ["study"]},
    "software": {"software": ["software"]},
    "mixed": {"study": ["study"], "software": ["software"], "both": ["study", "software"]},
}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate profile key")
        result[key] = value
    return result


def profile_for(common):
    path = common / "info" / "director.json"
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("unexpected profile link")
    try:
        data = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    profile = json.loads(data, object_pairs_hook=unique_keys)
    if not isinstance(profile, dict) or set(profile) != {"version", "project", "roles", "constraints"}:
        raise ValueError("unexpected profile format")
    if type(profile["version"]) is not int or profile["version"] != 1:
        raise ValueError("unsupported profile version")
    roles = profile["roles"]
    rules = profile["constraints"]
    if not isinstance(roles, dict) or not roles or not isinstance(rules, list):
        raise ValueError("invalid roles or constraints")
    if not all(isinstance(s, str) and s.strip() for s in [*roles, *roles.values(), *rules]):
        raise ValueError("expected nonempty text")
    return profile


def select(project, outcome, profile):
    if profile is not None and profile["project"] != project:
        raise ValueError("profile and project evidence disagree")
    paths = ROUTES.get(project, {}).get(outcome)
    if not paths:
        raise ValueError("missing or conflicting evidence for project and outcome")
    return {"workflows": paths, "profile": profile, "authority": "none"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, choices=[*ROUTES, "unknown"])
    parser.add_argument("--outcome", required=True, choices=["study", "software", "both", "unknown"])
    args = parser.parse_args()
    try:
        common = subprocess.check_output(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], text=True
        ).rstrip("\n")
        result = select(args.project, args.outcome, profile_for(Path(common)))
    except (ValueError, OSError, subprocess.CalledProcessError, RecursionError) as exc:
        print(f"Hold routing. Check project guidance and profile ({type(exc).__name__}).", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
