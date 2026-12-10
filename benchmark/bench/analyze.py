"""Turn raw.json (+ ETL files) into results.json: per-task records, metrics, comparisons, validity."""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys

from . import stats as st

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from collectors import emi as emimod  # noqa: E402

SCHEMA_VERSION = 1
CNT = ["TotalCycles", "InstructionRetired", "FRRetiredBranches", "FRRetiredBranchesMispredicted", "ICMiss", "ICFetch"]
SHORT = {"TotalCycles": "cyc", "InstructionRetired": "ins", "FRRetiredBranches": "br",
         "FRRetiredBranchesMispredicted": "mis", "ICMiss": "icm", "ICFetch": "icf"}
PRIMARY_ENERGY = "apu power"


# ------------------------------------------------------------------------------------------------------
# ETW
# ------------------------------------------------------------------------------------------------------
def _to_etw_clock(windows, clock_pairs, header):
    if header.get("clock_type") == "QPC":
        return windows
    # System-time clock: map QPC -> FILETIME through the nearest recorded clock pair.
    def conv(q):
        p = min(clock_pairs, key=lambda c: abs(c["qpc"] - q))
        return int(p["filetime"] + (q - p["qpc"]) * 1e7 / header["perf_freq_qpc"])
    return {lvl: [[conv(a), conv(b), n] for a, b, n in ws] for lvl, ws in windows.items()}


def etw_for_arm(rec, cache: Path, reparse=False):
    if not rec.get("etl") or not Path(rec["etl"]).exists():
        return None
    if cache.exists() and not reparse:
        return json.loads(cache.read_text(encoding="utf-8"))
    from collectors import etw
    from bench.orchestrator import ccx_map
    cpus, _ = ccx_map()
    udd = rec["udd_root"].lower()

    def classify(p):
        return "tree" if udd in p["cmd"].lower().replace('"', "") else None

    # Header first (clock type), then windows in that clock.
    res = etw.analyze(Path(rec["etl"]), rec["windows"], cpus, classify)
    if res["header"].get("clock_type") != "QPC":
        hdr = dict(res["header"], perf_freq_qpc=rec["qpc_freq"])
        res = etw.analyze(Path(rec["etl"]), _to_etw_clock(rec["windows"], rec["clock_pairs"], hdr), cpus, classify)
    cache.write_text(json.dumps(res), encoding="utf-8")
    return res


def _win(etwres, level, name, group="tree", ccx="all"):
    try:
        return etwres["windows"][level][name][group][ccx]
    except (KeyError, TypeError):
        return None


def _ticks_per_ms(etwres):
    h = etwres["header"]
    if h.get("clock_type") == "QPC":
        return h["perf_freq"] / 1000.0
    return 1e4  # 100 ns units


def counters_for(etwres, level, name):
    w = _win(etwres, level, name)
    if etwres is None:
        return {}
    if w is None:
        return {"cyc": 0.0, "ins": 0.0, "br": 0.0, "mis": 0.0, "icm": 0.0, "icf": 0.0, "cpu_ms": 0.0, "switch_ins": 0}
    out = {SHORT[k]: w.get(k, 0.0) for k in CNT}
    out["cpu_ms"] = w["run_ticks"] / _ticks_per_ms(etwres)
    out["switch_ins"] = w.get("switch_ins", 0)
    return out


# ------------------------------------------------------------------------------------------------------
# Energy
# ------------------------------------------------------------------------------------------------------
def energy_series(rec):
    e = rec.get("emi") or {}
    out = {}
    for ch in e.get("channels", []):
        out[ch.lower()] = emimod.channel_series([(q, {k: tuple(v) for k, v in vals.items()}) for q, vals in e["samples"]], ch)
    return out


def energy(series, q0, q1, freq, channel=PRIMARY_ENERGY):
    s = series.get(channel)
    if not s:
        return None
    return emimod.energy_in_window(s, q0, q1, freq)


