"""Front-page charts for the GCC 16 masked-epilogue study, in the style of charts 1-20.

python research/simd-width/gcc/charts.py   ->  docs/charts/21-gcc-long.svg, 22-gcc-short.svg

Reads summary.json (analyze.py) and, for the markers, the per-repetition data in time.jsonl(.gz).
Bars: Zen 5 core (logical CPU 2); Zen 5c agrees within about 3 % (summary.json).
Marker on the first bar (GCC 16, 512-bit, masked): "measured" when every repetition (or layout) lies on
the same side of 1.00 and the median is at least 1 % away from it, as in the CPU suite.
"""
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import make_charts as mc  # noqa: E402
from analyze import jsonl  # noqa: E402

S = json.loads((HERE / "summary.json").read_text(encoding="utf-8"))
LAB = "Zen 5"
MAIN = "h3_512"


def mark(med, lo, hi):
    if med is None or abs(med - 1) < 0.01 or not (lo > 1 or hi < 1):
        return ("≈ within noise", mc.MUTED)
    return ("▲ measured", mc.GOOD) if med > 1 else ("▼ measured", mc.BAD)


def short_rep_gmeans():
    """per (kernel, mode, arm): gmean over n = 1..128 of c256/arm, one value per repetition"""
    per = defaultdict(lambda: defaultdict(dict))
    for r in jsonl("time.jsonl"):
        if r.get("type") == "short" and r["core_label"] == LAB and r["n"] <= 128:
            per[(r["kernel"], r["mode"])][r["rep"]][r["n"]] = r["ns"]
    out = {}
    for (k, mode), reps in per.items():
        for arm in reps[0][1]:
            g = [math.exp(statistics.mean(math.log(v["c256"] / v[arm]) for v in ns.values())) for ns in reps.values()]
            out[(k, mode, arm)] = (min(g), max(g))
    return out


def main():
    f2 = lambda v: f"{v:.2f}"
    series_long = [
        ("h3_512", "GCC 16.2 · 512-bit · masked epilogue (-O3, its znver5 default)", "#31859C"),
        ("h3_256", "GCC 16.2 · 256-bit · masked epilogue (-O3)", "#93CDDD"),
        ("c512", "Clang 24 (Chromium's) · 512-bit", "#8064A2"),
        ("c256", "Clang 24 (Chromium's) · 256-bit = 1.00 (Thorium Z5 as shipped)", "#C0504D"),
    ]
    rows = [("saxpy_f32", "L1", "Float multiply-add", "saxpy · L1 · median of 32 layouts"),
            ("saxpy_f32", "L2", "Float multiply-add", "saxpy · L2"),
            ("sum_u32", "L1", "Integer sum", "sum_u32 · L1"), ("sum_u32", "L2", "Integer sum", "sum_u32 · L2"),
            ("count_u8", "L1", "Byte count", "count_u8 · L1"), ("count_u8", "L2", "Byte count", "count_u8 · L2"),
            ("blend_u8", "L1", "Byte blend", "blend_u8 · L1"), ("blend_u8", "L2", "Byte blend", "blend_u8 · L2")]
    groups = []
    for k, size, lab, sub in rows:
        if k == "saxpy_f32" and size == "L1":  # layout-sensitive: median over 32 x-y distances
            vals = [S["layout"][f"{LAB}|{a}"]["speed_vs_c256_median"] for a, _, _ in series_long]
            m = S["layout"][f"{LAB}|{MAIN}"]
            mk = mark(m["speed_vs_c256_median"], m["min"], m["max"])
        else:
            vals = [S["long"][f"{LAB}|{k}|{size}|{a}"]["speed_vs_c256"][0] for a, _, _ in series_long]
            med, lo, hi = S["long"][f"{LAB}|{k}|{size}|{MAIN}"]["speed_vs_c256"]
            mk = mark(med, lo, hi)
        groups.append((lab, sub, vals, mk))
    mc.hbar_chart("21-gcc-long.svg", "GCC 16 masked epilogues vs Clang: long loops",
                  "Same four loops, 14 builds, outputs identical · Zen 5 core · speed relative to the shipping build",
                  groups, None, 0.25, f2,
                  "Median of 5 rotated repetitions (saxpy L1: of 32 memory layouts) · Clang 256 = 1.00 · longer = faster",
                  ref=1.0, series=series_long, label_w=230)

    series_short = series_long[:3] + [
        ("h2_256", "GCC 16.2 · 256-bit · -O2 (Chromium's level: no masking, scalar tails)", "#F79646"),
        series_long[3]]
    reps = short_rep_gmeans()
    srows = [("saxpy_f32", "rotate", "Float multiply-add"), ("sum_u32", "rotate", "Integer sum"),
             ("count_u8", "rotate", "Byte count"), ("blend_u8", "rotate", "Byte blend"),
             ("saxpy_f32", "fixed", "saxpy, reads data just written"),
             ("blend_u8", "fixed", "blend, reads data just written")]
    groups = []
    for k, mode, lab in srows:
        vals = [S["short"][f"{LAB}|{k}|{mode}|1-128|{a}"]["gmean"] for a, _, _ in series_short]
        lo, hi = reps[(k, mode, MAIN)]
        groups.append((lab, "lengths repeat (predictable)", vals,
                       mark(S["short"][f"{LAB}|{k}|{mode}|1-128|{MAIN}"]["gmean"], lo, hi)))
        vals = [S["random"][f"{LAB}|{k}|{mode}|{a}"]["speed_vs_c256"][0] for a, _, _ in series_short]
        med, lo, hi = S["random"][f"{LAB}|{k}|{mode}|{MAIN}"]["speed_vs_c256"]
        groups.append(("", "random length every call", vals, mark(med, lo, hi)))
    mc.hbar_chart("22-gcc-short.svg", "GCC 16 masked epilogues vs Clang: short loops (n = 1–128)",
                  "Zen 5 core · predictable = one length per block (geomean of 128) · random = new length on every call",
                  groups, None, 0.5, f2,
                  "Geomean over n = 1–128 (predictable) or median of 9 repetitions (random) · Clang 256 = 1.00 · longer = faster",
                  ref=1.0, series=series_short, label_w=230)


if __name__ == "__main__":
    main()
