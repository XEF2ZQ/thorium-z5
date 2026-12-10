"""Run orchestration: preflight, counter calibration, arms (A, B, C), raw data capture."""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
import traceback

import numpy as np
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

from . import phases as ph
from . import winproc as wp
from .browser import Browser, browser_args, fresh_udd
from .server import Server, ASSETS, SPEEDOMETER, REPO

sys.path.insert(0, str(REPO))
from collectors import emi as emimod  # noqa: E402
from collectors import etw  # noqa: E402
from collectors import sysmon  # noqa: E402

ART = Path(r"C:\z5-artifacts\bench")
CALIB_EXE = ART / "tools" / "calib.exe"


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(p: Path):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def expand(p: str) -> Path:
    return Path(os.path.expandvars(p))


class Log:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self.f = open(path, "a", encoding="utf-8")

    def __call__(self, msg):
        line = f"{now_iso()} {msg}"
        print(line, flush=True)
        self.f.write(line + "\n")
        self.f.flush()


def emi_live_check(max_seconds: float = 10.0) -> dict:
    """Energy metrics use the 'Apu Power' channel (reported through the AMD graphics stack). It stops updating
    while the iGPU sleeps (seen with the display off) and catches up later, since the counter is cumulative.
    Keep one core busy and pass as soon as both its energy and its own clock advance; fail after max_seconds."""
    s = emimod.EmiSampler(wp.qpc, period_s=0.5)
    ch = next((c for c in s.channels if c.lower() == "apu power"), None)
    if not s.ok or ch is None:
        return {"ok": False, "why": "channel not available"}
    s.start()
    t0 = time.perf_counter()
    first = res = None
    x = 0
    try:
        while time.perf_counter() - t0 < max_seconds:
            x += sum(i * i for i in range(5000))
            if s.samples:
                cur = s.samples[-1][1][ch]
                first = first or cur
                if cur[0] > first[0] and cur[1] > first[1]:
                    res = {"ok": True, "energy_delta_pwh": cur[0] - first[0], "device_ms_delta": cur[1] - first[1],
                           "waited_s": round(time.perf_counter() - t0, 1)}
                    break
    finally:
        s.stop()
    return res or {"ok": False, "why": f"no update in {max_seconds:.0f} s (display off or meter stuck)"}


def ccx_map() -> list[str]:
    """CPU index -> 'ccx0' / 'ccx1' from GetLogicalProcessorInformationEx L3 cache masks."""
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32")
    RelationCache = 2
    size = wintypes.DWORD(0)
    k32.GetLogicalProcessorInformationEx(RelationCache, None, ctypes.byref(size))
    buf = (ctypes.c_uint8 * size.value)()
    if not k32.GetLogicalProcessorInformationEx(RelationCache, buf, ctypes.byref(size)):
        return [], []
    import struct
    off, l3 = 0, []
    while off < size.value:
        rel, sz = struct.unpack_from("<II", buf, off)
        level, assoc, line, csize, ctype = struct.unpack_from("<BBHII", buf, off + 8)
        if level == 3:
            mask, group = struct.unpack_from("<QH", buf, off + 8 + 12 + 18 + 2)
            l3.append((csize, mask))
        off += sz
    l3.sort(key=lambda x: x[1])
    out = ["other"] * 64
    for idx, (csize, mask) in enumerate(l3):
        for cpu in range(64):
            if mask >> cpu & 1:
                out[cpu] = f"ccx{idx}"
    n = os.cpu_count() or 24
    return out[:n], [{"ccx": f"ccx{i}", "l3_bytes": c, "mask": hex(m)} for i, (c, m) in enumerate(l3)]