# ------------------------------------------------------------------------------------------------------
# Task records
# ------------------------------------------------------------------------------------------------------
def build_tasks(rec, etwres):
    freq = rec["qpc_freq"]
    es = energy_series(rec)
    wins = {n: (a, b) for a, b, n in rec["windows"]["task"]}
    P = rec["phases"]
    T = {"failed": {}}
    for k, v in P.items():
        if not v.get("ok"):
            T["failed"][k] = v.get("error", "failed")

    def base(name):
        a, b = wins[name]
        d = {"seconds": (b - a) / freq, "energy_j": energy(es, a, b, freq),
             "energy_pkg_j": energy(es, a, b, freq, "rapl_package0_pkg")}
        d.update(counters_for(etwres, "task", name))
        return d

    if P.get("A", {}).get("ok"):
        T["A"] = [dict(base(f"A/{l['kind']}"), kind=l["kind"], startup_ms=l["startup_ms"]) for l in P["A"]["launches"]]
    if P.get("B", {}).get("ok"):
        b = P["B"]
        T["B"] = [dict(base(f"B/iter{i:02d}"), score=s, ms=b["iteration_ms"][i]) for i, s in enumerate(b["scores"])]
    if P.get("C", {}).get("ok"):
        T["C"] = []
        for r in P["C"]["rounds"]:
            d = base(f"C/round{r['round']:02d}")
            per_id = {}
            for e in r["events"]:
                per_id[e["id"]] = max(per_id.get(e["id"], 0), e["duration"])
            d.update(work_ms=r["work_ms"], frames=r["frame_deltas_ms"], inp=list(per_id.values()),
                     interactions=r["interactions"], switch_ms=r["switch_ms"])
            T["C"].append(d)
    if P.get("D", {}).get("ok"):
        T["D"] = {}
        for pr in P["D"]["probes"]:
            T["D"][pr["name"]] = [dict(base(f"D/{pr['name']}/i{i:03d}"), ms=ms, kind=pr["kind"])
                                  for i, ms in enumerate(pr["times"])]
    if P.get("E", {}).get("ok"):
        T["E"] = {}
        for c in P["E"]["clips"]:
            s = c["samples"]
            T["E"][c["clip"]] = [dict(base(f"E/{c['clip']}/s{i:02d}"), dropped=s[i + 1]["dropped"] - s[i]["dropped"],
                                      total=s[i + 1]["total"] - s[i]["total"]) for i in range(len(s) - 1)]
    if P.get("F", {}).get("ok"):
        idle = [base(f"F/idle/s{i:02d}") for i in range(P["F"]["idle_seconds"])]
        blocks = []
        for i in range(0, len(idle) - 4, 5):
            a = wins[f"F/idle/s{i:02d}"][0]
            b = wins[f"F/idle/s{i + 4:02d}"][1]
            e = energy(es, a, b, freq)
            blocks.append({"power_w": None if e is None else e / ((b - a) / freq), "seconds": (b - a) / freq})
        T["F"] = {"idle": idle, "blocks": blocks}
    return T


# ------------------------------------------------------------------------------------------------------
# Metric registry: id -> (task list extractor, statistic)
# ------------------------------------------------------------------------------------------------------
def _sum(key):
    return lambda ts: sum(t[key] for t in ts) / len(ts) if ts and all(t.get(key) is not None for t in ts) else math.nan


def _med(key):
    return lambda ts: st.median([t[key] for t in ts]) if ts and all(t.get(key) is not None for t in ts) else math.nan


def _probes(T, kinds=("scalar", "simd")):
    out = []
    for name, ts in (T.get("D") or {}).items():
        if ts and ts[0]["kind"] in kinds:
            out += ts
    return out


def _ratio(num, den, scale=1.0):
    return lambda ts: st.ratio_of_sums([t[num] for t in ts], [t[den] for t in ts], scale) if ts else math.nan


def _clip(T, prefix):
    for k, v in (T.get("E") or {}).items():
        if k.startswith(prefix):
            return v
    return None


def _has_counters(ts):
    return bool(ts) and "cyc" in ts[0]


