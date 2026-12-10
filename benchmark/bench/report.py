"""results.json -> RESULTS.md, results.csv, charts/*.svg (at most 6), scrubbed copies for the repository."""
from __future__ import annotations

import csv
import io
import json
import math
import os
import re
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ART = Path(r"C:\z5-artifacts\bench")
ARM_COLORS = {"A": "#257de0", "B": "#f47230", "C": "#00b894", "W": "#7c5cd6"}  # dataviz reference palette, slots 1-4
TEXT, TEXT2, GRID = "#191919", "#666666", "#e4e4e4"


def fmt(v, unit=""):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "N/A"
    a = abs(v)
    if a >= 1e9:
        s = f"{v / 1e9:.3f} G"
    elif a >= 1e6:
        s = f"{v / 1e6:.3f} M"
    elif a >= 1000:
        s = f"{v:,.0f}"
    elif a >= 10:
        s = f"{v:.1f}"
    else:
        s = f"{v:.3f}"
    return s


def fmt_delta(c):
    if not c or c.get("delta_pct") is None:
        return "N/A"
    if c.get("ci_unit") == "abs":
        lo, hi = c.get("ci95") or (None, None)
        ci = f" [{lo:+.2f}, {hi:+.2f}]" if lo is not None and hi is not None else ""
        return f"{c['delta']:+.2f} pp{ci}"
    ci = ""
    if c.get("ci95") and c["ci95"][0] is not None and c["ci95"][1] is not None:
        ci = f" [{c['ci95'][0]:+.1f}, {c['ci95'][1]:+.1f}]"
    return f"{c['delta_pct']:+.2f}%{ci}"


# --------------------------------------------------------------------------------------------------------
# Privacy scrubbing (user names, profile paths, host names)
# --------------------------------------------------------------------------------------------------------
def scrub_text(s: str) -> str:
    user = os.environ.get("USERNAME", "")
    host = os.environ.get("COMPUTERNAME", "")
    home = os.path.expanduser("~")
    for needle, rep in ((home, "%USERPROFILE%"), (home.replace("\\", "/"), "%USERPROFILE%"),
                        (home.replace("\\", "\\\\"), "%USERPROFILE%")):
        if needle:
            s = s.replace(needle, rep)
    for word in filter(None, {user, host, host.lower()}):
        s = re.sub(re.escape(word), "<redacted>", s, flags=re.I)
    return s


# --------------------------------------------------------------------------------------------------------
# Charts: grouped horizontal bars, linear axis from zero, direct value labels, legend, <title> tooltips
# --------------------------------------------------------------------------------------------------------
def lab(v):
    return f"{v:,.0f}" if abs(v) >= 1000 else f"{v:.3g}"


def nice_step(raw):
    """Round a raw tick step up to 1, 2, 2.5 or 5 x 10^k."""
    mag = 10 ** math.floor(math.log10(raw))
    for f in (1, 2, 2.5, 5, 10):
        if raw <= f * mag:
            return f * mag
    return 10 * mag


