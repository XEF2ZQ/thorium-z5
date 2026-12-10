"""Time all arms on one Zen 5 and one Zen 5c logical CPU while sampling per-core RAPL energy
(Windows Energy Meter, no elevation). Writes time.jsonl (one JSON object per line, energy attached
to the long-loop runs).

usage: python run.py [reps] [seconds_per_long_run]
"""
import ctypes
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "benchmark"))
from collectors import emi  # noqa: E402

CPUS = {"Zen 5": 2, "Zen 5c": 12}
k32 = ctypes.windll.kernel32


def qpc():
    v = ctypes.c_int64()
    k32.QueryPerformanceCounter(ctypes.byref(v))
    return v.value


def on_ac():
    class SPS(ctypes.Structure):
        _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                    ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                    ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]
    s = SPS()
    k32.GetSystemPowerStatus(ctypes.byref(s))
    return s.ACLineStatus == 1


def main():
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    secs = float(sys.argv[2]) if len(sys.argv) > 2 else 0.4
    k32.SetProcessAffinityMask(k32.GetCurrentProcess(), ctypes.c_size_t(1 << 22 | 1 << 23))
    freq = ctypes.c_int64()
    k32.QueryPerformanceFrequency(ctypes.byref(freq))
    exe = HERE / "build" / "gccbench.exe"
    chk = subprocess.run([str(exe), "check"], capture_output=True, text=True)
    if chk.returncode:
        sys.exit("output check failed:\n" + chk.stdout)
    chans = [c for c in emi.available_channels() if c.endswith("_CORE")]
    out = [json.loads(chk.stdout.splitlines()[-1])]
    for label, cpu in CPUS.items():
        ac0 = on_ac()
        sampler = emi.EmiSampler(qpc, period_s=0.05, channels=chans).start()
        p = subprocess.run([str(exe), "time", str(cpu), str(reps), str(secs)],
                           capture_output=True, text=True, check=True)
        sampler.stop()
        lines = [json.loads(l) for l in p.stdout.splitlines() if l.startswith("{")]
        series = {c: emi.channel_series(sampler.samples, c) for c in chans}
        runs = [r for r in lines if r["type"] == "long"]

        def total(c):
            return sum(emi.energy_in_window(series[c], r["q0"], r["q1"], freq.value) or 0 for r in runs)
        core = max(chans, key=total)
        for r in lines:
            r["core_label"] = label
            if r["type"] == "long":
                e = emi.energy_in_window(series[core], r["q0"], r["q1"], freq.value)
                r.update(core_channel=core, core_j=e,
                         nj_per_elem=(e * 1e9 / (r["calls"] * r["n"])) if e else None)
        out.append({"type": "session", "core_label": label, "cpu": cpu, "core_channel": core,
                    "on_ac": ac0 and on_ac()})
        out.extend(lines)
        print(f"{label}: cpu {cpu} -> {core}, {len(runs)} long runs, AC={ac0 and on_ac()}", flush=True)
    with open(HERE / "time.jsonl", "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