def registry():
    R = {}
    R["speedometer_score"] = (lambda T: T.get("B"), lambda ts: st.ratio_of_sums([t["score"] for t in ts], [1] * len(ts)))
    R["render_throughput"] = (lambda T: T.get("C"), lambda ts: st.throughput([t["work_ms"] for t in ts]))
    R["startup_fresh_ms"] = (lambda T: [t for t in T.get("A") or [] if t["kind"] == "fresh"] or None, _med("startup_ms"))
    R["startup_warm_ms"] = (lambda T: [t for t in T.get("A") or [] if t["kind"] != "fresh"] or None, _med("startup_ms"))
    R["scroll_p95_frame_ms"] = (lambda T: T.get("C"), lambda ts: st.p95([f for t in ts for f in t["frames"]]))
    R["scroll_missed_frames_pct"] = (lambda T: T.get("C"), lambda ts: st.missed_frames_pct([f for t in ts for f in t["frames"]]))
    R["inp_p95_ms"] = (lambda T: T.get("C"), lambda ts: st.inp_p95([d for t in ts for d in t["inp"]],
                                                                    sum(t["interactions"] for t in ts)))
    R["video_dropped_pct_1080p"] = (lambda T: _clip(T, "h264"), _ratio("dropped", "total", 100.0))
    R["video_dropped_pct_2160p"] = (lambda T: _clip(T, "av1"), _ratio("dropped", "total", 100.0))
    for ph in "BCE":
        R[f"cpu_ms_per_task_{ph}"] = ((lambda p: lambda T: (lambda ts: ts if _has_counters(ts) else None)(
            T.get(p) if p != "E" else [x for v in (T.get("E") or {}).values() for x in v] or None))(ph), _sum("cpu_ms"))
    R["cpu_ms_per_task_D"] = (lambda T: _probes(T) if _has_counters(_probes(T)) else None, _sum("cpu_ms"))
    R["energy_j_per_task_B"] = (lambda T: T.get("B"), _sum("energy_j"))
    R["energy_j_per_task_C"] = (lambda T: T.get("C"), _sum("energy_j"))
    R["energy_j_per_s_E"] = (lambda T: [x for v in (T.get("E") or {}).values() for x in v] or None, _ratio("energy_j", "seconds"))
    R["idle_power_w"] = (lambda T: (T.get("F") or {}).get("blocks"), _med("power_w"))
    R["idle_wakeups_per_s"] = (lambda T: (lambda ts: ts if _has_counters(ts) else None)((T.get("F") or {}).get("idle")),
                               _ratio("switch_ins", "seconds"))

    def ctr(ph):
        if ph == "D":
            return lambda T: _probes(T) if _has_counters(_probes(T)) else None
        return lambda T: T.get(ph) if _has_counters(T.get(ph)) else None

    for ph in "BCD":
        R[f"instructions_per_task_{ph}"] = (ctr(ph), _sum("ins"))
        R[f"cycles_per_task_{ph}"] = (ctr(ph), _sum("cyc"))
        R[f"icache_mpki_{ph}"] = (ctr(ph), _ratio("icm", "ins", 1000.0))
    for ph in "CD":
        R[f"branch_mpki_{ph}"] = (ctr(ph), _ratio("mis", "ins", 1000.0))
    R["ipc_C"] = (ctr("C"), _ratio("ins", "cyc"))
    R["mispredict_pct_C"] = (ctr("C"), _ratio("mis", "br", 100.0))
    for name in ("json", "clone", "textdecoder", "decode_png", "decode_jpg", "decode_webp", "decode_avif",
                 "canvas_blur", "gzip", "ctl_js_int", "ctl_wasm_simd", "ctl_sha256"):
        R[f"probe_{name}"] = ((lambda n: lambda T: (T.get("D") or {}).get(n))(name),
                              lambda ts: st.throughput([t["ms"] for t in ts]))
    return R


def phase_of(metric):
    return metric["phase"]


def metric_values(T, plan, invalid_arm):
    R = registry()
    out = {}
    for m in plan["metrics"]:
        mid = m["id"]
        if invalid_arm:
            out[mid] = {"value": None, "n": 0, "why": "arm invalid"}
            continue
        if m["phase"] in T["failed"]:
            out[mid] = {"value": None, "n": 0, "why": f"phase {m['phase']} failed: {T['failed'][m['phase']]}"}
            continue
        fn, stat = R[mid]
        ts = fn(T)
        if not ts:
            why = "no ETW counter data" if ("cyc" in mid or "instr" in mid or "mpki" in mid or "ipc" in mid
                                           or "cpu_ms" in mid or "wakeups" in mid or "mispredict" in mid) \
                else "no data"
            if mid.startswith(("energy", "idle_power")):
                why = "no Energy Meter data"
            out[mid] = {"value": None, "n": 0, "why": why}
            continue
        v = stat(ts)
        out[mid] = {"value": None if v is None or (isinstance(v, float) and math.isnan(v)) else v, "n": len(ts),
                    "why": None if v is not None and not (isinstance(v, float) and math.isnan(v)) else "not computable"}
        out[mid]["_tasks"] = ts
    return out


