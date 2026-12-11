#!/usr/bin/env python3
"""Repo hygiene gate (Max 2026-12-11: the old GitHub Pages workflow and the committed build were
"old trash, that should have been caught in code scanning/linting/CI").

What it refuses, and why each one matters here:

1. Any CI workflow not on ALLOWED_WORKFLOWS. maxdraco.com publishes only through
   deploy-cloudflare.sh, which runs the content gates and asks Max at a terminal. A workflow
   that deploys is a second publisher with none of those gates: .github/workflows/static.yml
   pushed a stale copy of public/ to GitHub Pages on every push for over a year. This is an
   ALLOWLIST on purpose: a list of known-bad deploy actions would pass the next one nobody
   has heard of. To add a workflow, add its file name below in the same commit, with the why.

2. Tracked build output: anything under the Hugo publish dir (public/) or the resource cache
   (resources/_gen/). Every build rewrites them, so a tracked copy is always stale, makes the
   tree dirty (which blocks the push queue), and is what the old workflow was publishing.

3. Leftovers of the pre-Hugo GitHub Pages site at the repo root: CNAME and index.html. Hugo
   never reads either, so they only mislead.

Usage: repo_hygiene.py check [REPO]   (exit 0 clean, 1 refused, 2 could not check)
"""
import os
import subprocess
import sys

ALLOWED_WORKFLOWS = set()  # file names under .github/workflows/ that may exist. None today.
BUILD_OUTPUT_PREFIXES = ("public/", "resources/_gen/")
ROOT_LEFTOVERS = ("CNAME", "index.html")


def tracked_files(repo):
    out = subprocess.run(["git", "-C", repo, "ls-files", "-z"], capture_output=True, check=True)
    return [p for p in out.stdout.decode().split("\0") if p]


def problems(files):
    found = []
    for f in files:
        if f.startswith(".github/workflows/"):
            name = f[len(".github/workflows/"):]
            if name not in ALLOWED_WORKFLOWS:
                found.append(f"{f}: CI workflow not on ALLOWED_WORKFLOWS in tools/repo_hygiene.py "
                             "(this site publishes only through deploy-cloudflare.sh)")
        elif f.startswith(BUILD_OUTPUT_PREFIXES):
            found.append(f"{f}: build output is tracked (every build rewrites it; it belongs in .gitignore)")
        elif f in ROOT_LEFTOVERS:
            found.append(f"{f}: leftover of the old GitHub Pages site (Hugo never reads it)")
    return found


def main(argv):
    if len(argv) < 2 or argv[1] != "check":
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    repo = argv[2] if len(argv) > 2 else os.getcwd()
    try:
        files = tracked_files(repo)
    except (OSError, subprocess.CalledProcessError) as e:
        print(f"repo-hygiene: could not list tracked files in {repo}: {e}", file=sys.stderr)
        return 2
    if not files:
        # An empty listing is "could not check", never "clean".
        print(f"repo-hygiene: no tracked files in {repo}; not a checkout?", file=sys.stderr)
        return 2
    found = problems(files)
    for p in found:
        print(f"repo-hygiene: {p}")
    if found:
        print(f"repo-hygiene: {len(found)} problem(s) in {len(files)} tracked files")
        return 1
    print(f"repo-hygiene: {len(files)} tracked files, no workflows, no build output, no leftovers")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
