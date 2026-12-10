# 256-bit vs 512-bit auto-vectorization on Strix Point (Ryzen AI 9 HX 370)

**Question:** Thorium Z5 is built with `-march=znver5 -mprefer-vector-width=256`. Strix Point executes AVX-512 on a 256-bit datapath (double pumping). Would 512-bit auto-vectorization be faster or more efficient?

**Answer (measured):**
- On long loops, 512-bit is never more than 0.5 % slower and up to 38 % faster.
- It uses 0–34 % less core energy per element, at an identical clock.
- On short loops it is mixed (×0.79 to ×1.31).
- The estimated browser-level effect is ≤ 1.5 %.
- **Measured in the browser (5-round A/B): keep 256-bit.** 512-bit was 3.8 % slower at text decoding and within noise elsewhere ([`benchmark/w512/RESULTS.md`](../../benchmark/w512/RESULTS.md)).
- Short-loop compiler options and the masked-epilogue ceiling: [`var/`](var).

## Method

| Step | File |
|---|---|
| 1. Four browser-typical kernels: float FMA stream, integer reduction, byte count, u8 alpha blend | `kernels.c` |
| 2. Compiled twice with Chromium's bundled clang 24 (`-march=znver5 /O2`, `-mprefer-vector-width=256` vs `=512`). Listings are kept; with no flag, the output is identical to the 512-bit listing | `k256.asm`, `k512.asm` |
| 3. Static resource count of each main loop | `asm_loops.py` |
| 4. **Analytical model, committed before measuring** (assumptions A1–A7 in the file) | `model.py` → `predictions.json` (commit `cb64ba2`) |
| 5. Driver: pins one logical CPU, alternates the 256- and 512-bit builds in ABBA order (5 reps × 1 s per run), and estimates the clock with a dependent-add chain | `simdbench.c` |
| 6. Per-core RAPL energy from Windows Energy Meter (`RAPL_Package0_CoreN_CORE`, no elevation needed), integrated over each run window | `run.py` → `results.json` |
| 7. Paired medians, charts | `analyze.py` → `summary.json`, `docs/charts/9–11` |
| 8. Loop anatomy: loop bounds parsed from the listings, iterations per call vs the measured short-loop sweep (r = 0.69) | `epilogue.py` → `epilogue.json`, `docs/charts/18–19` |
| 9. Battery discharge: measured SoC energy changes of the browser A/B and the CPU suite applied to this laptop's battery | `battery.py` → `battery.json` |
| 10. GCC 15/16 vs Clang: the same kernels in 14 builds, masked epilogues on and off, exact instruction counts, short and long loops, energy | [`gcc/`](gcc) → `docs/charts/21–22` |

Cores used: logical CPU 2 (Zen 5, RAPL Core1) and CPU 12 (Zen 5c, RAPL Core10). The core-to-channel mapping is detected from the data. Machine: AC power, Windows 11 26300, Balanced power scheme.

## Reproduce

```powershell
$cl = "<chromium>\third_party\llvm-build\Release+Asserts\bin\clang-cl.exe"
& $cl /nologo /O2 /c -march=znver5 -mprefer-vector-width=256 -DSUFFIX=_w256 /FAs /Fak256.asm /Fok256.obj kernels.c
& $cl /nologo /O2 /c -march=znver5 -mprefer-vector-width=512 -DSUFFIX=_w512 /FAs /Fak512.asm /Fok512.obj kernels.c
& $cl /nologo /O2 /c -march=znver5 /Fosimdbench.obj simdbench.c
& $cl /nologo -fuse-ld=lld simdbench.obj k256.obj k512.obj /Fesimdbench.exe
python model.py; python run.py 5 1.0; python analyze.py
```

## Limits

- These are microbenchmarks of four kernels, not the browser.
- Each run used a single core, with the rest of the system idle but not isolated.
- RAPL core energy covers the core only, not memory or fabric.
- FMA latency and port assignments in the model are assumptions; where the model missed, it is shown next to the measurement.
