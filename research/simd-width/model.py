"""Analytical prediction: 512-bit vs 256-bit auto-vectorization on a Strix Point core.

Written and committed BEFORE the full measurement run (predictions.json), and not tuned afterwards.
Disclosure: a 50 ms smoke test of saxpy (L1, L2) was seen before this model was written; the model
below was not adjusted to it.

Machine model (assumptions; Zen 5 as implemented in Strix Point, Zen 5 and Zen 5c alike):
  A1  Dispatch: 8 macro-ops per cycle. cmp+jcc fuse into one; a load-op instruction is one macro-op.
  A2  Vector datapath 256 bits wide. A 512-bit instruction is ONE macro-op that occupies a 256-bit
      pipe for 2 cycles ("double pumping"); it never doubles peak throughput.
  A3  Four vector pipes. Simple integer/logic/compare ops can use all 4; FMA/multiply, shifts and
      shuffles/widening/narrowing are limited to 2 pipes.
  A4  L1D: 2 vector loads per cycle of up to 256 bits; a 512-bit load uses 2 slots.
      1 vector store per cycle of up to 256 bits; a 512-bit store uses 2 slots.
  A5  Cycles per iteration T = max(dispatch, 4-pipe ops, 2-pipe ops, load slots, store slots).
      Latency chains are not modelled (the kernels use 4 independent accumulators).
  A6  L2- and DRAM-resident runs are bound by bytes moved through the cache hierarchy, which is the
      same for both widths, so the prediction there is 1.00 (+-3 % for out-of-order window effects).
  A7  Energy: core power = static + dynamic. Fetch/decode/rename/retire is taken as 25 % (range
      15-35 %) of core dynamic power, and dynamic as 75 % of core power at these clocks. Execution
      and data-movement energy per element are equal for both widths (A2, A4), so only the
      instruction-rate change moves power:
        P512/P256 = 1 - phi * (1 - rate512/rate256),  phi = 0.25 * 0.75 = 0.19 (0.11-0.26)
        E512/E256 = (t512/t256) * P512/P256
"""
import json
import re
from pathlib import Path

import asm_loops

HERE = Path(__file__).resolve().parent
TWO_PIPE = ("vfmadd", "vfmsub", "vfnmadd", "vmul", "vpmull", "vpmadd", "vpsrl", "vpsll", "vpsra",
            "vperm", "vpack", "vpshuf", "vpunpck", "vpmovzx", "vpmovsx", "vpmovwb", "vpmovdb",
            "vpmovm2", "vpbroadcast", "vshuf", "vinsert", "vextract")
PHI, PHI_LO, PHI_HI = 0.25 * 0.75, 0.15 * 0.75, 0.35 * 0.75


def loop_cost(body):
    fe = p4 = p2 = ld = st = 0
    elems = None
    for ins in body:
        parts = re.split(r"\s+", ins, maxsplit=1)
        op, args = parts[0], (parts[1] if len(parts) > 1 else "")
        if op.startswith("j"):
            continue  # fused with the preceding cmp
        fe += 1
        m = re.match(r"(add|sub)\s+(r\w+),\s*(-?\d+)$", ins)
        if m and not re.search(r"[xyz]mm", ins):
            elems = abs(int(m.group(3)))
        if m is None and op == "inc":
            elems = 1
        regs = re.findall(r"\b([xyz])mm\d+", args)
        mem = re.search(r"(\w+)\s+ptr\s+\[", args)
        dst_is_mem = bool(mem) and args.split(",")[0].strip().endswith("]")
        width = 2 if mem and mem.group(1) == "zmmword" else 1
        if dst_is_mem:
            st += width
        elif mem:
            ld += width
        is_move = op.startswith(("vmov", "mov")) and not op.startswith(("vpmovzx", "vpmovsx", "vpmovm2", "vpmovwb"))
        if regs and not is_move or op.startswith("vpmovwb"):
            f = 2 if "z" in regs else 1
            if op.startswith(TWO_PIPE):
                p2 += f
            else:
                p4 += f
    t = max(fe / 8, p4 / 4, p2 / 2, ld / 2, st / 1)
    return {"elements": elems, "dispatch": fe, "pipe4": p4, "pipe2": p2, "load_slots": ld,
            "store_slots": st, "cycles_per_iter": t, "cycles_per_elem": t / elems,
            "bound": max((fe / 8, "front end"), (p4 / 4, "vector ALU"), (p2 / 2, "2-pipe ops"),
                         (ld / 2, "loads"), (st / 1, "stores"))[1]}


