# Decisions and deviations

Each entry: what was decided, why, and what it costs. Entries were written before the first real run
unless marked otherwise.

**D1. Speedometer 3.1 comes from the local Chromium checkout, not a network clone.**
The Chromium tree at `C:\src\chromium\src\third_party\speedometer\v3.1` is a git checkout of the official
WebKit repository at commit `1386415be8fef2f6b6bbdbe1828872471c5d802a` ("Release/3.1").
`scripts/fetch_deps.py` exports that commit with `git archive` into `C:\z5-artifacts\bench\deps\speedometer-3.1`
and writes `.z5-commit`; with `--allow-network` it clones the official repository at the same commit instead.
Same bytes, no download. Preflight refuses to run if the commit does not match `configs/plan.json`.

**D2. MotionMark 1.3.1 is not fetched.** The fixed 300 s schedule has no MotionMark phase. It was in the
training set, so it would only have been another trained-on workload.

**D3. Speedometer runs 12 iterations, not the default 10.** 12 iterations fit the 90 s budget on battery
(~4-7 s each) and give 12 task samples. Iterations are read from `benchmarkClient._measuredValuesList`.

**D4. Scripted scroll uses `Input.dispatchMouseEvent` wheel events at a fixed cadence (100 px every 40 ms,
6000 px), not `Input.synthesizeScrollGesture`.** In smoke tests on arm B the gesture scrolled twice the
requested distance at device-pixel-ratio 1, so the amount of work would have depended on a synthesis quirk.
Wheel events produce real input, real compositor scrolls, and the harness checks the final scroll position
within 2 px.

**D5. INP is measured on the harness's own interactions.** Event Timing only reports interactions of
16 ms or more (8 ms granularity). Every dispatched interaction (7 per round) is counted; one without an entry
counts as 16 ms, an upper bound. Per interaction, the longest entry with its `interactionId` is used.
The sort and filter handlers rebuild a 10,000-row table synchronously, so these INP values are large
(1-2 s) by design: they measure the cost of heavy interactions, not of a typical page.

**D6. Startup n = 1 fresh + 2 warm launches.** The schedule allows 20 s. With n < 3, startup is reported
"indicative only (n<3)" in screening mode and becomes a real comparison only in publication mode.

**D7. GPU engine utilization is N/A.** Reading per-engine GPU counters (PDH `GPU Engine`, D3DKMT queries)
enumerates every adapter. On this machine that can power up the RTX 4070, which the brief forbids.
The integrated-GPU check uses CDP `SystemInfo.getInfo` only.

**D8. Power comes from the Windows Energy Meter (EMI) through PDH.** Measured: raw `Energy` is in
picowatt-hours and `Time` in milliseconds (ΔE 3.479e9 pWh over 6.045 s = 2.07 W, matching the cooked
`Power` counter's 2025 mW). The primary channel is `Apu Power` (SoC package telemetry, updated about once a
second); `RAPL_Package0_PKG` (~265 ms) is recorded as secondary. This is APU energy, never laptop energy.
AMD uProf is not installed; the brief asks to ask first, and EMI already gives package energy.

**D9. The harness is elevated; the browsers are not.** ETW hardware counters need an elevated process.
When elevated, the harness starts each browser with the interactive shell's medium-integrity token
(`CreateProcessWithTokenW`), checks the new process's integrity level before resuming it, and refuses
anything at high integrity. A preflight self-test starts `cmd /c exit 0` the same way and aborts the run if
it does not come up at medium integrity inside the job. Not testable without elevation; the self-test is
the guard.

**D10. Process tree tracking uses a Job object without limits.** Each browser is created suspended,
assigned to a new Job object, then resumed, so every child (including sandboxed ones) is a job member.
No limit flags are set (no kill-on-close, no breakaway changes), so the job does not alter sandbox
behaviour. Closing uses `Browser.close` over CDP; only job members that remain after 60 s are terminated.
ETW attribution independently selects processes whose command line carries the arm's disposable
`--user-data-dir`.

**D11. A's `args.gn` was not preserved.** `out\z5_final` was rebuilt for B. Per
`REPORT-googlePGO-fallback.md`, A is B's `args.gn` with `pgo_data_path` pointing at Google's profile.
The manifest records this note; both binaries are pinned by SHA-256 and report the same version.

**D12. Training-overlap labels.** Startup (A) and idle (F) are labelled trained-on because the training
scenario S6 had launch cycles and an idle session. Speedometer (B) is trained-on. Rendering (C) and
probes (D) are held-out. Media (E) is held-out content, but the training clips exercised the same decoder
path, so it is not an independent held-out code path. The verdict uses C and D only.