def host_info() -> dict:
    """Hardware/OS description for README/RESULTS (no user names, hostnames or paths)."""
    def cim(cls, props):
        ps = f"Get-CimInstance {cls} | Select-Object {props} | ConvertTo-Json -Compress"
        try:
            out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                                 timeout=60).stdout.strip()
            d = json.loads(out) if out else None
            return d
        except Exception:
            return None
    cpu = cim("Win32_Processor", "Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed")
    gpu = cim("Win32_VideoController", "Name,DriverVersion")
    osd = cim("Win32_OperatingSystem", "Caption,Version,BuildNumber")
    mem = cim("Win32_ComputerSystem", "TotalPhysicalMemory,Model,Manufacturer")
    try:
        scheme = subprocess.run(["powercfg", "/getactivescheme"], capture_output=True, text=True).stdout.strip()
        scheme = scheme.split("(")[-1].rstrip(")") if "(" in scheme else scheme
    except Exception:
        scheme = None
    return {"cpu": cpu, "gpu": gpu, "os": osd, "ram_bytes": (mem or {}).get("TotalPhysicalMemory"),
            "model": f"{(mem or {}).get('Manufacturer', '')} {(mem or {}).get('Model', '')}".strip(),
            "power_scheme": scheme, "python": platform.python_version()}


class ArmContext:
    def __init__(self, run, arm_id, arm_cfg, order_pos):
        self.run = run
        self.arm = arm_id
        self.cfg = arm_cfg
        self.exe = expand(arm_cfg["exe"])
        self.plan = run.plan
        self.assets = run.assets
        self.server = run.server
        self.log = run.log
        self.udd_root = ART / "udd" / f"{run.run_id}-{arm_id}"
        self.job = wp.JobSet()   # one Job object per browser launch
        self.windows = {"arm": [], "phase": [], "task": []}
        self.clock_pairs = [wp.clock_pair()]
        self.visibility = []
        self.identity = []
        self.gpu_checks = []
        self.foreground = []
        self.invalid = []
        self.browser = None
        self.tabs = {}
        self.order_pos = order_pos
        self.version = None

    # -- time mapping ---------------------------------------------------------------
    def window(self, level, name, q0, q1):
        self.windows[level].append([int(q0), int(q1), name])

    def filetime_to_qpc(self, ft: int) -> int:
        pair = min(self.clock_pairs, key=lambda p: abs(p["filetime"] - ft))
        return int(pair["qpc"] + (ft - pair["filetime"]) * wp.QPC_FREQ / 1e7)

    def epoch_to_qpc(self, ms: float) -> int:
        return self.filetime_to_qpc(wp.epoch_ms_to_filetime(ms))

    # -- checks ------------------------------------------------------------------------
    def check_version(self, ver: dict):
        want = self.cfg["expected_version"]
        self.version = ver
        prod = ver.get("product", "")
        if want not in prod:
            self.invalid.append(f"version {prod} != {want}")
            raise ph.PhaseError(f"version mismatch: {prod}")

    def check_gpu(self, gi: dict):
        devs = gi.get("devices") or []
        rule = self.plan["validity"]["gpu"]
        ok = bool(devs) and devs[0].get("vendorId") == rule["vendor_id"] and rule["device_substring"] in (devs[0].get("device") or "")
        nvidia = [d for d in devs if d.get("vendorId") == 0x10DE]
        if not ok or (nvidia and devs[0].get("vendorId") == 0x10DE):
            self.invalid.append(f"wrong GPU: {devs[:1]}")
            raise ph.PhaseError(f"arm is not running on the {rule['device_substring']}: {devs[:2]}")


