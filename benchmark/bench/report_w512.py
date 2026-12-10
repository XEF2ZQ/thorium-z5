"""Report for plan amendment 2: arm W (512-bit auto-vectorization) vs arm B (256-bit).

results.json -> RESULTS.md, results.csv and charts for the W-vs-B run, published to <repo>/w512/ so the
A/B/C publication (RESULTS.md, results/) is never overwritten.
"""
from __future__ import annotations

import csv
import io
import json
import shutil
from pathlib import Path

from .report import (REPO, ART, fmt, fmt_delta, hbar_svg, _arm_metric, _index, _val, _mode_note, scrub_text,
                     deviation_lines, export_raw_summaries)

ARMS = ("B", "W")


def _cmp(res, mid):
    return (res["comparisons"].get("W_vs_B") or {}).get("metrics", {}).get(mid) or {}


def charts(res, plan, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    made = []

    def write(name, svg):
        (out_dir / name).write_text(svg, encoding="utf-8")
        made.append(name)

    note = _mode_note(res)
    mids = ["cycles_per_task_C", "cycles_per_task_D", "cycles_per_task_B", "instructions_per_task_C",
            "instructions_per_task_D", "cpu_ms_per_task_C", "cpu_ms_per_task_D", "cpu_ms_per_task_E"]
    labels = ["C cycles/round", "D cycles/iter", "B cycles/iter", "C instructions/round", "D instructions/iter",
              "C CPU ms/round", "D CPU ms/iter", "E CPU ms/s video"]
    write("w1-work.svg", hbar_svg("Work per task, 512-bit (W) vs 256-bit (B) (index, B = 100)",
                                  f"Lower is better. Browser process tree. {note}",
                                  labels, _index(res, mids, ARMS, "B"), "index (B = 100)", ref_line=100))
    probes = [m["id"] for m in plan["metrics"] if m["id"].startswith("probe_")]
    write("w2-probes.svg", hbar_svg("Native probe throughput, W vs B (index, B = 100)",
                                    "Higher is better. ctl_* are negative controls (expected ~100).",
                                    [p[6:] for p in probes], _index(res, probes, ARMS, "B"), "index (B = 100)",
                                    ref_line=100))
    mids = ["icache_mpki_B", "icache_mpki_C", "icache_mpki_D", "branch_mpki_C", "branch_mpki_D"]
    write("w3-mpki.svg", hbar_svg("I-cache misses and branch mispredicts per 1,000 instructions",
                                  "Lower is better. ICMiss is the Windows PMC source name.",
                                  ["ICMiss MPKI, B (Speedometer)", "ICMiss MPKI, C", "ICMiss MPKI, D",
                                   "branch MPKI, C", "branch MPKI, D"],
                                  {a: [_val(res, a, m) for m in mids] for a in ARMS if a in res["arms"]},
                                  "events per 1,000 instructions"))
    mids = ["energy_j_per_task_C", "energy_j_per_task_B", "energy_j_per_s_E", "idle_power_w", "speedometer_score",
            "render_throughput", "startup_warm_ms", "scroll_p95_frame_ms", "inp_p95_ms"]
    write("w4-energy-latency.svg", hbar_svg("Energy, throughput and latency, W vs B (index, B = 100)",
                                            "Energy, startup, P95 frame, INP: lower is better. "
                                            "Speedometer, render throughput: higher is better.",
                                            ["C energy/round", "B energy/iter", "E playback power", "F idle power",
                                             "Speedometer 3.1", "render throughput", "startup warm",
                                             "P95 scroll frame", "P95 INP"],
                                            _index(res, mids, ARMS, "B"), "index (B = 100)", ref_line=100))
    return made


def results_csv(res, plan) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["metric", "plan_no", "phase", "unit", "better", "label", "B", "W", "W_vs_B_pct", "W_vs_B_ci_lo",
                "W_vs_B_ci_hi", "W_vs_B_quality"])
    for m in plan["metrics"]:
        c = _cmp(res, m["id"])
        ci = c.get("ci95") or [None, None]
        w.writerow([m["id"], m["n"], m["phase"], m["unit"], m["better"], m.get("label")] +
                   [_val(res, a, m["id"]) for a in ARMS] + [c.get("delta_pct"), ci[0], ci[1], c.get("quality")])
    return buf.getvalue()


def _rule_lines(v, plan):
    rules = (plan.get("w512_comparison") or {}).get("rules", {})
    out = []
    for rid, r in (v.get("rules") or {}).items():
        detail = {k: x for k, x in r.items() if k != "ok"}
        out.append(f"- **{rid}** {'holds' if r['ok'] else 'FAILS'}: {rules.get(rid, '')}  \n"
                   f"  `{json.dumps(detail, default=lambda o: None)}`")
    return out


