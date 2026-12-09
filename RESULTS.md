# Results

Run `20261209-154049`, mode **publication**. Plan SHA-256 `b42125cecc9d9c6d…` (configs/plan.json, pre-registered).

## Validity

- **A**, round 0 (fallback: Chromium 159.0.8154.74, znver5 + ThinLTO, Google's PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **A**, round 1 (fallback: Chromium 159.0.8154.74, znver5 + ThinLTO, Google's PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **A**, round 2 (fallback: Chromium 159.0.8154.74, znver5 + ThinLTO, Google's PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **A**, round 3 (fallback: Chromium 159.0.8154.74, znver5 + ThinLTO, Google's PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **A**, round 4 (fallback: Chromium 159.0.8154.74, znver5 + ThinLTO, Google's PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **B**, round 0 (Z5: same as A, custom-trained PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **B**, round 1 (Z5: same as A, custom-trained PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **B**, round 2 (Z5: same as A, custom-trained PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **B**, round 3 (Z5: same as A, custom-trained PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **B**, round 4 (Z5: same as A, custom-trained PGO profile): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **C**, round 0 (installed: official Thorium 138.0.7204.303 AVX2): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **C**, round 1 (installed: official Thorium 138.0.7204.303 AVX2): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **C**, round 2 (installed: official Thorium 138.0.7204.303 AVX2): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **C**, round 3 (installed: official Thorium 138.0.7204.303 AVX2): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- **C**, round 4 (installed: official Thorium 138.0.7204.303 AVX2): valid. Phases: A ok, B ok, C ok, D ok, E ok, F ok
- Counter calibration: passed {"instr_err_pct": 0.812, "branch_err_pct": 0.314, "mispredict_per_iter": 4.6921333333333334e-05, "ipc": 1.991, "reps_instr_err_pct": [0.823, 0.812, 0.617], "reps_branch_err_pct": [0.318, 0.314, 0.239]} {"instr_err_pct": 1.022, "branch_err_pct": 1.349, "mispredict_per_iter": 0.5006, "reps_instr_err_pct": [1.022, 1.102, 0.857], "reps_branch_err_pct": [1.349, 1.452, 1.14]}

## Table

Values are medians over rounds; Δ is the median of per-round paired differences. Δ% is direction-aware: **positive always means B is better**. Brackets: bootstrap 95% CI. Quality per the pre-registered noise rule. Counter metrics cover the browser process tree.

| # | Metric | Label | A | B | C | B vs A (Δ, %) | B vs C (Δ, %) | quality B vs A / B vs C |
|---|---|---|---|---|---|---|---|---|
| 1 | `speedometer_score` (score) | trained-on | 36.4 | 36.7 | 34.1 | +0.53% [-1.0, +2.8] | +7.48% [+5.7, +9.3] | within noise / measured |
| 2 | `render_throughput` (tasks/s) | held-out | 0.336 | 0.339 | 0.262 | +1.29% [+0.3, +3.4] | +29.58% [+27.0, +30.9] | measured / measured |
| 3 | `startup_fresh_ms` (ms) | trained-on | 498.7 | 515.6 | 376.1 | -0.07% [-8.4, +11.0] | -37.09% [-42.0, -22.8] | within noise / measured |
| 3 | `startup_warm_ms` (ms) | trained-on | 515.9 | 502.1 | 298.5 | +2.73% [-0.6, +4.2] | -67.87% [-68.2, -59.2] | within noise / measured |
| 4 | `scroll_p95_frame_ms` (ms) | held-out | 4.300 | 4.300 | 4.300 | +0.00% [+0.0, +0.0] | +0.00% [+0.0, +0.0] | within noise / within noise |
| 4 | `scroll_missed_frames_pct` (% of frames) | held-out | 0.000 | 0.000 | 0.000 | +0.00 pp [+0.00, +0.03] | +0.00 pp [+0.00, +0.00] | within noise / within noise |
| 5 | `inp_p95_ms` (ms) | held-out | 707.2 | 674.4 | 897.6 | +4.64% [-0.5, +12.9] | +29.68% [+21.0, +35.6] | within noise / measured |
| 6 | `video_dropped_pct_1080p` (% frames) | held-out content | 0.000 | 0.000 | 0.000 | +0.00 pp [+0.00, +0.00] | +0.00 pp [+0.00, +0.00] | within noise / within noise |
| 6 | `video_dropped_pct_2160p` (% frames) | held-out content | 0.000 | 0.000 | 0.070 | +0.00 pp [+0.00, +0.00] | +0.07 pp [+0.00, +0.07] | within noise / within noise |
| 7 | `cpu_ms_per_task_B` (ms) | trained-on | 4,114 | 3,954 | 3,613 | +3.43% [+1.6, +5.3] | -10.43% [-11.3, -8.4] | measured / measured |
| 7 | `cpu_ms_per_task_C` (ms) | held-out | 6,443 | 6,297 | 7,235 | +2.26% [+0.1, +5.5] | +11.97% [+11.3, +15.3] | measured / measured |
| 7 | `cpu_ms_per_task_D` (ms) | held-out | 20.5 | 19.8 | 38.7 | +3.51% [-1.6, +8.8] | +48.21% [+44.2, +49.9] | within noise / measured |
| 7 | `cpu_ms_per_task_E` (ms) | held-out content | 233.0 | 225.8 | 217.0 | +2.61% [+1.1, +16.0] | -4.58% [-8.4, +15.5] | measured / within noise |
| 8 | `energy_j_per_task_B` (J) | trained-on | 33.9 | 34.8 | 33.6 | -2.49% [-15.0, -0.8] | -3.28% [-18.3, -1.8] | within noise / measured |
| 8 | `energy_j_per_task_C` (J) | held-out | 95.7 | 94.2 | 107.1 | +1.09% [-29.1, +2.8] | +10.34% [-13.5, +13.8] | within noise / within noise |
| 8 | `energy_j_per_s_E` (W) | held-out content | 8.981 | 8.984 | 8.932 | +0.18% [-31.8, +1.5] | -0.74% [-30.9, -0.1] | within noise / within noise |
| 9 | `idle_power_w` (W) | trained-on | 7.477 | 7.560 | 7.388 | -2.15% [-18.7, +2.3] | -2.60% [-20.4, +3.0] | within noise / within noise |
| 9 | `idle_wakeups_per_s` (switch-ins/s) | trained-on | 90.7 | 95.9 | 72.6 | -9.73% [-19.7, +41.6] | -29.34% [-57.4, -15.3] | within noise / measured |
| 10 | `instructions_per_task_B` (instructions) | trained-on | 21.885 G | 21.582 G | 21.660 G | +1.41% [+0.5, +1.8] | +0.29% [-0.5, +1.6] | measured / within noise |
| 10 | `instructions_per_task_C` (instructions) | held-out | 56.299 G | 55.084 G | 63.702 G | +2.24% [+1.5, +2.8] | +13.60% [+12.8, +14.0] | measured / measured |
| 10 | `instructions_per_task_D` (instructions) | held-out | 219.063 M | 209.314 M | 270.504 M | +4.26% [+0.5, +4.7] | +22.66% [+18.8, +23.0] | measured / measured |
| 11 | `cycles_per_task_B` (cycles) | trained-on | 18.460 G | 17.963 G | 16.696 G | +2.70% [+1.0, +4.2] | -8.01% [-9.8, -6.3] | measured / measured |
| 11 | `cycles_per_task_C` (cycles) | held-out | 28.502 G | 28.073 G | 32.625 G | +1.57% [+0.1, +3.4] | +13.73% [+11.6, +15.1] | within noise / measured |
| 11 | `cycles_per_task_D` (cycles) | held-out | 95.078 M | 91.423 M | 173.398 M | +3.70% [-6.4, +5.8] | +46.68% [+39.5, +47.8] | within noise / measured |
| 11 | `ipc_C` (instr/cycle) | held-out | 1.967 | 1.956 | 1.953 | -0.58% [-2.2, +1.2] | +0.41% [-2.5, +2.8] | informational / informational |
| 12 | `branch_mpki_C` (mispredicts / 1k instr) | held-out | 0.795 | 0.804 | 0.723 | -0.70% [-8.2, +3.2] | -14.65% [-19.2, -10.8] | within noise / measured |
| 12 | `branch_mpki_D` (mispredicts / 1k instr) | held-out | 1.789 | 1.842 | 1.633 | -2.99% [-4.5, -1.4] | -13.21% [-14.3, -11.1] | measured / measured |
| 12 | `mispredict_pct_C` (% of branches) | held-out | 0.438 | 0.442 | 0.427 | -0.56% [-8.1, +3.3] | -6.80% [-11.1, -3.2] | within noise / measured |
| 13 | `icache_mpki_C` (ICMiss / 1k instr) | held-out | 3.164 | 3.071 | 5.361 | +2.97% [+0.9, +7.2] | +41.71% [+41.3, +43.6] | within noise / measured |
| 13 | `icache_mpki_D` (ICMiss / 1k instr) | held-out | 0.757 | 0.723 | 0.617 | +6.70% [-19.5, +11.6] | -17.19% [-49.9, +20.8] | within noise / within noise |
| 13 | `icache_mpki_B` (ICMiss / 1k instr) | trained-on | 5.740 | 5.781 | 6.267 | -0.58% [-2.7, +0.0] | +7.17% [+6.2, +8.6] | within noise / measured |
| 14 | `probe_json` (iter/s) | held-out scalar | 66.7 | 68.0 | 53.1 | +1.71% [-11.7, +2.4] | +27.89% [+10.5, +30.1] | within noise / measured |
| 14 | `probe_clone` (iter/s) | held-out scalar | 40.8 | 48.8 | 40.2 | +20.00% [+18.4, +22.1] | +21.46% [+9.0, +25.7] | measured / measured |
| 14 | `probe_textdecoder` (iter/s) | held-out scalar | 39.1 | 39.4 | 42.6 | +0.79% [-19.2, +1.2] | -7.48% [-25.9, -6.7] | within noise / measured |
| 15 | `probe_decode_png` (iter/s) | held-out SIMD-leaning | 67.3 | 67.1 | 51.0 | -0.34% [-6.0, +7.2] | +32.89% [+28.5, +42.4] | within noise / measured |
| 15 | `probe_decode_jpg` (iter/s) | held-out SIMD-leaning | 122.0 | 120.5 | 95.7 | -1.20% [-5.4, +29.5] | +25.90% [+8.7, +36.5] | within noise / measured |
| 15 | `probe_decode_webp` (iter/s) | held-out SIMD-leaning | 64.1 | 73.0 | 58.8 | +13.87% [+9.5, +17.8] | +27.54% [+20.6, +32.1] | measured / measured |
| 15 | `probe_decode_avif` (iter/s) | held-out SIMD-leaning | 83.3 | 82.0 | 72.5 | -0.82% [-14.0, +15.4] | +15.00% [-2.5, +19.3] | within noise / within noise |
| 15 | `probe_canvas_blur` (iter/s) | held-out SIMD-leaning | 70.9 | 76.3 | 39.5 | +4.58% [+2.5, +7.6] | +96.12% [+51.0, +115.6] | measured / measured |
| 15 | `probe_gzip` (iter/s) | held-out SIMD-leaning | 12.9 | 12.2 | 11.6 | -4.90% [-11.8, -1.1] | +5.96% [+2.0, +9.2] | measured / measured |
| ctl | `probe_ctl_js_int` (iter/s) | negative control (JIT) | 6.398 | 6.369 | 6.365 | -0.45% [-13.1, +0.1] | -0.06% [-12.6, +0.5] | within noise / within noise |
| ctl | `probe_ctl_wasm_simd` (iter/s) | negative control (Wasm JIT) | 50.3 | 50.3 | 44.4 | +0.00% [-13.9, +0.0] | +13.07% [-2.2, +13.6] | within noise / within noise |
| ctl | `probe_ctl_sha256` (iter/s) | negative control (BoringSSL asm, runtime dispatch) | 28.8 | 28.8 | 6.998 | -0.29% [-14.3, +0.3] | +310.69% [+251.1, +314.7] | within noise / measured |
| 15 | static SIMD census | generated code | see chart 6 | | | | | descriptive |
| — | top-down (frontend/backend/bad speculation) | | N/A | N/A | N/A | | | N/A: Top-down pipeline metrics need more counters than one multiplexing-free six-source pass; N/A unless AMD uProf is installed and a separate run is added. |
| — | GPU engine utilization | | N/A | N/A | N/A | | | N/A: see DECISIONS.md D7 |

## Verified observations

**Primary verdict (pre-registered rule):** no measurable difference on held-out work (within noise).

**Did custom PGO reduce instructions, cycles, branch MPKI or I-cache MPKI per task on held-out work?** B vs A, held-out phases C (rendering) and D (native probes, controls excluded): `instructions_per_task_C` +2.24% [+1.5, +2.8] (measured); `instructions_per_task_D` +4.26% [+0.5, +4.7] (measured); `cycles_per_task_C` +1.57% [+0.1, +3.4] (within noise); `cycles_per_task_D` +3.70% [-6.4, +5.8] (within noise); `branch_mpki_C` -0.70% [-8.2, +3.2] (within noise); `branch_mpki_D` -2.99% [-4.5, -1.4] (measured); `icache_mpki_C` +2.97% [+0.9, +7.2] (within noise); `icache_mpki_D` +6.70% [-19.5, +11.6] (within noise).

**Did that show up in time and energy?** `render_throughput` +1.29% [+0.3, +3.4] (measured); `cpu_ms_per_task_C` +2.26% [+0.1, +5.5] (measured); `cpu_ms_per_task_D` +3.51% [-1.6, +8.8] (within noise); `energy_j_per_task_C` +1.09% [-29.1, +2.8] (within noise); `probe_json` +1.71% [-11.7, +2.4] (within noise); `probe_clone` +20.00% [+18.4, +22.1] (measured); `probe_textdecoder` +0.79% [-19.2, +1.2] (within noise); `probe_decode_png` -0.34% [-6.0, +7.2] (within noise); `probe_decode_jpg` -1.20% [-5.4, +29.5] (within noise); `probe_decode_webp` +13.87% [+9.5, +17.8] (measured); `probe_decode_avif` -0.82% [-14.0, +15.4] (within noise); `probe_canvas_blur` +4.58% [+2.5, +7.6] (measured); `probe_gzip` -4.90% [-11.8, -1.1] (measured).

**Did the negative controls stay flat?** B vs A: `probe_ctl_js_int` -0.45% [-13.1, +0.1] (within noise); `probe_ctl_wasm_simd` +0.00% [-13.9, +0.0] (within noise); `probe_ctl_sha256` -0.29% [-14.3, +0.3] (within noise). No control exceeded the noise rule.

**Trained-on workloads (for the overfitting check, not the verdict):** `speedometer_score` +0.53% [-1.0, +2.8] (within noise); `cycles_per_task_B` +2.70% [+1.0, +4.2] (measured); `icache_mpki_B` -0.58% [-2.7, +0.0] (within noise).


## Protocol deviations and run conditions

- Arm A (5 rounds): no non-loopback TCP connection in any round (no-internet proxy flag in effect); AC power throughout; active phase time 180, 180, 179, 179, 179 s; window lost focus 2, 2, 2, 2, 2 times; visibility failures 0.
- Arm B (5 rounds): no non-loopback TCP connection in any round (no-internet proxy flag in effect); AC power throughout; active phase time 180, 178, 178, 177, 178 s; window lost focus 2, 2, 2, 2, 2 times; visibility failures 0.
- Arm C (5 rounds): no non-loopback TCP connection in any round (no-internet proxy flag in effect); AC power throughout; active phase time 188, 187, 187, 187, 187 s; window lost focus 8, 8, 8, 8, 8 times; visibility failures 0.

## Reading the verdict

The pre-registered verdict is "no measurable difference on held-out work". That is the rule's wording, and it needs
one sentence of context: on the primary endpoint (`cycles_per_task_C`, held-out rendering) **B used fewer cycles
than A in all 5 rounds** (per-round differences +0.1, +3.4, +0.9, +2.5, +1.6 %; median +1.57 %, 95 % CI
[+0.1, +3.4]). The difference is consistent, but its median is below the pre-registered minimum effect of 2 %, so
the rule rates it "within noise". The honest summary is: **a real but small effect, smaller than the threshold
set in advance.** The threshold is not changed after seeing the data.

All three negative controls stayed flat (medians −0.45 %, 0.00 %, −0.29 %), so the drift rule did not suppress
anything in this run. The +18.5 % SHA-256 control shift of the screening run (`20261209-144302`, commit
`e738754`) did not repeat: it was clock drift between arms in a single unrotated pass, as suspected there.

## What custom PGO changed, B vs A (rotated order, 5 rounds, all arm-rounds valid)

Rated "measured" by the pre-registered rule (CI excludes zero and median ≥ minimum effect), with the number of
rounds in which B was better:

| Metric | B compared with A | Rounds where B was better |
|---|---|---|
| Instructions per task, held-out rendering (C) | 2.2 % fewer | 5/5 |
| Instructions per task, held-out probes (D) | 4.3 % fewer | 5/5 |
| Instructions per task, trained-on (B) | 1.4 % fewer | 5/5 |
| Cycles per task, trained-on (B) | 2.7 % fewer | 5/5 |
| CPU time per task, rendering (C) / trained-on (B) / video (E) | 2.3 % / 3.4 % / 2.6 % less | 5/5 each |
| Render throughput (C) | 1.3 % higher | 5/5 |
| `structuredClone` probe | 20.0 % faster | 5/5 |
| WebP decode probe | 13.9 % faster | 5/5 |
| Canvas blur probe | 4.6 % faster | 5/5 |
| **gzip (CompressionStream) probe** | **4.9 % slower** | 0/5 |
| **Branch mispredicts per 1,000 instructions, probes (D)** | **3.0 % more mispredicts** | 0/5 |

Within noise: Speedometer (+0.5 %), startup, scroll, INP, dropped video frames (zero in every arm), energy, idle
power, I-cache MPKI. Held-out I-cache MPKI improved in all 5 rounds but only by a median 3.0 % (minimum effect 3 %),
far less than the screening run suggested (7.8 %); the screening figure was inflated by its single pass.

Energy per task did not show a difference. The Energy Meter resolution and round-to-round spread (one round
differs by 15–32 %) are much larger than a 2 % change in CPU work.

## Robustness notes

- **Round 0, arm B, probe phase:** all three controls ran about 14 % slower than in A and in later rounds, and B's
  energy and idle power in that round were off by 15–32 %. The cause is not recorded (no failed phase, no lost
  events, browser tree CPU matched the job accounting within 6 %); it looks like a transient system disturbance.
  Medians over 5 rounds are not driven by it. No round was excluded.
- `canvas_blur` and `structuredClone` changes are steady across rounds (spread ±2–3 points), unlike the
  screening run, where canvas blur alternated between code paths.
- Effective clock of the Zen 5 cores during held-out rendering was 4.69–4.71 GHz for A and B in every round
  except B round 0 (4.94 GHz); the Zen 5c share was 13–15 % for both. Cycle and instruction counts do not depend
  on clock speed; time-based metrics might, slightly.

## Microarchitectural interpretation (hypotheses, not measurements)

- B retires about 2 % fewer instructions on held-out rendering with unchanged IPC (−0.6 %, informational). The
  cycle saving therefore comes from executing less code, not from executing it faster. That fits profile-guided
  inlining and devirtualization: removing call overhead, argument moves and guard checks on paths the custom
  profile marks as hot.
- The large probe gains (`structuredClone` +20 %, WebP +14 %) suggest those serialization and decode paths are
  hot in the custom training set and cold or absent in Google's profile, so they were optimized for speed only
  in B. Conversely, gzip (zlib) got 5 % slower and probe branch prediction 3 % worse, the expected cost of a
  profile that treats some code as colder than Google's does.
- The I-cache effect is small (3 %) and does not explain the instruction savings; layout changes are a minor
  contributor at most.
- None of this was verified in the generated code; it is a reading of counters.

## Overall upgrade delta (B vs C; never attributed to PGO or znver5)

B is faster than the installed Thorium 138 on held-out rendering (render throughput +29.6 %, 13.7 % fewer
cycles), Speedometer (+7.5 %), most native probes, and responsiveness (INP +29.7 %). B is **much slower to start**:
first-launch paint 37 % later and warm-launch paint 68 % later (about 500 ms vs 300 ms), measured in all 5
rounds. It also uses 8 % more cycles per trained-on task and has 29 % more idle wakeups. Thorium 138's SHA-256 is
4.1× slower. Chromium version, compiler, ISA target and profile all differ between these arms, so none of this
is attributed to a single cause.

## Run conditions

Publication mode, 5 rounds, order rotated (ABC, BCA, CAB, ABC, BCA), 2 minutes of verified idle before each arm,
AC power throughout, plan amendment 1 in effect (no-internet proxy flag): **zero non-loopback connections in all
15 arm-rounds**. Radeon 890M with hardware video decode in every arm-round. Counter calibration passed. The
window lost focus 2 times per round for A and B and 8 times for C (cause not recorded;
no visibility failure). The owner's everyday Thorium instance may have been open (separate profile, outside the
measured tree).

## Charts

![1-work-per-task.svg](results/charts/1-work-per-task.svg)
![2-mpki.svg](results/charts/2-mpki.svg)
![3-probes.svg](results/charts/3-probes.svg)
![4-energy.svg](results/charts/4-energy.svg)
![5-latency-throughput.svg](results/charts/5-latency-throughput.svg)
![6-simd-census.svg](results/charts/6-simd-census.svg)