**D13. Power source.** At preparation time the machine was on battery (Balanced scheme). The run records
AC/battery state per arm; mixing power sources between arms would confound time and energy, so the
handover asks for AC power throughout. Counter-count metrics (instructions, branches, I-cache misses per
task) are far less sensitive to this than time and energy.

**D14. The browser window is placed at 0,0 at 1600x1000 and brought to the foreground with
`SetForegroundWindow`** (an Alt tap is used if Windows refuses focus to a background process).
Foreground state and page visibility are recorded per phase; a phase that ran hidden fails.

**D15. PDF open is a fixed-time step.** `Page.printToPDF` from arm B produced `assets/doc.pdf` once at
preparation. Opening it in the PDF viewer is a 1.5 s dwell (content type checked), so it contributes to
CPU, energy and counter totals but is excluded from `render_throughput`.

**D16. Top-down metrics are N/A.** One multiplexing-free six-source pass is already used by cycles,
instructions, branches, mispredicts, ICMiss and ICFetch. Top-down level 1 needs a different set and a
separate run; it would need AMD uProf or a second pass, neither of which is in this schedule.

**D17. The I-cache event is the Windows PMC source `ICMiss`.** The auxiliary calibration also records
`IcacheMisses`; both names are reported as Windows defines them, without claiming Zen 5 event semantics.
The calibration only checks that `ICMiss` responds (≥5×) to a large-footprint code loop.

**D18. Rendering and probe budgets were raised after smoke runs** (before pre-registration was committed):
rendering 60 → 70 s and probes 40 → 55 s, because the full work amounts took 69 s and 55 s on arm C.
Total active time per arm stays about 5 minutes. Thorium 138's `crypto.subtle` SHA-256 control is about 3×
slower than the 159 builds, which dominates its probe phase.

**D19. Image-decode wait happens while the scroll tab is in front.** Thorium 138 defers image decoding in
background tabs, so the setup waits for all 120 images before opening the next tab.

**D20. WPR buffers: 256 × 1 MiB, file mode.** Lost events and lost buffers are read from the ETL header;
more than 0.1 % lost CSwitch events invalidates an arm.

**D21. Repository size.** Generated media, images and the PDF (~30 MB) live in
`C:\z5-artifacts\bench\assets` and are reproduced by `python -m bench prepare` (ffmpeg 8.1.1, recorded in the
manifest with SHA-256 of every file). ETL files stay in `C:\z5-artifacts\bench\raw`. The repository holds
code, configuration, reports and scrubbed JSON summaries only.

**D22. PMC data slots are mapped by name from the trace, never by profile order.** (Found by the
calibration of the first elevated attempt, run `20261209-142428`, which aborted before any arm.) The kernel
writes the six counters into each CSwitch event in its own order, which differs from the WPR profile and
between counter sets: profile `[TotalCycles, InstructionRetired, FRRetiredBranches, ...]` was written as
`[FRRetiredBranches, FRRetiredBranchesMispredicted, ICFetch, ICMiss, InstructionRetired, TotalCycles]`.
The PerfInfo PMC configuration event (opcode 48: source names; opcode 49: source ids per CPU) states the
order; the ETL reader uses it and refuses a trace without it or with a different counter set. With the fix,
the same two calibration traces pass (loop instructions +0.41 %, branches +0.17 %, random-branch
mispredicts 0.501 per iteration, ICMiss 244x higher for the 512 KiB code footprint). No plan rule changed.

**D23. CSwitch records without PMC data at trace start are not counter gaps.** All 1,790 such records in
the first calibration trace fell within 23 ms of the trace start, before the kernel had programmed each
CPU's counters. Records on a CPU before its first record with PMC data are counted as `no_pmc_startup`
and excluded from the 1 % validity limit; any later record without PMC data still counts.

**D24. Auxiliary sources.** On this machine `DcacheMisses` reads 0 in every calibration run, so it is not
counting; it is not used by any metric. `IcacheMisses` and `ICMiss` give identical counts (same event), and
`FRRetiredx86Instructions` equals `InstructionRetired` within 0.0001 %.

**D25. Calibration repeats each mode 3 times and is judged on the median; the tolerance stays 2 %.**
(Added after the second elevated attempt, run `20261209-143426`, failed calibration and stopped before any
arm; no benchmark data existed.) In that run the main pass over-counted (loop instructions +2.55 %, random
loop +9.0 %), while the auxiliary pass on the same CPU seconds later was exact (+0.26 %, all process
start-up). Per interval, the excess sat only on CPU 6: the pure loop, which retires exactly one branch per
two instructions, showed 0.485 branches per instruction there and 0.4999 on CPU 0. That is a transient
burst of interrupt/DPC work on CPU 6, counted into the interrupted thread because the PMCs count in all
modes. It is not an attribution error, but one 1–3 s sample per mode cannot tell the two apart. The median
of three repetitions can; every repetition's error is kept in the report.