def hbar_svg(title, subtitle, cats, series, unit, ref_line=None, width=760):
    arms = [a for a in ("A", "B", "C", "W") if a in series]
    bar_h, gap_in, gap_cat = 14, 2, 14
    left, right, top = 210, 90, 64
    group_h = len(arms) * (bar_h + gap_in) - gap_in
    height = top + len(cats) * (group_h + gap_cat) + 40
    vals = [v for a in arms for v in series[a] if v is not None and not math.isnan(v)]
    vmax = max(vals + ([ref_line] if ref_line else [])) if vals else 1
    step = nice_step(vmax / 4 if vmax > 0 else 0.25)
    n_ticks = max(1, math.ceil(vmax * 1.04 / step))
    vmax = step * n_ticks
    plot_w = width - left - right
    x = lambda v: left + plot_w * v / vmax
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
         f'font-family="system-ui, -apple-system, Segoe UI, sans-serif" role="img" aria-label="{title}">',
         f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
         f'<text x="16" y="24" font-size="15" font-weight="600" fill="{TEXT}">{title}</text>',
         f'<text x="16" y="42" font-size="12" fill="{TEXT2}">{subtitle}</text>']
    lx = left
    for a in arms:  # legend
        o.append(f'<rect x="{lx}" y="50" width="10" height="10" rx="2" fill="{ARM_COLORS[a]}"/>'
                 f'<text x="{lx + 14}" y="59" font-size="11" fill="{TEXT}">arm {a}</text>')
        lx += 70
    # grid + axis (starts at zero)
    for k in range(n_ticks + 1):
        v = step * k
        o.append(f'<line x1="{x(v):.1f}" y1="{top}" x2="{x(v):.1f}" y2="{height - 34}" stroke="{GRID}" stroke-width="1"/>'
                 f'<text x="{x(v):.1f}" y="{height - 20}" font-size="10" fill="{TEXT2}" text-anchor="middle">{lab(v)}</text>')
    o.append(f'<text x="{left + plot_w / 2:.0f}" y="{height - 6}" font-size="11" fill="{TEXT2}" text-anchor="middle">{unit}</text>')
    if ref_line:
        o.append(f'<line x1="{x(ref_line):.1f}" y1="{top - 4}" x2="{x(ref_line):.1f}" y2="{height - 34}" '
                 f'stroke="{TEXT2}" stroke-width="1" stroke-dasharray="3 3"/>')
    y = top
    for i, c in enumerate(cats):
        o.append(f'<text x="{left - 8}" y="{y + group_h / 2 + 4:.0f}" font-size="11" fill="{TEXT}" text-anchor="end">{c}</text>')
        for a in arms:
            v = series[a][i]
            if v is None or math.isnan(v):
                o.append(f'<text x="{left + 4}" y="{y + bar_h - 3}" font-size="10" fill="{TEXT2}">N/A</text>')
            else:
                w = max(1.0, x(v) - left)
                o.append(f'<rect x="{left}" y="{y}" width="{w:.1f}" height="{bar_h}" rx="2" fill="{ARM_COLORS[a]}">'
                         f'<title>arm {a}, {c}: {v:.4g} {unit}</title></rect>'
                         f'<text x="{left + w + 4:.1f}" y="{y + bar_h - 3}" font-size="10" fill="{TEXT}">{lab(v)}</text>')
            y += bar_h + gap_in
        y += gap_cat - gap_in
    o.append("</svg>")
    return "\n".join(o)


def _mode_note(res):
    n = max((len(a["rounds"]) for a in res["arms"].values()), default=0)
    return f"Median of {n} rounds." if n > 1 else "Single screening pass."


def _first_round(res, arm):
    a = res["arms"].get(arm)
    return a["rounds"][0] if a and a["rounds"] else None


