"""Static vector-instruction census of a DLL with llvm-objdump (generated code, not executed code).

Counts, over every disassembled instruction in executable sections:
  total, zmm (any zmm operand), ymm (ymm, no zmm), xmm_vector (xmm operand, not a scalar-FP
  mnemonic), xmm_scalar_fp (xmm operand with an ss/sd/sh scalar mnemonic), evex (first opcode
  byte after legacy prefixes is 0x62, i.e. EVEX-encoded in 64-bit mode = AVX-512 family incl.
  AVX-512VL on xmm/ymm), vex (0xC4/0xC5), opmask (k-register mnemonics or {k} masking).

This describes the code the compiler generated. It says nothing about which code runs.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
import time

OBJDUMP = Path(r"C:\Program Files\LLVM\bin\llvm-objdump.exe")
LEGACY_PREFIXES = {"66", "67", "f2", "f3", "f0", "2e", "36", "3e", "26", "64", "65"}
SCALAR_RE = re.compile(r"^v?(?:[a-z0-9]*?)(ss|sd|sh)(?:2[a-z]+)?$")
SCALAR_EXCEPT = re.compile(r"^v?p")  # packed-integer mnemonics (pshufd ...) are never scalar
LINE_RE = re.compile(r"^\s*[0-9a-f]+:\s+((?:[0-9a-f]{2} )+)\s*(\S+)\s*(.*)$")


def classify(raw: str, mnemonic: str, operands: str, c: dict):
    c["total"] += 1
    bytes_ = raw.split()
    i = 0
    while i < len(bytes_) and bytes_[i] in LEGACY_PREFIXES:
        i += 1
    first = bytes_[i] if i < len(bytes_) else ""
    if first == "62":
        c["evex"] += 1
    elif first in ("c4", "c5"):
        c["vex"] += 1
    if mnemonic.startswith("k") or "{k" in operands:
        c["opmask"] += 1
    if "zmm" in operands:
        c["zmm"] += 1
    elif "ymm" in operands:
        c["ymm"] += 1
    elif "xmm" in operands:
        if SCALAR_RE.match(mnemonic) and not SCALAR_EXCEPT.match(mnemonic):
            c["xmm_scalar_fp"] += 1
        else:
            c["xmm_vector"] += 1


def census(dll: Path) -> dict:
    keys = ("total", "zmm", "ymm", "xmm_vector", "xmm_scalar_fp", "evex", "vex", "opmask")
    c = dict.fromkeys(keys, 0)
    t0 = time.time()
    proc = subprocess.Popen([str(OBJDUMP), "-d", "--no-leading-addr", "-M", "intel", str(dll)],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                            errors="replace", bufsize=1 << 20)
    # --no-leading-addr removes the address column; lines are "<bytes>\t<mnemonic> <operands>".
    for line in proc.stdout:
        if not line.startswith(" ") or "\t" not in line:
            continue
        raw, _, rest = line.strip().partition("\t")
        rest = rest.strip()
        if not rest:
            continue
        parts = rest.split(None, 1)
        mnemonic, operands = parts[0], (parts[1] if len(parts) > 1 else "")
        while mnemonic in ("lock", "rep", "repne", "repe", "data16", "addr32", "notrack", "bnd") and operands:
            parts = operands.split(None, 1)
            mnemonic, operands = parts[0], (parts[1] if len(parts) > 1 else "")
        classify(raw, mnemonic, operands, c)
    rc = proc.wait()
    out = {"dll": dll.name, "objdump_rc": rc, "seconds": round(time.time() - t0, 1), "counts": c}
    tot = max(c["total"], 1)
    out["per_million"] = {k: round(v * 1e6 / tot, 1) for k, v in c.items() if k != "total"}
    return out


def main(argv):
    label, dll, out = argv[1], Path(argv[2]), Path(argv[3])
    res = census(dll)
    res["arm"] = label
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res))


if __name__ == "__main__":
    main(sys.argv)
