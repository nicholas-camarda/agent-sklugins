#!/usr/bin/env python3
"""Symlink the skills in this repository into the user-level skill folders.

Codex reads ~/.agents/skills and Claude Code reads ~/.claude/skills. Each skill
directory under skills/ is linked into both, so edits in the repository are live
and no installed copy can go stale.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

TARGET_DIRS = (Path(".agents") / "skills", Path(".claude") / "skills")


def frontmatter_name(skill_md: Path) -> str | None:
    """Return the `name` value from a SKILL.md frontmatter block, or None."""
    lines = skill_md.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:]:
        if line.strip() == "---":
            return None
        if line.startswith("name:"):
            return line.split(":", 1)[1].strip()
    return None


def discover_skills(source_root: Path) -> list[dict[str, Any]]:
    """List skill directories under skills/ that contain a SKILL.md."""
    skills_dir = source_root / "skills"
    skills = []
    for child in sorted(skills_dir.iterdir(), key=lambda path: path.name):
        skill_md = child / "SKILL.md"
        if not skill_md.is_file():
            continue
        if frontmatter_name(skill_md) != child.name:
            raise ValueError(f"{skill_md} frontmatter name must equal its directory name {child.name!r}")
        script = child / "scripts" / (child.name.replace("-", "_") + ".py")
        skills.append({"name": child.name, "root": child.resolve(), "script": script if script.is_file() else None})
    if not skills:
        raise ValueError(f"No skills discovered under {skills_dir}")
    return skills


def select_skills(skills: list[dict[str, Any]], names: list[str] | None) -> list[dict[str, Any]]:
    """Restrict to the named skills; unknown names are an error."""
    if not names:
        return skills
    selected = [skill for skill in skills if skill["name"] in set(names)]
    missing = sorted(set(names) - {skill["name"] for skill in selected})
    if missing:
        raise ValueError(f"Unknown skills requested: {', '.join(missing)}")
    return selected


def same_tree(left: Path, right: Path) -> bool:
    """True when two directories hold the same relative files with identical bytes."""
    def files(root: Path) -> dict[str, bytes]:
        return {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*"))
            if path.is_file() and "__pycache__" not in path.parts
        }

    return files(left) == files(right)


def plan_link(skill: dict[str, Any], target_root: Path, chained_via: Path | None = None) -> str:
    """Decide what linking one skill would do, without changing anything.

    An existing link to the same skill is left alone, and a link that only reaches it through
    `chained_via` (the shared skills folder) is re-pointed directly at the repository. A real directory is replaced only when it is
    identical to the repository copy. Anything else is refused so no local edits are lost.
    """
    link = target_root / skill["name"]
    if link.is_symlink():
        if link.resolve() == skill["root"]:
            return "already-linked"
        hop = Path(os.path.normpath(link.parent / os.readlink(link)))
        if chained_via is not None and hop == chained_via / skill["name"]:
            return "relinked-from-chain"
        raise ValueError(f"{link} is a symlink to {link.resolve()}, not to {skill['root']}")
    if link.exists():
        if not link.is_dir() or not same_tree(link, skill["root"]):
            raise ValueError(f"{link} exists and differs from {skill['root']}; move it aside first")
        return "replaced-identical-copy"
    return "linked"


def apply_link(skill: dict[str, Any], target_root: Path, action: str) -> None:
    """Carry out a planned link."""
    if action == "already-linked":
        return
    link = target_root / skill["name"]
    if action == "relinked-from-chain":
        link.unlink()
    elif action == "replaced-identical-copy":
        for path in sorted(link.rglob("*"), reverse=True):
            path.unlink() if path.is_file() or path.is_symlink() else path.rmdir()
        link.rmdir()
    target_root.mkdir(parents=True, exist_ok=True)
    link.symlink_to(skill["root"], target_is_directory=True)


def stale_links(target_root: Path, source_root: Path, skill_names: set[str]) -> list[str]:
    """List links in target_root that point into this repo's skills/ folder for a skill that no longer exists."""
    if not target_root.is_dir():
        return []
    skills_dir = (source_root / "skills").resolve()
    stale = []
    for link in sorted(target_root.iterdir()):
        if not link.is_symlink() or link.name in skill_names:
            continue
        target = Path(os.readlink(link))
        target = target if target.is_absolute() else (link.parent / target)
        if target.parent.resolve() == skills_dir:
            stale.append(link.name)
    return stale


