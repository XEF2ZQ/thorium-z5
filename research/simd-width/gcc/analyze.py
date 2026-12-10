"""Combine the exact instruction traces (trace.jsonl) with the timed runs (time.jsonl).

Per arm, kernel and length: instructions per call by class (scalar, branch, xmm, ymm, zmm, mask
register), main-loop elements per iteration, cycles (time x measured core clock), IPC, elements per
cycle, and speed and energy relative to the shipping build (c256). Writes summary.json.

IPC here = (kernel instructions + harness instructions) / cycles of one harness iteration. On Strix
Point a zmm instruction is one instruction but two passes through a 256-bit unit, so IPC alone
understates 512-bit work: elements per cycle is the throughput measure.

usage: python analyze.py [path-to-llvm-objdump]
"""
import gzip
import json
import math
import re
import statistics
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
OBJDUMP = sys.argv[1] if len(sys.argv) > 1 else r"C:\Program Files\LLVM\bin\llvm-objdump.exe"
ARMS = ["c256", "c512", "g2_256", "g2_512", "g3_256", "g3_256m", "g3_512", "g3_512m",
        "h2_256", "h2_512", "h3_256", "h3_256u", "h3_512", "h3_512u"]
KERNELS = ["saxpy_f32", "sum_u32", "count_u8", "blend_u8"]
CLASSES = ["scalar", "branch", "xmm", "ymm", "zmm", "kmask"]
SLOWER = 0.98  # "slower" = more than 2 % slower than c256, as in ../var/README.md
SCALAR_FP = re.compile(r"^v?(mov|add|sub|mul|div|max|min|sqrt|fn?m(add|sub)\d{3}|u?comi|cvt\w*2)s[sd]$")


def classify(mn, ops):
    if mn.startswith("j") or mn in ("ret", "call"):
        return "branch"
    if mn.startswith("k"):
        return "kmask"
    for w in ("zmm", "ymm"):
        if w in ops:
            return w
    if "xmm" in ops and not SCALAR_FP.match(mn):
        return "xmm"
    return "scalar"


def disasm(exe):
    base = None
    for line in subprocess.run([OBJDUMP, "-p", str(exe)], capture_output=True, text=True).stdout.splitlines():
        if line.strip().startswith("ImageBase"):
            base = int(line.split()[-1], 16)
    txt = subprocess.run([OBJDUMP, "-d", "--no-show-raw-insn", "-M", "intel", str(exe)],
                         capture_output=True, text=True).stdout
    ins = {}
    for line in txt.splitlines():
        m = re.match(r"^\s*([0-9a-f]+):\s+(\S+)\s*(.*)$", line)
        if m:
            ins[int(m.group(1), 16) - base] = (m.group(2), m.group(3))
    return ins


def jsonl(name):
    """rows of HERE/name, or of HERE/name.gz (the repository keeps the large raw files gzipped)"""
    p = HERE / name
    f = open(p, encoding="utf-8") if p.exists() else gzip.open(HERE / (name + ".gz"), "rt", encoding="utf-8")
    with f:
        return [json.loads(l) for l in f]


def gmean(xs):
    xs = [x for x in xs if x]
    return math.exp(sum(math.log(x) for x in xs) / len(xs)) if xs else None


