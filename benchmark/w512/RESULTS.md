# 512-bit vs 256-bit auto-vectorization: results

Run `20261210-124315`, mode **publication**. Pre-registered as plan amendment 2 (`configs/plan.json` → `w512_comparison`); plan SHA-256 `085f6070bd1c4b92…`.

**Question:** Does 512-bit auto-vectorization (W) do the same work at least as well as 256-bit (B) on this Zen 5 laptop, without I-cache or energy cost?

## Decision (pre-registered rule): **keep 256-bit**

- **R1** FAILS: No plan metric (negative controls and 'info' excluded) is 'measured' worse for W under the publication rule (paired 95% CI excludes 0 AND |median| >= minimum effect).  
  `{"measured_worse": ["probe_textdecoder"]}`
- **R2** holds: icache_mpki_B, icache_mpki_C and icache_mpki_D each get no more than 2 % worse (median paired change, whatever its quality), and chrome.dll grows by no more than 2 % (static build comparison).  
  `{"icache_change_pct": {"icache_mpki_B": 4.522747202333721, "icache_mpki_C": 0.21433863136348666, "icache_mpki_D": 1.7113133002251493}, "chrome_dll_size_change_pct": 0.357, "failed": []}`
- **R3** holds: No energy metric (energy_j_per_task_B, energy_j_per_task_C, energy_j_per_s_E, idle_power_w) is 'measured' worse, and their median changes are not all worse.  
  `{"energy_change_pct": {"energy_j_per_task_B": -0.2836965111120835, "energy_j_per_task_C": 0.2720279444827822, "energy_j_per_s_E": 0.809074157050089, "idle_power_w": 2.2219383637351475}, "measured_worse": [], "all_medians_worse": false}`
- Measured better for W: `icache_mpki_B`
- Static, before the run: Static build comparison, done before this amendment: chrome.dll +0.357 %, .text +0.133 %, instruction count -0.009 %, zmm-register instructions 81,088 -> 339,911. The size part of R2 therefore already holds; it is listed for completeness.

## Validity

