#!/usr/bin/env python3
"""Fail when a retired name is still written anywhere in a repository.

A repository's GLOSSARY.md may end with a "Retired names" section, a table whose
rows are | Retired | Use instead | Allowed in |. Each retired name is matched
literally, case-sensitive, against every file git tracks. GLOSSARY.md itself is
the one place a retired name may stay, plus the globs in its "Allowed in" cell
(comma-separated, matched against the path from the repository root).

Usage: retired_names.py [repo]      exit 0 clean, 1 on a hit, 2 on a bad glossary
"""
import fnmatch
import os
import subprocess
import sys

SECTION = "## retired names"


def read_retired(glossary_text):
    """Return [(retired, use_instead, [allowed globs])] from the Retired names table."""
    rows, inside = [], False
    for line in glossary_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            inside = stripped.lower() == SECTION
            continue
        if not inside or not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if set("".join(cells)) <= set("-: "):
            continue  # the separator row
        if cells[0].lower() == "retired":
            continue  # the header row
        if len(cells) < 2 or not cells[0] or not cells[1]:
            raise ValueError(f"Retired names row needs a retired name and what to use instead: {line}")
        retired = cells[0].strip("`")
        allowed = [g.strip().strip("`") for g in cells[2].split(",")] if len(cells) > 2 and cells[2] else []
        rows.append((retired, cells[1], [g for g in allowed if g]))
    return rows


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


def find_hits(repo, rows):
    hits = []
    for path in tracked_files(repo):
        if os.path.basename(path) == "GLOSSARY.md":
            continue
        full = os.path.join(repo, path)
        try:
            with open(full, encoding="utf-8") as handle:
                lines = handle.read().splitlines()
        except (UnicodeDecodeError, IsADirectoryError, FileNotFoundError):
            continue  # binary, a submodule, or deleted but not yet staged
        for retired, use_instead, allowed in rows:
            if any(fnmatch.fnmatch(path, glob) for glob in allowed):
                continue
            for number, text in enumerate(lines, 1):
                if retired in text:
                    hits.append((path, number, retired, use_instead))
    return hits


def main(argv):
    repo = argv[1] if len(argv) > 1 else "."
    glossary = os.path.join(repo, "GLOSSARY.md")
    if not os.path.exists(glossary):
        return 0
    with open(glossary, encoding="utf-8") as handle:
        try:
            rows = read_retired(handle.read())
        except ValueError as error:
            print(f"GLOSSARY.md: {error}", file=sys.stderr)
            return 2
    hits = find_hits(repo, rows)
    for path, number, retired, use_instead in hits:
        print(f"{path}:{number}: '{retired}' is a retired name. Write {use_instead} instead. "
              f"If this line is history that has to keep the old name, add the path to that row's "
              f"'Allowed in' in GLOSSARY.md.")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
