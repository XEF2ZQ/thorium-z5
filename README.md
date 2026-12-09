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
| **CPU target** | `-march=znver5 -mprefer-vector-width=256` through a new **`znver5` profile** in Thorium's GN SIMD policy (AVX-512 F/CD/VL/BW/DQ). The 12 runtime-dispatched targets keep their own `/arch`. |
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
benchmark/     the A/B harness (git history kept): bench/, collectors/, workloads/, tests/, results/
docs/          TRAINING_REPORT.md · BUILD_REPORT.md · BUILD_DECISIONS.md (D1–D19) · charts/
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
<sub>Scripts, harness and documentation: BSD-3-Clause. Chromium and Thorium code in the patches keeps its upstream licence.</sub>

</div>