def validate_skills(skills: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Run each skill's own `validate` command; skills without a helper script pass on frontmatter alone."""
    results = []
    for skill in skills:
        if skill["script"] is None:
            results.append({"skill": skill["name"], "passed": True, "checks": []})
            continue
        proc = subprocess.run(
            [sys.executable, str(skill["script"]), "validate"], check=True, capture_output=True, text=True
        )
        payload = json.loads(proc.stdout)
        if not isinstance(payload, dict):
            raise ValueError(f"Validation for {skill['name']} returned a non-object payload")
        results.append(payload)
    return results


def install_skills(
    *,
    source_root: Path,
    home_root: Path,
    skill_names: list[str] | None = None,
    run_validate: bool = True,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Validate the selected skills, plan every link, then apply them only if the whole plan is allowed."""
    source_root = source_root.expanduser().resolve()
    # In a linked worktree .git is a file, wherever the folder is (.claude/worktrees/, ~/orca/workspaces/, ...).
    if (source_root / ".git").is_file() or (".claude" in source_root.parts and "worktrees" in source_root.parts):
        raise ValueError(f"{source_root} is a temporary worktree; install from the main checkout")
    home_root = home_root.expanduser().resolve()
    skills = select_skills(discover_skills(source_root), skill_names)

    validation_results = validate_skills(skills) if run_validate else []
    all_valid = all(result.get("passed") is not False for result in validation_results)

    actions: dict[str, dict[str, str]] = {}
    if all_valid:
        shared_root = home_root / TARGET_DIRS[0]
        planned = {
            home_root / target: {
                skill["name"]: plan_link(skill, home_root / target, None if target == TARGET_DIRS[0] else shared_root)
                for skill in skills
            }
            for target in TARGET_DIRS
        }
        names = {skill["name"] for skill in skills}
        pruned = {} if skill_names else {
            target_root: stale_links(target_root, source_root, names) for target_root in planned
        }
        if not dry_run:
            for target_root, plan in planned.items():
                for skill in skills:
                    apply_link(skill, target_root, plan[skill["name"]])
                for name in pruned.get(target_root, []):
                    (target_root / name).unlink()
        actions = {str(target_root): plan for target_root, plan in planned.items()}
        for target_root, names_removed in pruned.items():
            for name in names_removed:
                actions[str(target_root)][name] = "removed-stale-link"

    return {
        "command": "install",
        "status": "ok" if all_valid else "failed",
        "source_root": str(source_root),
        "home_root": str(home_root),
        "skills": [skill["name"] for skill in skills],
        "actions": actions,
        "validation_results": validation_results,
        "all_validations_passed": all_valid,
        "dry_run": bool(dry_run),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Symlink repository skills into ~/.agents/skills and ~/.claude/skills.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    install = subparsers.add_parser("install", help="validate and link skills into the user-level skill folders")
    install.add_argument("--source-root", default=str(Path(__file__).resolve().parents[1]))
    install.add_argument("--home", default=str(Path.home()))
    install.add_argument("--skill", action="append", dest="skills", default=[])
    install.add_argument("--skip-validate", action="store_true")
    install.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    payload = install_skills(
        source_root=Path(args.source_root),
        home_root=Path(args.home),
        skill_names=args.skills or None,
        run_validate=not args.skip_validate,
        dry_run=bool(args.dry_run),
    )
    json.dump(payload, sys.stdout, indent=2)
    sys.stdout.write("\n")
    if payload["status"] != "ok":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