# ------------------------------------------------------------------------------------------------------
# Comparisons
# ------------------------------------------------------------------------------------------------------
def compare(ref_vals, new_vals, plan, label):
    R = registry()
    res = {}
    controls = [m for m in plan["metrics"] if m.get("control")]
    # First the controls, to know the drift bound.
    drift = None
    for m in controls:
        r = _cmp_one(m, ref_vals, new_vals, R, None)
        res[m["id"]] = r
        if r["quality"] == "measured":
            drift = max(drift or 0.0, abs(r["delta_pct"]))
    for m in plan["metrics"]:
        if m.get("control"):
            continue
        res[m["id"]] = _cmp_one(m, ref_vals, new_vals, R, drift)
    return {"label": label, "control_drift_pct": drift, "metrics": res}


EXEMPT = ("instructions_per_task", "icache_mpki", "branch_mpki", "mispredict_pct")


def _cmp_one(m, ref_vals, new_vals, R, drift):
    a, b = ref_vals.get(m["id"], {}), new_vals.get(m["id"], {})
    if a.get("value") is None or b.get("value") is None:
        why = a.get("why") or b.get("why") or "missing"
        return {"delta": None, "delta_pct": None, "ci95": None, "quality": f"N/A: {why}"}
    better = m["better"]
    absolute = "min_effect_abs" in m
    stat = R[m["id"]][1]
    if better == "info":
        return {"delta": b["value"] - a["value"], "delta_pct": st.pct_better(a["value"], b["value"], "higher"),
                "ci95": None, "quality": "informational"}
    delta_abs = st.abs_better(a["value"], b["value"], better)
    delta_pct = st.pct_better(a["value"], b["value"], better)
    ci = st.bootstrap_ci(a["_tasks"], b["_tasks"], stat, better, absolute=absolute)
    eff = m.get("min_effect_abs") if absolute else m.get("min_effect_pct", 1.0)
    q = st.quality(delta_abs if absolute else delta_pct, ci, a["n"], b["n"], eff,
                   control_drift=drift, drift_exempt=m["id"].startswith(EXEMPT))
    return {"delta": delta_abs, "delta_pct": delta_pct, "ci95": list(ci), "ci_unit": "abs" if absolute else "pct",
            "quality": q}


# ------------------------------------------------------------------------------------------------------
# Validity and supplementary data
# ------------------------------------------------------------------------------------------------------
def arm_validity(rec, etwres, plan):
    reasons = list(rec.get("invalid") or [])
    if rec.get("fatal"):
        reasons.append(f"fatal: {rec['fatal']}")
    for k, v in (rec.get("phases") or {}).items():
        err = v.get("error") or ""
        if not v.get("ok") and any(s in err for s in ("checksum", "mismatch", "software video decoder", "PNG pixels",
                                                      "PSNR", "differs", "invariants")):
            reasons.append(f"phase {k}: {err}")
    # Amendment 1: with the no-internet proxy flag in effect, any non-loopback connection invalidates the arm.
    flag = plan["validity"].get("arm_invalid_if_non_loopback_tcp_when_flag")
    tcp = (rec.get("sysmon") or {}).get("non_loopback_tcp") or []
    if flag and flag in (rec.get("argv_flags") or []) and tcp:
        reasons.append(f"{len(tcp)} non-loopback TCP connections despite {flag}: "
                       + ", ".join(sorted({f"{t['remote']}:{t['port']}" for t in tcp})))
    if etwres:
        h, s = etwres["header"], etwres["stats"]
        lost = (h.get("events_lost") or 0)
        frac = lost / max(1, s["cswitch"])
        if frac > plan["validity"]["max_lost_event_fraction"] or (h.get("buffers_lost") or 0) > 0:
            reasons.append(f"ETW lost events {lost} ({100 * frac:.3f}%), buffers lost {h.get('buffers_lost')}")
        if s["no_pmc"] / max(1, s["cswitch"]) > plan["validity"]["max_no_pmc_fraction"]:
            reasons.append("CSwitch events without PMC data above threshold")
    return reasons


