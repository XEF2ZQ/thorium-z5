"""Summarize results.json against predictions.json and draw the README charts.

python research/simd-width/analyze.py   ->  summary.json, docs/charts/9-*.svg, 10-*.svg, 11-*.svg
Ratios are medians over reps of per-rep paired ratios (A/B alternated ABBA on the same core).
"""
import json
import statistics as st
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import make_charts as mc  # noqa: E402

R = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
P = json.loads((HERE / "predictions.json").read_text(encoding="utf-8"))
CORES = ["Zen 5", "Zen 5c"]
KERNELS = [("saxpy_f32", "k_saxpy", "saxpy  y += a·x", "float FMA, streaming"),
           ("sum_u32", "k_sum_u32", "Integer reduction", "u32 shift/xor/add"),
           ("count_u8", "k_count_u8", "Byte count", "u8 compare → u32 lanes"),
           ("blend_u8", "k_blend_u8", "Alpha blend", "u8 → u16 → u8")]
SIZES = [("L1", "16 KB"), ("L2", "512 KB"), ("DRAM", "64 MB")]
SERIES = [("z5", "Zen 5 core (CPU 2), measured", "#8064A2"),
          ("z5c", "Zen 5c core (CPU 12), measured", "#4BACC6"),
          ("model", "Analytical model, committed before measuring", "#a6a6a6")]


def paired(core, k, s, key):
    reps = sorted({r["rep"] for r in R["runs"]})
    out = []
    for rep in reps:
        v = {r["width"]: r[key] for r in R["runs"] if r["core_label"] == core and r["kernel"] == k
             and r["size"] == s and r["rep"] == rep}
        if v.get(256) and v.get(512):
            out.append(v[256] / v[512])
    return st.median(out), min(out), max(out)