def main():
    ins = disasm(HERE / "build" / "gccbench.exe")
    trace = jsonl("trace.jsonl")
    harness = {(r["kernel"], r["rot"]): r["per_call"] for r in trace if r["type"] == "harness"}
    # ---- exact instruction counts
    tr = {}
    masked_ops = defaultdict(int)
    for r in (r for r in trace if r["type"] == "trace"):
        mix = dict.fromkeys(CLASSES, 0)
        top = 0
        for rva, c in r["h"]:
            mn, ops = ins[rva]
            mix[classify(mn, ops)] += c
            top = max(top, c)
        assert sum(mix.values()) == r["ins"], r
        tr[(r["arm"], r["kernel"], r["n"])] = {"ins": r["ins"], "mix": mix, "loop_iters": top}
    # ---- timing
    rows = jsonl("time.jsonl")
    check = rows[0]
    sessions = [r for r in rows if r.get("type") == "session"]
    clock = {(r["core_label"], r["kernel"], r["mode"], r["rep"]): r["ghz"] for r in rows if r["type"] == "clock"}
    short = defaultdict(dict)  # (label, kernel, mode, n) -> rep -> {arm: ns}
    for r in (r for r in rows if r["type"] == "short"):
        short[(r["core_label"], r["kernel"], r["mode"], r["n"])][r["rep"]] = r["ns"]
    longr = defaultdict(dict)  # (label, kernel, size, arm) -> rep -> row
    for r in (r for r in rows if r["type"] == "long"):
        longr[(r["core_label"], r["kernel"], r["size"], r["arm"])][r["rep"]] = r
    labels = [s["core_label"] for s in sessions]
    out = {"check": check, "sessions": sessions, "harness_ins_per_call": {f"{k}/{'rotate' if r else 'fixed'}": v
           for (k, r), v in harness.items()}, "long": {}, "short": {}, "short_curve": {}, "mix": {}}

    def paired(reps, arm, key=lambda v, a: v[a]):
        """median over reps of c256 / arm (> 1 = arm faster), with min and max"""
        rs = [key(v, "c256") / key(v, arm) for v in reps.values() if key(v, arm) and key(v, "c256")]
        return (statistics.median(rs), min(rs), max(rs)) if rs else (None, None, None)

    # ---- long loops
    for lab in labels:
        for k in KERNELS:
            for size in ("L1", "L2"):
                by_rep = defaultdict(dict)
                for arm in ARMS:
                    for rep, r in longr[(lab, k, size, arm)].items():
                        by_rep[rep][arm] = r
                for arm in ARMS:
                    runs = list(longr[(lab, k, size, arm)].values())
                    n = runs[0]["n"]
                    t = tr[(arm, k, n)]
                    ns = statistics.median(r["ns_per_call"] for r in runs)
                    g = statistics.median(r["ghz"] for r in runs)
                    cyc = ns * g
                    sp = paired(by_rep, arm, lambda v, a: v[a]["ns_per_call"] if a in v else None)
                    en = paired(by_rep, arm, lambda v, a: v[a]["nj_per_elem"] if a in v else None)
                    out["long"][f"{lab}|{k}|{size}|{arm}"] = {
                        "n": n, "ins_per_elem": t["ins"] / n,
                        "mix_per_elem": {c: v / n for c, v in t["mix"].items()},
                        "elems_per_iter": n / t["loop_iters"], "ghz": g,
                        "cycles_per_elem": cyc / n, "elems_per_cycle": n / cyc,
                        "ipc": (t["ins"] + harness[(k, 0)]) / cyc,
                        "speed_vs_c256": sp, "energy_vs_c256": (1 / en[0] if en[0] else None),
                        "nj_per_elem": statistics.median(r["nj_per_elem"] for r in runs if r.get("nj_per_elem"))}
    # ---- short loops
    for lab in labels:
        for k in KERNELS:
            for mode in ("rotate", "fixed"):
                if (lab, k, mode, 1) not in short:
                    continue
                for arm in ARMS:
                    curve = []
                    for n in range(1, 257):
                        reps = short[(lab, k, mode, n)]
                        rat = paired(reps, arm)[0]
                        ns = statistics.median(v[arm] for v in reps.values())
                        g = statistics.median(clock[(lab, k, mode, rep)] for rep in reps)
                        t = tr[(arm, k, n)]
                        cyc = ns * g
                        curve.append({"n": n, "speed_vs_c256": rat, "ns": ns, "cycles": cyc, "ins": t["ins"],
                                      "ipc": (t["ins"] + harness[(k, 1 if mode == "rotate" else 0)]) / cyc})
                    out["short_curve"][f"{lab}|{k}|{mode}|{arm}"] = curve
                    for lo, hi, tag in ((1, 128, "1-128"), (129, 256, "129-256")):
                        seg = curve[lo - 1:hi]
                        rs = [c["speed_vs_c256"] for c in seg]
                        out["short"][f"{lab}|{k}|{mode}|{tag}|{arm}"] = {
                            "gmean": gmean(rs), "slower_pct": 100 * sum(r < SLOWER for r in rs) / len(rs),
                            "worst": min(rs), "best": max(rs),
                            "ins_per_call": statistics.mean(c["ins"] for c in seg),
                            "cycles_per_call": statistics.mean(c["cycles"] for c in seg),
                            "ipc": statistics.mean(c["ipc"] for c in seg)}
    # ---- random length 1..128 per call (random.jsonl): unpredictable tails
    rnd_path = HERE / "random.jsonl"
    if rnd_path.exists():
        cpu_label = {s["cpu"]: s["core_label"] for s in sessions}
        rr = defaultdict(dict)
        for r in (json.loads(l) for l in open(rnd_path, encoding="utf-8")):
            if r["type"] == "random":
                rr[(cpu_label[r["cpu"]], r["kernel"], r["mode"])][r["rep"]] = r
        out["random"] = {}
        for (lab, k, mode), reps in rr.items():
            for arm in ARMS:
                rat = paired({rep: r["ns"] for rep, r in reps.items()}, arm)
                ns = statistics.median(r["ns"][arm] for r in reps.values())
                g = statistics.median(r["ghz"] for r in reps.values())
                const = out["short"].get(f"{lab}|{k}|{mode}|1-128|{arm}")
                out["random"][f"{lab}|{k}|{mode}|{arm}"] = {
                    "speed_vs_c256": rat, "cycles_per_call": ns * g,
                    "ins_per_call": const and const["ins_per_call"],
                    "extra_cycles_vs_constant_n": (ns * g - const["cycles_per_call"]) if const else None}
    # ---- long saxpy vs y-x distance (layout.jsonl): medians over 32 layouts
    lay_path = HERE / "layout.jsonl"
    if lay_path.exists():
        cpu_label = {s["cpu"]: s["core_label"] for s in sessions}
        lay = [json.loads(l) for l in open(lay_path, encoding="utf-8")]
        lay = [x for x in lay if x["type"] == "layout"]
        out["layout"] = {}
        for cpu in sorted({x["cpu"] for x in lay}):
            rows = [x for x in lay if x["cpu"] == cpu]
            for arm in ARMS:
                rs = [r["ns"]["c256"] / r["ns"][arm] for r in rows]
                out["layout"][f"{cpu_label[cpu]}|{arm}"] = {
                    "layouts": len(rows), "speed_vs_c256_median": statistics.median(rs),
                    "min": min(rs), "max": max(rs),
                    "ns_median": statistics.median(r["ns"][arm] for r in rows),
                    "ns_min": min(r["ns"][arm] for r in rows), "ns_max": max(r["ns"][arm] for r in rows)}
    # ---- instruction mix, short (n = 1..128 mean per call)
    for arm in ARMS:
        for k in KERNELS:
            mix = dict.fromkeys(CLASSES, 0.0)
            for n in range(1, 129):
                for c, v in tr[(arm, k, n)]["mix"].items():
                    mix[c] += v / 128
            out["mix"][f"{k}|{arm}"] = mix
    # per-length detail (n = 1..256, every arm): derived, large, not committed
    curve = out.pop("short_curve")
    (HERE / "short_curve.json").write_text(json.dumps(curve, separators=(",", ":")), encoding="utf-8")
    (HERE / "summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    report(out, labels)


def report(out, labels):
    f = lambda x, d=3: "—" if x is None else f"{x:.{d}f}"
    print(f"check: {out['check']}")
    for lab in labels:
        print(f"\n## {lab}: long loops: speed vs c256 (>1 = faster) / core energy per element vs c256 (<1 = less)")
        print("| kernel | size | " + " | ".join(ARMS) + " |")
        for k in KERNELS:
            for size in ("L1", "L2"):
                cells = []
                for arm in ARMS:
                    r = out["long"][f"{lab}|{k}|{size}|{arm}"]
                    cells.append(f"{f(r['speed_vs_c256'][0])}/{f(r['energy_vs_c256'])}")
                print(f"| {k} | {size} | " + " | ".join(cells) + " |")
        print(f"\n## {lab}: long-loop IPC, elements/cycle, elements/main-loop iteration, instr/element (L1)")
        for k in KERNELS:
            cells = []
            for arm in ARMS:
                r = out["long"][f"{lab}|{k}|L1|{arm}"]
                cells.append(f"{r['ipc']:.2f}/{r['elems_per_cycle']:.1f}/{r['elems_per_iter']:.0f}/{r['ins_per_elem']:.3f}")
            print(f"| {k} | " + " | ".join(cells) + " |")
        for mode in ("rotate", "fixed"):
            print(f"\n## {lab}: short loops n=1-128, {mode} (gmean / % slower / worst / best)")
            for k in KERNELS:
                key = f"{lab}|{k}|{mode}|1-128|"
                if key + "c256" not in out["short"]:
                    continue
                cells = []
                for arm in ARMS:
                    r = out["short"][key + arm]
                    cells.append(f"{r['gmean']:.3f}/{r['slower_pct']:.0f}%/{r['worst']:.2f}/{r['best']:.2f}")
                print(f"| {k} | " + " | ".join(cells) + " |")
        print(f"\n## {lab}: short loops n=1-128 rotate: instructions/call, cycles/call, IPC")
        for k in KERNELS:
            cells = []
            for arm in ARMS:
                r = out["short"][f"{lab}|{k}|rotate|1-128|{arm}"]
                cells.append(f"{r['ins_per_call']:.1f}/{r['cycles_per_call']:.1f}/{r['ipc']:.2f}")
            print(f"| {k} | " + " | ".join(cells) + " |")
    if "random" in out:
        for lab in labels:
            print(f"\n## {lab}: random length 1..128 per call: speed vs c256 [min,max] / cycles per call / extra cycles vs constant n")
            for k in KERNELS:
                for mode in ("rotate", "fixed"):
                    key = f"{lab}|{k}|{mode}|"
                    if key + "c256" not in out["random"]:
                        continue
                    cells = []
                    for arm in ARMS:
                        r = out["random"][key + arm]
                        sp = r["speed_vs_c256"]
                        cells.append(f"{sp[0]:.3f} [{sp[1]:.2f},{sp[2]:.2f}] / {r['cycles_per_call']:.1f} / {r['extra_cycles_vs_constant_n']:+.1f}")
                    print(f"| {k} {mode} | " + " | ".join(cells) + " |")
    print("\n## instruction mix per call, n = 1..128 mean (scalar/branch/xmm/ymm/zmm/kmask)")
    for k in KERNELS:
        cells = []
        for arm in ARMS:
            m = out["mix"][f"{k}|{arm}"]
            cells.append("/".join(f"{m[c]:.1f}" for c in CLASSES))
        print(f"| {k} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
