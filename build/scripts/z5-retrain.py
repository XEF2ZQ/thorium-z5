"""Retrain v2 orchestrator (detached; resumable; every step checkpointed in state.json["retrain"]).

    python -u -B C:\\src\\build-runtime\\z5-retrain.py

  1 wait   until the stopped fallback build's ninja is gone, then remove its residue
  2 instr  rebuild out\\z5_instr (audited args, sha256 492bdd...) via z5-retrain-instr.py logic
  3 probe  launch-ownership reproduction + NativeProfiling check on the real instrumented binary
  4 control + pilot + gate-pilot   (fail -> BLOCKED.md, nothing else runs)
  5 train  ~120 min, resumable per session
  6 merge + gates                 (fail -> BLOCKED.md, no final build)
  7 install profile, sample-compile hash check with mismatch warnings enabled
  8 final build / validation / packaging via z5-stage-b.py; TRAINING_REPORT.md
"""
from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

WORK = Path(r"C:\src")
OUT = Path(r"C:\z5-artifacts")
SRC = WORK / "chromium" / "src"
RUNTIME = WORK / "build-runtime"
STATE = OUT / "state.json"
T2 = OUT / "train2"
PY = sys.executable
WRAPPER = WORK / "run-thorium-step.py"
FINAL = SRC / "out" / "z5_final"
INSTR = SRC / "out" / "z5_instr"
PROFILE = OUT / "z5.profdata"
CLANG = SRC / "third_party" / "llvm-build" / "Release+Asserts" / "bin" / "clang-cl.exe"


def stamp():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def log(msg):
    line = f"{stamp()} [retrain] {msg}"
    print(line, flush=True)
    with open(OUT / "retrain.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load():
    return json.loads(STATE.read_text(encoding="utf-8-sig"))


def save(state):
    state["updated_local"] = stamp()
    tmp = STATE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, STATE)


def rt(state):
    return state.setdefault("retrain", {})


def done(step):
    s = load()
    return bool(rt(s).get("done", {}).get(step))


def mark(step, value=True):
    s = load()
    rt(s).setdefault("done", {})[step] = value if value is not True else stamp()
    rt(s)["phase"] = step
    s["step"] = f"retrain: {step} done"
    save(s)


def status(headline, bullets=()):
    lines = ["# Thorium Zen 5 build status", "", headline, ""] + [f"- {b}" for b in bullets]
    lines += ["", f"Updated {stamp()}. Free space on C: {round(shutil.disk_usage('C:/').free / 2**30, 1)} GiB.",
              "Progress log: C:\\z5-artifacts\\retrain.log and C:\\z5-artifacts\\train2\\train.log", "",
              "Resume: `powershell -ExecutionPolicy Bypass -File C:\\src\\build-runtime\\launch-retrain.ps1`", ""]
    (OUT / "STATUS.md").write_text("\n".join(lines), encoding="utf-8")


def blocked(step, detail, fix):
    body = [f"# Retrain blocked at `{step}`", "", f"Time: {stamp()}", "", "## What happened", detail, "",
            "## Fix", fix, "", "## Resume",
            "`powershell -ExecutionPolicy Bypass -File C:\\src\\build-runtime\\launch-retrain.ps1`", ""]
    (OUT / "BLOCKED.md").write_text("\n".join(body), encoding="utf-8")
    s = load()
    s["status"] = "blocked"
    s["step"] = f"retrain blocked at {step}"
    save(s)
    status(f"Blocked at `{step}`. See BLOCKED.md.", [detail])
    log(f"BLOCKED at {step}: {detail}")
    return 1


def wrapped(name, cmdline):
    logf = OUT / f"retrain-{name}.log"
    log(f"START {name}: {cmdline}")
    with open(logf, "w", encoding="utf-8", errors="replace") as h:
        rc = subprocess.call([PY, str(WRAPPER), str(SRC), cmdline], stdout=h, stderr=subprocess.STDOUT)
    log(f"END {name}: exit {rc}")
    return rc, logf


def train(cmd):
    logf = T2 / f"cmd-{cmd}.log"
    T2.mkdir(parents=True, exist_ok=True)
    log(f"z5-train {cmd}")
    with open(logf, "a", encoding="utf-8", errors="replace") as h:
        rc = subprocess.call([PY, "-u", "-B", str(RUNTIME / "z5-train.py"), cmd], stdout=h, stderr=subprocess.STDOUT)
    log(f"z5-train {cmd}: exit {rc}")
    return rc


