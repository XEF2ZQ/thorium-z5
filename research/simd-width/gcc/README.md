# GCC 16 masked epilogues vs Clang on Zen 5 / Zen 5c (Strix Point)

**Question:** GCC 16 ships masked (AVX-512 lane-mask) epilogues, the fix for 512-bit's short-loop losses that Chromium's clang lacks. Would building with it keep the 512-bit long-loop gains, remove the short-loop losses, and match Clang's efficiency (IPC, instruction counts, SIMD vs scalar work)?

**Answer (measured):**
- **Short loops: yes, and more.**
  - With predictable lengths, GCC 16's masked 512-bit code is **×1.43** (saxpy) and **×1.22** (integer sum) the speed of the shipping Clang 256 build.
  - When the length changes unpredictably from call to call it is **×1.9 to ×2.9**, because one masked iteration replaces Clang's chain of tail branches.
- **Long loops: no.**
  - GCC keeps the 512-bit gain only for saxpy in L1 (**×1.18**, equal to Clang 512; from L2 ×0.95, Clang 512 ×0.98).
  - It loses **6–32 %** to the shipping build on the other three loops, and up to **51 %** to Clang 512. Its main loops handle one vector per iteration with a single accumulator, and it widens bytes through cross-lane shuffles.
- **Two costs remain:**
  - Byte loops with predictable lengths are slower (**×0.72**, **×0.80**).
  - Loops that read data the previous call just wrote are slower (**×0.78**, **×0.59**), because a masked load gets no store-to-load forwarding.
