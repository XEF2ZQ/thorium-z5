"""Ask LLVM's loop vectorizer what it did: optimization remarks for every source of a benchmark, at both widths.

  MSYS_NO_PATHCONV=1 python remarks.py pffft av1dec ...   ->  results/remarks-<name>.json, summary on stdout

Compiles each source again with the exact build flags plus -Rpass=loop-vectorize (objects are thrown away) and
records, per source loop, the vectorization factor (VF, lanes) and interleave count (IC) chosen at 256 and 512 bits.
VF x IC is the number of elements one main-loop iteration needs: below it, the loop runs only epilogue and scalar code.
"""
import json
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from build import BENCH, CLANG, COMMON, CXX, HERE, OUT, SRC, is_cxx

REM = re.compile(r"^(.*?)[(:](\d+)[,:](\d+)\)?: remark: vectorized loop \(vectorization width: (\d+), "
                 r"interleaved count: (\d+)\)")


def remarks(src, flags):
    src, extra = (src, []) if isinstance(src, str) else (src[0], [f"-D{d}" for d in src[1]])
    obj = OUT / "remarks" / "x.obj"
    obj.parent.mkdir(parents=True, exist_ok=True)
    cmd = [str(CLANG), "/c", *flags, *extra, *(CXX if is_cxx(src) else []), "/clang:-Rpass=loop-vectorize",
           src, f"/Fo{obj}.{abs(hash((src, tuple(flags)))) % 10**9}.obj"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    out = {}
    for line in (r.stdout + r.stderr).splitlines():
        m = REM.match(line)
        if m:
            f = Path(m.group(1))
            try:
                f = f.resolve().relative_to(Path(SRC).resolve())
            except ValueError:
                f = Path(f.name)
            out[f"{f.as_posix()}:{m.group(2)}:{m.group(3)}"] = (int(m.group(4)), int(m.group(5)))
    return out


def main(names):
    for name in names:
        b = BENCH[name]
        res = {}
        for w in (256, 512):
            flags = COMMON + [f"-mprefer-vector-width={w}"] + [f"/I{i}" for i in b["inc"] + [str(HERE)]] + \
                [f"-D{d}" for d in b["defs"]] + b.get("cflags", [])
            with ThreadPoolExecutor(12) as pool:
                parts = pool.map(lambda s: remarks(s, flags), b["srcs"])
            res[w] = {k: v for p in parts for k, v in p.items()}
        loops = sorted(set(res[256]) | set(res[512]))
        rows = [{"loop": l, "w256": res[256].get(l), "w512": res[512].get(l)} for l in loops]
        (HERE / "results" / f"remarks-{name}.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
        span = lambda w: Counter(v[0] * v[1] for v in res[w].values())
        print(f"{name}: {len(res[256])} loops vectorized at 256, {len(res[512])} at 512")
        print("   elements per main-loop iteration (VF x IC) at 256:", sorted(span(256).items()))
        print("   elements per main-loop iteration (VF x IC) at 512:", sorted(span(512).items()))


if __name__ == "__main__":
    main(sys.argv[1:])
