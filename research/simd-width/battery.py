"""Battery-discharge consequences of 512-bit vs 256-bit auto-vectorization on this laptop.

python research/simd-width/battery.py  ->  battery.json (numbers used in README.md)

Inputs
  * Battery, from `powercfg /batteryreport` on the test laptop (2026-12-10): design capacity 90,005 mWh,
    full-charge capacity 75,062 mWh, Windows' runtime estimate at full charge for active use 9 h 51 min 45 s
    (derived by Windows from the laptop's own observed drain).
  * Browser A/B (benchmark/w512/results/results.json): SoC energy ('APU power' channel) per task / per second,
    256-bit (B) and 512-bit (W), paired change and 95 % CI, positive = 512-bit uses less.
  * CPU suite (research/cpu-suite/summary.json, if present): package and core RAPL energy per task.

Model
  Runtime on battery  t = C / P_sys.  If the build changes SoC energy for the same work by a fraction d
  (d > 0: 512-bit uses less) and the SoC draws a share s of the laptop's power, then
      t_512 = C / (P_sys * (1 - s*d))   =>   dt = t * s*d / (1 - s*d)  ~  t * s * d.
  s is not measured here (the SoC channel is not the whole laptop). s <= 1 gives an upper bound on |dt|; the
  report also gives s = 0.5 as a typical laptop value (display, memory, storage and Wi-Fi draw the rest).
  Measurements were taken on AC power; the model assumes the *relative* SoC change carries over to battery.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DESIGN_WH, FULL_WH = 90.005, 75.062
ACTIVE_RUNTIME_MIN = 9 * 60 + 51 + 45 / 60          # Windows' estimate at full charge
P_AVG = FULL_WH / (ACTIVE_RUNTIME_MIN / 60)          # whole-laptop average active drain, W
FULL_J = FULL_WH * 3600

BROWSER = [("idle_power_w", "Idle, browser open", "W"),
           ("energy_j_per_s_E", "Video playback (1080p + 2160p, hardware decode)", "W"),
           ("energy_j_per_task_C", "Page rendering (held-out pages)", "J per task"),
           ("energy_j_per_task_B", "Speedometer 3.1 (JavaScript-heavy browsing)", "J per iteration")]


def dt_min(d, s, t=ACTIVE_RUNTIME_MIN):
    return t * s * d / (1 - s * d)


def per_round_median(res, arm, metric):
    vals = sorted(r["metrics"][metric]["value"] for r in res["arms"][arm]["rounds"] if r["valid"])
    return vals[len(vals) // 2]


def main():
    res = json.loads((ROOT / "benchmark/w512/results/results.json").read_text(encoding="utf-8"))
    cmp_ = res["comparisons"]["W_vs_B"]["metrics"]
    out = {"battery": {"design_wh": DESIGN_WH, "full_charge_wh": FULL_WH, "health_pct": 100 * FULL_WH / DESIGN_WH,
                       "active_runtime_min": ACTIVE_RUNTIME_MIN, "avg_active_drain_w": P_AVG},
           "browser": [], "suite": None}
    for m, label, unit in BROWSER:
        c = cmp_[m]
        d, (lo, hi) = c["delta_pct"] / 100, [x / 100 for x in c["ci95"]]
        row = {"metric": m, "scenario": label, "unit": unit,
               "b256": per_round_median(res, "B", m), "w512": per_round_median(res, "W", m),
               "soc_saving_pct": 100 * d, "ci95_pct": [100 * lo, 100 * hi], "quality": c["quality"],
               "dt_min_bound": dt_min(d, 1.0), "dt_min_ci_bound": [dt_min(lo, 1.0), dt_min(hi, 1.0)],
               "dt_min_typical": dt_min(d, 0.5)}
        if unit == "W":   # the SoC's own drain: time a full charge would last on the SoC alone (upper bound)
            row["soc_only_hours"] = {"b256": FULL_WH / row["b256"], "w512": FULL_WH / row["w512"]}
        else:             # tasks per charge if the SoC were the whole load (upper bound)
            row["tasks_per_charge_soc_only"] = {"b256": FULL_J / row["b256"], "w512": FULL_J / row["w512"]}
        out["browser"].append(row)
    sp = ROOT / "research/cpu-suite/summary.json"
    if sp.exists():
        s = json.loads(sp.read_text(encoding="utf-8"))
        rate = []
        for b, r in s["benchmarks"].items():
            if not r.get("rate pkg energy"):
                continue
            rate.append(b)
        g = s["suite"]["all"]
        d_rate = 1 - 1 / g["rate pkg energy"] if g.get("rate pkg energy") else None
        d_core = 1 - 1 / g["core energy Zen 5"] if g.get("core energy Zen 5") else None
        pkg = _suite_pkg(rate)
        out["suite"] = {"programs": len(rate), "soc_saving_rate_pct": 100 * d_rate if d_rate is not None else None,
                        "core_saving_speed_zen5_pct": 100 * d_core if d_core is not None else None,
                        "dt_min_bound_rate": dt_min(d_rate, 1.0) if d_rate is not None else None, **pkg}
    (HERE / "battery.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


def _suite_pkg(names):
    """Package power and energy of one full rate pass (24 copies of every program), from the raw rate log."""
    p = ROOT / "research/cpu-suite/results/rate.jsonl"
    if not p.exists():
        return {}
    recs = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    runs = [r for r in recs if r.get("type") == "rate" and r.get("pkg_j")]
    o = {}
    for w in (256, 512):
        e = {b: sorted(r["pkg_j"] for r in runs if r["bench"] == b and r["width"] == w) for b in names}
        t = {b: sorted(r["wall"] for r in runs if r["bench"] == b and r["width"] == w) for b in names}
        med = lambda xs: xs[len(xs) // 2]
        pass_j = sum(med(v) for v in e.values() if v)
        pass_s = sum(med(v) for v in t.values() if v)
        o[f"w{w}"] = {"pass_kj": pass_j / 1000, "pass_s": pass_s, "avg_pkg_w": pass_j / pass_s,
                      "passes_per_charge_soc_only": FULL_J / pass_j,
                      "hours_to_empty_soc_only": FULL_WH / (pass_j / pass_s)}
    return o


if __name__ == "__main__":
    main()