- **At `-O2` (Chromium's level) GCC 16 uses no masking at all.**
- **Not usable for Thorium anyway:** Chromium on Windows builds only with clang-cl, and Thorium's PGO profile is in LLVM's format.
- **What would get both:** Clang's interleaved main loops plus one masked tail. The recommendation stays **256-bit Clang**.

Front-page summary and charts 21–22: [README → GCC 16's masked epilogues, measured](../../../README.md#-gcc-16s-masked-epilogues-measured).

## Builds

The same [`../kernels.c`](../kernels.c) (float FMA stream, integer reduction, byte count, u8 alpha blend), compiled 14 ways with `-march=znver5`. Each build gets its own symbol suffix, and all are linked into one driver.

| Arm | Compiler | Options | Notes |
|---|---|---|---|
| `c256` | Chromium's clang 24 (`c3223914`) | `/O2 -mprefer-vector-width=256` | **Thorium Z5 as shipped** (= 1.00). Instructions identical to `../k256.asm` |
| `c512` | Chromium's clang 24 | `/O2 -mprefer-vector-width=512` | Identical to `../k512.asm` |
| `h2_256`, `h2_512` | **GCC 16.2.0** (winlibs r3, UCRT) | `-O2`, width 256 / 512 | Chromium's optimization level: no masking |
| `h3_256`, `h3_512` | **GCC 16.2.0** | `-O3`, width 256 / 512 | **Masked epilogues on: GCC 16's znver5 default.** `-O3` with no width flag = `h3_512` |
| `h3_256u`, `h3_512u` | **GCC 16.2.0** | `-O3 … -mtune-ctrl=^avx512_masked_epilogues` | Masking switched off |
| `g2_*`, `g3_*`, `g3_*m` | GCC 15.2.0 (MSYS2) | `-O2`, `-O3`, `-O3 --param vect-partial-vector-usage=1` | GCC 15 has no masking tuning; the parameter drives the same mechanism |

**What GCC 16 generates** (listings in [`build/`](build)):
- `--param vect-partial-vector-usage=1` gives byte-identical code to GCC 16's default at `-O3`.
- `-O2 -fvect-cost-model=dynamic` gives the same code as `-O3` for these loops.
- At `-O2` the parameter changes nothing: the `very-cheap` vectorizer model uses no masked or vector epilogues.
- **GCC 16's main loops are instruction-for-instruction identical to GCC 15.2's.** The differences are loop alignment (32–64 bytes) and the code around the loops. Every GCC 15 masked figure below is within 1–2 % of GCC 16's.

```asm
k_saxpy_h3_512:                          ; GCC 16.2 -O3 -march=znver5 -mprefer-vector-width=512
.L4:                                     ; main loop: ONE zmm (16 floats) per iteration; Clang: four
  vmovups      zmm0, [rdx+rax]
  vfmadd213ps  zmm0, zmm2, [rcx+rax]
  vmovups      [rcx+rax], zmm0
  add rax, 64 ; cmp rax, r8 ; jne .L4
.L3:                                     ; the whole remainder (1-15 floats) in one pass
  sub r9, rax ; mov r8d, 16 ; cmp r9, r8 ; cmova r9, r8   ; remaining = min(n - i, 16)
  vpbroadcastb xmm0, r9d                 ; mask k1 = lanes 0..15 with lane < remaining
  vpcmpub      k1, xmm0, [.LC0], 6       ;   (.LC0 = bytes 0, 1, ..., 15; predicate 6 = greater-than)
  vmovups      zmm1{k1}{z}, [rcx+rax*4]  ; masked loads: lanes past the end are not read
  vmovups      zmm0{k1}{z}, [rdx+rax*4]
  vfmadd132ps  zmm0{k1}{z}, zmm1, zmm2
  vmovups      [rcx+rax*4]{k1}, zmm0     ; masked store: lanes past the end are not written
```

Loop iterations per call: ⌊n/16⌋ + [n mod 16 ≠ 0], at most 9 for n ≤ 128. Clang 512 runs up to 15 (see [`../epilogue.py`](../epilogue.py)).

## Method

| Step | File |
|---|---|
| 1. Build all 14 arms, link them into one driver, keep the listings | [`build.py`](build.py) → `build/*.s`, `build/*.asm`, `build/compilers.txt` |
| 2. **Correctness:** every arm's output equals `c256` for n = 0–300 and 12 long lengths, all four loops: **17,528 checks, 0 mismatches** | `gccbench check` |
| 3. **Exact instruction counts:** every instruction of every call is single-stepped (trap flag + vectored exception handler) for n = 1–256 and the long lengths. Each executed instruction is classified from the disassembly: scalar, branch, xmm, ymm, zmm or mask register. The harness costs 7–12 instructions per call, the same for every arm | `gccbench trace` → [`trace.jsonl.gz`](trace.jsonl.gz) |
| 4. **Timing and energy:** long loops (L1 16 KB, L2 512 KB footprint), 0.4 s per run. Short loops n = 1–256, 50,000 calls each, with rotating buffers (16 L1 slots) and with a fixed buffer (each call reads what the previous one wrote). Arm order rotated, 5 repetitions. Core clock from a dependent-add chain. Per-core RAPL energy from Windows Energy Meter. One Zen 5 core (logical CPU 2) and one Zen 5c core (CPU 12), on AC power | `gccbench time`, [`run.py`](run.py) → [`time.jsonl.gz`](time.jsonl.gz) |
| 5. **Unpredictable lengths:** a new random length 1–128 on every call from xorshift64. The sequence never repeats within a run, and every arm gets the same one. 200,000 calls, 9 repetitions | `extra random` ([`extra.c`](extra.c)) → [`random.jsonl`](random.jsonl) |
| 6. **Memory-layout sensitivity:** long saxpy with the x array placed at 32 distances from y (all ≡ 2112 mod 4096) | `extra layout` → [`layout.jsonl`](layout.jsonl) |
| 7. Medians, geomeans, IPC, mix | [`analyze.py`](analyze.py) → [`summary.json`](summary.json), [`report.txt`](report.txt), and `short_curve.json` (every length n = 1–256, regenerated, not committed) |
| 8. Charts 21–22 | [`charts.py`](charts.py) → `docs/charts/21-gcc-long.svg`, `22-gcc-short.svg` |

- **IPC** = (kernel + harness instructions) / cycles, where cycles = time × measured clock.
- Instruction counts are exact; cycles are derived. The ETW hardware counters used for the browser A/B need an elevated shell, which this run did not have.
- On Strix Point a zmm instruction is one instruction but two passes through a 256-bit unit, so **elements per cycle**, not IPC, is the throughput measure.

## Results (Zen 5; Zen 5c agrees within about 3 %, see `summary.json`)

### Long loops

| Loop | Build | Speed L1 / L2 vs c256 | Core energy per element | Elements per cycle | IPC | Instructions per element | Elements per main-loop iteration |
|---|---|---|---|---|---|---|---|
| saxpy¹ | Clang 256 | 1.00 / 1.00 | 1.00 | 6.7 | 3.23 | 0.476 | 32 (4 ymm) |
| | Clang 512 | ×1.18 / ×0.98 | ×0.82 | 8.0 | 1.95 | 0.242 | 64 (4 zmm) |
| | **GCC 16 512 masked** | **×1.18 / ×0.95** | ×0.93 | 7.9 | 3.07 | 0.384 | 16 (1 zmm) |
| | GCC 16 256 masked | ×0.80 / ×1.00 | ×1.13 | 5.4 | 4.10 | 0.759 | 8 (1 ymm) |
| integer sum | Clang 256 | 1.00 / 1.00 | 1.00 | 9.6 | 5.78 | 0.601 | 32 |
| | Clang 512 | ×1.01 / ×1.02 | ×0.82 | 9.7 | 2.97 | 0.304 | 64 |
| | **GCC 16 512 masked** | **×0.81 / ×0.77** | ×0.96 | 7.8 | 3.46 | 0.445 | 16 |
| | GCC 16 256 masked | ×0.46 / ×0.41 | ×1.63 | 4.4 | 3.88 | 0.881 | 8 |
| byte count | Clang 256 | 1.00 / 1.00 | 1.00 | 9.0 | 5.38 | 0.596 | 32 |
| | Clang 512 | ×1.38 / ×1.38 | ×0.66 | 12.5 | 2.95 | 0.236 | 64 |
| | **GCC 16 512 masked** | **×0.68 / ×0.68** | ×1.01 | 6.2 | 1.75 | 0.283 | 64 |
| | GCC 16 256 masked | ×0.64 / ×0.63 | ×1.19 | 5.8 | 3.25 | 0.564 | 32 |
| byte blend | Clang 256 | 1.00 / 1.00 | 1.00 | 6.9 | 4.34 | 0.628 | 32 |
| | Clang 512 | ×1.03 / ×1.02 | ×0.84 | 7.1 | 1.97 | 0.276 | 128 |
| | **GCC 16 512 masked** | **×0.94 / ×0.93** | ×0.85 | 6.5 | 2.36 | 0.362 | 64 |
| | GCC 16 256 masked | ×0.91 / ×0.91 | ×1.00 | 6.3 | 4.54 | 0.722 | 32 |

¹ saxpy L1: speed, elements per cycle and IPC are medians over 32 memory layouts (see "Measurement traps"). Energy and L2 come from the single-layout run.

- **Masking makes no difference in long loops.** GCC 16 with masking off (`h3_512u`) runs at the same speed (×1.17, ×0.81, ×0.68, ×0.94).
- **GCC 16 at `-O2`** has the same main loops, so its long-loop numbers are the same.
- **Higher IPC is not more work.** GCC 256 reaches IPC 4.1 on saxpy against Clang's 3.2 and is still 20 % slower, because it needs 0.76 instructions per element instead of 0.48.

### Short loops (n = 1–128)

| Loop | Lengths | Clang 512 | **GCC 16 512 masked** | GCC 16 256 masked | GCC 16 512, masking off | GCC 16 256 `-O2` |
|---|---|---|---|---|---|---|
| saxpy | predictable | ×1.07 | **×1.43** (slower at 1 % of n) | ×1.24 | ×1.22 | ×1.04 |
| | random | ×1.03 | **×2.03** | ×1.74 | ×0.97 | ×1.20 |
| integer sum | predictable | ×0.98 | **×1.22** (10 %) | ×1.19 | ×1.04 | ×1.01 |
| | random | ×0.99 | **×1.90** | ×1.60 | ×0.93 | ×1.09 |
| byte count | predictable | ×1.04 | **×0.72** (95 %) | ×0.90 | ×0.79 | ×0.70 |
| | random | ×1.05 | **×2.82** | ×2.20 | ×0.86 | ×1.03 |
| byte blend | predictable | ×0.71 | **×0.80** (80 %) | ×0.98 | ×0.78 | ×0.50 |
| | random | ×1.09 | **×2.93** | ×2.09 | ×0.86 | ×0.92 |
| saxpy, reads data just written | predictable | ×1.02 | **×0.78** (80 %) | ×0.86 | ×1.02 | ×1.01 |
| | random | ×1.03 | **×2.03** | ×1.74 | ×0.97 | ×1.21 |
| blend, reads data just written | predictable | ×0.96 | **×0.59** (100 %) | ×0.75 | ×0.85 | ×0.72 |
| | random | ×1.09 | **×2.08** | ×2.09 | ×0.86 | ×0.92 |

- **Predictable** = one length per block of 50,000 calls; geomean over n = 1–128. **Random** = median of 9 repetitions.
- "Slower at" = share of lengths more than 2 % slower than Clang 256.

**Instructions and cycles per call** (mean over n = 1–128; Zen 5):

| Loop | Clang 256: instructions / branches / IPC | **GCC 16 512 masked: instructions / branches / IPC** | Cycles per call, predictable → random: Clang 256 | **GCC 16 512 masked** |
|---|---|---|---|---|
| saxpy | 74 / 13.1 / 4.85 | **49 / 7.6 / 5.00** | 17.8 → 81 | **12.8 → 40** |
| integer sum | 101 / 13.1 / 6.91 | **63 / 7.6 / 5.70** | 15.9 → 79 | **13.2 → 41** |
| byte count | 101 / 13.0 / 6.16 | **64 / 4.5 / 3.10** (+3 mask-register ops) | 18.2 → 81 | **24.9 → 29** |
| byte blend | 111 / 13.0 / 7.36 | **62 / 4.5 / 3.67** | 16.6 → 84 | **20.5 → 29** |

## Why

1. **No interleaving in GCC's main loops.** Clang interleaves 4 vectors per iteration, with 4 independent accumulators for reductions. GCC processes one vector per iteration with one accumulator. So GCC pays the counter, compare and branch per vector, and its reduction is one dependency chain. The integer sum runs at about 2 cycles per iteration at either width: 4.4 elements per cycle at 256-bit and 7.8 at 512-bit, against Clang's 9.6.
2. **Byte widening through cross-lane shuffles.**
   - For `k += (p[i] == c)`, GCC compares 64 bytes into a mask, materializes ones with `vpabsb`, then widens bytes → words → dwords with **6 `vpmovzx` and 3 `vextracti64x4`**. Those move data between the two 256-bit halves. That is 18 instructions per 64 bytes.
   - Clang loads 8 bytes per compare (`vmovq`), compares into mask registers, expands each mask with `vpmovm2d`, and subtracts into 4 accumulators. Nothing crosses halves.
   - Instructions per element are close (0.283 vs 0.236 for Clang 512), but GCC's loop runs at IPC 1.75 against 2.95. The shuffles are the likely bottleneck; this was not confirmed with hardware counters.
3. **Masked tails remove branches, which matters most when lengths change.**
   - Clang 256's tail is a chain: main loop, xmm epilogue (up to 7 iterations), scalar loop (up to 3). Every exit is a branch that mispredicts when n changes.
   - Unpredictable lengths add **63 – 67 cycles per call** to Clang 256 (saxpy 17.8 → 81), but only **27 – 28** to GCC's masked 512 code in the float and integer loops (saxpy 12.8 → 40), which still mispredict their main-loop exit, and **4 – 9** in the byte loops (count 24.9 → 29).
4. **The masked tail has a fixed cost:** clamp the count, build the mask (`vpbroadcastb` + `vpcmpub`), and for bytes widen it. With predictable lengths that costs more than Clang's well-predicted branches on byte loops (×0.72, ×0.80).
5. **Masked loads get no store-to-load forwarding.** When a call reads what the previous call just stored, the masked load waits for the store to reach L1: ×0.78 and ×0.59 with predictable lengths. The hand-written ceiling in [`../var/`](../var) showed the same (×0.78). With unpredictable lengths the branch savings dominate (×2.03, ×2.08).

## Measurement traps (for anyone reproducing)

- **The branch predictor learns a replayed "random" sequence.**
  - The first version took lengths from a 4,096-entry table replayed 50 times (`gccbench random`, now marked superseded).
  - Zen 5's predictor memorizes such a sequence. Whichever arm ran first in a block learned it and looked up to **3× faster**; arms that followed found the predictor tables occupied.
  - [`diag.c`](diag.c) isolates it: run alone, Clang 256 holds 3.3 ns per call.
  - `extra random` generates lengths on the fly with xorshift64 and never repeats them within a run. Those numbers are stable across repetitions and run order.
- **Memory layout moves long saxpy by up to 2.3×.**
  - With identical code, a 2,048-element saxpy call takes **59–137 ns** (Clang 256, Zen 5) depending only on the distance between its y and x arrays. All 32 distances are ≡ 2112 mod 4096, so this is not 4K aliasing; it is consistent with AMD's L1 way-predictor (µtag) aliasing.
  - Address randomization changes the distance from process to process, which is why the two full runs disagreed on saxpy (Clang 512 ×1.17 vs ×1.04).
  - Only 1–2 of the 32 layouts are slow for Clang 256 and none for the 512-bit builds; the medians are reported.
  - The published microbenchmark (charts 9–11: saxpy ×1.173, 59.0 ns per 2,048 elements) sits at the median layout and is unaffected.

## Limits

- **Four loops, not the browser.** Chromium on Windows cannot be built with GCC, so there is no browser-level GCC measurement.
- **Cycles are derived** (time × measured clock). Instruction counts are exact. Branch mispredictions are inferred from the predictable-vs-random difference, not counted.
- **Uniformly random lengths are a worst case** for branchy tails, and constant lengths a best case. Browser call sites lie in between.
- **GCC from winlibs** (16.2.0 r3, SHA-256 and SHA-512 verified) and MSYS2 (15.2.0); not distributed here. The listings in `build/` are compiler output for this repository's own `kernels.c`.
- **Layouts:** the L2 and energy figures come from one memory layout per core. The layout sweep covered L1 saxpy only.

## Reproduce

```powershell
python build.py [clang-cl] [gcc-15] [gcc-16]      # 14 arms -> build/gccbench.exe, listings
build\gccbench.exe check                           # 17,528 output comparisons
build\gccbench.exe trace > trace.jsonl             # exact instruction histograms
python run.py 5 0.4                                # timing + RAPL energy, Zen 5 and Zen 5c (~10 min)
build\extra.exe random 2 9 > random.jsonl ; build\extra.exe random 12 9 >> random.jsonl
build\extra.exe layout 2 > layout.jsonl ; build\extra.exe layout 12 >> layout.jsonl
python analyze.py > report.txt                     # summary.json + report (needs llvm-objdump)
python charts.py                                   # docs/charts/21-22
```

The repository keeps the two large raw files gzipped (`trace.jsonl.gz`, `time.jsonl.gz`). `analyze.py` and `charts.py` read the plain file if it exists, otherwise the `.gz`.

`build.py` links the same 14 objects into all three drivers: `gccbench.exe`, `extra.exe` (unrepeated random lengths, memory layouts) and `diag.exe` (run-order diagnostic).

[`superseded/`](superseded) keeps the first run: 8 arms, GCC 15 only. Its long-loop and predictable-length results agree with the final run; its table-based random-length data is invalid, as explained above.