def supplementary(rec, etwres):
    sup = {}
    if etwres:
        tpm = _ticks_per_ms(etwres)
        ph = etwres["windows"].get("phase", {})
        sup["ccx"] = {}
        for name, groups in ph.items():
            row = {}
            for ccx in ("ccx0", "ccx1"):
                w = (groups.get("tree") or {}).get(ccx)
                if w:
                    run_ms = w["run_ticks"] / tpm
                    row[ccx] = {"cycles": w["TotalCycles"], "instructions": w["InstructionRetired"],
                                "run_ms": run_ms, "effective_ghz": w["TotalCycles"] / (run_ms * 1e6) if run_ms else None,
                                "switch_ins": w.get("switch_ins", 0)}
            sup["ccx"][name] = row
        sup["etw_header"] = {k: etwres["header"].get(k) for k in ("clock_type", "events_lost", "buffers_lost",
                                                                   "buffers_written", "processors")}
        sup["etw_stats"] = etwres["stats"]
        sup["tree_processes_seen"] = len(etwres["processes"])
        whole = etwres["whole"].get("tree")
        if whole and rec.get("job_accounting"):
            etw_ms = whole["run_ticks"] / tpm
            job_ms = (rec["job_accounting"]["user_100ns"] + rec["job_accounting"]["kernel_100ns"]) / 1e4
            sup["tree_cpu_check"] = {"etw_cpu_ms": etw_ms, "job_cpu_ms": job_ms,
                                     "rel_diff": (etw_ms - job_ms) / job_ms if job_ms else None}
    mon = (rec.get("sysmon") or {}).get("samples") or []
    good = [s for s in mon if "private" in s]
    if good:
        sup["memory_peak"] = {"private_bytes": max(s["private"] for s in good),
                              "working_set": max(s["working_set"] for s in good)}
    sup["non_loopback_tcp"] = (rec.get("sysmon") or {}).get("non_loopback_tcp")
    sup["conditions"] = rec.get("conditions")
    sup["visibility_failures"] = [v for v in rec.get("visibility", []) if v.get("vis") != "visible"]
    sup["focus_lost"] = sum(1 for v in rec.get("visibility", []) if not v.get("focus"))
    sup["gpu"] = rec.get("gpu_checks")
    sup["foreground"] = rec.get("foreground")
    if rec.get("phases", {}).get("E", {}).get("clips"):
        sup["decoders"] = {c["clip"]: {"decoder": c["decoder"], "platform": c["platform_decoder"],
                                        "frames": c["frames"]} for c in rec["phases"]["E"]["clips"]}
    if rec.get("phases", {}).get("D", {}).get("probes"):
        sup["probe_detail"] = {p["name"]: {k: p.get(k) for k in ("psnr", "gz_bytes", "warmup_ms")}
                               for p in rec["phases"]["D"]["probes"]}
    sup["phase_seconds"] = {k: v.get("seconds") for k, v in (rec.get("phases") or {}).items()}
    return sup


