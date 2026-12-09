# Results

Run `20261209-144302`, mode **screening**. Plan SHA-256 `26c5a8abcce49b6d…` (configs/plan.json, pre-registered).

## Validity

- **A** (fallback: Chromium 159.0.8154.74, znver5 + ThinLTO, Google's PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **B** (Z5: same as A, custom-trained PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **C** (installed: official Thorium 138.0.7204.303 AVX2): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- Counter calibration: passed {"instr_err_pct": 0.244, "branch_err_pct": 0.101, "mispredict_per_iter": 3.0512e-05, "ipc": 1.989, "reps_instr_err_pct": [0.318, 0.244, 0.225], "reps_branch_err_pct": [0.13, 0.101, 0.094]} {"instr_err_pct": 0.397, "branch_err_pct": 0.551, "mispredict_per_iter": 0.5003, "reps_instr_err_pct": [0.424, 0.372, 0.397], "reps_branch_err_pct": [0.588, 0.518, 0.551]}

## Table

Δ% is direction-aware: **positive always means B is better**. Brackets: bootstrap 95% CI. Quality per the pre-registered noise rule. Counter metrics cover the browser process tree.

| # | Metric | Label | A | B | C | B vs A (Δ, %) | B vs C (Δ, %) | quality B vs A / B vs C |
|---|---|---|---|---|---|---|---|---|
| 1 | `speedometer_score` (score) | trained-on | 35.9 | 36.6 | 34.0 | +1.92% [-4.1, +9.2] | +7.71% [+2.0, +13.8] | within noise / within noise (control drift) |
| 2 | `render_throughput` (tasks/s) | held-out | 0.328 | 0.344 | 0.264 | +4.88% [-5.9, +10.5] | +30.42% [+17.0, +36.1] | within noise / within noise (control drift) |
| 3 | `startup_fresh_ms` (ms) | trained-on | 535.0 | 521.1 | 405.8 | +2.61% [+nan, +nan] | -28.42% [+nan, +nan] | indicative only (n<3) / indicative only (n<3) |
| 3 | `startup_warm_ms` (ms) | trained-on | 495.8 | 518.3 | 315.2 | -4.54% [-11.3, +1.4] | -64.45% [-65.0, -63.9] | indicative only (n<3) / indicative only (n<3) |
| 4 | `scroll_p95_frame_ms` (ms) | held-out | 4.300 | 4.300 | 4.300 | +0.00% [+0.0, +0.0] | +0.00% [+0.0, +0.0] | within noise / within noise |
| 4 | `scroll_missed_frames_pct` (% of frames) | held-out | 0.000 | 0.000 | 0.000 | +0.00 pp [+0.00, +0.00] | +0.00 pp [+0.00, +0.00] | within noise / within noise |
| 5 | `inp_p95_ms` (ms) | held-out | 719.2 | 655.2 | 896.0 | +8.90% [-16.8, +26.2] | +26.88% [+6.2, +38.0] | within noise / within noise (control drift) |
| 6 | `video_dropped_pct_1080p` (% frames) | held-out content | 0.000 | 0.000 | 0.000 | +0.00 pp [+0.00, +0.00] | +0.00 pp [+0.00, +0.00] | within noise / within noise |
| 6 | `video_dropped_pct_2160p` (% frames) | held-out content | 0.000 | 0.000 | 0.070 | +0.00 pp [+0.00, +0.00] | +0.07 pp [+0.00, +0.21] | within noise / within noise |
| 7 | `cpu_ms_per_task_B` (ms) | trained-on | 4,363 | 4,183 | 3,651 | +4.13% [-3.8, +11.2] | -14.57% [-22.0, -7.7] | within noise / within noise (control drift) |
| 7 | `cpu_ms_per_task_C` (ms) | held-out | 6,394 | 6,213 | 7,172 | +2.82% [+0.1, +5.3] | +13.37% [+9.6, +17.3] | within noise (control drift) / within noise (control drift) |
| 7 | `cpu_ms_per_task_D` (ms) | held-out | 23.2 | 19.4 | 38.9 | +16.53% [+5.8, +26.0] | +50.24% [+40.7, +57.9] | within noise (control drift) / within noise (control drift) |
| 7 | `cpu_ms_per_task_E` (ms) | held-out content | 232.5 | 218.4 | 196.7 | +6.09% [-35.2, +35.7] | -10.99% [-46.6, +17.0] | within noise / within noise |
| 8 | `energy_j_per_task_B` (J) | trained-on | 39.3 | 38.1 | 34.0 | +2.88% [-10.3, +13.8] | -12.05% [-23.8, -2.1] | within noise / within noise (control drift) |
| 8 | `energy_j_per_task_C` (J) | held-out | 97.8 | 96.2 | 106.7 | +1.62% [-4.4, +7.1] | +9.81% [+4.1, +15.1] | within noise / within noise (control drift) |
| 8 | `energy_j_per_s_E` (W) | held-out content | 9.174 | 9.133 | 8.950 | +0.44% [-3.0, +3.8] | -2.05% [-5.7, +1.6] | within noise / within noise |
| 9 | `idle_power_w` (W) | trained-on | 7.732 | 7.468 | 7.327 | +3.42% [+0.8, +8.0] | -1.93% [-5.7, +2.0] | within noise / within noise |
| 9 | `idle_wakeups_per_s` (switch-ins/s) | trained-on | 18.3 | 24.2 | 26.8 | -32.24% [-166.0, +37.0] | +9.81% [-176.5, +67.1] | within noise / within noise |
| 10 | `instructions_per_task_B` (instructions) | trained-on | 24.884 G | 24.517 G | 21.683 G | +1.48% [-14.5, +14.8] | -13.07% [-27.0, -0.8] | within noise / measured |
| 10 | `instructions_per_task_C` (instructions) | held-out | 56.050 G | 54.618 G | 63.722 G | +2.56% [-2.1, +7.0] | +14.29% [+8.9, +19.1] | within noise / measured |
| 10 | `instructions_per_task_D` (instructions) | held-out | 230.177 M | 210.168 M | 271.181 M | +8.69% [+1.7, +15.1] | +22.50% [+15.5, +28.9] | measured / measured |
| 11 | `cycles_per_task_B` (cycles) | trained-on | 19.713 G | 19.006 G | 16.935 G | +3.59% [-4.8, +10.9] | -12.23% [-20.0, -5.3] | within noise / within noise (control drift) |
| 11 | `cycles_per_task_C` (cycles) | held-out | 28.276 G | 27.391 G | 32.521 G | +3.13% [+0.7, +5.6] | +15.77% [+12.5, +19.1] | within noise (control drift) / within noise (control drift) |
| 11 | `cycles_per_task_D` (cycles) | held-out | 103.233 M | 90.712 M | 175.166 M | +12.13% [+1.1, +21.8] | +48.21% [+38.9, +55.9] | within noise (control drift) / within noise (control drift) |
| 11 | `ipc_C` (instr/cycle) | held-out | 1.982 | 1.994 | 1.959 | +0.59% | +1.76% | informational / informational |
| 12 | `branch_mpki_C` (mispredicts / 1k instr) | held-out | 0.755 | 0.775 | 0.726 | -2.73% [-6.5, +0.7] | -6.78% [-12.5, -1.9] | within noise / measured |
| 12 | `branch_mpki_D` (mispredicts / 1k instr) | held-out | 1.831 | 1.819 | 1.603 | +0.67% [-11.7, +11.5] | -13.42% [-27.2, -1.2] | within noise / measured |
| 12 | `mispredict_pct_C` (% of branches) | held-out | 0.416 | 0.426 | 0.429 | -2.54% [-6.3, +1.0] | +0.50% [-4.7, +5.0] | within noise / within noise |
| 13 | `icache_mpki_C` (ICMiss / 1k instr) | held-out | 3.307 | 3.050 | 5.347 | +7.80% [+4.7, +10.6] | +42.97% [+40.9, +44.6] | measured / measured |
| 13 | `icache_mpki_D` (ICMiss / 1k instr) | held-out | 0.805 | 0.685 | 0.599 | +14.85% [+7.8, +21.3] | -14.31% [-25.0, -4.4] | measured / measured |
| 13 | `icache_mpki_B` (ICMiss / 1k instr) | trained-on | 5.409 | 5.351 | 6.407 | +1.07% [-9.8, +10.9] | +16.49% [+10.9, +22.5] | within noise / measured |
| 14 | `probe_json` (iter/s) | held-out scalar | 66.2 | 66.2 | 52.9 | +0.00% [-12.2, +13.6] | +25.17% [+9.3, +27.0] | within noise / within noise (control drift) |
| 14 | `probe_clone` (iter/s) | held-out scalar | 36.9 | 49.0 | 40.5 | +32.84% [+30.1, +35.6] | +21.08% [+18.9, +24.8] | measured / within noise (control drift) |
| 14 | `probe_textdecoder` (iter/s) | held-out scalar | 32.2 | 39.4 | 42.2 | +22.44% [+21.3, +23.3] | -6.69% [-7.1, -6.3] | measured / within noise (control drift) |
| 15 | `probe_decode_png` (iter/s) | held-out SIMD-leaning | 56.2 | 68.0 | 51.2 | +21.09% [+19.2, +22.1] | +32.99% [+29.7, +34.5] | measured / within noise (control drift) |
| 15 | `probe_decode_jpg` (iter/s) | held-out SIMD-leaning | 91.3 | 123.5 | 98.0 | +35.19% [+31.9, +38.3] | +25.93% [+22.0, +27.5] | measured / within noise (control drift) |
| 15 | `probe_decode_webp` (iter/s) | held-out SIMD-leaning | 59.3 | 75.2 | 58.1 | +26.69% [+21.9, +29.3] | +29.32% [+27.6, +30.9] | measured / within noise (control drift) |
| 15 | `probe_decode_avif` (iter/s) | held-out SIMD-leaning | 72.5 | 84.7 | 70.9 | +16.95% [+14.0, +18.6] | +19.49% [+18.5, +20.3] | within noise (control drift) / within noise (control drift) |
| 15 | `probe_canvas_blur` (iter/s) | held-out SIMD-leaning | 69.9 | 82.0 | 37.3 | +17.21% [+12.7, +24.3] | +119.67% [+63.3, +156.4] | within noise (control drift) / within noise (control drift) |
| 15 | `probe_gzip` (iter/s) | held-out SIMD-leaning | 13.6 | 13.8 | 11.6 | +0.96% [-9.2, +11.5] | +18.36% [+3.9, +34.9] | within noise / within noise (control drift) |
| ctl | `probe_ctl_js_int` (iter/s) | negative control (JIT) | 6.398 | 6.390 | 6.398 | -0.13% [-0.3, -0.1] | -0.13% [-0.2, -0.0] | within noise / within noise |
| ctl | `probe_ctl_wasm_simd` (iter/s) | negative control (Wasm JIT) | 50.3 | 50.3 | 44.4 | -0.00% [-0.5, +0.0] | +13.07% [+13.1, +13.6] | within noise / measured |
| ctl | `probe_ctl_sha256` (iter/s) | negative control (BoringSSL asm, runtime dispatch) | 24.4 | 28.9 | 6.949 | +18.50% [+16.8, +19.4] | +315.90% [+314.1, +319.1] | measured / measured |
| 15 | static SIMD census | generated code | see chart 6 | | | | | descriptive |
| — | top-down (frontend/backend/bad speculation) | | N/A | N/A | N/A | | | N/A: Top-down pipeline metrics need more counters than one multiplexing-free six-source pass; N/A unless AMD uProf is installed and a separate run is added. |
| — | GPU engine utilization | | N/A | N/A | N/A | | | N/A: see DECISIONS.md D7 |

## Verified observations

**Primary verdict (pre-registered rule):** no measurable difference on held-out work (within noise).

**Did custom PGO reduce instructions, cycles, branch MPKI or I-cache MPKI per task on held-out work?** B vs A, held-out phases C (rendering) and D (native probes, controls excluded): `instructions_per_task_C` +2.56% [-2.1, +7.0] (within noise); `instructions_per_task_D` +8.69% [+1.7, +15.1] (measured); `cycles_per_task_C` +3.13% [+0.7, +5.6] (within noise (control drift)); `cycles_per_task_D` +12.13% [+1.1, +21.8] (within noise (control drift)); `branch_mpki_C` -2.73% [-6.5, +0.7] (within noise); `branch_mpki_D` +0.67% [-11.7, +11.5] (within noise); `icache_mpki_C` +7.80% [+4.7, +10.6] (measured); `icache_mpki_D` +14.85% [+7.8, +21.3] (measured).

**Did that show up in time and energy?** `render_throughput` +4.88% [-5.9, +10.5] (within noise); `cpu_ms_per_task_C` +2.82% [+0.1, +5.3] (within noise (control drift)); `cpu_ms_per_task_D` +16.53% [+5.8, +26.0] (within noise (control drift)); `energy_j_per_task_C` +1.62% [-4.4, +7.1] (within noise); `probe_json` +0.00% [-12.2, +13.6] (within noise); `probe_clone` +32.84% [+30.1, +35.6] (measured); `probe_textdecoder` +22.44% [+21.3, +23.3] (measured); `probe_decode_png` +21.09% [+19.2, +22.1] (measured); `probe_decode_jpg` +35.19% [+31.9, +38.3] (measured); `probe_decode_webp` +26.69% [+21.9, +29.3] (measured); `probe_decode_avif` +16.95% [+14.0, +18.6] (within noise (control drift)); `probe_canvas_blur` +17.21% [+12.7, +24.3] (within noise (control drift)); `probe_gzip` +0.96% [-9.2, +11.5] (within noise).

**Did the negative controls stay flat?** B vs A: `probe_ctl_js_int` -0.13% [-0.3, -0.1] (within noise); `probe_ctl_wasm_simd` -0.00% [-0.5, +0.0] (within noise); `probe_ctl_sha256` +18.50% [+16.8, +19.4] (measured). Control drift bound applied: 18.50%.

**Trained-on workloads (for the overfitting check, not the verdict):** `speedometer_score` +1.92% [-4.1, +9.2] (within noise); `cycles_per_task_B` +3.59% [-4.8, +10.9] (within noise); `icache_mpki_B` +1.07% [-9.8, +10.9] (within noise).


## Protocol deviations and run conditions

- **Arm A: 9 outgoing non-loopback TCP connections from browser processes** (first seen: between phases ×3, phase B ×6; remotes 142.251.127.84:443, 142.251.141.14:443, 151.101.65.229:443, 172.217.118.4:443, 185.199.108.153:443, 34.104.35.123:80, 34.160.122.198:443, 35.185.44.232:443, 82.165.93.184:443). These are the browser's own background requests, not workload requests (every workload was served from 127.0.0.1), and they breach the rule of no web request during measured phases.
- Arm A: AC online (start True, end True); phase seconds {'A': 9.03, 'B': 24.57, 'C': 37.91, 'D': 17.51, 'E': 50.64, 'F': 43.21}; window lost focus 2 times (visibility failures: 0).
- **Arm B: 9 outgoing non-loopback TCP connections from browser processes** (first seen: between phases ×4, phase B ×5; remotes 104.16.180.112:443, 142.251.127.84:443, 142.251.155.119:443, 172.217.119.4:443, 172.217.208.102:443, 185.199.111.153:443, 34.104.35.123:80, 34.160.122.198:443, 82.165.93.184:443). These are the browser's own background requests, not workload requests (every workload was served from 127.0.0.1), and they breach the rule of no web request during measured phases.
- Arm B: AC online (start True, end True); phase seconds {'A': 9.09, 'B': 23.47, 'C': 37.31, 'D': 15.34, 'E': 50.57, 'F': 43.2}; window lost focus 2 times (visibility failures: 0).
- **Arm C: 9 outgoing non-loopback TCP connections from browser processes** (first seen: between phases ×3, phase A ×1, phase B ×3, phase C ×1, phase E ×1; remotes 142.251.127.84:443, 142.251.141.14:443, 142.251.154.119:443, 142.251.155.119:443, 172.217.112.4:443, 172.217.116.4:443, 173.194.76.188:5228, 74.125.29.139:443). These are the browser's own background requests, not workload requests (every workload was served from 127.0.0.1), and they breach the rule of no web request during measured phases.
- Arm C: AC online (start True, end True); phase seconds {'A': 8.57, 'B': 20.26, 'C': 41.81, 'D': 23.58, 'E': 50.57, 'F': 43.19}; window lost focus 8 times (visibility failures: 0).

## Second analysis (post hoc, not pre-registered; does not change the verdict)

The pre-registered verdict is "no measurable difference on held-out work" because the `ctl_sha256` negative
control moved +18.5 % (B vs A), and the control-drift rule then rates every time, energy and cycle
difference smaller than 18.5 % as noise. That rule is kept. What follows explains why the control moved, from
data the harness recorded:

- **The control moved mostly because of clock speed, partly because of code.** Per iteration (medians),
  `ctl_sha256` retired 2.0 % fewer instructions on B, used 6.7 % fewer cycles, and ran at an effective
  5.12 GHz on B vs 4.60 GHz on A (≤ 2 % of its time on Zen 5c cores in either arm, so not core placement).
  Its hash core is BoringSSL assembly, but the buffer copies and task posting around it are C++ compiled
  with the profile, so it is not as profile-insensitive as assumed when it was chosen. The other two controls
  ran at the same clock in both arms and stayed flat: `ctl_js_int` −0.13 %, `ctl_wasm_simd` 0.00 %.
- **The clock drift was in phase D, not in the primary phase C.** Effective clock of the Zen 5 cores during
  browser-tree execution: phase C 4.69 GHz (A) vs 4.68 GHz (B), Zen 5c share 14 % in both; phase D 4.59 vs
  4.83 GHz. So time-based probe throughput (phase D) mixes code and clock, while the rendering phase ran
  under matched conditions.
- **If the drift bound were taken from the two clock-matched controls (|Δ| ≤ 0.13 %)**, these B vs A
  results would be rated "measured": `cycles_per_task_C` +3.13 % [+0.7, +5.6] (the primary endpoint;
  minimum effect 2 %), `cpu_ms_per_task_C` +2.82 % [+0.1, +5.3], `cycles_per_task_D` +12.1 % [+1.1, +21.8].
  This is a post-hoc reading of a single screening pass: indicative, not a result.

## Robustness notes on the "measured" counter results (pre-registered, exempt from drift)

- `icache_mpki_C` +7.8 % [+4.7, +10.6] (ICMiss per 1,000 instructions, held-out rendering) and
  `icache_mpki_D` +14.9 % [+7.8, +21.3] are the steadiest findings: excluding `canvas_blur` changes the
  probe figure only to +12.1 %.
- `instructions_per_task_D` +8.7 % [+1.7, +15.1] is a ratio of sums over all probe iterations, and those sums
  are dominated by a few iterations with unrelated browser activity (e.g. the Wasm control's summed
  instructions differ 18.7 % between arms while its median differs 0.2 %). By per-probe medians, clear
  instruction reductions on B appear only for `structuredClone` (−17 %) and WebP decode (−15 %); JSON, PNG,
  JPEG, AVIF, gzip and TextDecoder are within ±3.5 %. Read the +8.7 % as "fewer instructions in two probes".
- `canvas_blur` retires 50–190 M instructions per iteration within each arm, so it does not follow a fixed
  code path (likely switching between accelerated and software canvas). Its numbers are not interpretable
  as a code-generation effect.
- Trained-on workloads moved less than held-out ones: Speedometer +1.9 %, `cycles_per_task_B` +3.6 %,
  `icache_mpki_B` +1.1 %, all within noise. There is no sign that the custom profile overfits its training
  set at the expense of held-out work.

## Microarchitectural interpretation (hypotheses, not measurements)

- Lower ICMiss MPKI with near-equal instruction counts on held-out rendering (instructions +2.6 %, within
  noise; ICMiss MPKI +7.8 %, measured) fits a **better hot/cold code layout**: the custom profile, trained on
  browsing-like workloads, puts more of the DOM, style and layout code that the rendering pages execute into
  hot, contiguous text, so fewer instruction-cache lines are missed per instruction. IPC rose only 0.6 %
  (informational), so the front-end gain translates into few cycles; that matches the small cycle gain.
- Branch behaviour did not improve: branch MPKI on rendering is 2.7 % worse on B (within noise). The
  profile's gains, if any, come from layout and inlining, not from branch prediction.
- The 15–17 % fewer instructions in `structuredClone` and WebP decode suggest different inlining or
  specialization decisions in those code paths (for example, Google's profile treating them as colder). That
  is a reading of counters, not something verified in the generated code.

## Overall upgrade delta (B vs C; never attributed to PGO or znver5)

B is faster on held-out rendering (`render_throughput` +30 %, `cycles_per_task_C` +15.8 %) and in most probes,
and worse at startup (warm launch 518 vs 315 ms, n = 2, indicative). Thorium 138's `crypto.subtle` SHA-256 is
4.2× slower, which looks like a missing SHA-extension path in that build; it says nothing about PGO. Chromium
version, compiler, ISA target and profile all differ between these arms.

## Limits of this run

- One screening pass per arm, order A → B → C, no rotation. Clock drift between arms is not controlled
  (see the second analysis); `--repeat 5` with rotated order is the design that can separate it.
- The arms ran on AC power, faster than in the battery-powered sizing runs, so each arm had about 3.5 minutes
  of active work instead of 5 (the plan fixes the work, not the time).
- An everyday Thorium-Z5 instance (separate profile, not in the measured tree) was open throughout; its
  activity is system noise outside the measured scope.
- The browsers made a few background connections to the internet (listed above). They are a breach of the
  no-web-request rule, not workload requests; their CPU cost is negligible next to ~130 s of browser-tree
  CPU per arm.

## Charts

![1-work-per-task.svg](results/charts/1-work-per-task.svg)
![2-mpki.svg](results/charts/2-mpki.svg)
![3-probes.svg](results/charts/3-probes.svg)
![4-energy.svg](results/charts/4-energy.svg)
![5-latency-throughput.svg](results/charts/5-latency-throughput.svg)
![6-simd-census.svg](results/charts/6-simd-census.svg)
