"""Summarize the Z5 CPU suite runs against predictions.json and draw the charts.

  python research/cpu-suite/analyze.py collect   copy the newest speed/rate logs and manifests from <OUT> into results/
  python research/cpu-suite/analyze.py           results/ -> summary.json, RESULTS.md, docs/charts/16-*.svg, 17-*.svg

Ratios are medians over reps of per-rep paired ratios (256 and 512 alternated ABBA on the same core):
speed = t256 / t512 (> 1: 512-bit faster), energy = E256 / E512 (> 1: 512-bit uses less energy).
Suite scores are geometric means of the per-benchmark median ratios, as in SPEC CPU 2017.
A difference is called "measured" when every paired ratio lies on the same side of 1.00 and the median
differs from 1.00 by at least 1 %; otherwise it is "within noise". (This rule was fixed in this file before
the first measured run finished; it is not in predictions.json.)
"""
import json
import math
import shutil
import statistics as st
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RES = HERE / "results"
sys.path.insert(0, str(ROOT / "tools"))

CORES = ["Zen 5", "Zen 5c"]
NOISE = 0.01


def collect():
    import os
    out = Path(os.environ.get("Z5_SUITE_OUT", r"C:\z5-artifacts\cpu-suite"))
    RES.mkdir(exist_ok=True)
    for mode in ("speed", "rate"):
        logs = sorted((out / "runs").glob(f"{mode}-*.jsonl"))
        if logs:
            shutil.copy(logs[-1], RES / f"{mode}.jsonl")
            print("copied", logs[-1].name, "->", f"results/{mode}.jsonl")
    for log in sorted((out / "runs").glob("calibrate-*.jsonl")):   # 256-bit build only
        shutil.copy(log, RES / log.name)
    for f in ("build.json", "census.json", "inputs.json"):
        shutil.copy(out / f, RES / Path(f).name)
    for f in RES.iterdir():   # published files must not carry local paths
        t = f.read_text(encoding="utf-8")
        assert "Users" not in t and "z5-artifacts" not in t, f"local path in {f.name}"


def load(mode):
    p = RES / f"{mode}.jsonl"
    if not p.exists():
        return None, []
    recs = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    return recs[0], [r for r in recs[1:] if r["type"] == mode]


def paired(runs, bench, core, key):
    out = []
    for rep in sorted({r["rep"] for r in runs}):
        v = {r["width"]: r for r in runs if r["bench"] == bench and r["core"] == core and r["rep"] == rep}
        if 256 in v and 512 in v:
            a, b = key(v[256]), key(v[512])
            if a and b:
                out.append(a / b)
    if not out:
        return None
    med = st.median(out)
    same_side = all(x > 1 for x in out) or all(x < 1 for x in out)
    verdict = "measured" if same_side and abs(med - 1) >= NOISE else "within noise"
    return {"median": med, "min": min(out), "max": max(out), "n": len(out), "verdict": verdict}


def med(xs):
    xs = list(xs)
    return st.median(xs) if xs else None


def geomean(xs):
    xs = [x for x in xs if x]
    return math.exp(sum(math.log(x) for x in xs) / len(xs)) if xs else None


