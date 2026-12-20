#!/usr/bin/env python3
"""Fail if local-only data is tracked in the index or a selected Git tree."""

import argparse
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
LOCAL_ROOTS = {"workflow", "assets", "db", "tmp", ".cache"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree", help="Check a commit/tree instead of the Git index")
    args = parser.parse_args()
    args_git = (
        ["ls-tree", "-r", "-z", "--name-only", args.tree, "--"]
        if args.tree
        else ["ls-files", "--cached", "-z"]
    )
    result = subprocess.run(["git", *args_git], cwd=ROOT, stdout=subprocess.PIPE)
    if result.returncode:
        return result.returncode
    private_paths = [
        path for path in result.stdout.split(b"\0")
        if path.partition(b"/")[0].decode("utf-8", errors="replace").casefold() in LOCAL_ROOTS
    ]
    if private_paths:
        print(f"ERROR {len(private_paths)} tracked path(s) in local-only roots.")
        print("Inspect the affected paths locally to keep private names out of CI logs.")
        return 1
    print("Public tree check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