def results_md(res, plan, chart_names, deviations=None) -> str:
    L = ["# 512-bit vs 256-bit auto-vectorization: results\n"]
    wc = plan.get("w512_comparison") or {}
    L.append(f"Run `{res['run_id']}`, mode **{res.get('mode')}**. Pre-registered as plan amendment 2 "
             f"(`configs/plan.json` → `w512_comparison`); plan SHA-256 `{(res.get('plan_sha256') or '')[:16]}…`.\n")
    L.append(f"**Question:** {wc.get('question', '')}\n")
    if res.get("aborted"):
        L.append(f"**Run aborted:** {res['aborted']}\n")
    v = (res.get("verdict") or {}).get("w512") or {}
    L.append(f"## Decision (pre-registered rule): **{v.get('decision', 'N/A')}**\n")
    L.extend(_rule_lines(v, plan))
    if v.get("measured_better"):
        L.append(f"- Measured better for W: {', '.join('`' + m + '`' for m in v['measured_better'])}")
    if v.get("controls_measured"):
        L.append(f"- Negative controls with a measured difference (drift): `{json.dumps(v['controls_measured'])}`")
    if v.get("metrics_missing"):
        L.append(f"- Metrics without data: {', '.join(v['metrics_missing'])}")
    L.append(f"- Static, before the run: {wc.get('known_before_registration', '')}\n")
    L.append("## Validity\n")
    for arm in ARMS:
        a = res["arms"].get(arm)
        if not a:
            L.append(f"- **{arm}**: not run")
            continue
        for r in a["rounds"]:
            L.append(f"- **{arm}**, round {r['round']} ({a['label']}): "
                     f"{'valid' if r['valid'] else 'INVALID: ' + '; '.join(r['invalid_reasons'])}. Phases: " +
                     ", ".join(f"{k} {'ok' if s == 'ok' else 'FAILED (' + str(s)[:80] + ')'}"
                               for k, s in r["phase_status"].items()))
    cal = res.get("calibration") or {}
    if cal:
        L.append(f"- Counter calibration: {'passed' if cal.get('ok') else 'FAILED'}")
    L.append("")
    L.append("## Table\n")
    L.append("Values are medians over rounds; Δ is the median of per-round paired differences. "
             "Δ is direction-aware: **positive always means W (512-bit) is better**. Brackets: bootstrap 95% CI. "
             "Quality per the pre-registered noise rule.\n")
    L.append("| # | Metric | Label | B (256-bit) | W (512-bit) | W vs B (Δ) | quality |")
    L.append("|---|---|---|---|---|---|---|")
    for m in plan["metrics"]:
        c = _cmp(res, m["id"])
        vals = []
        for a in ARMS:
            val, why = _arm_metric(res, a, m["id"])
            vals.append(fmt(val) if val is not None else f"N/A ({(why or 'not run')[:40]})")
        L.append(f"| {m['n'] or 'ctl'} | `{m['id']}` ({m['unit']}) | {m.get('label', '')} | {vals[0]} | {vals[1]} | "
                 f"{fmt_delta(c)} | {c.get('quality', 'N/A')} |")
    L.append("")
    if deviations:
        L.append("## Protocol deviations and run conditions\n")
        L.extend(deviations)
        L.append("")
    L.append("## Charts\n")
    L.extend(f"![{c}](charts/{c})" for c in chart_names)
    L.append("")
    return "\n".join(L)


def write_reports(run_dir: Path, res, publish_dir: Path | None = None):
    plan = json.loads((REPO / "configs" / "plan.json").read_text(encoding="utf-8"))
    run_dir = Path(run_dir)
    names = charts(res, plan, run_dir / "charts")
    md = results_md(res, plan, names, deviation_lines(run_dir, res))
    (run_dir / "RESULTS.md").write_text(md, encoding="utf-8")
    (run_dir / "results.csv").write_text(results_csv(res, plan), encoding="utf-8")
    if publish_dir and not res.get("short") and not res.get("aborted"):
        dest = Path(publish_dir)
        data = dest / "results"
        data.mkdir(parents=True, exist_ok=True)
        (dest / "RESULTS.md").write_text(scrub_text(md.replace("](charts/", "](results/charts/")), encoding="utf-8")
        for f in ("results.json", "results.csv"):
            (data / f).write_text(scrub_text((run_dir / f).read_text(encoding="utf-8")), encoding="utf-8")
        shutil.copytree(run_dir / "charts", data / "charts", dirs_exist_ok=True)
        export_raw_summaries(run_dir, data)
    return names
