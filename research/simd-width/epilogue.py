"""Loop anatomy of LLVM's vectorized saxpy at 256 and 512 bits, and how it explains the short-trip-count sawtooth.

python research/simd-width/epilogue.py  ->  epilogue.json, docs/charts/18-epilogue-anatomy.svg, 19-epilogue-model.svg

The structure is read from the compiler's own listings (k256.asm, k512.asm, function k_saxpy_*):
  256-bit: n >= 32 -> main loop, 4 x ymm = 32 floats/iteration; then while >= 4 left: xmm loop (4); then scalar.
  512-bit: n >= 64 -> main loop, 4 x zmm = 64 floats/iteration; then while >= 8 left: ymm loop (8); then scalar.
  masked (var/masked.c, what LLVM PR #208764 / GCC avx512_masked_epilogues generate): 4 x zmm main loop (64),
  1 x zmm loop (16), then one masked zmm iteration for the last 1-15 elements.
The model counts loop iterations executed per call. It is checked against the measured sweep in var/sweep3.json
(t256 / t512, Zen 5 CPU 2, rotating L1-resident buffers).
"""
import json
import re
import statistics as st
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import make_charts as mc  # noqa: E402

MAIN_C, EPI_C, SCAL_C, MASK_C = "#4A3470", "#8064A2", "#F79646", "#1e7b34"


def skeleton(asm, fn):
    """Thresholds and step sizes of the loops in one function of a clang listing: [(threshold, step, reg)]."""
    body = asm[asm.index(f"{fn}:"):]
    body = body[:body.index("vzeroupper")]
    cmps = [int(x) for x in re.findall(r"cmp\s+r9, (\d+)", body)]
    steps = [(int(m.group(1)), None) for m in re.finditer(r"add\s+r8, (\d+)", body)]
    regs = re.findall(r"vfmadd213ps\s+([xyz]mm)1", body)
    return {"entry_checks": cmps, "vector_steps": [s for s, _ in steps], "vector_regs": regs}


def split(n, main, epi, masked=False):
    m, r = divmod(n, main)
    e, s = divmod(r, epi)
    return {"main": m, "epi": e, "tail": (1 if s else 0) if masked else s, "tail_elems": s}


def iters(p):
    return p["main"] + p["epi"] + p["tail"]


def loops(p):
    return sum(1 for k in ("main", "epi", "tail") if p[k])


