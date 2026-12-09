"""Resumable stage driver for the Zen 5 Thorium build (runs natively on Windows).

    python -u -B C:\\src\\build-runtime\\z5-pipeline.py a

Stage a  = regenerate GN for z5_instr, audit compile flags, build the instrumented browser.
Stage b  = training, profile merge, final ThinLTO build, validation, packaging. It lives in
z5-stage-b.py; when that file exists, a successful stage a hands over to it automatically.
Every step runs through C:\\src\\run-thorium-step.py (environment, keep-awake, battery
guard, hard-stop deadline). Re-running a stage is safe: gn gen and the audit are cheap and
ninja resumes where it stopped.

Exit codes: 0 stage complete, 1 blocked (see BLOCKED.md), 124 hard-stop deadline,
125 battery guard gave up, 2 usage error.
"""
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

WORK = Path(r"C:\src")
OUT = Path(r"C:\z5-artifacts")
RUNTIME = WORK / "build-runtime"
SRC = WORK / "chromium" / "src"
WRAPPER = WORK / "run-thorium-step.py"
STATE = OUT / "state.json"
STAGE_B = RUNTIME / "z5-stage-b.py"
JOBS = os.environ.get("Z5_JOBS", "20")  # leaves headroom for the OS on 24 logical CPUs / 32 GB


def stamp():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def log(message):
    print(f"{stamp()} [pipeline] {message}", flush=True)


def load_state():
    return json.loads(STATE.read_text(encoding="utf-8-sig"))


def save_state(state):
    state["updated_local"] = stamp()
    tmp = STATE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, STATE)


def free_gib():
    return round(shutil.disk_usage(str(WORK)).free / 2**30, 2)


def tail(path, count=40):
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as exc:
        return [f"(log unreadable: {exc})"]
    return lines[-count:]


def write_status(state, headline, bullets):
    text = ["# Thorium Zen 5 build status", "", headline, ""]
    text += [f"- {b}" for b in bullets]
    text += ["", f"Updated {stamp()}. Free space on C: {free_gib()} GiB.",
             f"Hard stop: {state['hard_stop_local']}.", "",
             "Resume: `powershell -ExecutionPolicy Bypass -File "
             r"C:\src\build-runtime\launch-pipeline.ps1 " + state.get("next_stage", "a") + "`", ""]
    (OUT / "STATUS.md").write_text("\n".join(text), encoding="utf-8")


def block(state, step, rc, logfile, hint):
    lines = tail(logfile)
    body = [
        f"# Blocked at stage step `{step}` (exit code {rc})", "",
        f"Time: {stamp()}", "", "## Likely cause / one-step fix", hint, "",
        "## Last 40 log lines", "```", *lines, "```", "",
        "## Resume", r"`powershell -ExecutionPolicy Bypass -File C:\src\build-runtime\launch-pipeline.ps1 a`", "",
    ]
    (OUT / "BLOCKED.md").write_text("\n".join(body), encoding="utf-8")
    state["status"] = "blocked"
    state["step"] = f"blocked at {step} (exit {rc})"
    save_state(state)
    write_status(state, f"Blocked at `{step}`. Details are in BLOCKED.md.", [hint])


def run_step(state, name, cmdline):
    logfile = OUT / f"stage-{state['_stage']}-{name}.log"
    log(f"START {name}: {cmdline}")
    state["step"] = f"stage {state['_stage']}: {name} running"
    state["status"] = "running"
    save_state(state)
    with open(logfile, "w", encoding="utf-8", errors="replace") as handle:
        rc = subprocess.call([sys.executable, str(WRAPPER), str(SRC), cmdline],
                             stdout=handle, stderr=subprocess.STDOUT)
    log(f"END   {name}: exit {rc} (log {logfile.name}); free {free_gib()} GiB")
    return rc, logfile


def stage_a(state):
    hints = {
        "gn_gen_instr": "GN could not generate z5_instr. Most often a syntax error in build/config/compiler/BUILD.gn "
                        "(edited for the znver5 link flags) or in out\\z5_instr\\args.gn. Read the log tail; "
                        r"originals are in C:\z5-artifacts\backup.",
        "audit_instr": "The compile-flag audit found a real violation (see FAIL lines). Do not build until it is understood.",
        "build_instr": "Compilation or link failed. If the tail shows out-of-memory, lower the job count "
                       "(set Z5_JOBS=12) and resume; ninja keeps finished work.",
    }
    steps = [
        ("gn_gen_instr", r"buildtools\win\gn.exe gen out\z5_instr --fail-on-unused-args"),
        ("audit_instr", r"python -B C:\src\build-runtime\audit-z5-objects.py z5_instr"),
        ("build_instr", rf"third_party\ninja\ninja.exe -C out\z5_instr -j {JOBS} -k 10 thorium"),
    ]
    for name, cmdline in steps:
        if datetime.now().astimezone() >= datetime.fromisoformat(state["hard_stop_local"]):
            log("Hard stop reached before starting " + name)
            return 124
        rc, logfile = run_step(state, name, cmdline)
        if rc in (124, 125):
            state["status"] = "paused"
            state["step"] = f"stage a paused during {name} ({'deadline' if rc == 124 else 'battery'})"
            save_state(state)
            write_status(state, f"Paused during `{name}`; resumable.", [state["step"]])
            return rc
        if rc != 0:
            block(state, name, rc, logfile, hints[name])
            return 1
    return 0


def run_stage_b():
    if not STAGE_B.exists():
        return None
    log("Handing over to stage b: " + str(STAGE_B))
    return subprocess.call([sys.executable, "-u", "-B", str(STAGE_B)])


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else ""
    if stage == "b":
        rc = run_stage_b()
        if rc is None:
            print("Stage b script is not installed yet: " + str(STAGE_B))
            return 2
        return rc
    if stage != "a":
        print(__doc__)
        return 2
    state = load_state()
    state["_stage"] = stage
    (OUT / "BLOCKED.md").unlink(missing_ok=True)
    rc = stage_a(state)
    state = load_state() if rc != 0 else state
    if rc == 0:
        state.pop("_stage", None)
        state.update({
            "phase": 3, "status": "ready_for_training", "next_stage": "b",
            "step": "Instrumented build complete; training + merge pending (stage b)",
            "instrumented_build_finished": stamp(), "free_gib_after_instr_build": free_gib(),
        })
        save_state(state)
        write_status(state, "Instrumented build finished. Training and the final build remain.", [
            "z5_instr built without ThinLTO (Chromium's own default for the PGO instrumentation phase).",
            "Compile-flag audit passed: one -march=znver5, width 256, -O3 only where upstream optimize_speed puts it.",
        ])
        log("Stage a complete.")
        handed = run_stage_b()
        if handed is not None:
            return handed
    else:
        state.pop("_stage", None)
        save_state(state)
    return rc


if __name__ == "__main__":
    sys.exit(main())
