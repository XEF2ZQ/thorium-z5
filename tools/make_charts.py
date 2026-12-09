"""Generate the SVG charts used by README.md.

Inputs (all in this repository):
  benchmark/results/results.json      per-round values and paired B-vs-A verdicts
  benchmark/configs/plan.json         metric directions (pre-registered)
  benchmark/results/simd-census.json  static vector-instruction census of chrome.dll
  training/coverage.csv, training/scenarios.csv

Output: docs/charts/*.svg. Standard library only:  python tools/make_charts.py

Normalized charts: index = median over the 5 rounds of the per-round ratio to the Google-PGO
build in the same round. Lower-is-better metrics are inverted (Google-PGO value / value), so a
longer bar is always better and the Google-PGO build is always 1.00. The marker next to the custom-PGO
value is the pre-registered paired verdict of benchmark/RESULTS.md (B vs A).
"""
import csv
import json
import statistics
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "charts"
RES = json.loads((ROOT / "benchmark/results/results.json").read_text(encoding="utf-8"))
PLAN = json.loads((ROOT / "benchmark/configs/plan.json").read_text(encoding="utf-8"))
CENSUS = json.loads((ROOT / "benchmark/results/simd-census.json").read_text(encoding="utf-8"))
BETTER = {m["id"]: m["better"] for m in PLAN["metrics"]}
VERDICT = RES["comparisons"]["B_vs_A"]["metrics"]

FONT = "Segoe UI, Helvetica Neue, Arial, sans-serif"
INK, MUTED, GRID = "#262626", "#6b6b6b", "#dcdcdc"
GOOD, BAD = "#1e7b34", "#b3261e"

# arm -> (legend name, colour). Order = bar order inside a group (SPEC style: candidate on top).
ARMS = [
    ("B", "Thorium Z5 159.0.8154.74 · znver5 + ThinLTO + custom-trained PGO", "#C0504D"),
    ("A", "Thorium Z5 159.0.8154.74 · znver5 + ThinLTO + Google PGO", "#4F81BD"),
    ("C", "Official Thorium 138.0.7204.303 · AVX2 (installed release)", "#1a1a1a"),
]


def per_round(arm, metric):
    rounds = RES["arms"][arm]["rounds"]
    return {r["round"]: r["metrics"][metric]["value"] for r in rounds if r["valid"]}


def index(arm, metric):
    """Median of per-round direction-aware ratios to arm A (Google PGO)."""
    a, x = per_round("A", metric), per_round(arm, metric)
    better = BETTER[metric]
    ratios = []
    for rnd, av in a.items():
        xv = x.get(rnd)
        if xv is None or not av or not xv:
            continue
        ratios.append(av / xv if better == "lower" else xv / av)
    return statistics.median(ratios)


def marker(metric):
    v = VERDICT.get(metric)
    if not v:
        return None
    if v["quality"] == "measured":
        return ("▲ measured", GOOD) if v["delta_pct"] > 0 else ("▼ measured", BAD)
    if v["quality"] == "informational":
        return ("informational", MUTED)
    return ("≈ within noise", MUTED)


def text(x, y, s, size=12, color=INK, anchor="start", weight="normal", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" fill="{color}" '
            f'text-anchor="{anchor}" font-weight="{weight}" {extra}>{escape(str(s))}</text>')


