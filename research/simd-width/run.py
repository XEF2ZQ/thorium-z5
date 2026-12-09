"""Run simdbench.exe on one Zen 5 and one Zen 5c logical CPU while sampling per-core RAPL energy
(Windows Energy Meter, no elevation needed). Writes results.json.

usage: python run.py [reps] [seconds_per_run]
"""
import ctypes
import json
import os
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "benchmark"))
from collectors import emi  # noqa: E402

CPUS = {"Zen 5": 2, "Zen 5c": 12}
k32 = ctypes.windll.kernel32


def qpc():
    v = ctypes.c_int64()
    k32.QueryPerformanceCounter(ctypes.byref(v))
    return v.value


def main():
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    secs = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
    # keep this sampler off the measured cores
    k32.SetProcessAffinityMask(k32.GetCurrentProcess(), ctypes.c_size_t(1 << 22 | 1 << 23))
    freq = ctypes.c_int64()
    k32.QueryPerformanceFrequency(ctypes.byref(freq))
    chans = [c for c in emi.available_channels() if c.endswith("_CORE")] + ["Apu Power"]
    out = {"runs": [], "short": [], "channels": {}}
    for label, cpu in CPUS.items():
        sampler = emi.EmiSampler(qpc, period_s=0.05, channels=chans).start()
        p = subprocess.run([str(HERE / "simdbench.exe"), str(cpu), str(reps), str(secs)],
                           capture_output=True, text=True, check=True)
        sampler.stop()
        lines = [json.loads(l) for l in p.stdout.splitlines() if l.startswith("{")]
        series = {c: emi.channel_series(sampler.samples, c) for c in chans}
        runs = [r for r in lines if r["type"] == "long"]
        # the core channel that this CPU loads: largest energy over all measured windows
        def total(c):
            return sum(emi.energy_in_window(series[c], r["q0"], r["q1"], freq.value) or 0 for r in runs)
        core = max((c for c in chans if c.endswith("_CORE")), key=total)
        out["channels"][label] = core
        for r in runs:
            e = emi.energy_in_window(series[core], r["q0"], r["q1"], freq.value)
            elems = r["calls"] * r["n"]
            r.update(core_label=label, core_channel=core,
                     core_j=e, nj_per_elem=(e * 1e9 / elems) if e else None,
                     core_w=(e / r["sec"]) if e else None,
                     cycles_per_elem=r["ns_per_elem"] * r["ghz"])
            out["runs"].append(r)
        for r in lines:
            if r["type"] == "short":
                r["core_label"] = label
                out["short"].append(r)
        print(f"{label}: cpu {cpu} -> {core}, {len(runs)} runs")
    (HERE / "results.json").write_text(json.dumps(out, indent=1), encoding="utf-8")

    # summary: median over reps of the per-rep paired ratio 256/512 (>1 = 512 better)
    def med_ratio(label, k, s, key):
        rs = []
        for rep in range(reps):
            v = {r["width"]: r[key] for r in out["runs"] if r["core_label"] == label and
                 r["kernel"] == k and r["size"] == s and r["rep"] == rep}
            if v.get(256) and v.get(512):
                rs.append(v[256] / v[512])
        return (statistics.median(rs), min(rs), max(rs)) if rs else None
    for label in CPUS:
        for k in ("saxpy_f32", "sum_u32", "count_u8", "blend_u8"):
            for s in ("L1", "L2", "DRAM"):
                t = med_ratio(label, k, s, "cycles_per_elem")
                e = med_ratio(label, k, s, "nj_per_elem")
                print(f"{label:6s} {k:10s} {s:4s} speed x{t[0]:.3f} [{t[1]:.3f},{t[2]:.3f}]  "
                      f"energy/elem x{1/e[0]:.3f}" if e else "")


if __name__ == "__main__":
    main()