# ------------------------------------------------------------------------------------------------------
def analyze_run(run_dir: Path, write=True, reparse=False):
    run_dir = Path(run_dir)
    raw = json.loads((run_dir / "raw.json").read_text(encoding="utf-8"))
    plan = json.loads((REPO / "configs" / "plan.json").read_text(encoding="utf-8"))
    arms_cfg = json.loads((REPO / "configs" / "arms.json").read_text(encoding="utf-8"))["arms"]
    out = {"schema_version": SCHEMA_VERSION, "run_id": raw["run_id"], "mode": raw.get("mode"),
           "short": raw.get("short"), "etw": raw.get("etw"), "plan_sha256": raw.get("plan_sha256"),
           "aborted": raw.get("aborted"), "host": raw.get("host"), "calibration": _cal_summary(raw.get("calibration")),
           "rounds": [], "arms": {}, "comparisons": {}}
    per_round_vals = []
    for rr in raw.get("rounds", []):
        rvals = {}
        for arm, rec in rr["arms"].items():
            etwres = etw_for_arm(rec, run_dir / f"etw-r{rr['round']}-{arm}.json", reparse) if raw.get("etw") else None
            reasons = arm_validity(rec, etwres, plan)
            T = build_tasks(rec, etwres) if rec.get("phases") else {"failed": {"*": "not run"}}
            vals = metric_values(T, plan, bool(reasons))
            rvals[arm] = vals
            out["arms"].setdefault(arm, {"label": arms_cfg[arm]["label"], "rounds": []})
            out["arms"][arm]["rounds"].append({
                "round": rr["round"], "position": rec.get("position"), "valid": not reasons, "invalid_reasons": reasons,
                "phase_status": {k: ("ok" if v.get("ok") else v.get("error")) for k, v in (rec.get("phases") or {}).items()},
                "metrics": {k: {kk: vv for kk, vv in v.items() if not kk.startswith("_")} for k, v in vals.items()},
                "supplementary": supplementary(rec, etwres),
                "manifest": {"exe_name": Path(rec.get("exe", "")).name, "hashes": rec.get("hashes"),
                             "version": _version(rec), "flags": rec.get("argv_flags"),
                             "build": arms_cfg[arm]["build"]}})
        per_round_vals.append(rvals)
        out["rounds"].append({"round": rr["round"], "order": rr["order"], "waits": rr.get("waits")})
    if per_round_vals:
        if len(per_round_vals) == 1:
            v = per_round_vals[0]
            for ref, new, label in PAIRS:
                if ref in v and new in v:
                    out["comparisons"][f"{new}_vs_{ref}"] = compare(v[ref], v[new], plan, label)
        else:
            out["comparisons"] = paired(per_round_vals, plan)
    out["verdict"] = verdict(out, plan)
    if "W_vs_B" in out["comparisons"]:
        out["verdict"]["w512"] = verdict_w512(out, plan)
    from bench import schema
    errs = schema.validate(clean(out)) + schema.check_plan_consistency(out, plan)
    out["schema_errors"] = errs
    if errs:
        print("results.json schema problems:", *errs[:20], sep="\n  ")
    if write:
        (run_dir / "results.json").write_text(json.dumps(clean(out), indent=1, default=_nan, allow_nan=False),
                                              encoding="utf-8")
    return out


# (reference arm, new arm, label). W vs B is plan amendment 2 (configs/plan.json -> w512_comparison).
PAIRS = (("A", "B", "B vs A (custom PGO, primary)"), ("C", "B", "B vs C (overall upgrade delta)"),
         ("B", "W", "W vs B (512-bit vs 256-bit auto-vectorization, plan amendment 2)"))


def paired(rounds, plan):
    res = {}
    for ref, new, label in PAIRS:
        if not any(ref in v and new in v for v in rounds):
            continue
        mets = {}
        for m in plan["metrics"]:
            absolute = "min_effect_abs" in m   # metrics whose minimum effect is in percentage points
            diff = st.abs_better if absolute else st.pct_better
            diffs = []
            for v in rounds:
                a, b = v.get(ref, {}).get(m["id"], {}), v.get(new, {}).get(m["id"], {})
                if a.get("value") is not None and b.get("value") is not None:
                    d = diff(a["value"], b["value"], "higher" if m["better"] == "info" else m["better"])
                    if not math.isnan(d):
                        diffs.append(d)
            med, ci = st.paired_ci(diffs)
            eff = m.get("min_effect_abs") if absolute else m.get("min_effect_pct", 1.0)
            if not diffs:
                q = "N/A: no round with values for both arms"
            elif m["better"] == "info":
                q = "informational"
            else:
                q = ("measured" if (len(diffs) >= 5 and not math.isnan(ci[0]) and (ci[0] > 0 or ci[1] < 0)
                                    and abs(med) >= eff) else "within noise")
            rec = {"delta_pct": None if absolute else med, "delta": med if absolute else None,
                   "ci95": list(ci), "ci_unit": "abs" if absolute else "pct", "rounds": len(diffs), "quality": q}
            if absolute and diffs:
                rec["delta_pct"] = med   # report column shows points for these metrics (ci_unit 'abs')
            mets[m["id"]] = rec
        res[f"{new}_vs_{ref}"] = {"label": label, "metrics": mets}
    return res


