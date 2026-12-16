#!/usr/bin/env python3
"""Synchronize this repository's skills to Codex and Doubao."""
import argparse
import os
from pathlib import Path
import sys

SOURCE = Path(__file__).resolve().parent.parent
HOME = Path.home()
HOSTS = (
    HOME / ".codex/skills",
    HOME / ".claude/skills",
    HOME / "Library/Application Support/Doubao/Default/.doubao/agent_mode/workspace/.user_skills",
)


def target_of(link):
    return Path(os.path.abspath(link.parent / os.readlink(link)))


def plan(source, hosts):
    skills = {
        path.name: path for path in source.iterdir()
        if not path.name.startswith(".") and path.is_dir()
        and not path.is_symlink() and (path / "SKILL.md").is_file()
    }
    actions = []
    conflicts = []
    for host in hosts:
        for name, path in skills.items():
            link = host / name
            if link.is_symlink():
                if target_of(link) != path:
                    conflicts.append(str(link))
            elif os.path.lexists(link):
                conflicts.append(str(link))
            else:
                actions.append(("add", link, path))
        if host.is_dir():
            for link in host.iterdir():
                if link.is_symlink():
                    target = target_of(link)
                    # Only remove links owned by this repository.
                    if target.parent == source and link.name == target.name and link.name not in skills:
                        actions.append(("remove", link, target))
    return actions, conflicts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    actions, conflicts = plan(SOURCE, HOSTS)
    for operation, link, target in actions:
        print(f"{operation}: {link} -> {target}")
    for link in conflicts:
        print(f"Conflict, left untouched: {link}", file=sys.stderr)
    if conflicts:
        return 1
    if args.check:
        return int(bool(actions))
    if args.apply:
        for operation, link, target in actions:
            if operation == "add":
                link.parent.mkdir(parents=True, exist_ok=True)
                link.symlink_to(target, target_is_directory=True)
            else:
                if not link.is_symlink() or target_of(link) != target:
                    raise RuntimeError(f"Link changed during sync: {link}")
                link.unlink()
    if not actions:
        print("Host links are synchronized.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
