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
| **256- or 512-bit vectors?** | **Keep 256-bit.** In isolated long loops 512-bit is up to **38 % faster** and uses up to **34 % less core energy**. In the whole browser (5-round A/B, same PGO profile) it was **3.8 % slower at text decoding** and **within noise everywhere else**, so the pre-registered rule keeps 256-bit |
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
- **Microbenchmark verdict:** 512-bit looked like the better default on this chip, with a small gain. The 256-bit cap is an Intel-era precaution against AVX-512 clock penalties, which AMD does not have. So the browser was rebuilt at 512-bit and benchmarked.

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

- **Result: keep 256-bit.** R1 fails on text decoding; R2 and R3 hold.
- **Why:** text decoding and JSON work on many short strings. That is where 512-bit's later main-loop start costs most, the weak spot the microbenchmark predicted. The browser spends too little time in long auto-vectorized loops for the gains to show above noise.
- **The I-cache did not get worse:** code size grew by only 0.36 %, and Speedometer had fewer I-cache misses at 512-bit.
- **No compiler option fixed the short loops** without losing the long-loop gains. A masked epilogue would ([`research/simd-width/var`](research/simd-width/var)), but this clang cannot generate one yet.
- Full results: [`benchmark/w512/RESULTS.md`](benchmark/w512/RESULTS.md).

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
research/      simd-width/: 256- vs 512-bit study (kernels, pre-registered model, microbenchmark, RAPL energy);
               simd-width/var/: short-loop compiler options and the masked-epilogue ceiling
tools/         make_charts.py: regenerates every chart from benchmark/results/results.json
```

## 🔁 Reproduce

```powershell
python tools/make_charts.py                                   # charts from the published results
cd benchmark; python -m bench test                            # unit tests of every metric formula
python -m bench run --arms A,B,C --repeat 5                   # full publication run (elevated, ~80 min)
```

Rebuilding the browser requires a Chromium + Thorium checkout at the pinned commits. Then: [`write-z5-args.py`](build/scripts/write-z5-args.py) → [`z5-pipeline.py`](build/scripts/z5-pipeline.py) (instrumented build) → [`z5-retrain.py`](build/scripts/z5-retrain.py) (training, merge, gates, profile check, final build). **A profile only matches the exact commit it was trained on.**

---

<div align="center">

**Built on [Thorium](https://github.com/Alex313031/thorium) and [Chromium](https://www.chromium.org/).** Not affiliated with either project, Google or AMD.<br>
<b>© 2026 Peter Gabor Kosanyi</b> · code: <a href="LICENSE.md">PolyForm Noncommercial 1.0.0</a> · docs, charts and data: <a href="LICENSE-DOCS.txt">CC BY-NC 4.0</a> · commercial use by licence only. <a href="COPYRIGHT.md">Details</a><br>
<sub>Chromium and Thorium code in the patches keeps its upstream BSD-3-Clause licence.</sub>

</div>