def all_loops(lines):
    loops, label, body = [], None, []
    for ins in lines:
        if ins.endswith(":"):
            label, body = ins[:-1], []
            continue
        body.append(ins)
        m = re.match(r"j\w+\s+(\S+)$", ins)
        if m and m.group(1) == label:
            loops.append(list(body))
    return loops


def short_trip(costs, main, epi, n, c0=5.0):
    """Cycles for one saxpy call of n elements: main loop, vectorized epilogue, scalar rest."""
    m = n // main if n >= main else 0
    r = n - m * main
    e = r // epi if n >= epi else 0
    s = r - e * epi
    return c0 + m * costs["main"] + e * costs["epi"] + s * costs["scalar"]


def main():
    f256 = asm_loops.functions(HERE / "k256.asm")
    f512 = asm_loops.functions(HERE / "k512.asm")
    out = {"assumptions": __doc__, "long": {}, "short_saxpy": {}}
    for k in asm_loops.KERNELS:
        a = loop_cost(asm_loops.main_loop(f256[k]))
        b = loop_cost(asm_loops.main_loop(f512[k]))
        speed = a["cycles_per_elem"] / b["cycles_per_elem"]          # >1: 512 faster
        rate = (b["dispatch"] / b["elements"]) / (a["dispatch"] / a["elements"]) * speed
        e = lambda phi: (1 / speed) * (1 - phi * (1 - rate))          # E512/E256
        out["long"][k] = {
            "w256": a, "w512": b,
            "L1": {"speedup_512": speed, "energy_ratio_512": e(PHI),
                   "energy_ratio_range": [e(PHI_HI), e(PHI_LO)]},
            "L2": {"speedup_512": 1.0, "band": [0.97, 1.03]},
            "DRAM": {"speedup_512": 1.0, "band": [0.97, 1.03]},
        }
        print(f"{k:12s} 256: {a['cycles_per_elem']:.4f} c/el ({a['bound']})  "
              f"512: {b['cycles_per_elem']:.4f} c/el ({b['bound']})  "
              f"predicted 512 speed-up x{speed:.2f}, energy x{e(PHI):.2f}")
    # short trip counts for saxpy: per-iteration costs of main, epilogue and scalar loops
    sizes = {}
    for w, fns in (("w256", f256), ("w512", f512)):
        loops = sorted((loop_cost(l) for l in all_loops(fns["k_saxpy"])), key=lambda c: -(c["elements"] or 0))
        sizes[w] = {"main": loops[0], "epi": loops[1], "scalar": loops[-1]}
    for n in range(1, 129):
        c = {}
        for w in ("w256", "w512"):
            L = sizes[w]
            c[w] = short_trip({k: L[k]["cycles_per_iter"] for k in L}, L["main"]["elements"],
                              L["epi"]["elements"], n)
        out["short_saxpy"][n] = {"cycles_256": c["w256"], "cycles_512": c["w512"],
                                 "speedup_512": c["w256"] / c["w512"]}
    out["short_saxpy_loops"] = {w: {k: {"elements": v["elements"], "cycles_per_iter": v["cycles_per_iter"]}
                                    for k, v in sizes[w].items()} for w in sizes}
    (HERE / "predictions.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("short-trip loops:", json.dumps(out["short_saxpy_loops"]))


if __name__ == "__main__":
    main()
