#!/usr/bin/env python3
"""Hold a repository to one open migration per system, and to finishing it.

A migration plan is a Markdown file in the plans directory (default docs/plans)
whose frontmatter has a `system:` key. It also lists, under `retires:`, the
path globs where the old way lives:

    ---
    title: Move sessions from KV to D1
    status: active
    system: sessions
    retires: [src/sessions/kv/**, migrations/kv-*.sql]
    ---

A plan is open until its status is done, dropped or complete. The check fails
when two open plans name the same system, when an open plan lacks `retires:`,
and when a plan marked finished still has tracked files under `retires:`.

Usage:
  migrations.py [repo] [--plans docs/plans]      check every plan
  migrations.py [repo] --finished PLAN            is this one ready to close?
Exit 0 clean, 1 on a failure.
"""
import argparse
import fnmatch
import os
import subprocess
import sys

CLOSED = {"done", "dropped", "complete", "completed"}


def frontmatter(text):
    """Read the flat YAML subset plans use: scalars and lists, inline or as `- item` lines."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    data, key = {}, None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if line.startswith((" ", "\t")) and line.strip().startswith("- ") and key:
            if not isinstance(data.get(key), list):
                data[key] = []
            data[key].append(clean(line.strip()[2:]))
            continue
        if ":" not in line or line.startswith("#"):
            continue
        key, value = line.split(":", 1)
        key, value = key.strip(), value.split(" #")[0].strip()
        if value.startswith("[") and value.endswith("]"):
            data[key] = [clean(v) for v in value[1:-1].split(",") if v.strip()]
        else:
            data[key] = clean(value) if value else []
    return data


def clean(value):
    return value.strip().strip("'\"`")


def tracked_files(repo):
    """Files git tracks, or every file when the directory is not a git repository."""
    result = subprocess.run(["git", "-C", repo, "ls-files", "-z"], capture_output=True)
    if result.returncode == 0:
        return [p for p in result.stdout.decode("utf-8").split("\0") if p]
    found = []
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d != ".git"]
        found += [os.path.relpath(os.path.join(root, f), repo) for f in files]
    return sorted(found)


def read_plans(repo, plans_dir):
    plans = []
    root = os.path.join(repo, plans_dir)
    if not os.path.isdir(root):
        return plans
    for name in sorted(os.listdir(root)):
        if not name.endswith(".md"):
            continue
        rel = os.path.join(plans_dir, name)
        with open(os.path.join(repo, rel), encoding="utf-8") as handle:
            meta = frontmatter(handle.read())
        if meta.get("system"):
            plans.append((rel, meta))
    return plans


def as_list(value):
    if isinstance(value, list):
        return value
    return [value] if value else []


def leftovers(repo, plan_path, meta):
    globs = as_list(meta.get("retires"))
    return [p for p in tracked_files(repo)
            if p != plan_path and any(fnmatch.fnmatch(p, g) for g in globs)]


def check(repo, plans_dir):
    problems, open_by_system = [], {}
    for path, meta in read_plans(repo, plans_dir):
        status = str(meta.get("status") or "").lower()
        if status in CLOSED:
            if status != "dropped":
                for left in leftovers(repo, path, meta):
                    problems.append(f"{path}: marked {status}, but {left} is still here. Finish the migration "
                                    f"(delete what `retires:` lists) or set the plan back to active.")
            continue
        open_by_system.setdefault(meta["system"], []).append(path)
        if not as_list(meta.get("retires")):
            problems.append(f"{path}: an open migration needs `retires:`, the paths where the old way lives, "
                            f"so the repo can tell when it is finished.")
    for system, paths in sorted(open_by_system.items()):
        if len(paths) > 1:
            problems.append(f"system '{system}' has {len(paths)} open migrations: {', '.join(paths)}. Finish one "
                            f"before starting the next, or merge them into one plan.")
    return problems


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("repo", nargs="?", default=".")
    parser.add_argument("--plans", default="docs/plans")
    parser.add_argument("--finished", metavar="PLAN")
    args = parser.parse_args(argv[1:])
    if args.finished:
        rel = os.path.relpath(os.path.join(args.repo, args.finished), args.repo) if os.path.isabs(args.finished) else args.finished
        with open(os.path.join(args.repo, rel), encoding="utf-8") as handle:
            meta = frontmatter(handle.read())
        left = leftovers(args.repo, rel, meta)
        for path in left:
            print(f"{rel}: {path} is still here; the old way is not gone yet.")
        if not left:
            print(f"{rel}: nothing under `retires:` is left. Close the plan.")
        return 1 if left else 0
    problems = check(args.repo, args.plans)
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