class Run:
    def __init__(self, arms: list[str], repeat: int = 1, short: bool = False, etw_on: bool = True,
                 run_id: str | None = None, phases_sel: str = "ABCDEF", wait_between: bool = True):
        self.plan = load_json(REPO / "configs" / "plan.json")
        self.arms_cfg = load_json(REPO / "configs" / "arms.json")["arms"]
        self.arms = arms
        self.repeat = repeat
        self.short = short
        self.etw_on = etw_on
        self.phases_sel = phases_sel
        self.wait_between = wait_between
        self.run_id = run_id or datetime.now().strftime("%Y%m%d-%H%M%S") + ("-smoke" if short else "")
        self.dir = ART / "runs" / self.run_id
        self.dir.mkdir(parents=True, exist_ok=True)
        self.log = Log(self.dir / "run.log")
        self.assets = load_json(ASSETS / "manifest.json")
        if short:
            self.plan = json.loads(json.dumps(self.plan))
            self.plan["work"].update(self.plan["smoke_overrides"])
        self.server = None

    # -- preflight ------------------------------------------------------------------------
    def preflight(self) -> dict:
        pf = {"time": now_iso(), "elevated": wp.is_elevated(), "power": wp.power_status(),
              "problems": []}
        for rel, f in self.assets["files"].items():
            p = ASSETS / rel
            if not p.exists() or sha256(p) != f["sha256"]:
                pf["problems"].append(f"asset {rel} missing or changed")
        if not (ASSETS / "doc.pdf").exists():
            pf["problems"].append("assets/doc.pdf missing (run: python -m bench prepare)")
        spd = SPEEDOMETER / "index.html"
        if not spd.exists():
            pf["problems"].append("Speedometer 3.1 checkout missing (run scripts/fetch_deps.py)")
        else:
            pf["speedometer_commit"] = (SPEEDOMETER / ".z5-commit").read_text().strip() \
                if (SPEEDOMETER / ".z5-commit").exists() else None
            if pf["speedometer_commit"] != self.plan["deps"]["speedometer_3_1_commit"]:
                pf["problems"].append("Speedometer checkout commit does not match plan")
        if self.etw_on:
            if not pf["elevated"]:
                pf["problems"].append("ETW hardware counters need an elevated process")
            if not CALIB_EXE.exists():
                pf["problems"].append("calib.exe missing (run: python -m bench prepare)")
        for a in self.arms:
            exe = expand(self.arms_cfg[a]["exe"])
            if not exe.exists():
                pf["problems"].append(f"arm {a}: {exe.name} missing")
        pf["ccx"] = ccx_map()[1]
        pf["energy_meter"] = emi_live_check()
        if not pf["energy_meter"]["ok"] and not self.short:
            pf["problems"].append(f"Energy Meter channel 'Apu Power' is not advancing ({pf['energy_meter']}); "
                                  "energy metrics would be lost. A reboot usually clears this.")
        from bench.browser import launch_selftest
        pf["launch_selftest"] = launch_selftest()
        if not pf["launch_selftest"]["ok"]:
            pf["problems"].append(f"launch self-test failed: {pf['launch_selftest']}")
        return pf

    # -- calibration --------------------------------------------------------------------------
    def calibrate(self) -> dict:
        """Known-loop calibration of the PMC attribution, before any arm. Aborts the run on failure."""
        cal = {"sets": {}}
        tdir = ART / "raw" / self.run_id
        tdir.mkdir(parents=True, exist_ok=True)
        cpus, _ = ccx_map()
        tol = self.plan["calibration"]
        for set_name, counters in (("main", etw.PMC_SET), ("aux", etw.AUX_SET)):
            prof = etw.write_profile(tdir / f"calib-{set_name}.wprp", counters, "Z5CAL")
            etw.cancel()
            st = etw.start(prof, "Z5CAL", tdir / "tmp")
            if st["rc"] != 0:
                return {"ok": False, "error": f"wpr start failed: {st['out'][-500:]}"}
            runs = []
            modes = (("loop", tol["loop_n"]), ("random", tol["random_n"]), ("icache", tol["icache_n"]))
            for mode, n in [m for _ in range(tol.get("repetitions", 1)) for m in modes]:
                t0 = wp.qpc()
                p = subprocess.run([str(CALIB_EXE), mode, str(n)], capture_output=True, text=True)
                t1 = wp.qpc()
                runs.append({"mode": mode, "expected": json.loads(p.stdout), "rc": p.returncode, "qpc": [t0, t1]})
            etl = tdir / f"calib-{set_name}.etl"
            sp = etw.stop(etl)
            if sp["rc"] != 0:
                return {"ok": False, "error": f"wpr stop failed: {sp['out'][-500:]}"}
            # Attribute per calibrator process (image calib.exe, distinguished by start order).
            order = {"n": 0}

            def classify(rec, order=order):
                if rec["image"].lower() == "calib.exe":
                    order["n"] += 1
                    return f"calib{order['n']}"
                return None

            res = etw.analyze(etl, {"all": [[runs[0]["qpc"][0] - 10**7, runs[-1]["qpc"][1] + 10**7, "all"]]},
                              cpus, classify, counters)
            cal["sets"][set_name] = {"counters": counters, "runs": runs, "whole": res["whole"],
                                     "stats": res["stats"], "header": res["header"]}
        cal.update(check_calibration(cal, tol))
        return cal

    # -- one arm --------------------------------------------------------------------------------
    def run_arm(self, arm_id: str, pos: int, rnd: int) -> dict:
        cfg = self.arms_cfg[arm_id]
        ctx = ArmContext(self, arm_id, cfg, pos)
        rec = {"arm": arm_id, "round": rnd, "position": pos, "label": cfg["label"], "started": now_iso(),
               "phases": {}, "conditions": {}}
        exe = expand(cfg["exe"])
        # Binary identity before anything runs.
        hashes = {}
        for name, rel in cfg["files"].items():
            p = exe.parent / rel
            hashes[name] = sha256(p) if p.exists() else None
        rec["hashes"] = hashes
        for name, want in cfg["sha256"].items():
            if hashes.get(name) != want:
                ctx.invalid.append(f"binary hash mismatch: {name}")
        rec["argv_flags"] = browser_args(Path("<udd>"))
        if ctx.invalid:
            rec["invalid"] = ctx.invalid
            self.log(f"[{arm_id}] INVALID before start: {ctx.invalid}")
            return rec
        rec["conditions"]["start"] = {"power": wp.power_status(), "battery": sysmon.battery_state(),
                                      "thermal": sysmon.thermal_zones(), "time": now_iso()}
        etl = ART / "raw" / self.run_id / f"r{rnd}-{arm_id}.etl"
        if self.etw_on:
            prof = etw.write_profile(ART / "raw" / self.run_id / "z5pmc.wprp", etw.PMC_SET, "Z5PMC")
            etw.cancel()
            st = etw.start(prof, "Z5PMC", ART / "raw" / self.run_id / "tmp")
            rec["wpr_start"] = st
            if st["rc"] != 0:
                ctx.invalid.append("wpr start failed")
                rec["invalid"] = ctx.invalid
                return rec
        emi = emimod.EmiSampler(wp.qpc).start()
        mon = sysmon.SysMon(lambda: set(ctx.job.pids())).start()
        q_arm0 = wp.qpc()
        try:
            sel = self.phases_sel
            if "A" in sel:
                rec["phases"]["A"] = ph.run_phase(ctx, "A", ph.phase_a)
            ph.start_main(ctx)
            rec["identity"] = ctx.identity
            if "B" in sel:
                rec["phases"]["B"] = ph.run_phase(ctx, "B", ph.phase_b)
            if "C" in sel:
                ph.phase_c_setup(ctx)
                rec["phases"]["C"] = ph.run_phase(ctx, "C", ph.phase_c)
            if "D" in sel:
                ph.phase_d_setup(ctx)
                rec["phases"]["D"] = ph.run_phase(ctx, "D", ph.phase_d)
            if "E" in sel:
                rec["phases"]["E"] = ph.run_phase(ctx, "E", ph.phase_e)
            if "F" in sel:
                main_target = ctx.tabs["main"].target
                for key in list(ctx.tabs):
                    if key != "main":
                        t = ctx.tabs.pop(key)
                        if t.target != main_target:
                            ctx.browser.close_tab(t)
                rec["phases"]["F"] = ph.run_phase(ctx, "F", ph.phase_f)
        except Exception as exc:
            rec["fatal"] = f"{type(exc).__name__}: {exc}"
            rec["traceback"] = traceback.format_exc()
            self.log(f"[{arm_id}] FATAL: {rec['fatal']}" + chr(10) + rec['traceback'])
        finally:
            q_arm1 = wp.qpc()
            ctx.window("arm", "arm", q_arm0, q_arm1)
            if ctx.browser:
                rec["close"] = ctx.browser.close()
            rec["job_accounting"] = ctx.job.accounting()
            mon_res = mon.stop()
            emi.stop()
            if self.etw_on:
                rec["wpr_stop"] = etw.stop(etl)
                rec["etl"] = str(etl)
        rec["conditions"]["end"] = {"power": wp.power_status(), "battery": sysmon.battery_state(),
                                    "thermal": sysmon.thermal_zones(), "time": now_iso()}
        rec.update({"windows": ctx.windows, "clock_pairs": ctx.clock_pairs, "visibility": ctx.visibility,
                    "gpu_checks": ctx.gpu_checks, "foreground": ctx.foreground,
                    "emi": {"channels": emi.channels, "samples": emi.samples},
                    "sysmon": mon_res, "invalid": ctx.invalid, "qpc_freq": wp.QPC_FREQ,
                    "udd_root": str(ctx.udd_root), "exe": str(exe), "cdp_version": ctx.version})
        shutil.rmtree(ctx.udd_root, ignore_errors=True)
        ctx.job.close()
        return rec

    # -- whole run ----------------------------------------------------------------------------------
    def order_for_round(self, rnd: int) -> list[str]:
        arms = list(self.arms)
        k = rnd % len(arms)
        return arms[k:] + arms[:k]

    def execute(self) -> Path:
        wp.keep_awake(True)
        self.server = Server()
        raw = {"run_id": self.run_id, "started": now_iso(), "mode": "publication" if self.repeat > 1 else "screening",
               "short": self.short, "etw": self.etw_on, "plan_sha256": sha256(REPO / "configs" / "plan.json"),
               "arms_requested": self.arms, "repeat": self.repeat, "rounds": []}
        try:
            raw["preflight"] = pf = self.preflight()
            raw["host"] = host_info()
            self.log(f"preflight: {json.dumps({k: pf[k] for k in ('elevated', 'power', 'problems')})}")
            if pf["problems"]:
                raw["aborted"] = "preflight: " + "; ".join(pf["problems"])
                return self._save(raw)
            if self.etw_on:
                self.log("counter calibration ...")
                raw["calibration"] = cal = self.calibrate()
                self.log(f"calibration ok={cal.get('ok')} {cal.get('summary', cal.get('error'))}")
                if not cal.get("ok"):
                    raw["aborted"] = "counter calibration failed: " + str(cal.get("error") or cal.get("failures"))
                    return self._save(raw)
            for rnd in range(self.repeat):
                order = self.order_for_round(rnd)
                self.log(f"round {rnd}: order {order}")
                rr = {"round": rnd, "order": order, "arms": {}}
                raw["rounds"].append(rr)
                for pos, arm in enumerate(order):
                    if self.wait_between:
                        self.log(f"waiting for idle before arm {arm} ...")
                        rr.setdefault("waits", {})[arm] = sysmon.wait_idle(
                            min_wait_s=self.plan["between_arms"]["min_wait_s"],
                            quiet_s=self.plan["between_arms"]["quiet_s"],
                            threshold=self.plan["between_arms"]["cpu_busy_below"],
                            max_wait_s=self.plan["between_arms"]["max_wait_s"], log=self.log)
                    self.log(f"=== arm {arm} (round {rnd}, position {pos}) ===")
                    rr["arms"][arm] = self.run_arm(arm, pos, rnd)
                    self._save(raw)
        finally:
            self.server.stop()
            wp.keep_awake(False)
        raw["finished"] = now_iso()
        return self._save(raw)

    def _save(self, raw) -> Path:
        p = self.dir / "raw.json"
        p.write_text(json.dumps(raw, indent=None, default=str), encoding="utf-8")
        return p