**D26. Counter totals include kernel and interrupt work done on browser threads' CPU time.** Thread
attribution by CSwitch cannot separate ISR/DPC execution from the thread it interrupts. Such bursts are
not tied to an arm, so they add noise rather than bias, but a burst during one arm's single screening pass
can move counter metrics by a few percent. This is why counter metrics have minimum effects of 1–3 % and
why the publication mode (`--repeat 5`, rotated order) is the stronger design.

**D27. One Job object per browser launch.** (Found in the third elevated attempt, run `20261209-143805`:
calibration passed, then arm A's second launch failed with `AssignProcessToJobObject` access denied.)
A process started with `CreateProcessWithTokenW` is placed by the Secondary Logon service in a job of its
own, so assigning it to the harness's job nests that job under the service job. A job can sit in one
hierarchy only, so the next launch, in a different service job, could not join it. Unelevated launches
never go through that service, which is why every smoke run passed. Each launch now gets its own Job
object; the arm's CPU accounting and process lists are summed over its jobs. The preflight self-test now
starts three processes in a row the same way, so this case aborts the run in seconds.

**D28. Background connections of the browsers (found in the first complete run, `20261209-144302`).** With
exactly the allowed flags, each arm's browser opened about 9 outgoing TCP connections (Google services and
update hosts, GitHub/Fastly, and for Thorium 138 Google's push service on port 5228), mostly 10–15 s after
start. The harness recorded them but did not invalidate the arms, because the brief fixes the flag list and
forbids changing system settings, so nothing allowed could stop them. They are reported as a protocol breach
in RESULTS.md. Blocking them would need a change only the owner can approve, for example one more flag
(`--proxy-server=127.0.0.1:9`, which fails every non-local request while leaving 127.0.0.1 direct) or a
pre-seeded disposable profile.

**D29. Published raw summaries are gzip-compressed.** The per-window ETW summaries were ~1 MB each as JSON;
compressed (deterministically, mtime 0) the whole `results/` folder is ~0.8 MB.

**D30. Amendment 1: no-internet proxy flag and publication run (approved by the owner after run
`20261209-144302`).** Every arm now also gets `--proxy-server=127.0.0.1:9`. Chromium never sends loopback
addresses through a proxy, so the 127.0.0.1 workload server is reached directly; every other request goes to a
local port with no listener and fails at once. With the flag in effect, any non-loopback TCP connection of the
browser tree invalidates the arm (the rule applies only to arms launched with the flag, so run
`20261209-144302` keeps its original analysis). Smoke runs of arms B and C with the flag: all phases pass,
zero non-loopback connections. The next run is publication mode, `--repeat 5`, rotated order. Metrics, units
of work, noise rules and the primary endpoint are unchanged. Also fixed for publication mode before it was
ever used: metrics with a minimum effect in percentage points are compared in points (not percent of a
zero baseline), IPC is labelled informational, and the report shows each arm's median over rounds.

**D31. Amendment 2: arm W, 512-bit auto-vectorization (approved by the owner on 2026-12-10, before any arm-W
data existed).** Arm W is arm B rebuilt with LLVM's znver5 default vector width (512-bit; B passes
`-mprefer-vector-width=256`), reusing B's custom PGO profile unchanged (no out-of-date-profile warnings in the
sampled objects). The run is `python -m bench run --arms B,W --repeat 5` and is published to `w512/`, never
over the A/B/C publication. The decision rule (`configs/plan.json` → `w512_comparison`, rules R1–R3: no
measured regression, I-cache MPKI no more than 2 % worse, energy not measured worse) is applied in code by
`analyze.verdict_w512`. The static build comparison (chrome.dll +0.357 %, `.text` +0.133 %, zmm-register
instructions 81,088 → 339,911) was known before the rule was written; the rule says so. A short B+W smoke
(`20261210-055007-smoke`, no ETW) passed every phase of W.

**D32. Energy Meter liveness check before real runs.** On 2026-12-10, with the display off, the 'Apu Power'
channel (and the other SMU-reported channels) stopped updating, both its energy and its own clock, for minutes,
while the RAPL channels kept counting. It updated normally while a browser was running. A real run (not a
smoke run) now aborts at preflight if 'Apu Power' does not advance within 10 s under a one-core load, instead
of recording energy metrics from a stalled counter. The harness already keeps the display on during a run.
