"""Rebuild out\\z5_instr for the retraining run (detached helper).

Waits until no ninja.exe is running (the stopped fallback build must be gone first, so the
two builds never compete for RAM), then runs the compile-flag audit and the instrumented
build through C:\\src\\run-thorium-step.py. Result: C:\\z5-artifacts\\retrain-instr.json
"""
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import time

SRC = Path(r"C:\src\chromium\src")
OUT = Path(r"C:\z5-artifacts")
WRAPPER = Path(r"C:\src\run-thorium-step.py")
RESULT = OUT / "retrain-instr.json"
JOBS = os.environ.get("Z5_JOBS", "20")


def stamp():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def ninja_running():
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq ninja.exe", "/NH"],
                         capture_output=True, text=True).stdout
    return "ninja.exe" in out.lower()


def write(result):
    result["updated"] = stamp()
    RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


def step(name, cmdline):
    log = OUT / f"retrain-{name}.log"
    with open(log, "w", encoding="utf-8", errors="replace") as handle:
        return subprocess.call([sys.executable, str(WRAPPER), str(SRC), cmdline],
                               stdout=handle, stderr=subprocess.STDOUT)


def main():
    result = {"status": "waiting_for_old_build_to_stop", "started": stamp()}
    write(result)
    while ninja_running():
        time.sleep(20)
    result["old_build_gone"] = stamp()
    for name, cmd in (("audit_instr", r"python -B C:\src\build-runtime\audit-z5-objects.py z5_instr"),
                      ("build_instr", rf"third_party\ninja\ninja.exe -C out\z5_instr -j {JOBS} -k 10 thorium")):
        result["status"] = f"running {name}"
        write(result)
        rc = step(name, cmd)
        result[name] = {"exit": rc, "finished": stamp()}
        if rc != 0:
            result["status"] = f"failed at {name} (exit {rc})"
            write(result)
            return rc
    result["status"] = "done"
    write(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