def verdict(out, plan):
    cmp = out["comparisons"].get("B_vs_A")
    if not cmp:
        return {"pgo": "N/A: comparison B vs A not available"}
    pe = plan["primary_comparison"]["primary_endpoint"]
    p = cmp["metrics"].get(pe, {})
    ctl = {m["id"]: cmp["metrics"].get(m["id"], {}) for m in plan["metrics"] if m.get("control")}
    ctl_measured = {k: v.get("delta_pct") for k, v in ctl.items() if v.get("quality") == "measured"}
    q = p.get("quality", "N/A")
    if q.startswith("N/A"):
        text = f"N/A: primary endpoint {pe} unavailable ({q})"
    elif q == "measured" and (p.get("delta_pct") or 0) > 0 and \
            all(abs(v) < abs(p["delta_pct"]) for v in ctl_measured.values()):
        text = "measured improvement on held-out work"
    elif q == "measured" and (p.get("delta_pct") or 0) < 0:
        text = "measured regression on held-out work"
    else:
        text = "no measurable difference on held-out work (within noise)"
    return {"pgo": text, "primary_endpoint": pe, "primary": p, "controls_measured": ctl_measured}


ENERGY = ("energy_j_per_task_B", "energy_j_per_task_C", "energy_j_per_s_E", "idle_power_w")
ICACHE = ("icache_mpki_B", "icache_mpki_C", "icache_mpki_D")


def verdict_w512(out, plan):
    """Pre-registered rule of plan amendment 2 (w512_comparison.rules R1-R3). Positive delta = W better."""
    wc = plan.get("w512_comparison") or {}
    mets = out["comparisons"]["W_vs_B"]["metrics"]
    ctl_ids = {m["id"] for m in plan["metrics"] if m.get("control")}
    judged = [m for m in plan["metrics"] if m["id"] not in ctl_ids and m["better"] != "info"]
    q = lambda mid: (mets.get(mid) or {}).get("quality", "N/A")
    d = lambda mid: (mets.get(mid) or {}).get("delta_pct")
    worse = [m["id"] for m in judged if q(m["id"]) == "measured" and (d(m["id"]) or 0) < 0]
    better = [m["id"] for m in judged if q(m["id"]) == "measured" and (d(m["id"]) or 0) > 0]
    missing = [m["id"] for m in judged if q(m["id"]).startswith("N/A")]
    ic = {k: d(k) for k in ICACHE}
    size = wc.get("chrome_dll_size_change_pct")
    r2_fail = [k for k, v in ic.items() if v is None or v < -2.0] + (["chrome.dll size"] if size is None or size > 2.0 else [])
    en = {k: d(k) for k in ENERGY}
    en_worse = [k for k in ENERGY if q(k) == "measured" and (d(k) or 0) < 0]
    en_known = [v for v in en.values() if v is not None]
    all_worse = bool(en_known) and all(v < 0 for v in en_known)
    rules = {"R1": {"ok": not worse, "measured_worse": worse},
             "R2": {"ok": not r2_fail, "icache_change_pct": ic, "chrome_dll_size_change_pct": size, "failed": r2_fail},
             "R3": {"ok": not en_worse and not all_worse and bool(en_known), "energy_change_pct": en,
                    "measured_worse": en_worse, "all_medians_worse": all_worse}}
    ctl = {k: d(k) for k in ctl_ids if q(k) == "measured"}
    if all(r["ok"] for r in rules.values()):
        text = "adopt 512-bit (measured gain)" if better else "adopt 512-bit (no measured difference)"
    else:
        text = "keep 256-bit"
    return {"decision": text, "rules": rules, "measured_better": better, "metrics_missing": missing,
            "controls_measured": ctl}


def _version(rec):
    v = rec.get("cdp_version") or {}
    return {k: v.get(k) for k in ("product", "revision", "jsVersion")} if v else None


def clean(o):
    """Replace NaN/inf by None recursively (strict JSON)."""
    if isinstance(o, float):
        return None if (math.isnan(o) or math.isinf(o)) else o
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    return o


def _cal_summary(cal):
    if not cal:
        return None
    return {"ok": cal.get("ok"), "failures": cal.get("failures"), "summary": cal.get("summary"),
            "error": cal.get("error")}


def _nan(o):
    if isinstance(o, float) and math.isnan(o):
        return None
    return str(o)


def smoke_summary(res):
    s = {"aborted": res.get("aborted")}
    for arm, a in res["arms"].items():
        r = a["rounds"][0]
        s[arm] = {"valid": r["valid"], "invalid": r["invalid_reasons"], "phases": r["phase_status"],
                  "metrics": {k: (round(v["value"], 3) if isinstance(v.get("value"), float) else v.get("value"))
                              for k, v in r["metrics"].items() if v.get("value") is not None},
                  "na": {k: v["why"] for k, v in r["metrics"].items() if v.get("value") is None}}
    return s