def corr(a, b):
    ma, mb = st.mean(a), st.mean(b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (
        sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** 0.5


def main():
    k256 = (HERE / "k256.asm").read_text(encoding="utf-8")
    k512 = (HERE / "k512.asm").read_text(encoding="utf-8")
    sk = {"w256": skeleton(k256, "k_saxpy_w256"), "w512": skeleton(k512, "k_saxpy_w512")}
    # The listings must match the model's constants; fail loudly if the compiler output ever differs.
    assert sk["w256"]["entry_checks"][:2] == [4, 32] and sk["w256"]["vector_steps"] == [32, 4], sk
    assert sk["w512"]["entry_checks"][:2] == [8, 64] and sk["w512"]["vector_steps"] == [64, 8], sk
    shapes = {"256": (32, 4, False), "512": (64, 8, False), "masked": (64, 16, True)}
    meas = json.loads((HERE / "var" / "sweep3.json").read_text(encoding="utf-8"))
    N = range(1, 129)
    sp = {k: [split(n, *v) for n in N] for k, v in shapes.items()}
    it = {k: [iters(p) for p in v] for k, v in sp.items()}
    model_plain = [a / b for a, b in zip(it["256"], it["512"])]
    model_mask = [a / b for a, b in zip(it["256"], it["masked"])]
    out = {
        "skeleton_from_listings": sk,
        "shapes": {k: {"main_elems": v[0], "epilogue_elems": v[1], "masked_tail": v[2]} for k, v in shapes.items()},
        "iterations": it,
        "loops_entered": {k: [loops(p) for p in v] for k, v in sp.items()},
        "r_plain_vs_measured_rotate": corr(model_plain, meas["base/rotate"]),
        "r_masked_vs_measured_rotate": corr(model_mask, meas["masked/rotate"]),
        "more_iterations_at_512": sum(a > b for a, b in zip(it["512"], it["256"])),
        "fewer_iterations_at_512": sum(a < b for a, b in zip(it["512"], it["256"])),
        "max_iterations": {k: max(v) for k, v in it.items()},
        "mean_iterations": {k: st.mean(v) for k, v in it.items()},
    }
    (HERE / "epilogue.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    anatomy(sp)
    model_chart(it, meas, out)
    print(json.dumps({k: v for k, v in out.items() if k not in ("iterations", "loops_entered")}, indent=1))


def anatomy(sp):
    W, label_w = 960, 200
    x0, x1 = label_w + 30, 720
    ns = [7, 24, 60, 100, 127]
    rows = [("256", "256-bit (shipping)"), ("512", "512-bit, LLVM today"), ("masked", "512-bit + masked epilogue")]
    rh, rg, gg, top = 15, 5, 26, 104
    gh = len(rows) * (rh + rg) - rg
    H = top + len(ns) * (gh + gg) + 96
    px = (x1 - x0) / 128
    t = mc.text
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" fill="none" stroke="#c8c8c8"/>',
         t(W / 2, 36, "Anatomy of a vectorized loop: where short trip counts go", 21, mc.INK, "middle"),
         t(W / 2, 60, "saxpy (float) as clang 24 compiles it for znver5 · each block = one loop iteration · "
                      "block width = elements it handles", 12.5, mc.MUTED, "middle")]
    for e in (0, 16, 32, 48, 64, 80, 96, 112, 128):
        X = x0 + e * px
        o.append(f'<line x1="{X:.1f}" y1="{top-10}" x2="{X:.1f}" y2="{top + len(ns) * (gh + gg) - gg}" '
                 f'stroke="{mc.GRID}"/>')
        o.append(t(X, top - 16, e, 11, mc.MUTED, "middle"))
    o.append(t(x1 + 12, top - 16, "iterations · loops entered", 11, mc.MUTED))
    y = top
    for n in ns:
        o.append(t(24, y + gh / 2 + 4, f"n = {n}", 14, mc.INK, weight="700"))
        for i, (key, lab) in enumerate(rows):
            ry = y + i * (rh + rg)
            p = sp[key][n - 1]
            main_w, epi_w, masked = {"256": (32, 4, False), "512": (64, 8, False), "masked": (64, 16, True)}[key]
            o.append(t(x0 - 10, ry + 11.5, lab, 11.5, mc.INK, "end"))
            X = x0
            for _ in range(p["main"]):
                o.append(f'<rect x="{X:.1f}" y="{ry}" width="{main_w*px-1.5:.1f}" height="{rh}" fill="{MAIN_C}"/>')
                X += main_w * px
            for _ in range(p["epi"]):
                o.append(f'<rect x="{X:.1f}" y="{ry}" width="{epi_w*px-1.5:.1f}" height="{rh}" fill="{EPI_C}"/>')
                X += epi_w * px
            if masked and p["tail_elems"]:
                o.append(f'<rect x="{X:.1f}" y="{ry}" width="{16*px-1.5:.1f}" height="{rh}" fill="{MASK_C}" '
                         f'fill-opacity="0.25" stroke="{MASK_C}"/>')
                o.append(f'<rect x="{X:.1f}" y="{ry}" width="{p["tail_elems"]*px-1.5:.1f}" height="{rh}" '
                         f'fill="{MASK_C}"/>')
            else:
                for _ in range(p["tail_elems"]):
                    o.append(f'<rect x="{X:.1f}" y="{ry}" width="{max(px-1.2, 1):.1f}" height="{rh}" fill="{SCAL_C}"/>')
                    X += px
            o.append(t(x1 + 12, ry + 11.5, f"{iters(p):>2} · {loops(p)}", 12, mc.INK,
                       weight="700" if key == "512" else "normal"))
        y += gh + gg
    ly = y + 10
    legend = [(MAIN_C, "main loop: 4 registers per iteration (32 floats at 256-bit, 64 at 512-bit)"),
              (EPI_C, "vector epilogue: 1 register of half width (xmm = 4 floats at 256-bit, ymm = 8 at 512-bit)"),
              (SCAL_C, "scalar remainder: 1 float per iteration"),
              (MASK_C, "masked epilogue: 1 × zmm loop (16), then one masked iteration for the last 1–15")]
    for i, (c, s) in enumerate(legend):
        o.append(f'<rect x="{x0 - 160}" y="{ly + i * 18 - 10}" width="12" height="12" fill="{c}"/>')
        o.append(t(x0 - 140, ly + i * 18, s, 11.5, mc.INK))
    o.append(t(W / 2, H - 12, "Loop bounds parsed from k256.asm / k512.asm (clang 24, -march=znver5 /O2) · "
               "masked epilogue: var/masked.c, bit-identical output", 10.5, mc.MUTED, "middle"))
    o.append("</svg>")
    (mc.OUT / "18-epilogue-anatomy.svg").write_text("\n".join(o), encoding="utf-8")
    print("wrote 18-epilogue-anatomy.svg")


def model_chart(it, meas, out):
    W, H = 960, 690
    x0, x1 = 80, W - 30
    a0, a1 = 96, 330          # top panel: measured speed ratio
    b0, b1 = 392, 560         # bottom panel: iterations per call
    lo, hi = 0.6, 1.9
    sx = lambda n: x0 + (x1 - x0) * (n - 1) / 127
    sy = lambda v: a1 - (a1 - a0) * (min(max(v, lo), hi) - lo) / (hi - lo)
    imax = 16
    si = lambda v: b1 - (b1 - b0) * v / imax
    t = mc.text
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" fill="none" stroke="#c8c8c8"/>',
         t(W / 2, 36, "The epilogue explains the short-loop sawtooth", 21, mc.INK, "middle"),
         t(W / 2, 60, "Top: measured 256-bit time ÷ 512-bit time (above 1.00 = 512 faster) · "
                      "bottom: loop iterations each build executes per call", 12.5, mc.MUTED, "middle")]
    for v in (0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8):
        Y = sy(v)
        o.append(f'<line x1="{x0}" y1="{Y:.1f}" x2="{x1}" y2="{Y:.1f}" stroke="{"#4d4d4d" if v == 1.0 else mc.GRID}"'
                 f'{" stroke-dasharray=\"4 3\"" if v == 1.0 else ""}/>')
        o.append(t(x0 - 8, Y + 4, f"{v:.1f}", 11, mc.MUTED, "end"))
    for v in range(0, imax + 1, 4):
        Y = si(v)
        o.append(f'<line x1="{x0}" y1="{Y:.1f}" x2="{x1}" y2="{Y:.1f}" stroke="{mc.GRID}"/>')
        o.append(t(x0 - 8, Y + 4, v, 11, mc.MUTED, "end"))
    for n in (1, 8, 16, 24, 32, 48, 64, 80, 96, 112, 128):
        X = sx(n)
        o.append(f'<line x1="{X:.1f}" y1="{a0}" x2="{X:.1f}" y2="{b1}" stroke="#f0f0f0"/>')
        o.append(t(X, b1 + 18, n, 11, mc.MUTED, "middle"))
    o.append(t((x0 + x1) / 2, b1 + 38, "elements per call (n)", 11.5, mc.MUTED, "middle"))
    o.append(t(x0, a0 - 10, "speed ratio, measured (Zen 5, rotating L1 buffers)", 12, mc.INK, weight="600"))
    o.append(t(x0, b0 - 10, "loop iterations per call (model, from the listings)", 12, mc.INK, weight="600"))
    for key, color, wdt in (("masked/rotate", MASK_C, 2), ("base/rotate", "#8064A2", 2.4)):
        pts = " ".join(f"{sx(n):.1f},{sy(meas[key][n-1]):.1f}" for n in range(1, 129))
        o.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{wdt}"/>')
    for key, color, wdt in (("256", "#C0504D", 2), ("512", "#8064A2", 2.4), ("masked", MASK_C, 2)):
        pts = []
        for n in range(1, 129):
            pts += [f"{sx(n - 0.5 if n > 1 else 1):.1f},{si(it[key][n-1]):.1f}", f"{sx(min(n + 0.5, 128)):.1f},{si(it[key][n-1]):.1f}"]
        o.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{color}" stroke-width="{wdt}"/>')
    o.append(t(x1 - 6, a0 + 14, f"model vs measured: r = {out['r_plain_vs_measured_rotate']:.2f} (plain 512), "
               f"r = {out['r_masked_vs_measured_rotate']:.2f} (masked)", 11.5, mc.INK, "end", "600"))
    ly = H - 52
    legend = [("#C0504D", "256-bit (iterations)"), ("#8064A2", "512-bit, LLVM today (ratio and iterations)"),
              (MASK_C, "512-bit + masked epilogue (ratio and iterations)")]
    X = x0
    for c, s in legend:
        o.append(f'<rect x="{X}" y="{ly-10}" width="12" height="12" fill="{c}"/>')
        o.append(t(X + 18, ly, s, 12, mc.INK))
        X += 18 + 7.0 * len(s) + 30
    o.append(t(W / 2, H - 16, "Measured: var/sweep3.json (saxpy, call overhead included) · r = Pearson correlation, "
               "iteration ratio vs speed ratio, n = 1–128", 10.5, mc.MUTED, "middle"))
    o.append("</svg>")
    (mc.OUT / "19-epilogue-model.svg").write_text("\n".join(o), encoding="utf-8")
    print("wrote 19-epilogue-model.svg")


if __name__ == "__main__":
    main()