- **B**, round 0 (Z5: same as A, custom-trained PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **B**, round 1 (Z5: same as A, custom-trained PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **B**, round 2 (Z5: same as A, custom-trained PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **B**, round 3 (Z5: same as A, custom-trained PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **B**, round 4 (Z5: same as A, custom-trained PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **W**, round 0 (Z5-w512: same as B, 512-bit auto-vectorization (no -mprefer-vector-width)): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **W**, round 1 (Z5-w512: same as B, 512-bit auto-vectorization (no -mprefer-vector-width)): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **W**, round 2 (Z5-w512: same as B, 512-bit auto-vectorization (no -mprefer-vector-width)): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **W**, round 3 (Z5-w512: same as B, 512-bit auto-vectorization (no -mprefer-vector-width)): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **W**, round 4 (Z5-w512: same as B, 512-bit auto-vectorization (no -mprefer-vector-width)): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- Counter calibration: passed

## Table

Values are medians over rounds; Δ is the median of per-round paired differences. Δ is direction-aware: **positive always means W (512-bit) is better**. Brackets: bootstrap 95% CI. Quality per the pre-registered noise rule.

| # | Metric | Label | B (256-bit) | W (512-bit) | W vs B (Δ) | quality |
|---|---|---|---|---|---|---|
| 1 | `speedometer_score` (score) | trained-on | 37.0 | 37.0 | -0.11% [-1.2, +1.9] | within noise |
| 2 | `render_throughput` (tasks/s) | held-out | 0.335 | 0.343 | +2.69% [-0.5, +2.9] | within noise |
| 3 | `startup_fresh_ms` (ms) | trained-on | 546.7 | 538.6 | -2.50% [-19.1, +8.5] | within noise |
| 3 | `startup_warm_ms` (ms) | trained-on | 512.5 | 507.8 | +0.32% [-0.4, +1.6] | within noise |
| 4 | `scroll_p95_frame_ms` (ms) | held-out | 4.300 | 4.300 | +0.00% [-4.7, +2.3] | within noise |
| 4 | `scroll_missed_frames_pct` (% of frames) | held-out | 0.000 | 0.000 | +0.00 pp [+0.00, +0.00] | within noise |
| 5 | `inp_p95_ms` (ms) | held-out | 674.4 | 666.4 | +2.34% [-1.6, +3.6] | within noise |
| 6 | `video_dropped_pct_1080p` (% frames) | held-out content | 0.000 | 0.000 | +0.00 pp [+0.00, +0.00] | within noise |
| 6 | `video_dropped_pct_2160p` (% frames) | held-out content | 0.000 | 0.000 | +0.00 pp [+0.00, +0.00] | within noise |
| 7 | `cpu_ms_per_task_B` (ms) | trained-on | 3,917 | 3,938 | +0.25% [-2.4, +2.5] | within noise |
| 7 | `cpu_ms_per_task_C` (ms) | held-out | 6,275 | 6,247 | -0.67% [-1.4, +1.2] | within noise |
| 7 | `cpu_ms_per_task_D` (ms) | held-out | 19.5 | 19.5 | -0.66% [-2.0, +3.8] | within noise |
| 7 | `cpu_ms_per_task_E` (ms) | held-out content | 225.4 | 223.7 | +0.75% [-3.4, +2.0] | within noise |
| 8 | `energy_j_per_task_B` (J) | trained-on | 35.1 | 35.4 | -0.28% [-1.0, +5.8] | within noise |
| 8 | `energy_j_per_task_C` (J) | held-out | 94.3 | 94.3 | +0.27% [-0.6, +16.1] | within noise |
| 8 | `energy_j_per_s_E` (W) | held-out content | 8.973 | 8.924 | +0.81% [-1.6, +1.6] | within noise |
| 9 | `idle_power_w` (W) | trained-on | 7.678 | 7.553 | +2.22% [-1.6, +3.4] | within noise |
| 9 | `idle_wakeups_per_s` (switch-ins/s) | trained-on | 102.5 | 105.6 | +1.71% [-14.7, +16.3] | within noise |
| 10 | `instructions_per_task_B` (instructions) | trained-on | 21.628 G | 21.508 G | +0.89% [-4.1, +4.7] | within noise |
| 10 | `instructions_per_task_C` (instructions) | held-out | 54.821 G | 54.411 G | +0.77% [-0.5, +0.9] | within noise |
| 10 | `instructions_per_task_D` (instructions) | held-out | 208.666 M | 208.752 M | -0.04% [-1.2, +1.8] | within noise |
| 11 | `cycles_per_task_B` (cycles) | trained-on | 17.796 G | 17.818 G | +0.09% [-2.5, +2.6] | within noise |
| 11 | `cycles_per_task_C` (cycles) | held-out | 27.646 G | 27.536 G | +0.12% [-0.5, +1.7] | within noise |
| 11 | `cycles_per_task_D` (cycles) | held-out | 90.786 M | 91.427 M | -0.37% [-1.4, +3.5] | within noise |
| 11 | `ipc_C` (instr/cycle) | held-out | 1.983 | 1.982 | -0.03% [-1.0, +1.0] | informational |
| 12 | `branch_mpki_C` (mispredicts / 1k instr) | held-out | 0.791 | 0.791 | -1.02% [-4.1, +1.9] | within noise |
| 12 | `branch_mpki_D` (mispredicts / 1k instr) | held-out | 1.855 | 1.839 | -0.74% [-7.5, +1.7] | within noise |
| 12 | `mispredict_pct_C` (% of branches) | held-out | 0.435 | 0.433 | -0.65% [-3.7, +2.4] | within noise |
| 13 | `icache_mpki_C` (ICMiss / 1k instr) | held-out | 3.431 | 3.540 | +0.21% [-21.8, +4.7] | within noise |
| 13 | `icache_mpki_D` (ICMiss / 1k instr) | held-out | 0.731 | 0.724 | +1.71% [-4.7, +22.4] | within noise |
| 13 | `icache_mpki_B` (ICMiss / 1k instr) | trained-on | 5.849 | 5.584 | +4.52% [+3.4, +5.6] | measured |
| 14 | `probe_json` (iter/s) | held-out scalar | 68.3 | 66.4 | -2.33% [-3.3, +2.6] | within noise |
| 14 | `probe_clone` (iter/s) | held-out scalar | 48.3 | 48.8 | +0.49% [-1.5, +2.8] | within noise |
| 14 | `probe_textdecoder` (iter/s) | held-out scalar | 39.5 | 38.0 | -3.80% [-9.6, -3.0] | measured |
| 15 | `probe_decode_png` (iter/s) | held-out SIMD-leaning | 68.0 | 68.5 | +0.00% [-12.3, +4.9] | within noise |
| 15 | `probe_decode_jpg` (iter/s) | held-out SIMD-leaning | 123.5 | 125.0 | +1.25% [-2.5, +3.8] | within noise |
| 15 | `probe_decode_webp` (iter/s) | held-out SIMD-leaning | 74.6 | 74.3 | -0.37% [-4.5, +1.5] | within noise |
| 15 | `probe_decode_avif` (iter/s) | held-out SIMD-leaning | 82.0 | 82.6 | +0.00% [-1.2, +2.5] | within noise |
| 15 | `probe_canvas_blur` (iter/s) | held-out SIMD-leaning | 75.2 | 74.1 | +0.00% [-5.9, +7.1] | within noise |
| 15 | `probe_gzip` (iter/s) | held-out SIMD-leaning | 13.9 | 13.9 | -0.14% [-1.0, +0.1] | within noise |
| ctl | `probe_ctl_js_int` (iter/s) | negative control (JIT) | 6.402 | 6.390 | -0.19% [-0.3, +0.3] | within noise |
| ctl | `probe_ctl_wasm_simd` (iter/s) | negative control (Wasm JIT) | 50.5 | 50.5 | +0.00% [-0.5, +0.5] | within noise |
| ctl | `probe_ctl_sha256` (iter/s) | negative control (BoringSSL asm, runtime dispatch) | 28.9 | 28.9 | +0.00% [-0.9, +0.3] | within noise |

## Protocol deviations and run conditions

- Arm B (5 rounds): no non-loopback TCP connection in any round (no-internet proxy flag in effect); AC power throughout; active phase time 179, 178, 177, 177, 177 s; window lost focus 2, 2, 2, 2, 2 times; visibility failures 0.
- Arm W (5 rounds): no non-loopback TCP connection in any round (no-internet proxy flag in effect); AC power throughout; active phase time 180, 177, 177, 177, 177 s; window lost focus 2, 2, 2, 2, 2 times; visibility failures 0.

## Charts

![w1-work.svg](results/charts/w1-work.svg)
![w2-probes.svg](results/charts/w2-probes.svg)
![w3-mpki.svg](results/charts/w3-mpki.svg)
![w4-energy-latency.svg](results/charts/w4-energy-latency.svg)
