# Short loops at 512-bit: compiler options and the masked-epilogue ceiling

**Question:** 512-bit vectors lose on short loops, because the main loop starts at 64 elements instead of 32. Can a compiler option in Chromium's clang remove that loss and keep the long-loop gains?

**Answer:**
- **No option in this clang does.** Every variant either keeps the short-loop loss or gives up long-loop speed.
- **A single masked epilogue would**, but only when the data was not stored just before it is read. This clang cannot generate one by itself, so the build keeps plain 512-bit settings with no extra options.
- The browser benchmark later settled the width question: **keep 256-bit** ([`benchmark/w512/RESULTS.md`](../../../benchmark/w512/RESULTS.md)).

All numbers are 512-bit speed ÷ 256-bit speed for the same kernels as [`../kernels.c`](../kernels.c) (×1.10 means 10 % faster at 512-bit). They were measured on logical CPU 2 (Zen 5) with the ABBA driver from [`../simdbench.c`](../simdbench.c). Compiler: Chromium's clang 24 (`llvmorg-24-init-17044-gc3223914`), `-march=znver5 /O2`. "Slower" means more than 2 % slower. Short loops are n = 1–128.

## Compiler options tried

| Variant | Options added to 512-bit | Long loops (geomean, worst) | Short loops (geomean, slower at, worst) |
|---|---|---|---|
| `base` | none | ×1.11, −1 % | ×1.02, 33 %, −22 % |
| `ic2` | `-mllvm -force-vector-interleave=2` | ×1.09, −3 % | ×0.96, 62 %, −14 % |
| `ic1` | `-mllvm -force-vector-interleave=1` | ×0.94, −22 % | ×0.98, 49 %, −19 % |
| `tf` | `-mllvm -tail-folding-policy=prefer-fold-tail` | ×0.40, −73 % | ×0.66, 99 %, −47 % |
| `epi4` | `-mllvm -epilogue-vectorization-force-VF=4` | — | ×0.93, 45 %, −30 % |
| `pgo` | PGO trained on short trip counts ([`trainer.c`](trainer.c)) | ×1.05, −18 % | ×1.01, 32 %, −13 % |
| `pgolong` | PGO trained on long trip counts ([`trainer_long.c`](trainer_long.c)) | ×1.11, 0 % | ×1.08, 19 %, −12 % |

- **Tail folding** (`tf`) rebuilds the lane mask on every iteration and drops to interleave 1, which costs more than it saves.
- **`-epilogue-tail-folding-policy`** is accepted but changes nothing in this clang (`etf*.asm` = `base.asm`).
- **PGO** follows the trip counts it was trained on. Trained on short loops, LLVM drops to interleave 1 and starts the main loop at 16 elements with an xmm epilogue. That cuts the short-loop loss but also long-loop speed.
- Results: [`variants.json`](variants.json), raw runs `res_*.jsonl`, listings `*.asm`.

## Ceiling: one masked epilogue

[`masked.c`](masked.c) hand-writes what LLVM PR #208764 and GCC's `avx512_masked_epilogues` generate for `saxpy`: a 4× zmm main loop, a 1× zmm loop, then **one masked zmm iteration**. [`check.c`](check.c) confirms its output is bit-identical to the 256-bit build for n = 0–200. [`sweep3.c`](sweep3.c) times n = 1–128 in two modes:

| Mode | Plain 512-bit | Masked epilogue |
|---|---|---|
| **Rotating buffers** (16 L1-resident slots, no 4K aliasing) | ×1.02, slower at 37 %, worst −33 %, best +40 % | **×1.31, slower at 3 %**, worst −20 %, best +78 % |
| **Fixed buffer** (each call reads what the previous call just stored) | ×1.01, slower at 28 %, worst −21 % | **×0.78, slower at 83 %**, worst −43 % |

- With rotating buffers the masked epilogue removes nearly all short-loop losses.
- With a fixed buffer it is much slower: **a masked load does not get store-to-load forwarding** from the previous call's stores, so it waits for them to reach the cache.
- Results: [`sweep3.json`](sweep3.json), raw runs `sw3_*.jsonl`. `sw_*.jsonl` and `res2_*.jsonl` are an earlier layout with 4 KB-strided slots; there x and y 4K-aliased and missed L1, so those runs are kept but not used.

## Status in LLVM (checked 2026-12-09)

- **PR #208764** (tail-folded epilogue) was merged 2026-11-06. It needs forced vector widths and excludes reductions. Chromium's clang `c3223914` (2026-10-29) predates it.
- **PR #241065** (any width, behind an option) and **PR #241372** (reductions) are open.
- **Issue #193357:** an AMD engineer notes that x86 lane masks are generated inefficiently and plans an RFC.
- **GCC** has `avx512_masked_epilogues` tuned for znver4/5. On SPEC it saved 3 % code size with performance within noise.
  **Measured here with GCC 16.2** ([`../gcc/`](../gcc)): ×1.9 – 2.9 on short loops of unpredictable length (×1.2 – 1.4 for float and integer loops of repeated length, ×0.7 – 0.8 for byte loops), but 6 – 32 % slower than this clang in 3 of 4 long loops (one vector per main-loop iteration, no interleaving).

**Worth re-testing** once Chromium's clang includes cost-model epilogue tail folding: add `-mllvm -epilogue-tail-folding-policy=prefer-fold-tail` as an extra arm of the browser benchmark.
