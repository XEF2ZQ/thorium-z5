"""Print the hottest (largest) innermost loop of each kernel in a clang /FA listing,
with a static per-iteration resource count used by model.py.

usage: python asm_loops.py k256.asm [k512.asm ...]
"""
import json
import re
import sys

KERNELS = ["k_saxpy", "k_sum_u32", "k_count_u8", "k_blend_u8"]


def functions(path):
    text = open(path, encoding="utf-8", errors="replace").read().splitlines()
    out, name = {}, None
    for line in text:
        m = re.match(r"^(k_\w+?)_w\w+:", line)
        if m:
            name = m.group(1)
            out[name] = []
            continue
        if name and line.startswith(".Lfunc_end"):
            name = None
        elif name:
            s = line.split("#")[0].rstrip()
            if s.strip() and not s.strip().startswith("."):
                out[name].append(s.strip())
            elif re.match(r"^\.LBB\S+:", line):
                out[name].append(line.split(":")[0] + ":")
    return out


def main_loop(lines):
    """Innermost loops are blocks that end with a jump back to their own label."""
    loops, label, body = [], None, []
    for ins in lines:
        if ins.endswith(":"):
            label, body = ins[:-1], []
            continue
        body.append(ins)
        m = re.match(r"j\w+\s+(\S+)$", ins)
        if m and m.group(1) == label:
            loops.append(list(body))
    return max(loops, key=len)


def classify(body):
    c = {"instructions": 0, "vec_loads": 0, "vec_stores": 0, "vec_alu": 0, "width_bits": 0}
    for ins in body:
        parts = re.split(r"\s+", ins, maxsplit=1)
        op, args = parts[0], (parts[1].strip() if len(parts) > 1 else "")
        if op in ("cmp", "test") or op.startswith("j"):
            # cmp+jcc macro-fuse on Zen 5: count the pair once
            c["instructions"] += 0 if op.startswith("j") else 1
            continue
        c["instructions"] += 1
        regs = re.findall(r"\b([xyz])mm\d+", args)
        if not regs:
            continue
        c["width_bits"] = max(c["width_bits"], {"x": 128, "y": 256, "z": 512}[max(regs, key="xyz".index)])
        mem = "ptr [" in args
        dst_mem = mem and args.split(",")[0].strip().endswith("]")
        if dst_mem:
            c["vec_stores"] += 1
        elif mem:
            c["vec_loads"] += 1
            if not op.startswith(("vmov", "vpbroadcast", "vbroadcast")):
                c["vec_alu"] += 1  # load-op: one load plus one ALU op
        else:
            c["vec_alu"] += 1
    return c


if __name__ == "__main__":
    report = {}
    for path in sys.argv[1:]:
        fns = functions(path)
        for k in KERNELS:
            body = main_loop(fns[k])
            c = classify(body)
            report[f"{k}@{path}"] = c
            print(f"== {k}  {path}: {c}")
            for ins in body:
                print("     ", ins)
    json.dump(report, open("loops.json", "w"), indent=1)