def _arm_metric(res, arm, mid):
    """(value, why) for an arm: the single round's value, or the median over rounds that have one."""
    a = res["arms"].get(arm)
    if not a or not a["rounds"]:
        return None, "not run"
    ms = [(r["metrics"].get(mid) or {}) for r in a["rounds"]]
    vals = [m["value"] for m in ms if m.get("value") is not None]
    if not vals:
        return None, next((m.get("why") for m in ms if m.get("why")), "no data")
    vals.sort()
    k = len(vals)
    return (vals[k // 2] if k % 2 else (vals[k // 2 - 1] + vals[k // 2]) / 2), None


def _val(res, arm, mid):
    return _arm_metric(res, arm, mid)[0]


def _index(res, mids, arms=("A", "B", "C"), base_arm="A"):
    series = {}
    for a in arms:
        if a not in res["arms"]:
            continue
        row = []
        for m in mids:
            base, v = _val(res, base_arm, m), _val(res, a, m)
            row.append(100.0 * v / base if base and v is not None else None)
        series[a] = row
    return series


def charts(res, plan, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    made = []
    better = {m["id"]: m["better"] for m in plan["metrics"]}

    def write(name, svg):
        (out_dir / name).write_text(svg, encoding="utf-8")
        made.append(name)

    mids = ["cycles_per_task_C", "instructions_per_task_C", "cpu_ms_per_task_C",
            "cycles_per_task_D", "instructions_per_task_D", "cpu_ms_per_task_D",
            "cycles_per_task_B", "instructions_per_task_B", "cpu_ms_per_task_B"]
    labels = ["C cycles/task", "C instructions/task", "C CPU ms/task", "D cycles/iter", "D instructions/iter",
              "D CPU ms/iter", "B cycles/iter (trained)", "B instructions/iter (trained)", "B CPU ms/iter (trained)"]
    write("1-work-per-task.svg", hbar_svg("Work per task, browser process tree (index, A = 100)",
                                          f"Lower is better. C, D held-out; B trained-on. {_mode_note(res)}",
                                          labels, _index(res, mids), "index (A = 100)", ref_line=100))
    mids = ["branch_mpki_C", "branch_mpki_D", "icache_mpki_C", "icache_mpki_D", "icache_mpki_B"]
    series = {a: [_val(res, a, m) for m in mids] for a in ("A", "B", "C") if a in res["arms"]}
    write("2-mpki.svg", hbar_svg("Branch mispredicts and ICMiss per 1,000 instructions",
                                 "Lower is better. Browser process tree; ICMiss is the Windows PMC source name.",
                                 ["branch MPKI, C", "branch MPKI, D", "ICMiss MPKI, C", "ICMiss MPKI, D",
                                  "ICMiss MPKI, B (trained)"], series, "events per 1,000 instructions"))
    probes = [m["id"] for m in plan["metrics"] if m["id"].startswith("probe_")]
    write("3-probes.svg", hbar_svg("Native probe throughput (index, A = 100)",
                                   "Higher is better. ctl_* are negative controls (expected ~100).",
                                   [p[6:] for p in probes], _index(res, probes), "index (A = 100)", ref_line=100))
    mids = ["energy_j_per_task_C", "energy_j_per_task_B", "energy_j_per_s_E", "idle_power_w", "idle_wakeups_per_s"]
    write("4-energy.svg", hbar_svg("Energy and idle (index, A = 100)",
                                   "Lower is better. EMI 'Apu Power' channel (SoC telemetry, not laptop energy).",
                                   ["C energy/round", "B energy/iter (trained)", "E playback power", "F idle power",
                                    "F idle switch-ins/s"], _index(res, mids), "index (A = 100)", ref_line=100))
    mids = ["startup_fresh_ms", "startup_warm_ms", "scroll_p95_frame_ms", "inp_p95_ms", "render_throughput",
            "speedometer_score"]
    write("5-latency-throughput.svg", hbar_svg("Latency and throughput (index, A = 100)",
                                               "Startup, P95 frame, INP: lower is better. Throughput, Speedometer: higher is better.",
                                               ["startup fresh", "startup warm", "P95 scroll frame", "P95 INP",
                                                "render throughput", "Speedometer 3.1"],
                                               _index(res, mids), "index (A = 100)", ref_line=100))
    cen = {}
    for a in ("A", "B", "C"):
        p = ART / "census" / f"{a}.json"
        if p.exists():
            cen[a] = json.loads(p.read_text(encoding="utf-8"))["per_million"]
    if cen:
        keys = ["zmm", "ymm", "xmm_vector", "evex", "opmask"]
        write("6-simd-census.svg", hbar_svg("Static vector-instruction census of chrome.dll",
                                            "Generated code, not executed code. Instructions per million.",
                                            keys, {a: [cen[a].get(k) for k in keys] for a in cen},
                                            "per million instructions"))
    return made


# --------------------------------------------------------------------------------------------------------
def results_csv(res, plan) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["metric", "plan_no", "phase", "unit", "better", "label", "A", "B", "C", "B_vs_A_pct",
                "B_vs_A_ci_lo", "B_vs_A_ci_hi", "B_vs_A_quality", "B_vs_C_pct", "B_vs_C_ci_lo", "B_vs_C_ci_hi",
                "B_vs_C_quality"])
    for m in plan["metrics"]:
        row = [m["id"], m["n"], m["phase"], m["unit"], m["better"], m.get("label")]
        row += [_val(res, a, m["id"]) for a in ("A", "B", "C")]
        for k in ("B_vs_A", "B_vs_C"):
            c = (res["comparisons"].get(k) or {}).get("metrics", {}).get(m["id"]) or {}
            ci = c.get("ci95") or [None, None]
            row += [c.get("delta_pct"), ci[0], ci[1], c.get("quality")]
        w.writerow(row)
    return buf.getvalue()


def results_md(res, plan, chart_names, deviations=None, interpretation=None) -> str:
    L = []
    cal = res.get("calibration") or {}
    L.append("# Results\n")
    L.append(f"Run `{res['run_id']}`, mode **{res.get('mode')}**"
             f"{' (SMOKE: shortened work, not a result)' if res.get('short') else ''}. "
             f"Plan SHA-256 `{(res.get('plan_sha256') or '')[:16]}…` (configs/plan.json, pre-registered).\n")
    if res.get("aborted"):
        L.append(f"**Run aborted:** {res['aborted']}\n")
    L.append("## Validity\n")
    for arm, a in res["arms"].items():
        for r in a["rounds"]:
            rtag = f", round {r['round']}" if len(a["rounds"]) > 1 else ""
            L.append(f"- **{arm}**{rtag} ({a['label']}): "
                     f"{'valid' if r['valid'] else 'INVALID: ' + '; '.join(r['invalid_reasons'])}. "
                     f"Phases: " + ", ".join(f"{k} {'ok' if v == 'ok' else 'FAILED (' + str(v)[:80] + ')'}"
                                             for k, v in r["phase_status"].items()))
    if cal:
        L.append(f"- Counter calibration: {'passed' if cal.get('ok') else 'FAILED'} "
                 f"{json.dumps(cal.get('summary', {}).get('loop', {}))} {json.dumps(cal.get('summary', {}).get('random', {}))}")
    L.append("")
    L.append("## Table\n")
    L.append(("Values are medians over rounds; Δ is the median of per-round paired differences. "
              if res.get("mode") == "publication" else "") +
             "Δ% is direction-aware: **positive always means B is better**. Brackets: bootstrap 95% CI. "
             "Quality per the pre-registered noise rule. Counter metrics cover the browser process tree.\n")
    L.append("| # | Metric | Label | A | B | C | B vs A (Δ, %) | B vs C (Δ, %) | quality B vs A / B vs C |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for m in plan["metrics"]:
        ca = (res["comparisons"].get("B_vs_A") or {}).get("metrics", {}).get(m["id"]) or {}
        cc = (res["comparisons"].get("B_vs_C") or {}).get("metrics", {}).get(m["id"]) or {}
        vals = []
        for a in ("A", "B", "C"):
            v, why = _arm_metric(res, a, m["id"])
            vals.append(fmt(v) if v is not None else f"N/A ({(why or 'not run')[:40]})")
        L.append(f"| {m['n'] or 'ctl'} | `{m['id']}` ({m['unit']}) | {m.get('label', '')} | {vals[0]} | {vals[1]} | {vals[2]} | "
                 f"{fmt_delta(ca)} | {fmt_delta(cc)} | {ca.get('quality', 'N/A')} / {cc.get('quality', 'N/A')} |")
    L.append("| 15 | static SIMD census | generated code | see chart 6 | | | | | descriptive |")
    L.append("| — | top-down (frontend/backend/bad speculation) | | N/A | N/A | N/A | | | N/A: " +
             plan["out_of_scope"]["topdown"] + " |")
    L.append("| — | GPU engine utilization | | N/A | N/A | N/A | | | N/A: see DECISIONS.md D7 |")
    L.append("")
    v = res.get("verdict", {})
    L.append("## Verified observations\n")
    L.append(f"**Primary verdict (pre-registered rule):** {v.get('pgo')}.\n")
    L.extend(observation_paragraphs(res, plan))
    if deviations:
        L.append("\n## Protocol deviations and run conditions\n")
        L.extend(deviations)
    if interpretation:
        L.append("")
        L.append(interpretation)
    else:
        L.append("\n## Microarchitectural interpretation (hypotheses, not measurements)\n")
        L.append("_Not written yet._\n")
    L.append("## Charts\n")
    for c in chart_names:
        L.append(f"![{c}](charts/{c})")
    L.append("")
    return "\n".join(L)


def _q(res, key, mid):
    return (res["comparisons"].get(key) or {}).get("metrics", {}).get(mid) or {}


def observation_paragraphs(res, plan):
    out = []
    ids = ["instructions_per_task_C", "instructions_per_task_D", "cycles_per_task_C", "cycles_per_task_D",
           "branch_mpki_C", "branch_mpki_D", "icache_mpki_C", "icache_mpki_D"]
    parts = [f"`{i}` {fmt_delta(_q(res, 'B_vs_A', i))} ({_q(res, 'B_vs_A', i).get('quality', 'N/A')})" for i in ids]
    out.append("**Did custom PGO reduce instructions, cycles, branch MPKI or I-cache MPKI per task on held-out work?** "
               "B vs A, held-out phases C (rendering) and D (native probes, controls excluded): " + "; ".join(parts) + ".\n")
    ids = ["render_throughput", "cpu_ms_per_task_C", "cpu_ms_per_task_D", "energy_j_per_task_C"] + \
          [m["id"] for m in plan["metrics"] if m["id"].startswith("probe_") and not m.get("control")]
    parts = [f"`{i}` {fmt_delta(_q(res, 'B_vs_A', i))} ({_q(res, 'B_vs_A', i).get('quality', 'N/A')})" for i in ids]
    out.append("**Did that show up in time and energy?** " + "; ".join(parts) + ".\n")
    ids = [m["id"] for m in plan["metrics"] if m.get("control")]
    parts = [f"`{i}` {fmt_delta(_q(res, 'B_vs_A', i))} ({_q(res, 'B_vs_A', i).get('quality', 'N/A')})" for i in ids]
    drift = (res["comparisons"].get("B_vs_A") or {}).get("control_drift_pct")
    out.append("**Did the negative controls stay flat?** B vs A: " + "; ".join(parts) +
               (f". Control drift bound applied: {drift:.2f}%." if drift else ". No control exceeded the noise rule.") + "\n")
    tr = [f"`{i}` {fmt_delta(_q(res, 'B_vs_A', i))} ({_q(res, 'B_vs_A', i).get('quality', 'N/A')})"
          for i in ("speedometer_score", "cycles_per_task_B", "icache_mpki_B")]
    out.append("**Trained-on workloads (for the overfitting check, not the verdict):** " + "; ".join(tr) + ".\n")
    return out


def write_reports(run_dir: Path, res, publish_dir: Path | None = None):
    plan = json.loads((REPO / "configs" / "plan.json").read_text(encoding="utf-8"))
    run_dir = Path(run_dir)
    names = charts(res, plan, run_dir / "charts")
    notes = run_dir / "interpretation.md"
    md = results_md(res, plan, names, deviation_lines(run_dir, res),
                    notes.read_text(encoding="utf-8") if notes.exists() else None)
    (run_dir / "RESULTS.md").write_text(md, encoding="utf-8")
    (run_dir / "results.csv").write_text(results_csv(res, plan), encoding="utf-8")
    if publish_dir and not res.get("short") and not res.get("aborted"):
        dest = Path(publish_dir)
        data = dest / "results"
        data.mkdir(parents=True, exist_ok=True)
        (dest / "RESULTS.md").write_text(scrub_text(md.replace("](charts/", "](results/charts/")), encoding="utf-8")
        (data / "results.json").write_text(scrub_text((run_dir / "results.json").read_text(encoding="utf-8")),
                                           encoding="utf-8")
        (data / "results.csv").write_text(scrub_text((run_dir / "results.csv").read_text(encoding="utf-8")),
                                          encoding="utf-8")
        shutil.copytree(run_dir / "charts", data / "charts", dirs_exist_ok=True)
        export_raw_summaries(run_dir, data)
    return names


def _write_gz(path: Path, text: str):
    """Deterministic gzip (mtime 0) so unchanged data gives unchanged bytes in git."""
    import gzip
    with open(path, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9) as gz:
        gz.write(text.encode("utf-8"))


def _round_counts(o):
    if isinstance(o, dict):
        return {k: _round_counts(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_round_counts(v) for v in o]
    if isinstance(o, float) and math.isfinite(o) and abs(o) >= 100:
        return round(o)
    if isinstance(o, float) and math.isfinite(o):
        return float(f"{o:.6g}")
    return o


def export_raw_summaries(run_dir: Path, data: Path):
    """ETW summaries (per-window counters), power samples and manifests, scrubbed; never the ETL files."""
    raw = json.loads((run_dir / "raw.json").read_text(encoding="utf-8"))
    for f in run_dir.glob("etw-*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        d.pop("processes", None)  # per-process image names only; command lines were never stored
        # Counts are integers; pro-rated fractions below one event carry no information. Compact separators.
        d = _round_counts(d)
        _write_gz(data / (f.name + ".gz"), scrub_text(json.dumps(d, separators=(",", ":"))))
    power, manifest = {}, {}
    for rr in raw.get("rounds", []):
        for arm, rec in rr["arms"].items():
            power[f"r{rr['round']}-{arm}"] = {"channels": (rec.get("emi") or {}).get("channels"),
                                              "qpc_freq": rec.get("qpc_freq"),
                                              "samples": (rec.get("emi") or {}).get("samples")}
            manifest[arm] = {"hashes": rec.get("hashes"), "cdp_version": rec.get("cdp_version"),
                             "flags": rec.get("argv_flags"), "conditions": rec.get("conditions")}
    _write_gz(data / "power-samples.json.gz", scrub_text(json.dumps(power, separators=(",", ":"))))
    arms_cfg = json.loads((REPO / "configs" / "arms.json").read_text(encoding="utf-8"))["arms"]
    for arm, cfg in arms_cfg.items():
        m = manifest.setdefault(arm, {})
        m["build"] = cfg["build"]
        m["path"] = cfg["exe"]
        gn = cfg["build"].get("args_gn")
        if gn and Path(gn).exists():
            m["args_gn_text"] = Path(gn).read_text(encoding="utf-8", errors="replace")
    (data / "build-manifest.json").write_text(scrub_text(json.dumps(manifest, indent=1)), encoding="utf-8")
    census = {a: json.loads((ART / "census" / f"{a}.json").read_text(encoding="utf-8"))
              for a in arms_cfg if (ART / "census" / f"{a}.json").exists()}
    if census:
        (data / "simd-census.json").write_text(json.dumps(census, indent=1), encoding="utf-8")
    if raw.get("calibration"):
        (data / "calibration.json").write_text(scrub_text(json.dumps(raw["calibration"], default=str)), encoding="utf-8")


def deviation_lines(run_dir: Path, res) -> list[str]:
    """Facts recorded by the harness that a reader must see: non-loopback traffic, power, focus.
    One line per arm (all rounds); a separate bold line for any arm-round with internet traffic."""
    rawp = Path(run_dir) / "raw.json"
    if not rawp.exists():
        return []
    raw = json.loads(rawp.read_text(encoding="utf-8"))
    rounds = raw.get("rounds", [])
    out = []
    for arm in sorted({a for rr in rounds for a in rr["arms"]}):
        n_tcp, ac_all, flagged, focus, vis, secs = 0, True, True, [], 0, []
        for rr in rounds:
            rec = rr["arms"].get(arm)
            if not rec:
                continue
            tcp = (rec.get("sysmon") or {}).get("non_loopback_tcp") or []
            phases = (rec.get("windows") or {}).get("phase") or []

            def where(q):
                return next((f"phase {n}" for a, b, n in phases if a <= q <= b), "between phases")
            if tcp:
                n_tcp += len(tcp)
                by = {}
                for t in tcp:
                    k = where(t["first_qpc"])
                    by[k] = by.get(k, 0) + 1
                hosts = sorted({f"{t['remote']}:{t['port']}" for t in tcp})
                out.append(f"- **Arm {arm}, round {rr['round']}: {len(tcp)} outgoing non-loopback TCP connections from "
                           f"browser processes** (first seen: {', '.join(f'{k} ×{v}' for k, v in sorted(by.items()))}; "
                           f"remotes {', '.join(hosts)}). These are the browser's own background requests, not "
                           "workload requests (every workload was served from 127.0.0.1), and they breach the rule of "
                           "no web request during measured phases.")
            flagged &= any("proxy-server" in f for f in rec.get("argv_flags") or [])
            ac_all &= all((v or {}).get("power", {}).get("ac_online") for v in (rec.get("conditions") or {}).values())
            rres = next((x for x in res["arms"].get(arm, {}).get("rounds", []) if x["round"] == rr["round"]), {})
            sup = rres.get("supplementary", {})
            focus.append(sup.get("focus_lost"))
            vis += len(sup.get("visibility_failures") or [])
            secs.append(sum((sup.get("phase_seconds") or {}).values()))
        traffic = ("no non-loopback TCP connection in any round (no-internet proxy flag in effect)"
                   if not n_tcp and flagged else f"{n_tcp} non-loopback TCP connections in total")
        out.append(f"- Arm {arm} ({len(focus)} round{'s' if len(focus) != 1 else ''}): {traffic}; AC power "
                   f"{'throughout' if ac_all else 'NOT throughout'}; active phase time "
                   f"{', '.join(f'{x:.0f}' for x in secs)} s; window lost focus {', '.join(str(f) for f in focus)} "
                   f"times; visibility failures {vis}.")
    return out
