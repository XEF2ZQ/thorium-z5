"""Static vector-register census of each benchmark executable at both widths (no execution).
Writes <OUT>/census.json: per benchmark and width, instruction counts using zmm / ymm / xmm registers."""
import json
import subprocess
from pathlib import Path

from build import OUT, BENCH, WIDTHS

OBJDUMP = r"C:\Program Files\LLVM\bin\llvm-objdump.exe"


def census(exe):
    c = {"zmm": 0, "ymm": 0, "xmm": 0, "total": 0}
    p = subprocess.Popen([OBJDUMP, "-d", "--no-show-raw-insn", "--no-leading-addr", str(exe)],
                         stdout=subprocess.PIPE, text=True, errors="replace")
    for line in p.stdout:
        if line.startswith(("\t", " ")):
            c["total"] += 1
            for k in ("zmm", "ymm", "xmm"):
                if k in line:
                    c[k] += 1
                    break
    p.wait()
    return c


if __name__ == "__main__":
    res = {b: {f"w{w}": census(OUT / f"w{w}" / f"{b}.exe") for w in WIDTHS} for b in BENCH}
    (OUT / "census.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    for b, r in res.items():
        a, z = r["w256"], r["w512"]
        print(f"{b:12s} zmm {a['zmm']:6d} -> {z['zmm']:6d}   ymm {a['ymm']:6d} -> {z['ymm']:6d}   "
              f"insns {a['total']:7d} -> {z['total']:7d}")
