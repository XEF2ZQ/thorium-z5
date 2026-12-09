"""Reproduce the pinned benchmark checkout outside the repository.

Speedometer 3.1 at the commit pinned in configs/plan.json. Preferred source: the Chromium checkout
on this machine (third_party/speedometer/v3.1 is a git checkout of WebKit/Speedometer pinned by
Chromium's DEPS), exported with `git archive` (no network). Fallback: clone the official
repository (network; only with --allow-network).

MotionMark 1.3.1 is not part of the 300-second schedule, so it is not fetched (DECISIONS.md).
"""
from __future__ import annotations

import json
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEST = Path(r"C:\z5-artifacts\bench\deps\speedometer-3.1")
LOCAL = Path(r"C:\src\chromium\src\third_party\speedometer\v3.1")


def main():
    plan = json.loads((REPO / "configs" / "plan.json").read_text(encoding="utf-8"))
    commit = plan["deps"]["speedometer_3_1_commit"]
    marker = DEST / ".z5-commit"
    if marker.exists() and marker.read_text().strip() == commit:
        print(f"Speedometer 3.1 already at {commit}")
        return 0
    DEST.mkdir(parents=True, exist_ok=True)
    src = None
    if (LOCAL / ".git").exists():
        r = subprocess.run(["git", "-C", str(LOCAL), "cat-file", "-e", f"{commit}^{{commit}}"])
        if r.returncode == 0:
            src = str(LOCAL)
    if src is None:
        if "--allow-network" not in sys.argv:
            print("local checkout not available; rerun with --allow-network to clone " + plan["deps"]["speedometer_3_1_repo"])
            return 2
        tmp = Path(tempfile.mkdtemp(prefix="z5-speedo-"))
        subprocess.run(["git", "clone", "--filter=blob:none", "--no-checkout", plan["deps"]["speedometer_3_1_repo"],
                        str(tmp)], check=True)
        src = str(tmp)
    with tempfile.TemporaryDirectory() as td:
        tar = Path(td) / "s.tar"
        subprocess.run(["git", "-C", src, "archive", "--format=tar", "-o", str(tar), commit], check=True)
        with tarfile.open(tar) as t:
            t.extractall(DEST, filter="data")
    marker.write_text(commit + "\n")
    print(f"Speedometer 3.1 exported at {commit} -> {DEST}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
