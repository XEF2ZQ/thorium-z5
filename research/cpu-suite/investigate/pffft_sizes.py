"""Summarize the per-size pffft probe (pffft_sizes.c) and draw docs/charts/20-pffft-sizes.svg.

Raw: raw/sz_<width>_<run>.jsonl, 4 runs per width on CPU 2 in ABBA order, best of 5 trials per size within a run.
Ratio per size = median(256-bit ns) / median(512-bit ns); > 1 means 512-bit is faster.
"""
import collections
import glob
import json
import statistics as st
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
import make_charts as mc  # noqa: E402

d = collections.defaultdict(list)
for f in glob.glob(str(HERE / "raw" / "sz_*.jsonl")):
    w = int(Path(f).name.split("_")[1])
    for line in open(f, encoding="utf-8"):
        r = json.loads(line)
        d[(r["kind"], r["n"], w)].append(r["ns"])
out = {}
for kind in ("real", "complex"):
    for n in sorted({k[1] for k in d if k[0] == kind}):
        a, b = st.median(d[(kind, n, 256)]), st.median(d[(kind, n, 512)])
        out.setdefault(str(n), {})[kind] = {"ns_256": a, "ns_512": b, "ratio": a / b,
                                            "runs": len(d[(kind, n, 256)])}
(HERE / "pffft_sizes.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
series = [("real", "512-bit · real transform, forward + backward", "#8064A2"),
          ("complex", "512-bit · complex transform, forward + backward", "#B2A1C7"),
          ("b", "256-bit build = 1.00", "#C0504D")]
groups = [(f"n = {int(n):,}", None,
           [v.get("real", {}).get("ratio"), v.get("complex", {}).get("ratio"), 1.0], None) for n, v in out.items()]
mc.hbar_chart("20-pffft-sizes.svg", "Why pffft loses at 512-bit: the loss shrinks as transforms grow",
              "pffft (scalar build, compiler-vectorized) · time 256 / time 512 per transform size · longer = 512-bit faster",
              groups, None, 0.25, lambda x: f"{x:.3f}",
              "Zen 5 (CPU 2) · the suite's own pffft objects · median of 4 ABBA runs · the few short radix stages "
              "(ido < VF × IC) weigh less as n grows",
              ref=1.0, series=series, label_w=150)
print(json.dumps({n: {k: round(v["ratio"], 3) for k, v in x.items()} for n, x in out.items()}))