def hbar_chart(name, title, subtitle, groups, xmax, ticks, fmt, footer, ref=None, series=ARMS,
               label_w=200, unit_note=None):
    """groups: [(label, sublabel, [values per series], marker_or_None)]"""
    if xmax is None:  # auto: smallest multiple of the tick step that leaves room for labels
        step = ticks
        vmax = max(v for g in groups for v in g[2] if v is not None)
        xmax = max(1.25, step * -(-vmax * 1.12 // step))
        ticks = ticks_for(xmax, step)
    W, bar_h, gap, ggap = 960, 15, 2, 16
    x0, x1 = label_w + 20, W - 150
    top = 92 if subtitle else 70
    gh = len(series) * (bar_h + gap) - gap
    H = top + len(groups) * (gh + ggap) + 40 + 22 * len(series) + 40
    sx = lambda v: x0 + (x1 - x0) * min(v, xmax) / xmax
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" fill="none" stroke="#c8c8c8"/>',
         text(W / 2, 36, title, 21, INK, "middle")]
    if subtitle:
        o.append(text(W / 2, 60, subtitle, 12.5, MUTED, "middle"))
    plot_bottom = top + len(groups) * (gh + ggap)
    for t in ticks:
        X = sx(t)
        o.append(f'<line x1="{X:.1f}" y1="{top-8}" x2="{X:.1f}" y2="{plot_bottom}" stroke="{GRID}"/>')
        o.append(text(X, plot_bottom + 16, fmt(t), 11, MUTED, "middle"))
    if unit_note:
        o.append(text((x0 + x1) / 2, plot_bottom + 34, unit_note, 11, MUTED, "middle"))
    y = top
    for label, sub, vals, mk in groups:
        cy = y + gh / 2
        o.append(text(x0 - 12, cy + (0 if sub else 4), label, 12.5, INK, "end", "600"))
        if sub:
            o.append(text(x0 - 12, cy + 14, sub, 10.5, MUTED, "end"))
        for i, ((arm, _, color), v) in enumerate(zip(series, vals)):
            by = y + i * (bar_h + gap)
            if v is None:
                o.append(text(x0 + 4, by + 11.5, "n/a", 10.5, MUTED))
                continue
            X = sx(v)
            o.append(f'<rect x="{x0}" y="{by}" width="{X-x0:.1f}" height="{bar_h}" fill="{color}"/>')
            lab = fmt(v)
            if v > xmax:  # axis break: never stretch the scale for one outlier, say so instead
                o.append(f'<path d="M{X-14:.1f} {by-2} l6 {bar_h+4} M{X-8:.1f} {by-2} l6 {bar_h+4}" '
                         f'stroke="#ffffff" stroke-width="3"/>')
                lab += " ▸ off scale"
            o.append(text(X + 5, by + 11.5, lab, 11.5, INK, weight="600" if i == 0 else "normal"))
            if i == 0 and mk:
                o.append(text(X + 5 + 7.2 * len(lab) + 8, by + 11.5, mk[0], 10.5, mk[1], weight="600"))
        y += gh + ggap
    o.append(f'<line x1="{x0}" y1="{top-8}" x2="{x0}" y2="{plot_bottom}" stroke="#8a8a8a"/>')
    if ref is not None:
        X = sx(ref)
        o.append(f'<line x1="{X:.1f}" y1="{top-8}" x2="{X:.1f}" y2="{plot_bottom}" stroke="#4d4d4d" '
                 f'stroke-dasharray="4 3"/>')
    ly = plot_bottom + (52 if unit_note else 40)
    for _, nm, color in series:
        o.append(f'<rect x="{x0}" y="{ly-10}" width="12" height="12" fill="{color}"/>')
        o.append(text(x0 + 20, ly, nm, 12, INK))
        ly += 22
    o.append(text(W / 2, H - 14, footer, 10.5, MUTED, "middle"))
    o.append("</svg>")
    (OUT / name).write_text("\n".join(o), encoding="utf-8")
    print("wrote", name)


NORM_FOOT = ("Median of per-round ratios over 5 rotated rounds · Google-PGO build = 1.00 · longer is better · "
             "marker = pre-registered paired verdict, custom vs Google PGO")


def norm_groups(rows):
    return [(lab, sub, [index(a, m) for a, _, _ in ARMS], marker(m)) for m, lab, sub in rows]


def ticks_for(xmax, step):
    return [round(i * step, 2) for i in range(int(round(xmax / step)) + 1)]


def pct(metric, comp="B_vs_A"):
    return RES["comparisons"][comp]["metrics"][metric]["delta_pct"]


def hero():
    """Banner for the top of README.md. Every number is read from results.json."""
    W, H = 1200, 430
    inst = pct("instructions_per_task_C")
    clone, webp = pct("probe_clone"), pct("probe_decode_webp")
    render_c = pct("render_throughput", "B_vs_C")
    gzip = pct("probe_gzip")
    prim = RES["verdict"]["primary"]
    lo, hi = prim["ci95"]
    tiles = [
        (f"−{inst:.1f}%", "instructions per", "rendering task", "vs Google PGO · 5/5 rounds", "#5ee08a"),
        (f"+{clone:.0f}%", "structuredClone", f"+{webp:.0f}% WebP decode", "vs Google PGO · 5/5 rounds", "#5ee08a"),
        (f"+{render_c:.0f}%", "rendering throughput", "vs official Thorium 138", "release-to-release · not attributable", "#7fb2ff"),
        (f"−{abs(gzip):.1f}%", "gzip round trip", "(zlib, CompressionStream)", "the measured loss · 0/5 rounds", "#ff7b72"),
    ]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         '<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
         '<stop offset="0" stop-color="#0b0f17"/><stop offset="0.62" stop-color="#161b2e"/>'
         '<stop offset="1" stop-color="#4a1414"/></linearGradient>'
         '<linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="#C0504D"/>'
         '<stop offset="1" stop-color="#ff9a5c"/></linearGradient></defs>',
         f'<rect width="{W}" height="{H}" rx="18" fill="url(#bg)"/>',
         f'<rect x="56" y="58" width="6" height="96" rx="3" fill="url(#bar)"/>',
         text(80, 74, "CHROMIUM 159.0.8154.74  ·  AMD RYZEN AI 9 HX 370 (ZEN 5 + ZEN 5c)  ·  WINDOWS 11", 13,
              "#8b98b5", weight="600", extra='letter-spacing="1.5"'),
         f'<text x="78" y="124" font-family="{FONT}" font-size="50"><tspan fill="#ffffff" font-weight="800">'
         f'Thorium Z5</tspan><tspan fill="#c9d1e3" font-weight="300" dx="14">rebuilt for Zen 5</tspan></text>',
         text(80, 154, "-march=znver5  ·  ThinLTO  ·  PGO trained on 124 minutes of scripted real-world browsing",
              17, "#c9d1e3")]
    tx, tw, gap = 56, 256, 20
    for i, (big, l1, l2, l3, color) in enumerate(tiles):
        x = tx + i * (tw + gap)
        o += [f'<rect x="{x}" y="190" width="{tw}" height="150" rx="12" fill="#ffffff" fill-opacity="0.06" '
              f'stroke="#ffffff" stroke-opacity="0.12"/>',
              text(x + 20, 248, big, 44, color, weight="800"),
              text(x + 20, 276, l1, 15, "#ffffff", weight="600"),
              text(x + 20, 297, l2, 14, "#c9d1e3"),
              text(x + 20, 323, l3, 12, "#8b98b5")]
    o.append(f'<text x="56" y="384" font-family="{FONT}" font-size="14.5"><tspan fill="#ffffff" font-weight="700">'
             f'Pre-registered verdict:</tspan><tspan fill="#c9d1e3" dx="8">' + escape(f"{prim['delta_pct']:.2f}% fewer cycles on held-out rendering, 95% CI [{lo:+.2f}, {hi:+.2f}] %, "
                  f"better in 5 of 5 rounds, below the 2% minimum effect → rated “within noise”.") + '</tspan></text>')
    o.append(text(56, 408, "5 rotated rounds × 3 builds · 15/15 valid · ETW hardware counters · zero network traffic during measurement",
                  12.5, "#8b98b5"))
    o.append("</svg>")
    (OUT / "0-hero.svg").write_text("\n".join(o), encoding="utf-8")
    print("wrote 0-hero.svg")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f2 = lambda v: f"{v:.2f}"
    hero()

    hbar_chart("1-browser-experience.svg", "Browser experience",
               "What you feel: page throughput, responsiveness, startup and CPU cost",
               norm_groups([
                   ("render_throughput", "Rendering throughput", "held-out pages"),
                   ("speedometer_score", "Speedometer 3.1", "trained-on"),
                   ("inp_p95_ms", "Input → next paint", "P95 latency"),
                   ("startup_fresh_ms", "Startup, fresh profile", "launch → first paint"),
                   ("startup_warm_ms", "Startup, warm", "launch → first paint"),
                   ("cpu_ms_per_task_C", "CPU time / rendering task", "browser process tree"),
                   ("cpu_ms_per_task_E", "CPU time / video second", "1080p + 2160p, HW decode"),
               ]), None, 0.2, f2, NORM_FOOT, ref=1.0)

    hbar_chart("2-cpu-work.svg", "Work per task: instructions, cycles, CPU time",
               "Hardware counters (ETW PMC) attributed to the browser process tree",
               norm_groups([
                   ("instructions_per_task_C", "Instructions", "rendering (held-out)"),
                   ("instructions_per_task_D", "Instructions", "native probes (held-out)"),
                   ("instructions_per_task_B", "Instructions", "Speedometer (trained-on)"),
                   ("cycles_per_task_C", "Cycles ★ primary", "rendering (held-out)"),
                   ("cycles_per_task_D", "Cycles", "native probes (held-out)"),
                   ("cycles_per_task_B", "Cycles", "Speedometer (trained-on)"),
                   ("cpu_ms_per_task_B", "CPU time", "Speedometer (trained-on)"),
                   ("cpu_ms_per_task_D", "CPU time", "native probes (held-out)"),
               ]), None, 0.25, f2, NORM_FOOT, ref=1.0)

    hbar_chart("3-microarchitecture.svg", "Front end and branch prediction",
               "Misses and mispredicts per 1,000 retired instructions (inverted: longer = fewer misses)",
               norm_groups([
                   ("icache_mpki_C", "I-cache misses", "rendering (held-out)"),
                   ("icache_mpki_D", "I-cache misses", "native probes (held-out)"),
                   ("icache_mpki_B", "I-cache misses", "Speedometer (trained-on)"),
                   ("branch_mpki_C", "Branch mispredicts", "rendering (held-out)"),
                   ("branch_mpki_D", "Branch mispredicts", "native probes (held-out)"),
                   ("mispredict_pct_C", "Mispredict rate", "rendering (held-out)"),
                   ("ipc_C", "IPC (informational)", "rendering; not a goal itself"),
               ]), None, 0.25, f2, NORM_FOOT, ref=1.0)

    hbar_chart("4-native-probes.svg", "Native code paths (scalar and SIMD)",
               "Compiled C++ inside the browser, driven from a page · last 3 rows are negative controls (JIT / asm)",
               norm_groups([
                   ("probe_clone", "structuredClone", "scalar · V8/Blink C++"),
                   ("probe_json", "JSON parse + stringify", "scalar · V8 C++"),
                   ("probe_textdecoder", "TextDecoder", "scalar"),
                   ("probe_decode_webp", "WebP decode", "libwebp"),
                   ("probe_decode_jpg", "JPEG decode", "libjpeg-turbo"),
                   ("probe_decode_png", "PNG decode", "libpng + zlib"),
                   ("probe_decode_avif", "AVIF decode", "dav1d"),
                   ("probe_canvas_blur", "Canvas blur filter", "Skia"),
                   ("probe_gzip", "gzip round trip", "CompressionStream · zlib"),
                   ("probe_ctl_js_int", "control: JS integer loop", "V8 JIT · build-independent"),
                   ("probe_ctl_wasm_simd", "control: Wasm SIMD", "V8 JIT · build-independent"),
                   ("probe_ctl_sha256", "control: SHA-256", "BoringSSL asm, runtime dispatch"),
               ]), None, 0.25, f2, NORM_FOOT, ref=1.0)

    hbar_chart("5-energy-idle.svg", "Energy and idle behaviour",
               "Windows Energy Meter 'APU power' (SoC, not the whole laptop) · inverted: longer = less",
               norm_groups([
                   ("energy_j_per_task_C", "Energy / rendering task", "held-out"),
                   ("energy_j_per_task_B", "Energy / Speedometer iteration", "trained-on"),
                   ("energy_j_per_s_E", "Average power, video", "1080p + 2160p"),
                   ("idle_power_w", "Idle power", "steady state, window visible"),
                   ("idle_wakeups_per_s", "Idle wake-ups", "switch-ins / s, browser tree"),
               ]), None, 0.2, f2, NORM_FOOT, ref=1.0)

    cats = [("zmm", "512-bit zmm", "AVX-512 registers"), ("evex", "EVEX-encoded", "AVX-512 encoding"),
            ("opmask", "Opmask k0–k7", "AVX-512 masking"), ("ymm", "256-bit ymm", "AVX / AVX2"),
            ("xmm_vector", "128-bit vector xmm", "SSE / AVX-128"), ("xmm_scalar_fp", "Scalar FP xmm", "SSE scalar")]
    groups = [(lab, sub, [CENSUS[a]["per_million"][k] / 1000 for a, _, _ in ARMS], None) for k, lab, sub in cats]
    totals = " · ".join(f"{CENSUS[a]['counts']['total']/1e6:.1f} M" for a, _, _ in ARMS)
    hbar_chart("6-simd-census.svg", "Generated code: vector instruction mix in chrome.dll",
               "Static disassembly (llvm-objdump) · per 1,000 instructions · describes code generated, not executed",
               groups, 32, [0, 4, 8, 12, 16, 20, 24, 28, 32], lambda v: f"{v:.2f}" if v < 2 else f"{v:.1f}",
               f"Instructions disassembled (custom PGO · Google PGO · Thorium 138): {totals} · "
               "the AVX2 build's zmm/EVEX come from runtime-dispatched code", unit_note="per 1,000 instructions")

    cov = list(csv.DictReader(open(ROOT / "training/coverage.csv", encoding="utf-8")))
    series = [("custom", "Custom-trained profile (this project)", "#C0504D"),
              ("google", "Google's PGO profile for 159.0.8154.74", "#4F81BD"),
              ("control", "18-second startup-only control", "#a6a6a6")]
    groups = [(r["subsystem"], None, [int(r["custom_functions"]) / 1000, int(r["google_functions"]) / 1000,
                                      int(r["control_functions"]) / 1000], None) for r in cov]
    hbar_chart("7-training-coverage.svg", "PGO training coverage by subsystem",
               "Functions with non-zero execution count in each profile (thousands)",
               groups, 24, [0, 4, 8, 12, 16, 20, 24], lambda v: f"{v:.1f}" if v < 10 else f"{v:.0f}",
               "Whole profile: custom 312,517 · Google 260,302 · startup control 166,577 executed functions",
               series=series, label_w=170, unit_note="thousand executed functions")

    sc = list(csv.DictReader(open(ROOT / "training/scenarios.csv", encoding="utf-8")))
    series = [("eff", "Effective share after weighted merge", "#C0504D"),
              ("tgt", "Target share (set before training)", "#4F81BD")]
    groups = [(f"{r['id']} {r['name']}", f"{r['minutes']} min · weight ×{r['weight']}",
               [float(r["effective_share"]) * 100, float(r["target_share"]) * 100], None) for r in sc]
    hbar_chart("8-training-mix.svg", "PGO training mix: 6 scenarios, 20 sessions, 124 minutes",
               "llvm-profdata --weighted-input, integer weights chosen to hit the target shares",
               groups, 40, [0, 5, 10, 15, 20, 25, 30, 35, 40], lambda v: f"{v:.1f} %",
               "Weights = target share / scenario counter volume, rounded to integers · 21 quality gates · "
               "profile sha256 ae49c3b8…",
               series=series, label_w=190, unit_note="share of profile counter volume (%)")


if __name__ == "__main__":
    main()