def ninja_running():
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq ninja.exe", "/NH"], capture_output=True, text=True).stdout
    return "ninja.exe" in out.lower()


# ----------------------------------------------------------------------------
def step_wait_and_clean():
    if done("residue_removed"):
        return 0
    if ninja_running():
        status("Waiting: the old fallback build (running as Administrator) must be stopped first.",
               ["In an ADMIN PowerShell: Stop-Process -Id 20284 -Force; Get-Process clang-cl -EA 0 | Stop-Process -Force",
                "Everything after that runs by itself."])
        log("waiting for the old fallback ninja to exit")
    while ninja_running():
        time.sleep(20)
    time.sleep(10)
    # Residue of the stopped fallback build: its partial objects (all will recompile with the
    # new profile anyway) and the redundant copy of Google's profile (original stays in
    # chrome\build\pgo_profiles, sha256 recorded in state.json).
    free0 = shutil.disk_usage("C:/").free
    rc, _ = wrapped("gn_clean_final", r"buildtools\win\gn.exe clean out\z5_final")
    s = load()
    fb_sha = s.get("fallback_profile_sha256")
    removed = []
    if PROFILE.exists() and fb_sha:
        import hashlib
        h = hashlib.sha256()
        with open(PROFILE, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
        if h.hexdigest() == fb_sha:
            PROFILE.unlink()
            removed.append("z5.profdata (copy of Google's fallback profile)")
    crash = SRC / "out" / "clang-crashreports"
    if crash.exists():
        shutil.rmtree(crash, ignore_errors=True)
        removed.append("out\\clang-crashreports (from the 01:08 OOM)")
    freed = round((shutil.disk_usage("C:/").free - free0) / 2**30, 1)
    s = load()
    rt(s)["residue"] = {"gn_clean_final_rc": rc, "removed": removed, "freed_gib": freed, "time": stamp()}
    sbd = s.setdefault("stage_b", {})
    for k in ("final_built", "final_build_tries", "validated", "packaged", "gn_gen_final", "audit_final",
              "profile_ready", "profile_source", "profile_sha256", "profile_bytes", "profile_weights"):
        sbd.pop(k, None)
    save(s)
    mark("residue_removed")
    log(f"residue removed: {removed}; gn clean rc {rc}; freed {freed} GiB")
    return 0


def step_instr():
    if done("instr_built") and (INSTR / "thorium.exe").exists():
        return 0
    status("Rebuilding the instrumented (profiling) browser, about 2-2.5 hours.")
    for name, cmd in (("audit_instr", r"python -B C:\src\build-runtime\audit-z5-objects.py z5_instr"),
                      ("build_instr", rf"third_party\ninja\ninja.exe -C out\z5_instr -j {os.environ.get('Z5_JOBS', '20')} -k 10 thorium")):
        if done(name):
            continue
        for attempt in (1, 2):
            rc, logf = wrapped(name, cmd)
            if rc == 0:
                break
            if rc in (124, 125):
                return blocked(name, f"stopped by the hard-stop deadline or the battery guard (rc {rc})",
                               "Plug in AC (or extend hard_stop_local in state.json) and resume.")
            log(f"{name} attempt {attempt} failed rc {rc}")
            cmd = cmd.replace("-j 20", "-j 12")
        if rc != 0:
            return blocked(name, f"{name} failed twice (see {logf.name})", "Read the log tail; resume after fixing.")
        mark(name)
    mark("instr_built")
    return 0


def step_training():
    for name in ("probe", "control", "pilot"):
        if done(name):
            continue
        status(f"Training v2: {name} running in a visible Thorium window. Please don't use the laptop.")
        rc = train(name)
        if rc != 0 and name != "probe":
            if name == "pilot" and not done("pilot_retry"):
                mark("pilot_retry")
                rc = train(name)
            if rc != 0:
                return blocked(name, f"z5-train {name} failed (see train2\\train.log and train2\\{name}\\{name}.json)",
                               "Infrastructure must be repaired before training continues.")
        mark(name)
    if not done("gate_pilot"):
        if train("gate-pilot") != 0:
            return blocked("gate-pilot", "pilot profile is not materially richer than the startup control "
                           "(see train2\\pilot-gate.json)", "Repair profiling/automation; do not train on bad data.")
        mark("gate_pilot")
    if not done("train"):
        status("Training v2: full ~120 min run in a visible Thorium window. Please don't use the laptop.")
        rc = train("train")
        if rc == 1:   # one more pass for failed sessions
            rc = train("train")
        if rc != 0:
            return blocked("train", f"training finished with failed sessions or stopped (rc {rc}); see train2\\progress.json",
                           "Resume repeats only unfinished/failed sessions.")
        mark("train")
    if not done("merge"):
        if train("merge") != 0:
            return blocked("merge", "profile merge failed (see train2\\final\\manifest.json)", "Inspect merge output.")
        mark("merge")
    if not done("gates"):
        if train("gates") != 0:
            return blocked("gates", "a mandatory profile quality gate failed (see train2\\gates.json)",
                           "Repair or repeat the failing scenario; the final build was NOT started.")
        mark("gates")
    return 0


def _sample_commands(n_per=1):
    """Compile commands of a few representative objects in z5_final (from ninja)."""
    want = ["obj/third_party/blink/renderer/core/core/layout_block_flow.obj",
            "obj/third_party/blink/renderer/core/core/paint_layer.obj",
            "obj/v8/v8_base_without_compiler/heap.obj", "obj/cc/cc/layer_tree_host_impl.obj",
            "obj/net/net/http_stream_parser.obj", "obj/skia/skia_core_and_effects/SkCanvas.obj",
            "obj/media/filters/filters/video_renderer_algorithm.obj",
            "obj/third_party/blink/renderer/platform/image-decoders/image_decoders/jpeg_image_decoder.obj"]
    ninja = SRC / "third_party" / "ninja" / "ninja.exe"
    out = []
    for obj in want:
        p = subprocess.run([str(ninja), "-C", str(FINAL), "-t", "commands", "-s", obj], capture_output=True,
                           text=True, errors="replace")
        lines = [l for l in p.stdout.splitlines() if "clang-cl" in l and obj.replace("/", "\\") in l.replace("/", "\\")]
        if lines:
            out.append((obj, lines[-1]))
    return out


def step_install_and_check():
    if done("profile_installed"):
        return 0
    man = json.loads((T2 / "final" / "manifest.json").read_text(encoding="utf-8"))
    src = Path(man["final"]["path"])
    shutil.copyfile(src, PROFILE)
    s = load()
    sbd = s.setdefault("stage_b", {})
    gates = json.loads((T2 / "gates.json").read_text(encoding="utf-8"))
    sbd.update(profile_ready=True,
               profile_source="OWN TRAINING v2 (validated: pilot gate + 20 profile quality gates; train2\\gates.json)",
               profile_sha256=man["final"]["sha256"], profile_bytes=man["final"]["bytes"],
               profile_weights=man["normalization"]["weights"], keep_instr=True,
               training_runs=[{"attempt": "v2", "minutes": None, "result": f"gates all_pass={gates['all_pass']}",
                               "scenario_totals": man["normalization"]["totals"]}])
    save(s)
    # gn gen so the sample compile commands exist, then compile samples with mismatch warnings ON.
    rc, _ = wrapped("gn_gen_final_check", r"buildtools\win\gn.exe gen out\z5_final --fail-on-unused-args")
    # out\z5_final was gn-cleaned, so the samples' generated headers do not exist yet: build the sample
    # objects (and their generated prerequisites) normally first. This is work the final build needs anyway.
    samples = _sample_commands()
    if not done("hashcheck_prereqs"):
        # -j 20 hit a MemoryError in v8 torque at 18:51 (32 GB RAM); use -j 12 and retry once (ninja resumes).
        for jobs in (12, 8):
            rc, logf = wrapped("hashcheck_prereqs",
                               f"third_party\\ninja\\ninja.exe -C out\\z5_final -j {jobs} " + " ".join(o for o, _ in samples))
            if rc in (0, 124, 125):
                break
            log(f"hashcheck_prereqs failed at -j {jobs}; retrying with fewer jobs")
        if rc in (124, 125):
            return blocked("hashcheck_prereqs", f"stopped by the hard-stop deadline or the battery guard (rc {rc})",
                           "Plug in AC (or extend hard_stop_local in state.json) and resume.")
        if rc != 0:
            return blocked("hashcheck_prereqs", f"building the sample objects failed (see {logf.name})",
                           "Read the log tail; resume after fixing.")
        mark("hashcheck_prereqs")
    results = []
    tmp = OUT / "train2" / "hashcheck"
    tmp.mkdir(parents=True, exist_ok=True)
    for obj, cmd in samples:
        c = cmd.replace("-Wno-profile-instr-out-of-date", "-Wprofile-instr-out-of-date") \
               .replace("-Wno-profile-instr-unprofiled", "-Wprofile-instr-unprofiled")
        fo = f'/Fo{tmp / (Path(obj).stem + ".obj")}'
        c = re.sub(r'/Fo(\S+)', lambda _m: fo, c)      # lambda: Windows path is not a regex template
        # No cmd.exe: its 8191-char limit rejected 6 of 8 commands ("The command line is too long").
        # CreateProcess (like ninja) allows 32767; the exe must be absolute because CreateProcess does not
        # resolve a relative program path against the child's cwd.
        exe, rest = c.split(" ", 1)
        c = f'"{(FINAL / exe).resolve()}" {rest}'
        p = subprocess.run(c, cwd=str(FINAL), shell=False, capture_output=True, text=True, errors="replace")
        text = p.stdout + p.stderr
        ood = len(re.findall(r"profile data may be out of date|profile-instr-out-of-date", text))
        unp = len(re.findall(r"no profile data available|profile-instr-unprofiled", text))
        results.append({"obj": obj, "rc": p.returncode, "out_of_date_warnings": ood, "unprofiled_warnings": unp,
                        "sample": [l for l in text.splitlines() if "warning" in l][:3]})
        log(f"hash check {obj}: rc={p.returncode} out_of_date={ood} unprofiled={unp}")
    shutil.rmtree(tmp, ignore_errors=True)
    s = load()
    rt(s)["profile_hash_check"] = results
    save(s)
    bad = [r for r in results if r["rc"] != 0 or r["out_of_date_warnings"] > 0]
    if not results or bad:
        return blocked("profile_hash_check", f"sample compiles show profile mismatch or failed: {bad or 'no samples'}",
                       "The profile does not match the final build's source/flags; investigate before the final build.")
    mark("profile_installed")
    return 0


def step_disk_for_final():
    free = shutil.disk_usage("C:/").free / 2**30
    s = load()
    if free < 45 and INSTR.exists():
        before = free
        shutil.rmtree(INSTR, ignore_errors=True)
        free = shutil.disk_usage("C:/").free / 2**30
        rt(s)["instr_deleted_for_disk"] = {"free_before": round(before, 1), "free_after": round(free, 1), "time": stamp(),
                                          "reproduce": "args sha256 492bdd...; z5-retrain-instr.py rebuilds it"}
        log(f"deleted out\\z5_instr for disk space ({before:.1f} -> {free:.1f} GiB); profile already validated")
    else:
        rt(s)["instr_kept"] = round(free, 1)
    save(s)


def step_final():
    if done("final_stage_b"):
        return 0
    status("Final ThinLTO + PGO build with the validated custom profile is running (several hours). "
           "You can use the laptop normally.")
    log("handing over to z5-stage-b.py (final build, validation, packaging)")
    with open(OUT / "retrain-stage-b.log", "a", encoding="utf-8", errors="replace") as h:
        rc = subprocess.call([PY, "-u", "-B", str(RUNTIME / "z5-stage-b.py")], stdout=h, stderr=subprocess.STDOUT)
    if rc != 0:
        return rc
    mark("final_stage_b")
    return 0


def keep_awake():
    """Hold off system sleep for this process only (no global power settings are changed).
    The first run slept 05:22-12:14 while waiting between wrapper-protected steps."""
    import ctypes
    ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
    if not ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED):
        log("warning: SetThreadExecutionState failed; the system may sleep between steps")


def main():
    keep_awake()
    s = load()
    rt(s)["orchestrator_started"] = stamp()
    s["status"] = "running"
    save(s)
    (OUT / "BLOCKED.md").unlink(missing_ok=True)
    for fn in (step_wait_and_clean, step_instr, step_training, step_install_and_check):
        rc = fn()
        if rc:
            return rc
    step_disk_for_final()
    subprocess.call([PY, "-u", "-B", str(RUNTIME / "z5-train.py"), "report"])
    rc = step_final()
    subprocess.call([PY, "-u", "-B", str(RUNTIME / "z5-train.py"), "report"])
    log(f"orchestrator finished rc {rc}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
