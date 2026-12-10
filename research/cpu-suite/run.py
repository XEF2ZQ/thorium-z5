"""Run the Z5 CPU suite: 256-bit vs 512-bit builds, SPEC-style speed and rate modes, with RAPL energy.

  python run.py calibrate            256-bit build only, one run per benchmark on CPU 2 (run lengths)
  python run.py speed [reps]         one copy on a Zen 5 core (CPU 2) and a Zen 5c core (CPU 12); ABBA order
  python run.py rate [reps]          24 copies, one per logical CPU; alternating width order
Writes <OUT>/runs/<mode>-<time>.jsonl (one line per run). Energy comes from Windows Energy Meter RAPL
channels (no elevation): the loaded core's channel in speed mode, the package channel in both.
"""
from __future__ import annotations

import ctypes
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "benchmark"))
from collectors import emi  # noqa: E402
from build import OUT, BENCH  # noqa: E402

INP = OUT / "inputs"
CORES = {"Zen 5": (2, "RAPL_Package0_Core1_CORE"), "Zen 5c": (12, "RAPL_Package0_Core10_CORE")}
PKG = "RAPL_Package0_PKG"
COPIES = 24
# Repetitions of each program's fixed task, chosen on the 256-bit build so one run takes ~5 s on a Zen 5 core.
SCALE = {"sqlite": 11, "lzma": 2, "zstd": 3, "brotli": 2, "zlib": 4, "xslt": 5, "h264enc": 4, "av1dec": 3,
         "jpeg": 10, "harfbuzz": 3, "libyuv": 150, "eigen_cg": 5, "eigen_dense": 70, "fft2d": 70, "pffft": 190,
         "opus": 10, "skcms": 9}
k32 = ctypes.windll.kernel32


def qpc():
    v = ctypes.c_int64()
    k32.QueryPerformanceCounter(ctypes.byref(v))
    return v.value


def qpf():
    v = ctypes.c_int64()
    k32.QueryPerformanceFrequency(ctypes.byref(v))
    return v.value


class _SPS(ctypes.Structure):
    _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]


def on_ac():
    s = _SPS()
    k32.GetSystemPowerStatus(ctypes.byref(s))
    return s.ACLineStatus == 1


def exe(bench, width):
    return str(OUT / f"w{width}" / f"{bench}.exe")


def launch(bench, width, cpu):
    return subprocess.Popen([exe(bench, width), str(cpu), str(SCALE[bench]), str(INP)], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)


def finish(p):
    out, err = p.communicate()
    if p.returncode:
        raise RuntimeError(f"exit {p.returncode}: {err.strip()[-300:]}")
    return json.loads(out.strip().splitlines()[-1])


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "speed"
    reps = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    names = sys.argv[3].split(",") if len(sys.argv) > 3 else list(BENCH)
    freq = qpf()
    if mode != "rate":   # keep this process and the sampler off the measured cores
        k32.SetProcessAffinityMask(k32.GetCurrentProcess(), ctypes.c_size_t(1 << 22 | 1 << 23))
    chans = [PKG] + [c for _, c in CORES.values()]
    runs_dir = OUT / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    path = runs_dir / f"{mode}-{datetime.now():%Y%m%d-%H%M%S}.jsonl"
    sampler = emi.EmiSampler(qpc, period_s=0.1, channels=chans).start()
    ref_ck = {}
    with open(path, "w", encoding="utf-8") as log:
        def record(rec):
            log.write(json.dumps(rec) + "\n")
            log.flush()

        record({"type": "meta", "mode": mode, "reps": reps, "scale": SCALE, "ac": on_ac(), "copies": COPIES,
                "cores": CORES, "started": datetime.now().isoformat(timespec="seconds")})
        try:
            if mode == "calibrate":
                for b in names:
                    r = finish(launch(b, 256, 2))
                    print(f"{b:12s} {r['seconds']:7.2f} s  scale {SCALE[b]}", flush=True)
                    record(dict(type="calibrate", **r))
                return
            plan = []
            for b in names:
                for rep in range(reps):
                    order = (256, 512) if rep % 2 == 0 else (512, 256)
                    if mode == "speed":
                        for label, (cpu, ch) in CORES.items():
                            plan += [(b, rep, w, label, cpu, ch) for w in order]
                    else:
                        plan += [(b, rep, w, "all", None, None) for w in order]
            for i, (b, rep, w, label, cpu, ch) in enumerate(plan):
                time.sleep(1.0)
                q0 = qpc()
                if mode == "speed":
                    res = [finish(launch(b, w, cpu))]
                else:
                    ps = [launch(b, w, c) for c in range(COPIES)]
                    res = [finish(p) for p in ps]
                q1 = qpc()
                time.sleep(0.3)   # let the sampler read past the window
                series = {c: emi.channel_series(sampler.samples, c) for c in chans}
                pkg = emi.energy_in_window(series[PKG], q0, q1, freq)
                core = emi.energy_in_window(series[ch], q0, q1, freq) if ch else None
                cks = {r["checksum"] for r in res}
                key = b
                ref_ck.setdefault(key, cks)
                rec = {"type": mode, "bench": b, "rep": rep, "width": w, "core": label, "cpu": cpu,
                       "seconds": [r["seconds"] for r in res], "wall": (q1 - q0) / freq,
                       "pkg_j": pkg, "core_j": core, "checksums": sorted(cks),
                       "checksum_ok": len(cks) == 1 and cks == ref_ck[key], "ac": on_ac()}
                record(rec)
                t = max(rec["seconds"])
                print(f"[{i + 1}/{len(plan)}] {b:11s} w{w} {label:6s} rep{rep} {t:7.2f} s  pkg {pkg or 0:7.1f} J"
                      f"{'' if rec['checksum_ok'] else '  CHECKSUM MISMATCH'}", flush=True)
        finally:
            sampler.stop()
            print(f"log: {path}")


if __name__ == "__main__":
    main()