def main():
    import make_charts as mc
    pred = json.loads((HERE / "predictions.json").read_text(encoding="utf-8"))
    build = json.loads((RES / "build.json").read_text(encoding="utf-8"))["benchmarks"]
    census = json.loads((RES / "census.json").read_text(encoding="utf-8"))
    smeta, speed = load("speed")
    rmeta, rate = load("rate")
    names = [b for b in build if b in pred["per_benchmark"]]
    names = [b for b in names if build[b]["group"] == "int"] + [b for b in names if build[b]["group"] == "fp"]
    t = lambda r: max(r["seconds"])
    rows = {}
    for b in names:
        row = {"group": build[b]["group"], "like": build[b]["like"], "prediction": pred["per_benchmark"][b],
               "census": census[b]}
        for core in CORES:
            row[f"speed {core}"] = paired(speed, b, core, t)
            row[f"core energy {core}"] = paired(speed, b, core, lambda r: r["core_j"])
            row[f"seconds {core}"] = {w: med(t(r) for r in speed if r["bench"] == b and r["core"] == core
                                                   and r["width"] == w) for w in (256, 512)} if speed else None
        row["rate"] = paired(rate, b, "all", lambda r: r["wall"])
        row["rate pkg energy"] = paired(rate, b, "all", lambda r: r["pkg_j"])
        row["rate seconds"] = {w: med(r["wall"] for r in rate if r["bench"] == b and r["width"] == w)
                               for w in (256, 512)} if rate else None
        m = row["speed Zen 5"]
        lo, hi = pred["per_benchmark"][b]["range"]
        row["prediction_hit"] = (lo <= m["median"] <= hi) if m else None
        rows[b] = row
    metrics = ["speed Zen 5", "speed Zen 5c", "rate", "core energy Zen 5", "core energy Zen 5c", "rate pkg energy"]
    suite = {}
    for grp, members in (("int", [b for b in names if rows[b]["group"] == "int"]),
                         ("fp", [b for b in names if rows[b]["group"] == "fp"]), ("all", names)):
        suite[grp] = {k: geomean([rows[b][k]["median"] for b in members if rows[b][k]]) for k in metrics}
        suite[grp]["prediction"] = geomean([rows[b]["prediction"]["central"] for b in members])
    checks = {"runs": len(speed) + len(rate),
              "checksum_mismatches": sum(not r["checksum_ok"] for r in speed + rate),
              "not_on_ac": sum(not r["ac"] for r in speed + rate),
              "prediction_hits": sum(bool(r["prediction_hit"]) for r in rows.values()),
              "benchmarks": len(names)}
    summary = {"rule": f"measured = all paired ratios on one side of 1.00 and |median - 1| >= {NOISE:.0%}",
               "checks": checks, "suite": suite, "benchmarks": rows,
               "speed_meta": smeta, "rate_meta": rmeta}
    (HERE / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    write_md(rows, suite, checks, smeta, rmeta)
    charts(mc, rows, suite, names, smeta, rmeta)
    print(json.dumps({"checks": checks, "suite": {g: {k: round(v, 4) for k, v in s.items() if v}
                                                   for g, s in suite.items()}}, indent=1))


def fmt_r(m):
    if not m:
        return "n/a"
    mark = {"measured": "**", "within noise": ""}[m["verdict"]]
    return f"{mark}{m['median']:.3f}{mark}"


def write_md(rows, suite, checks, smeta, rmeta):
    L = ["# Z5 CPU suite: results", "",
         "Generated by `analyze.py` from `results/`. Ratios: 256-bit time / 512-bit time (speed, rate) and "
         "256-bit energy / 512-bit energy; **> 1 means the 512-bit build is better**. Bold = measured "
         f"(every pair on one side of 1.00 and at least {NOISE:.0%} from it); plain = within noise.", "",
         f"Runs: {checks['runs']} · checksum mismatches between widths or copies: {checks['checksum_mismatches']} · "
         f"runs not on AC power: {checks['not_on_ac']} · speed reps: {smeta['reps'] if smeta else 'n/a'} · "
         f"rate reps: {rmeta['reps'] if rmeta else 'n/a'} ({rmeta['copies'] if rmeta else '-'} copies)", "",
         "## Suite scores (geometric means)", "",
         "| Group | Speed, Zen 5 | Speed, Zen 5c | Rate, 24 copies | Core energy, Zen 5 | Core energy, Zen 5c | "
         "Package energy, rate | Predicted speed |", "|---|---|---|---|---|---|---|---|"]
    for g, lab in (("int", "Integer (11)"), ("fp", "Floating point (6)"), ("all", "All 17")):
        s = suite[g]
        f = lambda v: f"{v:.3f}" if v else "n/a"
        L.append(f"| {lab} | {f(s['speed Zen 5'])} | {f(s['speed Zen 5c'])} | {f(s['rate'])} | "
                 f"{f(s['core energy Zen 5'])} | {f(s['core energy Zen 5c'])} | {f(s['rate pkg energy'])} | "
                 f"{f(s['prediction'])} |")
    L += ["", "## Per benchmark", "",
          "| Benchmark | Group | SPEC-like role | 256-bit s, Zen 5 | Speed, Zen 5 | Speed, Zen 5c | Rate | "
          "Core energy, Zen 5 | Package energy, rate | Predicted (range) | zmm insns, 512-bit build |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for b, r in rows.items():
        p = r["prediction"]
        sec = r["seconds Zen 5"][256] if r["seconds Zen 5"] and r["seconds Zen 5"][256] else float("nan")
        hit = "" if r["prediction_hit"] is None else (" ✓" if r["prediction_hit"] else " ✗")
        L.append(f"| {b} | {r['group']} | {r['like']} | {sec:.2f} | {fmt_r(r['speed Zen 5'])} | "
                 f"{fmt_r(r['speed Zen 5c'])} | {fmt_r(r['rate'])} | {fmt_r(r['core energy Zen 5'])} | "
                 f"{fmt_r(r['rate pkg energy'])} | {p['central']:.2f} ({p['range'][0]:.2f}–{p['range'][1]:.2f}){hit} | "
                 f"{r['census']['w512']['zmm']:,} |")
    L += ["", f"Predictions inside the pre-registered range (Zen 5 speed): {checks['prediction_hits']} of "
          f"{checks['benchmarks']}.", "",
          "Min–max of the paired ratios for every cell are in `summary.json`; raw runs are in `results/*.jsonl`.", ""]
    (HERE / "RESULTS.md").write_text("\n".join(L), encoding="utf-8")


def charts(mc, rows, suite, names, smeta, rmeta):
    """Charts 16-17 in the front-page style (tools/make_charts.hbar_chart): 256-bit = 1.00, longer is better."""
    base = ("b", "256-bit build (-mprefer-vector-width=256) = 1.00", "#C0504D")
    SPEED = [("z5", "512-bit · speed: one copy on a Zen 5 core (CPU 2)", "#8064A2"),
             ("z5c", "512-bit · speed: one copy on a Zen 5c core (CPU 12)", "#B2A1C7"),
             ("rate", "512-bit · rate: 24 copies, one per logical CPU", "#4A3470"), base]
    ENERGY = [("z5", "512-bit · core energy, speed run on Zen 5 (RAPL Core1)", "#8064A2"),
              ("z5c", "512-bit · core energy, speed run on Zen 5c (RAPL Core10)", "#B2A1C7"),
              ("rate", "512-bit · package energy, rate run (24 copies)", "#4A3470"), base]

    def mk(m):
        if not m:
            return None
        if m["verdict"] == "measured":
            return ("▲ measured", mc.GOOD) if m["median"] > 1 else ("▼ measured", mc.BAD)
        return ("≈ within noise", mc.MUTED)

    v = lambda m: m["median"] if m else None
    short = lambda b: rows[b]["like"].split(" (")[0]
    gm = (("int", "Integer geomean"), ("fp", "Floating-point geomean"), ("all", "Suite geomean"))
    count = lambda g: sum(rows[b]["group"] == g for b in names) if g != "all" else len(names)

    def build(keys):
        g = [(b, f"{rows[b]['group']} · {short(b)}", [v(rows[b][k]) for k in keys] + [1.0], mk(rows[b][keys[0]]))
             for b in names]
        g += [(lab, f"{count(x)} programs", [suite[x][k] for k in keys] + [1.0], None) for x, lab in gm]
        return g

    reps = f"{smeta['reps']} ABBA pairs" if smeta else "-"
    foot = (f"Median of {reps} per program and mode · geomeans as in SPEC CPU 2017 · "
            "marker: all pairs on one side of 1.00 and ≥ 1 % away")
    f3 = lambda x: f"{x:.3f}"
    mc.hbar_chart("16-cpu-suite-speed.svg", "Z5 CPU suite: 512-bit vs 256-bit, speed and rate",
                  "17 programs from Chromium's third_party tree, SPEC CPU 2017-style (not SPEC) · time 256 / time 512 · "
                  "longer = 512-bit faster", build(["speed Zen 5", "speed Zen 5c", "rate"]), None, 0.25, f3, foot,
                  ref=1.0, series=SPEED, label_w=210)
    mc.hbar_chart("17-cpu-suite-energy.svg", "Z5 CPU suite: 512-bit vs 256-bit, energy per task",
                  "RAPL via Windows Energy Meter · energy 256 / energy 512 · longer = 512-bit uses less",
                  build(["core energy Zen 5", "core energy Zen 5c", "rate pkg energy"]), None, 0.25, f3, foot,
                  ref=1.0, series=ENERGY, label_w=210)


if __name__ == "__main__":
    collect() if sys.argv[1:] == ["collect"] else main()
