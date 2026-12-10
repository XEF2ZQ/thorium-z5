"""Front-page charts for the 512-bit vs 256-bit browser A/B (benchmark/w512/results/results.json).

python tools/make_w512_charts.py   ->  docs/charts/12-w512-browser.svg … 15-w512-energy.svg

Same renderer, groups and statistics as charts 1-5 (tools/make_charts.py): per-round direction-aware ratio to the
256-bit build (arm B), median over the 5 rounds; the marker is the pre-registered paired verdict W vs B.
"""
import json
import statistics
from pathlib import Path

import make_charts as mc

ROOT = Path(__file__).resolve().parents[1]
RES = json.loads((ROOT / "benchmark/w512/results/results.json").read_text(encoding="utf-8"))
VERDICT = RES["comparisons"]["W_vs_B"]["metrics"]

SERIES = [("W", "Thorium Z5 · 512-bit auto-vectorization (flag dropped, same PGO profile)", "#8064A2"),
          ("B", "Thorium Z5 · 256-bit auto-vectorization (-mprefer-vector-width=256, shipping build)", "#C0504D")]
FOOT = ("Median of per-round ratios over 5 rotated rounds · 256-bit build = 1.00 · longer is better · "
        "marker = pre-registered paired verdict, 512-bit vs 256-bit")


def per_round(arm, metric):
    return {r["round"]: r["metrics"][metric]["value"] for r in RES["arms"][arm]["rounds"]
            if r["valid"] and metric in r["metrics"]}


def index(arm, metric):
    b, x = per_round("B", metric), per_round(arm, metric)
    better = mc.BETTER[metric]
    ratios = [(bv / x[r] if better == "lower" else x[r] / bv) for r, bv in b.items() if x.get(r) and bv]
    return statistics.median(ratios) if ratios else None


def marker(metric):
    v = VERDICT.get(metric)
    if not v:
        return None
    if v["quality"] == "measured":
        return ("▲ measured", mc.GOOD) if v["delta_pct"] > 0 else ("▼ measured", mc.BAD)
    if v["quality"] == "informational":
        return ("informational", mc.MUTED)
    return ("≈ within noise", mc.MUTED)


def groups(rows):
    return [(lab, sub, [index(a, m) for a, _, _ in SERIES], marker(m)) for m, lab, sub in rows]


def main():
    f2 = lambda v: f"{v:.2f}"
    kw = dict(ref=1.0, series=SERIES)
    mc.hbar_chart("12-w512-browser.svg", "512-bit vs 256-bit: browser experience",
                  "Same build, same PGO profile, only the vector width differs · page throughput, responsiveness, startup",
                  groups([
                      ("render_throughput", "Rendering throughput", "held-out pages"),
                      ("speedometer_score", "Speedometer 3.1", "trained-on"),
                      ("inp_p95_ms", "Input → next paint", "P95 latency"),
                      ("startup_fresh_ms", "Startup, fresh profile", "launch → first paint"),
                      ("startup_warm_ms", "Startup, warm", "launch → first paint"),
                      ("cpu_ms_per_task_C", "CPU time / rendering task", "browser process tree"),
                      ("cpu_ms_per_task_E", "CPU time / video second", "1080p + 2160p, HW decode"),
                  ]), None, 0.25, f2, FOOT, **kw)
    mc.hbar_chart("13-w512-work.svg", "512-bit vs 256-bit: work per task and front end",
                  "Hardware counters (ETW PMC), browser process tree · misses inverted: longer = fewer",
                  groups([
                      ("instructions_per_task_C", "Instructions", "rendering (held-out)"),
                      ("instructions_per_task_D", "Instructions", "native probes (held-out)"),
                      ("instructions_per_task_B", "Instructions", "Speedometer (trained-on)"),
                      ("cycles_per_task_C", "Cycles", "rendering (held-out)"),
                      ("cycles_per_task_D", "Cycles", "native probes (held-out)"),
                      ("cycles_per_task_B", "Cycles", "Speedometer (trained-on)"),
                      ("icache_mpki_C", "I-cache misses", "rendering (held-out)"),
                      ("icache_mpki_D", "I-cache misses", "native probes (held-out)"),
                      ("icache_mpki_B", "I-cache misses", "Speedometer (trained-on)"),
                      ("branch_mpki_C", "Branch mispredicts", "rendering (held-out)"),
                      ("ipc_C", "IPC (informational)", "rendering; not a goal itself"),
                  ]), None, 0.25, f2, FOOT, **kw)
    mc.hbar_chart("14-w512-native.svg", "512-bit vs 256-bit: native code paths",
                  "Compiled C++ inside the browser, driven from a page · last 3 rows are negative controls (JIT / asm)",
                  groups([
                      ("probe_textdecoder", "TextDecoder", "UTF-8 → string, short runs"),
                      ("probe_json", "JSON parse + stringify", "scalar · V8 C++"),
                      ("probe_clone", "structuredClone", "scalar · V8/Blink C++"),
                      ("probe_decode_webp", "WebP decode", "libwebp"),
                      ("probe_decode_jpg", "JPEG decode", "libjpeg-turbo"),
                      ("probe_decode_png", "PNG decode", "libpng + zlib"),
                      ("probe_decode_avif", "AVIF decode", "dav1d"),
                      ("probe_canvas_blur", "Canvas blur filter", "Skia"),
                      ("probe_gzip", "gzip round trip", "CompressionStream · zlib"),
                      ("probe_ctl_js_int", "control: JS integer loop", "V8 JIT · build-independent"),
                      ("probe_ctl_wasm_simd", "control: Wasm SIMD", "V8 JIT · build-independent"),
                      ("probe_ctl_sha256", "control: SHA-256", "BoringSSL asm, runtime dispatch"),
                  ]), None, 0.25, f2, FOOT, **kw)
    mc.hbar_chart("15-w512-energy.svg", "512-bit vs 256-bit: energy and idle",
                  "Windows Energy Meter 'APU power' (SoC, not the whole laptop) · inverted: longer = less",
                  groups([
                      ("energy_j_per_task_C", "Energy / rendering task", "held-out"),
                      ("energy_j_per_task_B", "Energy / Speedometer iteration", "trained-on"),
                      ("energy_j_per_s_E", "Average power, video", "1080p + 2160p"),
                      ("idle_power_w", "Idle power", "steady state, window visible"),
                      ("idle_wakeups_per_s", "Idle wake-ups", "switch-ins / s, browser tree"),
                  ]), None, 0.2, f2, FOOT, **kw)


if __name__ == "__main__":
    main()
