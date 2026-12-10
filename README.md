<div align="center">

<img src="docs/charts/0-hero.svg" alt="Thorium Z5: Chromium 159 rebuilt for AMD Zen 5 with ThinLTO and custom-trained PGO" width="100%">

<br>

![Chromium](https://img.shields.io/badge/Chromium-159.0.8154.74-4285F4?logo=googlechrome&logoColor=white)
![Target](https://img.shields.io/badge/--march-znver5-ED1C24?logo=amd&logoColor=white)
![LTO](https://img.shields.io/badge/ThinLTO-lld%20O2%20·%20CGO3-6E40C9)
![PGO](https://img.shields.io/badge/PGO-custom--trained%20·%20124%20min-C0504D)
![Clang](https://img.shields.io/badge/Clang-Chromium%20bundled%20LLVM-262D3A?logo=llvm)
![Benchmark](https://img.shields.io/badge/benchmark-5%20rounds%20×%203%20builds%20·%2015%2F15%20valid-1E7B34)
![Platform](https://img.shields.io/badge/Windows%2011-x64-0078D4?logo=windows)
[![License](https://img.shields.io/badge/license-PolyForm%20Noncommercial%20·%20CC%20BY--NC%204.0-555555)](COPYRIGHT.md)

**A from-source Thorium browser build tuned for one CPU, with its own PGO profile,<br>and a pre-registered hardware-counter benchmark that says exactly what that bought.**

</div>

---

## ⚡ In 30 seconds

| Question | Answer |
|---|---|
| **What** | Thorium (Chromium **159.0.8154.74**) compiled for **AMD Zen 5** (`-march=znver5`), **ThinLTO**, and a **PGO profile trained on my own workload** instead of Google's |
| **Did custom PGO help?** | **Yes, but only a little.** **2.2 % fewer instructions** and **1.6 % fewer cycles** per held-out rendering task, better in **5 of 5** rounds, but below the **2 %** threshold set in advance, so the pre-registered verdict is **"within noise"** |
| **Biggest wins** | **structuredClone +20 %** · **WebP decode +14 %** · **Canvas blur +4.6 %** · **CPU time −2 to 3 %** per task |
| **Measured losses** | **gzip −4.9 %** · **branch mispredicts +3 %** on native probes |
| **256- or 512-bit vectors?** | **Keep 256-bit.** In isolated long loops 512-bit is up to **38 % faster** and uses up to **34 % less core energy**, but it doubles every loop-edge threshold. In the whole browser (5-round A/B, same PGO profile) it was **3.8 % slower at text decoding** and **within noise everywhere else**. In a **17-program SPEC CPU 2017-style suite** the geomean is **×1.000** (speed) and **×0.999** (rate). **Battery life: no measurable change** |
| **GCC 16's masked epilogues?** | **They fix short loops but slow down long ones.** In 4 loops, 14 builds: GCC 16's default 512-bit code with masked tails is **×1.9 – 2.9** faster on short loops of unpredictable length (×1.2 – 1.4 on float and integer loops of repeated length, ×0.7 – 0.8 on byte loops), but its one-vector main loops are **6 – 32 % slower** in 3 of 4 long loops. Chromium for Windows cannot be built with GCC anyway. [Details](#-gcc-16s-masked-epilogues-measured) |
| **vs the official Thorium 138** | **+30 % rendering throughput** · **+7.5 % Speedometer** · **P95 input latency 674 vs 898 ms**, but **slower startup** (≈ 500 ms vs 300–380 ms) |
| **Honesty clause** | The Thorium 138 comparison mixes **21 Chromium versions** and a different compiler, ISA target and profile: it shows **what you gain by switching**, never **what PGO did** |

---

## 🥊 The three contestants

| Colour in charts | Build | Source | ISA | LTO | PGO profile |
|:---:|---|---|---|---|---|
| 🟥 | **Thorium Z5 · custom PGO** *(this project)* | Chromium 159.0.8154.74 | `znver5` | ThinLTO | **custom-trained**, 489.6 MB, `sha256 ae49c3b8…` |
| 🟦 | **Thorium Z5 · Google PGO** *(control)* | same commit | `znver5` | ThinLTO | Google's profile for 159.0.8154.74 |
| ⬛ | **Official Thorium 138** *(installed release)* | Chromium 138.0.7204.303 | AVX2 | ThinLTO | Google's profile for 138 |

> **🟥 vs 🟦 is the experiment:** same source, compiler, flags and ISA, and **only the profile differs**. **🟥 vs ⬛ is context:** an upgrade delta with many causes.

---

## 🏁 Results

<p align="center"><img src="docs/charts/1-browser-experience.svg" width="100%" alt="Browser experience: rendering throughput, Speedometer, input latency, startup, CPU time"></p>
<p align="center"><img src="docs/charts/2-cpu-work.svg" width="100%" alt="Instructions, cycles and CPU time per task"></p>
<p align="center"><img src="docs/charts/4-native-probes.svg" width="100%" alt="Native scalar and SIMD code paths, plus negative controls"></p>

<details>
<summary><b>More charts:</b> front end and branch prediction · energy and idle · vector instruction mix in <code>chrome.dll</code></summary>
<br>
<p align="center"><img src="docs/charts/3-microarchitecture.svg" width="100%" alt="I-cache misses, branch mispredicts, IPC"></p>
<p align="center"><img src="docs/charts/5-energy-idle.svg" width="100%" alt="Energy per task, power, idle"></p>
<p align="center"><img src="docs/charts/6-simd-census.svg" width="100%" alt="Static vector instruction census of chrome.dll"></p>
</details>

**How to read the charts:**
- The bars are an index where the **Google-PGO build = 1.00** and a **longer bar is better** (time, energy and miss metrics are inverted).
- Each value is the median of **5 rotated rounds**.
- **▲ / ▼ measured** means the paired 95 % CI excludes zero *and* the effect beats the metric's pre-registered minimum; **≈** means it did not.
- **Negative controls stay flat:** JIT-only JavaScript and Wasm, and runtime-dispatched SHA-256 assembly, show **−0.45 %, 0.00 % and −0.29 %**. So the gains above are not clock or thermal drift.

**Full table with all 43 metrics, CIs and per-round data:** [`benchmark/RESULTS.md`](benchmark/RESULTS.md)

### What changed, and what didn't

| 🟢 **Custom PGO, measured better** | 🔴 **Custom PGO, measured worse** | ⚪ **Within noise** |
|---|---|---|
| Instructions / task: **−2.2 %** rendering, **−4.3 %** probes, **−1.4 %** Speedometer | **gzip** (zlib) **−4.9 %** | **Speedometer 3.1** (+0.5 %) |
| Cycles / Speedometer task **−2.7 %** | Branch MPKI on probes **+3.0 %** | **Startup**, scroll frame time, **INP** |
| CPU time / task **−2.3 %** rendering, **−3.4 %** Speedometer, **−2.6 %** video | | **Energy**, idle power, I-cache MPKI |
| **structuredClone +20 %**, **WebP +14 %**, **Canvas blur +4.6 %** | | Dropped video frames (**0** everywhere) |

**Interpretation (hypothesis, not measured):**
- **IPC is unchanged (−0.6 %).** The saving comes from executing **less code**, not from executing it faster. That fits profile-guided inlining and devirtualisation on paths my workload exercises.
- **Instruction-cache misses hardly moved.** Code layout contributed little.

---

## 🔧 Build configuration

| Layer | Setting |
|---|---|
| **CPU target** | `-march=znver5 -mprefer-vector-width=256` through a new **`znver5` profile** in Thorium's GN SIMD policy (AVX-512 F/CD/VL/BW/DQ). The 12 runtime-dispatched targets keep their own `/arch`. **256 vs 512: [measured below](#-256-bit-or-512-bit-vectors)** |
| **Optimisation** | Upstream levels: `/O2` + `/clang:-O2` by default; `-O3` only where Chromium opts in (`optimize_speed`: V8, zlib, Opus, PartitionAlloc …). **No global `-O3`.** |
| **ThinLTO** | `use_thin_lto`, `thin_lto_enable_optimizations`, `/opt:lldlto=2`, `-opt:lldltocgo=3`, plus Thorium's link flags (`import-hot-multiplier=15`, `enable-gvn-hoist/sink`, `machine-sink-split`, `phi-node-folding-threshold=4`, `x86-cmov-converter` …), kept as shipped |
| **Removed** | **Intel Jcc-erratum padding** (`-x86-align-branch-boundary=32`, `-x86-align-branch=jcc+jmp+indirect`). Zen 5 is not affected, and the padding only inflates hot code. → [patch](build/patches/chromium-znver5-no-jcc-padding.patch) |
| **PGO** | `chrome_pgo_phase = 2`, `pgo_data_path = z5.profdata` (custom). Profile match verified on 8 sample objects: **0 out-of-date, 0 unprofiled** warnings |
| **Kept on** | **CFG**, **CET**, **sandbox**, **site isolation**, HW video decode, GPU compositing, background throttling, EcoQoS. **No BOLT/Propeller, no `-mllvm` threshold tuning of my own.** |
| **Toolchain** | Chromium-bundled clang/lld/llvm-profdata `llvmorg-24-init-17044-gc3223914-1`; Thorium `6ccaf073` (gz83/thorium) |
| **Audit** | **42/42** sampled compile commands carry `znver5`, width 256, profile-use and LTO; `-O3` exactly on `optimize_speed` targets ([audit](build/z5_final-commands-audit.json)) |
| **Validation** | `check_simd.py` **PASS** on Zen 5 · headless smoke tests in the build dir and the package · packaged `chrome.dll` byte-identical to the build output |

<details>
<summary><b>Full <code>args.gn</code></b> (final and instrumented)</summary>

[`build/args/z5_final.args.gn`](build/args/z5_final.args.gn) · [`build/args/z5_instr.args.gn`](build/args/z5_instr.args.gn): the instrumented build differs only in `chrome_pgo_phase = 1` and `use_thin_lto = false`, matching Chromium's own default for phase 1.

```gn
thorium_x86_profile = "znver5"         is_official_build = true
use_thin_lto = true                    thin_lto_enable_optimizations = true
chrome_pgo_phase = 2                   pgo_data_path = "C:/z5-artifacts/z5.profdata"
win_enable_cfg_guards = true           use_text_section_splitting = true
symbol_level = 0                       v8_enable_wasm_simd256_revec = true
```
</details>

**Build times on the laptop itself:** instrumented build **2 h 46 m** · final ThinLTO+PGO build **3 h 49 m** at `-j14`.

---

## 🧮 256-bit or 512-bit vectors?

> **This build auto-vectorizes at 256 bits.** The `znver5` profile passes `-mprefer-vector-width=256`. **LLVM's own `znver5` default is 512**: without the flag, clang 24 emits exactly the 512-bit code.
> **Strix Point has a 256-bit vector datapath.** It supports the full AVX-512 ISA, but each 512-bit instruction is **one macro-op that passes twice through a 256-bit pipe** ("double pumping"). Peak throughput is identical at either width: **2 FMA pipes × 8 lanes × 2 = 32 FP32 FLOP/cycle**.

**The math:**
- A loop's cost per element is **T = max(dispatch, vector pipes, loads, stores)**.
- Double pumping leaves the pipe, load and store terms unchanged but **halves instructions per element**.
- **Prediction:** 512-bit wins on speed only where a loop is front-end bound, and saves energy wherever the same work takes fewer instructions. It loses on short trip counts, because the main loop needs **≥ 64** elements instead of **≥ 32**.
- The model was **committed before measuring** ([`model.py`](research/simd-width/model.py), commit `cb64ba2`). The measurement then ran the same source compiled both ways, with clang 24, alternating A/B on one **Zen 5** and one **Zen 5c** core, and read **per-core RAPL energy**.

<p align="center"><img src="docs/charts/9-vector-width-speed.svg" width="100%" alt="512-bit vs 256-bit speed per kernel and cache level"></p>

| | 🔮 **Predicted** | 📏 **Measured** (Zen 5 / Zen 5c) |
|---|---|---|
| **Long loops, speed** | ×1.00 – 1.12 | **×0.995 – 1.38**, never more than **0.5 % slower** |
| **Core energy per element** | −9 to −20 % | **0 to −34 %**, at the same clock (**5.12 / 3.28 GHz** at both widths) |
| **AVX-512 clock penalty** | none on AMD | **none** |
| **L2 / DRAM-bound loops** | ×1.00 | ×1.00 – 1.02; **byte count ×1.22 – 1.35**, because it stays compute-bound even when streaming from DRAM |
| **Short loops (n ≤ 128)** | sawtooth 0.67 – 1.38 | **0.67 – 1.40**; 512-bit is **more than 2 % slower at 37 %** of lengths (worst **−33 %**) and faster at 52 %, with rotating L1 buffers ([`var/`](research/simd-width/var)). Chart 11 shows the first sweep (fixed buffer): 0.79 – 1.31, slower at 29 % |
| **Code size** | larger EVEX encodings | **+10 %** for these kernels |

<details>
<summary><b>Energy and short-loop charts</b>, and where the model was wrong</summary>
<br>
<p align="center"><img src="docs/charts/10-vector-width-energy.svg" width="100%" alt="512-bit vs 256-bit core energy per element"></p>
<p align="center"><img src="docs/charts/11-vector-width-short-loops.svg" width="100%" alt="512-bit vs 256-bit speed by trip count"></p>

**Where the model was wrong:**
- **saxpy in L1:** predicted ×1.00, measured **×1.17**. The 256-bit loop ran slower than its store bound.
- **Byte count:** predicted ×1.12, measured **×1.38**.
- **Integer reduction:** predicted ×1.12, measured **×1.01**.
- **Energy:** the model assumed the front end (fetch, decode, rename, retire) takes 19 % of core power. The measured savings imply about **40 %**.

**Where it was right:**
- no clock penalty
- parity for memory-bound loops in 3 of 4 kernels
- the shape of the short-loop sawtooth (correlation 0.62)

Method, raw data and reproduction steps: [`research/simd-width/`](research/simd-width).
</details>

**What this means for the browser:**
- Only **compiler-vectorized** loops follow this flag. The hand-written SIMD in Skia, libyuv, dav1d and BoringSSL does not.
- **Estimate (Amdahl's law):** if 1–5 % of browser cycles run in such loops, switching to 512-bit would give **+0.1 to +1.5 % speed** and **−0.3 to −1.5 % core energy**. That is below this benchmark's 1–2 % detection floor.
- **Microbenchmark verdict:** 512-bit looked like the better default on this chip, with a small gain. The 256-bit cap is an Intel-era precaution against AVX-512 clock penalties, which AMD does not have. So the browser was rebuilt at 512-bit and benchmarked (below). First, why short loops behave so differently.

### 🔬 The epilogue: why the trip count decides

A vectorized loop is really **three loops**. LLVM's loop vectorizer emits a **main vector loop** (vector width × interleave elements per iteration), then a **vectorized epilogue** at a narrower width for what is left, then a **scalar remainder**. A short call never reaches the main loop. It runs entirely in the epilogue and the scalar loop, and **those are where 512-bit is weaker**.

This is the actual code clang 24 emits for `saxpy` (`y[i] += a·x[i]`, float) at `-march=znver5` ([`k512.asm`](research/simd-width/k512.asm), [`k256.asm`](research/simd-width/k256.asm)), annotated with LLVM's block names:

```asm
k_saxpy_w512:                         ; n in r9                       │ 256-bit build (k_saxpy_w256)
  cmp   r9, 8      ; iter.check       ; n < 8  → scalar loop only     │ cmp r9, 4
  cmp   r9, 64     ; main.loop.check  ; n < 64 → skip the main loop   │ cmp r9, 32
.LBB0_7:           ; vector.body      ; 4 × zmm = 64 floats / iter    │ 4 × ymm = 32 floats / iter
  vmovups      zmm1, [rdx+4*r8]       ;   ×4 loads of x               │
  vfmadd213ps  zmm1, zmm0, [rcx+4*r8] ;   ×4 FMA with y from memory   │
  vmovups      [rcx+4*r8], zmm1       ;   ×4 stores of y              │
  test  r9b, 56    ; vec.epilog.check ; (n mod 64) ≥ 8 ?              │ test r9b, 28  → (n mod 32) ≥ 4 ?
.LBB0_11:          ; epilogue body    ; 1 × ymm = 8 floats / iter     │ 1 × xmm = 4 floats / iter
.LBB0_3:           ; scalar loop      ; 1 float / iter (up to 7)      │ 1 float / iter (up to 3)
```

<p align="center"><img src="docs/charts/18-epilogue-anatomy.svg" width="100%" alt="Loop anatomy: main loop, vector epilogue and scalar remainder at 256 and 512 bits for n = 7, 24, 60, 100, 127"></p>

**The arithmetic.** Loop iterations executed per call, for n elements:

| Build | Iterations per call | Mean, n = 1–128 | Worst |
|---|---|---|---|
| 256-bit | ⌊n/32⌋ + ⌊(n mod 32)/4⌋ + (n mod 4) | **6.5** | 13 (n = 127) |
| 512-bit, LLVM today | ⌊n/64⌋ + ⌊(n mod 64)/8⌋ + (n mod 8) | **7.5** | 15 (n = 127) |
| 512-bit + masked epilogue | ⌊n/64⌋ + ⌊(n mod 64)/16⌋ + [n mod 16 ≠ 0] | **3.0** | 5 |

- **Doubling the width doubles every threshold:** the main loop needs **64** floats instead of 32, the epilogue **8** instead of 4, and the scalar loop can run **7** times instead of 3.
- 512-bit executes **more** loop iterations than 256-bit at **72 of 128** trip counts and fewer at 37. Example: n = 60 is 1 main + 7 xmm iterations at 256-bit, but 7 ymm + 4 scalar at 512-bit (8 vs 11 iterations; measured **×0.88**). n = 100: 4 vs 9 iterations (measured **×0.86**).
- Every loop entered also costs a trip-count check, a backward branch and, when n changes from call to call, a likely **exit mispredict**, which typically costs more than a whole main-loop iteration.
- **This first-order model predicts the measured sawtooth with r = 0.69** (chart below; model in [`epilogue.py`](research/simd-width/epilogue.py), loop bounds parsed from the listings).

<p align="center"><img src="docs/charts/19-epilogue-model.svg" width="100%" alt="Measured speed ratio vs trip count, and loop iterations per call at each width"></p>

**The fix exists, but not in this compiler:**
- **Masked epilogue:** AVX-512 can finish any remainder in **one** iteration with a lane mask (`k` register). The 512-bit remainder then takes at most 4 iterations (up to 3 zmm + 1 masked) instead of up to 14 (7 ymm + 7 scalar). Hand-written ([`var/masked.c`](research/simd-width/var/masked.c), bit-identical output), it lifts short loops from ×1.02 to **×1.31** (geomean, n = 1–128), slower at only 3 % of lengths.
- **The catch: store-to-load forwarding.** A masked load does not receive forwarded data from a store that is still in flight. When a loop reads what the previous call just wrote (common in browser code: copy then transform), the masked version waits for the store to reach L1. In that setting it is **×0.78**, slower at 83 % of lengths. A compiler must weigh this, and LLVM's cost model does not model it yet.
- **Status:** LLVM's tail-folded epilogue landed 2026-11-06 (PR #208764, forced widths only); a general version and reductions are open (PRs #241065, #241372). Chromium's clang (`c3223914`, 2026-10-29) predates all of them. GCC 16 masks epilogues by default for znver4/5 at `-O3` ([measured below](#-gcc-16s-masked-epilogues-measured)). Every compiler option available in this clang was measured: none removes the short-loop loss without losing the long-loop gain ([`var/`](research/simd-width/var)).

### 🧪 GCC 16's masked epilogues, measured

> **The question:** GCC 16 already does what Chromium's clang cannot. It finishes the remainder of a 512-bit loop in **one masked iteration**, and enables this **by default for `znver5` at `-O3`**. Does that keep 512-bit's long-loop gains, remove its short-loop losses, and match Clang's efficiency?

**Answer: it fixes the edges of the loop but makes the middle slower.**
- **Short loops: mostly fixed.** When the length changes on every call, GCC 16's masked 512-bit code is **×1.9 – 2.9** the speed of the shipping build on all four loops, because one masked pass replaces a chain of tail branches that mispredict. With repeated lengths it is **×1.43** (saxpy) and **×1.22** (integer sum), but **×0.72** and **×0.80** on the two byte loops.
- **Long loops: the gain survives only in saxpy, and only in L1** (**×1.18**, the same as Clang 512; ×0.95 from L2, where Clang 512 is ×0.98). The integer sum is **×0.81**, byte count **×0.68** and blend **×0.94**, where Clang 512 reaches ×1.01, ×1.38 and ×1.03. Switching masking off does not change these numbers: **the loss comes from GCC's main loops, not from the mask.**
- **Not an option for Thorium:** Chromium on Windows builds only with clang-cl, the PGO profile is in LLVM's format, and at Chromium's `-O2` GCC does no masking at all.

**How it was tested.**
- The same four loops ([`kernels.c`](research/simd-width/kernels.c)) were built **14 ways** and linked into one driver:
  - Chromium's clang 24 at 256 and 512 bits (the shipping build and the 512-bit rebuild);
  - **GCC 16.2.0** at `-O2` and `-O3`, 256 and 512 bits, masking on (its default) and off;
  - GCC 15.2 for comparison.
- **Outputs are identical in 17,528 checks.**
- **Every instruction of every call was counted exactly** by single-stepping, and classified as scalar, branch, xmm, ymm, zmm or mask register.
- Timing rotated the build order over 5 repetitions on one Zen 5 and one Zen 5c core (which agree within 3 %), with per-core RAPL energy.
- Details, listings and data: [`research/simd-width/gcc/`](research/simd-width/gcc).

```asm
k_saxpy_h3_512:                        ; GCC 16.2 -O3 -march=znver5, 512-bit (its default)
.L4:                                   ; main loop: ONE zmm = 16 floats / iter      │ Clang: 4 zmm = 64 floats
  vmovups      zmm0, [rdx+rax]
  vfmadd213ps  zmm0, zmm2, [rcx+rax]
  vmovups      [rcx+rax], zmm0
  add rax, 64 ; cmp rax, r8 ; jne .L4
.L3:                                   ; the whole remainder (1-15 floats) in one pass │ Clang: up to 7 ymm + 7 scalar
  vpbroadcastb xmm0, r9d               ;   r9 = min(n - i, 16)
  vpcmpub      k1, xmm0, [.LC0], 6     ;   k1 = lanes below r9 (.LC0 = 0, 1, ..., 15)
  vmovups      zmm1{k1}{z}, [rcx+rax*4]
  vmovups      zmm0{k1}{z}, [rdx+rax*4]
  vfmadd132ps  zmm0{k1}{z}, zmm1, zmm2
  vmovups      [rcx+rax*4]{k1}, zmm0   ;   masked store: lanes past n are not touched
```

<p align="center"><img src="docs/charts/21-gcc-long.svg" width="100%" alt="GCC 16 masked epilogues vs Clang, long loops: speed relative to the shipping Clang 256 build"></p>

**Efficiency in long loops** (L1, Zen 5): elements per cycle · IPC · instructions per element.

| Loop | Clang 256 (shipped) | Clang 512 | **GCC 16 512, masked** | GCC 16 256, masked |
|---|---|---|---|---|
| **saxpy** (float FMA) | 6.7 · 3.23 · 0.48 | **8.0** · 1.95 · 0.24 | **7.9** · 3.07 · 0.38 | 5.4 · 4.10 · 0.76 |
| **Integer sum** | 9.6 · 5.78 · 0.60 | **9.7** · 2.97 · 0.30 | 7.8 · 3.46 · 0.45 | 4.4 · 3.88 · 0.88 |
| **Byte count** | 9.0 · 5.38 · 0.60 | **12.5** · 2.95 · 0.24 | 6.2 · 1.75 · 0.28 | 5.8 · 3.25 · 0.56 |
| **Byte blend** | 6.9 · 4.34 · 0.63 | **7.1** · 1.97 · 0.28 | 6.5 · 2.36 · 0.36 | 6.3 · 4.54 · 0.72 |
| **Core energy per element** (4 loops, vs shipped) | 1.00 | **0.66 – 0.84** | 0.85 – 1.01 | 1.00 – 1.63 |

- **Higher IPC is not more work.** GCC's 256-bit saxpy has the highest IPC (4.10) and is still 20 % slower, because it needs 0.76 instructions per element instead of 0.48. On a double-pumped core a zmm instruction is one instruction but two passes through a 256-bit pipe, so **elements per cycle** is the measure that counts.
- **No interleaving, so less instruction-level parallelism.** Clang's main loop handles **4 vectors per iteration** with **4 independent accumulators**. GCC handles **1 vector** with **1 accumulator**: one dependency chain and one counter, compare and branch per vector. Its integer sum runs at about 2 cycles per vector at either width (1.8 at 256-bit, 2.05 at 512-bit).
- **Byte loops widen through cross-lane shuffles.** For `count += (p[i] == c)`, GCC compares 64 bytes at once, then widens them bytes → words → dwords with **6 `vpmovzx` and 3 `vextracti64x4`**, which move data between the two 256-bit halves (18 instructions per 64 bytes). Clang loads 8 bytes per compare, compares into mask registers and expands each mask with `vpmovm2d`, so nothing crosses halves. Instructions per element are close (0.28 vs Clang 512's 0.24), but GCC's loop runs at IPC 1.75 against Clang 512's 2.95, so the shuffles are the likely bottleneck (not confirmed with counters).

<p align="center"><img src="docs/charts/22-gcc-short.svg" width="100%" alt="GCC 16 masked epilogues vs Clang, short loops n = 1-128: predictable and random lengths, and reads of data just written"></p>

**Short loops, per call** (n = 1–128; Zen 5; exact counts by single-stepping):

| Loop | Clang 256: instructions · branches · IPC | **GCC 16 512 masked** | Cycles per call, Clang 256: repeated → random length | **GCC 16 512 masked** |
|---|---|---|---|---|
| **saxpy** | 74 · 13.1 · 4.85 | **49 · 7.6 · 5.00** | 17.8 → 81 | **12.8 → 40** |
| **Integer sum** | 101 · 13.1 · 6.91 | **63 · 7.6 · 5.70** | 15.9 → 79 | **13.2 → 41** |
| **Byte count** | 101 · 13.0 · 6.16 | **64 · 4.5 · 3.10** (+3 mask ops) | 18.2 → 81 | **24.9 → 29** |
| **Byte blend** | 111 · 13.0 · 7.36 | **62 · 4.5 · 3.67** | 16.6 → 84 | **20.5 → 29** |

- **Per call, the masked 512-bit code executes 34–44 % fewer instructions and 42–65 % fewer branches than the shipping build.** That is what pays off when lengths are unpredictable: a changing length adds **63 – 67 cycles per call** to the shipping build (mispredicted loop exits), but only **27 – 28** to GCC's masked code in the float and integer loops (it still mispredicts its main-loop exit) and **4 – 9** in the byte loops.
- **Two costs remain.**
  - With repeated lengths, the byte loops are slower (**×0.72**, **×0.80**): building and widening the mask costs more than branches that predict well.
  - When a call reads what the previous call just wrote, the masked load gets **no store-to-load forwarding** (**×0.78** saxpy, **×0.59** blend), the same effect as the hand-written ceiling above.
- **At `-O2`** (Chromium's level) GCC 16 emits no masked or vector epilogues. Its byte loops then fall to **×0.70** and **×0.50** with repeated lengths, because their tails are scalar.
- **GCC 15.2** with `--param vect-partial-vector-usage=1` generates the same main loops and gives the same results within 1–2 %.

**Verdict.**
- **Masked epilogues work.** On real compiler output they remove 512-bit's short-loop penalty in the float and integer loops, and with unpredictable lengths they cut the time per call by **half to two-thirds** in all four.
- **GCC 16 is not the better compiler for this chip.** Its one-vector main loops give back 6–32 % in three of four long loops, and it cannot build Chromium for Windows.
- **What is needed:** Clang's interleaved, mask-register main loops plus one masked tail, chosen by a cost model that knows about store forwarding. That is the open LLVM work. **Until Chromium's clang has it, keep 256-bit.**

### 📏 Browser A/B: 512-bit loses, keep 256-bit

- **Build:** identical to this one except for the vector width. The `-mprefer-vector-width=256` flag was dropped, and the same PGO profile was reused (no out-of-date warnings).
  - chrome.dll: **+0.36 %** size (`.text` +0.13 %).
  - 512-bit (zmm) instructions: **81,088 → 339,911**.
  - 256-bit (ymm) instructions: **685,060 → 418,615**.
- **Test:** the [benchmark](benchmark) harness, 5 rounds, rotated order, run on AC power with no internet traffic. All 10 arm-rounds and the counter calibration were valid.
- **Decision rule:** registered before any 512-bit data existed ([plan amendment 2](benchmark/configs/plan.json)):
  - **R1:** no metric measurably worse.
  - **R2:** I-cache misses no more than 2 % worse.
  - **R3:** energy not measurably worse.

<p align="center"><img src="docs/charts/12-w512-browser.svg" width="100%" alt="512-bit vs 256-bit: browser experience"></p>
<p align="center"><img src="docs/charts/14-w512-native.svg" width="100%" alt="512-bit vs 256-bit: native code paths"></p>

<details>
<summary><b>Work per task, front end, energy</b> (charts) and the full table</summary>
<br>
<p align="center"><img src="docs/charts/13-w512-work.svg" width="100%" alt="512-bit vs 256-bit: instructions, cycles, I-cache and branch misses"></p>
<p align="center"><img src="docs/charts/15-w512-energy.svg" width="100%" alt="512-bit vs 256-bit: energy and idle"></p>

| W (512-bit) vs B (256-bit), positive = 512-bit better | Δ (median of 5 paired rounds) | 95 % CI | Quality |
|---|---|---|---|
| **Text decoding** (`TextDecoder`, UTF-8) | **−3.8 %** | −9.6 to −3.0 | **measured: slower in all 5 rounds** |
| JSON parse + stringify | −2.3 % | −3.3 to +2.6 | within noise (slower in 4 of 5) |
| Page rendering throughput | +2.7 % | −0.5 to +2.9 | within noise (faster in 4 of 5) |
| Speedometer 3.1 | −0.1 % | −1.2 to +1.9 | within noise |
| Image decode (PNG, JPEG, WebP, AVIF), canvas blur, gzip | −0.4 to +1.3 % | | within noise |
| Cycles per task (rendering, probes, Speedometer) | −0.4 to +0.1 % | | within noise |
| Energy (rendering, Speedometer, video), idle power | −0.3 to +2.2 % | | within noise |
| I-cache misses per 1,000 instructions, Speedometer | **+4.5 %** (fewer misses) | +3.4 to +5.6 | measured |
| Negative controls (JS JIT, Wasm SIMD, SHA-256 asm) | −0.2 to 0 % | | flat |

Full results: [`benchmark/w512/RESULTS.md`](benchmark/w512/RESULTS.md).
</details>

- **Result: keep 256-bit.** R1 fails on text decoding; R2 and R3 hold.
- **Why text decoding loses:** the probe decodes a 5.7 MB JSON payload of mixed-language text. **8 % of its characters are multi-byte**, so the decoder's ASCII fast path and its 8- to 16-bit widening copies restart 117,429 times, on ASCII runs with a **median of 13 bytes** (mean 40). That is the 8–64-element range where the 512-bit build runs more epilogue and scalar iterations (above). JSON parses the same text (−2.3 %, within noise). The measurements point to this mechanism; it was not profiled per function.
- **Why nothing else moved:** instructions and cycles per task are within ±1 %. Long, compiler-vectorized loops are a small share of browser time, and the media paths that have them (dav1d, libyuv, Skia, BoringSSL) run hand-written SIMD that this flag does not change. The negative controls stayed flat, so the harness itself did not drift.
- **The I-cache did not get worse:** code size grew by only 0.36 %, and Speedometer had **4.5 % fewer** I-cache misses at 512-bit (1 of 3 I-cache metrics; likely a layout side effect, not a 512-bit property).

### 🏁 Whole programs: a SPEC CPU 2017-style suite

The microbenchmark measures loops; the browser A/B measures the browser. In between are **whole programs**, the level at which compiler changes are usually judged (SPEC CPU 2017). SPEC CPU is licensed and its rules forbid calling non-compliant runs "SPEC", so this is an **open suite in the same style**, built only from code that Chromium ships ([`research/cpu-suite/`](research/cpu-suite)):

- **17 programs, 11 integer + 6 floating point:** SQLite, LZMA (557.xz), zstd, brotli, zlib, HarfBuzz, libxml2 + libxslt (523.xalancbmk), dav1d AV1 decode, OpenH264 encode (525.x264), libjpeg-turbo, libyuv, Eigen sparse CG (510.parest) and dense algebra, Opus, skcms, Ooura FFT, PFFFT.
- **Portable builds:** hand-written SIMD and assembly are off in every library, so whatever is vectorized was vectorized by the compiler. The two builds differ **only** in `-mprefer-vector-width=256|512`. Every run checks that both widths produce identical output (408 runs, **0 mismatches**).
- **Speed:** one copy on a Zen 5 core (CPU 2) and on a Zen 5c core (CPU 12). **Rate:** 24 copies, one per logical CPU. 4 ABBA pairs each, about 5 s per run, RAPL energy per run. Scores are **geometric means**, as in SPEC.
- **Predictions committed first** ([`predictions.json`](research/cpu-suite/predictions.json), commit `c1a7e41`).

<p align="center"><img src="docs/charts/16-cpu-suite-speed.svg" width="100%" alt="CPU suite: 512-bit vs 256-bit speed and rate per program, with geomeans"></p>

| 512-bit ÷ 256-bit (> 1 = 512-bit better) | Speed, Zen 5 | Speed, Zen 5c | Rate, 24 copies | Core energy / task | Package energy / task (rate) | 🔮 Predicted speed |
|---|---|---|---|---|---|---|
| **Integer geomean** (11) | ×1.004 | ×0.996 | ×1.002 | ×1.003 | ×1.006 | ×1.006 |
| **Floating-point geomean** (6) | ×0.992 | ×0.991 | ×0.993 | ×1.000 | ×0.998 | ×1.013 |
| **Suite geomean** (17) | **×1.000** | **×0.994** | **×0.999** | ×1.002 | ×1.003 | ×1.008 |

- **The suite is a draw.** 512-bit wins clearly on 2 programs and loses clearly on 2; the other 13 are within noise, and the geomeans land within 0.6 % of 1.00 in every mode.
- **Wins: loops over long rows.** libyuv **+3.1 %** (3840-pixel rows), libjpeg-turbo **+1.8 %** (4096-pixel colour conversion and upsampling). Both also use **2–4 % less core energy**. Eigen dense: same speed, **2.1 % less core energy**. That is the microbenchmark's front-end saving (half the µops per element) showing up in a real program.
- **Losses: block- and stage-structured code with short inner loops.** dav1d **−3.8 %**, PFFFT **−6.0 %**, both slower in every pair, at speed and rate, on both core types. The vectorizer's own remarks ([`remarks.py`](research/cpu-suite/remarks.py)) show the cause: at 512-bit every motion-compensation loop in dav1d needs **32 instead of 16 pixels** per main-loop iteration (27 loops) and PFFFT's radix loops need **16 instead of 8** complex elements. Block rows of 4–16 pixels and radix stages with short `ido` then run entirely in the epilogue and scalar code (the anatomy above).
- **The dose-response confirms it** (chart below). PFFFT's loss shrinks steadily as transforms grow, from **−17 %** (complex, n = 64) to **−3 %** (real, n = 16,384), because the few short radix stages weigh less in a longer transform.
- **Zen 5 vs Zen 5c:** the same ranking on both core types (Zen 5c ×0.994). Double pumping behaves the same on the compact cores.
- **Rate ≈ speed:** with 24 copies at a 44 W package limit, ratios stay within about 2 points of the single-copy ratios. There is no clock penalty for 512-bit, and no extra power: **44.0 W vs 44.2 W** package power over a full rate pass.
- **Predictions:** **14 of 17** inside the pre-registered range. Two misses were noise (zstd +5.0 %, where the pairs span −3.5 to +12 %; SQLite +1.4 %). The real miss is **PFFFT**: predicted ×1.02, measured ×0.94. I underestimated how many of its stages run short inner loops.

<p align="center"><img src="docs/charts/20-pffft-sizes.svg" width="100%" alt="PFFFT: the 512-bit loss shrinks as the transform size grows"></p>

<details>
<summary><b>Energy per task</b> (chart) and per-program results</summary>
<br>
<p align="center"><img src="docs/charts/17-cpu-suite-energy.svg" width="100%" alt="CPU suite: 512-bit vs 256-bit energy per task"></p>

Per-program table with min–max of every pair: [`research/cpu-suite/RESULTS.md`](research/cpu-suite/RESULTS.md). Raw runs: [`results/speed.jsonl`, `results/rate.jsonl`](research/cpu-suite/results). Vectorizer remarks per loop: `results/remarks-*.json`.
</details>

### 🔋 Battery: what 512-bit would change per charge

**The laptop's battery** (`powercfg /batteryreport`): **90.0 Wh** design, **75.06 Wh** at full charge (83 % health). Windows estimates **9 h 52 min** of active use per full charge from the laptop's own drain history, an average of **7.61 W** for the whole laptop.

**The model.** Runtime is t = C / P. If the 512-bit build changes the SoC's energy for the same work by a fraction *d* (positive = 512-bit uses less), and the SoC draws a share *s* of the laptop's power, then

> t₅₁₂ − t₂₅₆ = t · s·d / (1 − s·d) ≈ t · s · d

The meter used here reads the **SoC, not the whole laptop**, so *s* is not measured. **s = 1 gives a hard upper bound** on the effect; s = 0.5 is a typical laptop (display, memory, storage and Wi-Fi draw the rest). The runs were on AC power; the model assumes the *relative* SoC change carries over to battery.

| Scenario (browser A/B, SoC power or energy) | 256 → 512-bit, measured | SoC energy saved by 512-bit | **Runtime change per full charge, bound (s = 1)** | 95 % CI of the bound | Typical (s = 0.5) |
|---|---|---|---|---|---|
| Idle, browser open | 7.68 → 7.55 W | +2.2 % (CI -1.6 to +3.4) | **+13 min** | -10 to +21 min | +7 min |
| Video playback (1080p + 2160p, hardware decode) | 8.97 → 8.92 W | +0.8 % (CI -1.6 to +1.6) | **+5 min** | -9 to +9 min | +2 min |
| Page rendering (held-out pages) | 94.25 → 94.27 J | +0.3 % (CI -0.6 to +16.1) | **+2 min** | -3 to +114 min ¹ | +1 min |
| Speedometer 3.1 | 35.08 → 35.43 J | -0.3 % (CI -1.0 to +5.8) | **-2 min** | -6 to +37 min ¹ | -1 min |
| **CPU suite, rate** (24 copies; package energy of one full pass) | 15.33 → 15.32 kJ | +0.3 % (geomean of 17) · +0.06 % (total) | **+0.3 min** of a 1.70 h full-load discharge | n/a | +0.1 min |

¹ One round of five drives the upper CI bound of these two metrics; the median of the paired rounds is the reliable figure.

- **Under full load the battery drains at the same rate at either width:** 44.2 W vs 44.0 W package power. The SoC alone would empty the battery in **1.700 h vs 1.704 h**, about 17.6 full suite passes per charge either way.
- **Battery verdict: no measurable change.** The largest point estimate (idle, +13 min at most over 9 h 52 min) has a confidence interval that includes *losing* 10 minutes. The Amdahl estimate from the microbenchmark agrees: up to 34 % less core energy in long vector loops × 1–5 % of browser time = **0.3–1.5 % SoC energy, at most 2–9 minutes per charge**, below what this setup can resolve.
- Numbers: [`research/simd-width/battery.json`](research/simd-width/battery.json), model and inputs: [`battery.py`](research/simd-width/battery.py).

### 🧾 Conclusion: 256 or 512 bits on Zen 5 mobile

**Keep `-mprefer-vector-width=256` for Chromium on Strix Point.** Five levels of evidence, each measured, agree:

| Level | What was measured | 512-bit vs 256-bit |
|---|---|---|
| **Loops** (4 kernels, long trip counts) | cycles and core energy per element | **×0.995 – 1.38 speed, 0 to −34 % energy**, no clock penalty |
| **Loop anatomy** (n = 1–128) | loop iterations per call, from the listings | **more iterations at 72 of 128 lengths** (mean 7.5 vs 6.5); model vs measured r = 0.69 |
| **Programs** (17, SPEC CPU 2017-style) | speed (Zen 5, Zen 5c), rate (24 copies), energy | **geomean ×1.000 / ×0.994 / ×0.999**; +3 % on long rows, −4 to −6 % on short-block code |
| **Browser** (5-round A/B, pre-registered) | 43 metrics, hardware counters | **text decoding −3.8 % (measured)**, everything else within noise |
| **Battery** (75 Wh, 9 h 52 min) | SoC energy changes applied to this battery | **no measurable change** (bounds of −10 to +21 min) |

**Why 512-bit doesn't pay off here.**
1. **Double pumping gives no extra execution throughput.** A zmm instruction on Strix Point is one macro-op that occupies a 256-bit pipe for two cycles. What 512-bit saves is **front-end and back-end bookkeeping**: half the instructions to fetch, decode, rename, track in the reorder buffer and retire per element. That is a real gain (up to +38 % and −34 % energy in the microbenchmark, −2 % energy in Eigen dense), but only in loops long enough to stay in the main loop.
2. **The cost of the wider vector is paid at the edges of every loop.** Doubling the vector width doubles the main-loop threshold (32 → 64 floats), the epilogue width (4 → 8) and the scalar tail (up to 3 → up to 7). Code whose inner loops run 4–64 times (pixel blocks, FFT stages, text between non-ASCII characters) loses more at the edges than it gains in the middle.
3. **LLVM's x86 cost model chooses the width per loop without knowing the trip count** (unless PGO data says otherwise) and without a masked epilogue. It is right for long loops and wrong for short ones, and browser code is dominated by short ones. The hot media paths with long loops (dav1d, libyuv, Skia, BoringSSL) run hand-written SIMD in Chromium, which this flag does not touch.

**What would change the decision.**
- **Masked (tail-folded) epilogues chosen by the cost model.** They cut the 512-bit tail to at most 4 iterations and, hand-written, lifted short loops from ×1.02 to ×1.31. The cost model must also account for the missing store-to-load forwarding (×0.78 when data was just written). This is the open LLVM work (PRs #241065, #241372); re-test when Chromium's clang includes it.
  - **GCC 16 already masks by default** ([measured](#-gcc-16s-masked-epilogues-measured)): ×1.9 – 2.9 on unpredictable short loops, but its one-vector main loops lose 6 – 32 % in 3 of 4 long loops. **The masked tail has to come together with Clang's interleaved main loop.**
- **A full-width 512-bit datapath** (desktop Zen 5, or a future mobile core). Then long loops also halve their *execution* cycles, and the balance moves toward 512. The suite in [`research/cpu-suite/`](research/cpu-suite) is portable and answers that question in about 85 minutes of measurement.
- **Per-component width.** The flag can be set per build target (GN `cflags`): LLVM records it as a per-function attribute (`prefer-vector-width`), which survives ThinLTO. Long-row C code (libyuv's C fallbacks, JPEG colour conversion) gains 2–3 %, but in Chromium these paths are already hand-vectorized, so the browser-level gain would be below what can be measured.

**Recommendation for anyone building Chromium for Zen 5 laptops:** use `-march=znver5 -mprefer-vector-width=256` (what this build ships). Do not trust LLVM's `znver5` default of 512 for browser-type code on a double-pumped core, and re-measure when masked epilogues or a full-width datapath arrive.

### 🔁 Loop unrolling

- **No unroll flags were set.** LLVM's cost model and the PGO profile decide. For these loops LLVM **interleaves 4×** at both widths:
  - **128 B (2 cache lines) per iteration** at 256-bit
  - **256 B (4 lines)** at 512-bit

  PGO lets LLVM unroll hot loops more and leave cold loops alone.
- **Latency hiding (Little's law):** independent chains needed = latency × throughput. For an FP32 FMA reduction (FMA latency of 4 cycles assumed):
  - 256-bit: 4 × 2 per cycle = **8 chains**, so 4× interleave reaches **50 % of peak**.
  - 512-bit: 4 × 1 per cycle = **4 chains**, so 4× interleave reaches **100 %**.
  - AVX-512 provides 32 vector registers, so even 8 chains fit.
- **Cache size limits blocking, not unrolling.** One 4× iteration uses **256 B, 0.5 % of the 48 KB L1D**. Blocking means keeping a multi-pass working set within about **32 KB of L1D** or about **0.75 MB of the 1 MB L2**.
- **The instruction cache is the real constraint.** The browser already runs at **3–6 I-cache misses per 1,000 instructions**, so unrolling more everywhere would cost more than it gains.
- **In isolated loops, the ideal for the HX 370 is 512-bit × 4× interleave**, which is LLVM's `znver5` default, with no global unroll increase. **For the browser as a whole, 256-bit measured better** (see the browser A/B above), and LLVM's default 4× interleave stays.

---

## 🎯 How the profile was trained

<p align="center"><img src="docs/charts/8-training-mix.svg" width="100%" alt="Training mix: target vs effective share per scenario"></p>

<details>
<summary><b>Coverage by subsystem:</b> custom profile vs Google's profile vs startup-only control</summary>
<br>
<p align="center"><img src="docs/charts/7-training-coverage.svg" width="100%" alt="Executed functions per subsystem"></p>
</details>

- **6 scenarios, 20 sessions, 124 minutes**, driven over the DevTools protocol on an instrumented build:
  - everyday browsing
  - web apps
  - Speedometer 3.1, JetStream 3 and MotionMark 1.3.1
  - YouTube up to 2160p plus local H.264/VP9/AV1/HEVC clips
  - 8-tab multitasking
  - cold, warm and idle starts
- **Per-scenario merge with integer weights** (`llvm-profdata --weighted-input`). The shares came within 1 point of target.
- **Coverage: 312,517 executed functions** vs **260,302** in Google's profile and **166,577** for an 18-second startup-only control.
  - It is stronger in layout, style, media, image decode and **PDF**, where Google's profile has 2 functions and this one has 2,041.
  - Edge-profile overlap with Google's profile is **37 %**.
- **Root-caused a failed first attempt.** Chromium's process-singleton handoff meant the launched PID was not the real browser, so profiles were never written. The fix is fresh profiles per session, browser identity from CDP and an explicit `NativeProfiling.dumpProfilingDataOfAllProcesses` ([report §2–3](docs/TRAINING_REPORT.md)).
- **21 quality gates passed.** ⚠️ **Two acceptance thresholds were relaxed after seeing data**: the pilot gate (≥ 1.5× control → ≥ 1.25× control and halfway to Google's breadth) and gate 7 (> 2× control → ≥ max(Google's breadth, 1.5× control)). Both originals are kept and the change is documented in [report §12b](docs/TRAINING_REPORT.md) and [`training/`](training). The benchmark below was **pre-registered** precisely so that this could not happen again.

---

## 🔬 How it was measured

| Aspect | How |
|---|---|
| **Design** | **3 builds × 5 rounds**, order **rotated** (ABC, BCA, CAB, ABC, BCA), **2 min verified idle** before each build, **AC power**, all **15/15** build-rounds valid |
| **Pre-registration** | Metrics, units of work, minimum effects and the primary endpoint were committed **before the first run** ([`plan.json`](benchmark/configs/plan.json)). **No threshold was changed afterwards.** |
| **Counters** | **ETW PMC on CSwitch events**, attributed to the browser's **Job-object process tree**. 6 counters in one pass (**no multiplexing**): instructions, cycles, branches, mispredicts, I-cache misses, I-cache fetches. Calibrated against known loops: **0.8–1.4 % error** |
| **Energy** | Windows Energy Meter **APU power** (the SoC, **not** the whole laptop) |
| **Workloads** | Served from **127.0.0.1** only; **zero** non-loopback connections in all 15 build-rounds. Each workload is labelled **trained-on** or **held-out**, and **the verdict uses held-out work only** |
| **Controls** | 3 negative controls the build cannot affect (V8 JIT, Wasm JIT, runtime-dispatched asm), to catch drift |
| **Statistics** | Paired per-round differences, **bootstrap 95 % CI**, direction-aware signs (positive is always better) |
| **Not measured** | Top-down pipeline metrics (need more than 6 counters; no AMD uProf) · GPU engine utilisation · **znver5 alone** (no generic AVX2 build of 159 exists) |

---

## ⚠️ Limitations

- **One laptop** (ROG Zephyrus G16, **Ryzen AI 9 HX 370**, Radeon 890M, 32 GB, Windows 11 26300). Results do not transfer automatically to other CPUs.
- **Small effects.** The custom-profile gains are **1–4 %** on whole-browser work; only a few native paths move by double digits.
- **Speedometer was in the training set.** Its +0.5 % is reported as trained-on and not used for the verdict.
- **Energy resolution** (Energy Meter, round-to-round spread up to 30 %) is far coarser than a 2 % change in CPU work.
- **The PGO training thresholds were revised after seeing data** (see above). The benchmark was not.
- **The CPU suite is SPEC-style, not SPEC.** Its programs are Chromium's own libraries built without their hand-written SIMD, which is right for judging the compiler flag but not how Chromium ships them. Before its predictions were written, a correctness check had run 7 of its 17 programs once at both widths (disclosed in [`research/cpu-suite/`](research/cpu-suite)).
- **Battery numbers are derived, not measured on battery.** They apply SoC energy changes measured on AC power to this laptop's capacity and Windows' runtime estimate, with the SoC's share of laptop power bounded rather than measured.
- **The GCC comparison covers four loops, not the browser.** Chromium for Windows cannot be built with GCC, so GCC's effect on the whole browser is not measured. Cycles in that study are time × measured clock; instruction counts are exact.
- **No binaries are distributed:** Widevine CDM and codec licensing. Build it yourself from the scripts.

---

## 📁 Repository map

```
build/
  args/        args.gn of the instrumented and final builds
  patches/     znver5 profile for Thorium's SIMD policy · Jcc-padding removal for znver5
  scripts/     pipeline, training driver (CDP), orchestrator, compile-flag audit, guards
  z5_final-commands-audit.json
training/      profile manifest + hashes, 21 gates (and the original thresholds), coverage, scenario mix
benchmark/     the A/B harness (git history kept): bench/, collectors/, workloads/, tests/, results/;
               w512/: the 512- vs 256-bit browser run
docs/          TRAINING_REPORT.md · BUILD_REPORT.md · BUILD_DECISIONS.md (D1–D19) · charts/
research/      simd-width/: 256- vs 512-bit study (kernels, pre-registered model, microbenchmark, RAPL energy),
                 epilogue.py (loop anatomy from the listings), battery.py (battery-discharge model);
               simd-width/var/: short-loop compiler options and the masked-epilogue ceiling;
               simd-width/gcc/: GCC 15/16 vs Clang, masked epilogues, 14 builds of the same loops,
                 exact instruction counts (single-stepping), RAPL energy, charts 21-22 (charts.py);
               cpu-suite/: SPEC CPU 2017-style suite of 17 programs from Chromium's third_party tree,
                 256- vs 512-bit, speed + rate + RAPL energy, predictions committed before measuring
tools/         make_charts.py: charts 0-8 from benchmark/results/results.json;
               make_w512_charts.py: charts 12-15 from benchmark/w512/results/results.json
```

## 🔁 Reproduce

```powershell
python tools/make_charts.py                                   # charts from the published results
cd benchmark; python -m bench test                            # unit tests of every metric formula
python -m bench run --arms A,B,C --repeat 5                   # full publication run (elevated, ~80 min)
cd ..; python tools/make_w512_charts.py                       # 512- vs 256-bit browser charts (12-15)
python research/simd-width/epilogue.py                        # loop anatomy and model (18-19)
python research/simd-width/battery.py                         # battery-discharge numbers
python research/simd-width/gcc/charts.py                      # GCC 16 vs Clang charts (21-22)
```

The CPU suite (charts 16–17) has its own steps in [`research/cpu-suite/`](research/cpu-suite).

Rebuilding the browser requires a Chromium + Thorium checkout at the pinned commits. Then: [`write-z5-args.py`](build/scripts/write-z5-args.py) → [`z5-pipeline.py`](build/scripts/z5-pipeline.py) (instrumented build) → [`z5-retrain.py`](build/scripts/z5-retrain.py) (training, merge, gates, profile check, final build). **A profile only matches the exact commit it was trained on.**

---

<div align="center">

**Built on [Thorium](https://github.com/Alex313031/thorium) and [Chromium](https://www.chromium.org/).** Not affiliated with either project, Google or AMD.<br>
<b>© 2026 Peter Gabor Kosanyi</b> · code: <a href="LICENSE.md">PolyForm Noncommercial 1.0.0</a> · docs, charts and data: <a href="LICENSE-DOCS.txt">CC BY-NC 4.0</a> · commercial use by licence only. <a href="COPYRIGHT.md">Details</a><br>
<sub>Chromium and Thorium code in the patches keeps its upstream BSD-3-Clause licence.</sub>

</div>