def main():
    summary = {"long": {}, "short": {}}
    speed_groups, energy_groups = [], []
    for k, pk, label, sub in KERNELS:
        for s, sz in SIZES:
            row = {}
            for core in CORES:
                sp = paired(core, k, s, "cycles_per_elem")          # >1: 512 faster
                en = paired(core, k, s, "nj_per_elem")              # E256/E512 >1: 512 uses less
                w = {wd: st.median(r["core_w"] for r in R["runs"] if r["core_label"] == core and
                                   r["kernel"] == k and r["size"] == s and r["width"] == wd) for wd in (256, 512)}
                g = {wd: st.median(r["ghz"] for r in R["runs"] if r["core_label"] == core and
                                   r["kernel"] == k and r["size"] == s and r["width"] == wd) for wd in (256, 512)}
                row[core] = {"speedup_512": sp, "energy_256_over_512": en,
                             "energy_512_vs_256_pct": (1 / en[0] - 1) * 100,
                             "core_watts": w, "ghz": g}
            pred = P["long"][pk][s]
            row["model"] = {"speedup_512": pred["speedup_512"],
                            "energy_256_over_512": 1 / pred.get("energy_ratio_512", 1.0)}
            summary["long"][f"{k}/{s}"] = row
            speed_groups.append((f"{label} · {s}", f"{sub} · {sz}",
                                 [row["Zen 5"]["speedup_512"][0], row["Zen 5c"]["speedup_512"][0],
                                  row["model"]["speedup_512"]], None))
            energy_groups.append((f"{label} · {s}", f"{sub} · {sz}",
                                  [row["Zen 5"]["energy_256_over_512"][0], row["Zen 5c"]["energy_256_over_512"][0],
                                   row["model"]["energy_256_over_512"] if s == "L1" else None], None))
    for core in CORES:
        summary["short"][core] = {n: st.median(r["ns_256"] / r["ns_512"] for r in R["short"]
                                               if r["core_label"] == core and r["n"] == n) for n in range(1, 129)}
    (HERE / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")

    foot = ("Median of 5 ABBA-alternated pairs per core · same clock for both widths (5.12 GHz Zen 5, 3.28 GHz Zen 5c) · "
            "clang 24 -march=znver5 /O2")
    mc.hbar_chart("9-vector-width-speed.svg", "512-bit vs 256-bit vectorization: speed",
                  "Same source, compiled with -mprefer-vector-width=512 vs =256 · cycles per element · 256-bit = 1.00 · longer = 512 faster",
                  speed_groups, None, 0.2, lambda v: f"{v:.2f}", foot, ref=1.0, series=SERIES, label_w=210)
    mc.hbar_chart("10-vector-width-energy.svg", "512-bit vs 256-bit vectorization: core energy per element",
                  "Per-core RAPL energy (Windows Energy Meter) · 256-bit = 1.00 · longer = 512 uses less energy",
                  energy_groups, None, 0.2, lambda v: f"{v:.2f}",
                  foot + " · model energy only for L1 (A7)", ref=1.0, series=SERIES, label_w=210)
    line_chart(summary["short"])
    print(json.dumps({k: {c: round(v[c]["speedup_512"][0], 3) for c in CORES} for k, v in summary["long"].items()}))


def line_chart(short):
    W, H = 960, 470
    x0, x1, y0, y1 = 80, W - 30, 90, H - 110
    lo, hi = 0.6, 1.45
    sx = lambda n: x0 + (x1 - x0) * (n - 1) / 127
    sy = lambda v: y1 - (y1 - y0) * (min(max(v, lo), hi) - lo) / (hi - lo)
    t = mc.text
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" fill="none" stroke="#c8c8c8"/>',
         t(W / 2, 36, "Short loops: 512-bit wins or loses depending on the trip count", 21, mc.INK, "middle"),
         t(W / 2, 60, "saxpy with n elements per call, call overhead included · 256-bit time ÷ 512-bit time · above 1.00 = 512 faster",
           12.5, mc.MUTED, "middle")]
    o.append(f'<rect x="{x0}" y="{sy(hi)}" width="{x1-x0}" height="{sy(1.0)-sy(hi):.1f}" fill="#8064A2" fill-opacity="0.04"/>')
    for v in (0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4):
        Y = sy(v)
        o.append(f'<line x1="{x0}" y1="{Y:.1f}" x2="{x1}" y2="{Y:.1f}" stroke="{"#4d4d4d" if v == 1.0 else mc.GRID}"'
                 f'{" stroke-dasharray=\"4 3\"" if v == 1.0 else ""}/>')
        o.append(t(x0 - 8, Y + 4, f"{v:.1f}", 11, mc.MUTED, "end"))
    for n in (1, 8, 16, 24, 32, 48, 64, 80, 96, 112, 128):
        o.append(t(sx(n), y1 + 18, n, 11, mc.MUTED, "middle"))
    o.append(t((x0 + x1) / 2, y1 + 38, "elements per call (n)", 11.5, mc.MUTED, "middle"))
    o.append(t(x1 - 6, sy(1.42), "512 faster ↑", 11, "#8064A2", "end", "600"))
    o.append(t(x1 - 6, sy(0.63), "512 slower ↓", 11, mc.BAD, "end", "600"))
    model = {int(n): v["speedup_512"] for n, v in P["short_saxpy"].items()}
    lines = [("model", model, "#a6a6a6", 'stroke-dasharray="5 4"', 2),
             ("Zen 5c", short["Zen 5c"], "#4BACC6", "", 2),
             ("Zen 5", short["Zen 5"], "#8064A2", "", 2.4)]
    for _, d, color, dash, wdt in lines:
        pts = " ".join(f"{sx(n):.1f},{sy(d[n]):.1f}" for n in range(1, 129))
        o.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{wdt}" {dash}/>')
    ly = H - 52
    for i, (key, nm, color) in enumerate(SERIES):
        X = x0 + i * 300
        o.append(f'<rect x="{X}" y="{ly-10}" width="12" height="12" fill="{color}"/>')
        o.append(t(X + 18, ly, nm, 12, mc.INK))
    o.append(t(W / 2, H - 16, "Main loop needs ≥32 (256-bit) or ≥64 (512-bit) elements; remainders run 4-wide (xmm) or 8-wide (ymm), "
               "then scalar · median of 5 reps", 10.5, mc.MUTED, "middle"))
    o.append("</svg>")
    (mc.OUT / "11-vector-width-short-loops.svg").write_text("\n".join(o), encoding="utf-8")
    print("wrote 11-vector-width-short-loops.svg")


if __name__ == "__main__":
    main()