def check_calibration(cal: dict, tol: dict) -> dict:
    """Compare attributed counts of the calibrator with the known loop counts.

    Each mode runs `repetitions` times; the checks use the median over repetitions, so a transient burst of
    interrupt/DPC work landing on one repetition (seen in run 20261209-143426, DECISIONS D25) is reported
    but does not decide the outcome. Every repetition's numbers are kept in the summary.
    """
    fails, summary = [], {}
    main = cal["sets"]["main"]
    whole = main["whole"]
    by_mode = {}
    for i, r in enumerate(main["runs"]):
        w = whole.get(f"calib{i + 1}")
        if not w:
            fails.append(f"{r['mode']} #{i + 1}: no counts attributed to calib.exe")
            continue
        by_mode.setdefault(r["mode"], []).append((r, w))
    med = lambda xs: float(np.median(xs))

    def per_rep(mode, fn):
        return [fn(r["expected"], w) for r, w in by_mode.get(mode, [])]

    if "loop" in by_mode:
        ins = per_rep("loop", lambda e, w: w["InstructionRetired"] / e["loop_instructions"] - 1)
        br = per_rep("loop", lambda e, w: w["FRRetiredBranches"] / e["loop_branches"] - 1)
        mis = per_rep("loop", lambda e, w: w["FRRetiredBranchesMispredicted"] / e["n"])
        ipc = per_rep("loop", lambda e, w: w["InstructionRetired"] / max(1, w["TotalCycles"]))
        summary["loop"] = {"instr_err_pct": round(100 * med(ins), 3), "branch_err_pct": round(100 * med(br), 3),
                           "mispredict_per_iter": med(mis), "ipc": round(med(ipc), 3),
                           "reps_instr_err_pct": [round(100 * x, 3) for x in ins],
                           "reps_branch_err_pct": [round(100 * x, 3) for x in br]}
        if abs(med(ins)) > tol["instr_tolerance"]:
            fails.append(f"loop instructions off by {100 * med(ins):.2f}% (median of {len(ins)})")
        if abs(med(br)) > tol["branch_tolerance"]:
            fails.append(f"loop branches off by {100 * med(br):.2f}% (median of {len(br)})")
        if med(mis) > tol["loop_max_mispredict_per_iter"]:
            fails.append(f"loop mispredicts/iter {med(mis):.4f}")
        if not (tol["ipc_min"] <= med(ipc) <= tol["ipc_max"]):
            fails.append(f"loop IPC {med(ipc):.2f} implausible")
    if "random" in by_mode:
        ins = per_rep("random", lambda e, w: w["InstructionRetired"] / e["loop_instructions"] - 1)
        br = per_rep("random", lambda e, w: w["FRRetiredBranches"] / e["loop_branches"] - 1)
        mis = per_rep("random", lambda e, w: w["FRRetiredBranchesMispredicted"] / e["n"])
        summary["random"] = {"instr_err_pct": round(100 * med(ins), 3), "branch_err_pct": round(100 * med(br), 3),
                             "mispredict_per_iter": round(med(mis), 4),
                             "reps_instr_err_pct": [round(100 * x, 3) for x in ins],
                             "reps_branch_err_pct": [round(100 * x, 3) for x in br]}
        if abs(med(ins)) > tol["instr_tolerance"]:
            fails.append(f"random instructions off by {100 * med(ins):.2f}% (median of {len(ins)})")
        if abs(med(br)) > tol["branch_tolerance"]:
            fails.append(f"random branches off by {100 * med(br):.2f}% (median of {len(br)})")
        lo, hi = tol["random_mispredict_per_iter"]
        if not (lo <= med(mis) <= hi):
            fails.append(f"random mispredicts/iter {med(mis):.3f} outside [{lo}, {hi}]")
    if "icache" in by_mode and "loop" in by_mode:
        mpki_i = med(per_rep("icache", lambda e, w: 1000 * w["ICMiss"] / max(1, w["InstructionRetired"])))
        mpki_l = med(per_rep("loop", lambda e, w: 1000 * w["ICMiss"] / max(1, w["InstructionRetired"])))
        icf = med(per_rep("icache", lambda e, w: 1000 * w["ICFetch"] / max(1, w["InstructionRetired"])))
        summary["icache"] = {"icmiss_mpki_icache_mode": round(mpki_i, 3), "icmiss_mpki_loop_mode": round(mpki_l, 4),
                             "icfetch_per_kins_icache_mode": round(icf, 2)}
        if not mpki_i > tol["icache_min_ratio"] * max(mpki_l, 1e-3):
            fails.append(f"ICMiss does not respond to a 512 KiB code footprint ({mpki_i:.3f} vs {mpki_l:.4f} MPKI)")
    st = main["stats"]
    lost = main["header"].get("events_lost", 0) + main["header"].get("buffers_lost", 0)
    summary["no_pmc_fraction"] = st["no_pmc"] / max(1, st["cswitch"])
    if summary["no_pmc_fraction"] > 0.01:
        fails.append(f"{100 * summary['no_pmc_fraction']:.1f}% of CSwitch events carry no PMC data")
    summary["lost"] = lost
    aux = cal["sets"].get("aux")
    if aux:
        summary["aux"] = {k: {n: v for n, v in w.items() if n in aux["counters"]} for k, w in aux["whole"].items()}
    return {"ok": not fails, "failures": fails, "summary": summary}
