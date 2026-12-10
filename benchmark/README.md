# z5-bench

A/B microarchitectural benchmark of three Thorium builds on one laptop:

| Arm | Build | Role |
|---|---|---|
| A | Chromium 159.0.8154.74, znver5 + ThinLTO, **Google's PGO profile** (`C:\z5-artifacts\Thorium-Z5-googlePGO-fallback`) | baseline |
| B | same commit, compiler and flags, **custom PGO profile** (`C:\z5-artifacts\Thorium-Z5`) | B vs A = primary result |
| C | installed Thorium 138.0.7204.303 AVX2 | B vs C = overall upgrade delta only |

Results: [RESULTS.md](RESULTS.md) (after a run). Second experiment, 512- vs 256-bit auto-vectorization (arm W vs B, plan amendment 2): [w512/RESULTS.md](w512/RESULTS.md). How each number is defined: [METHODOLOGY.md](METHODOLOGY.md).
Deviations and their reasons: [DECISIONS.md](DECISIONS.md). Pre-registration: [configs/plan.json](configs/plan.json).

## Hardware and software

- ASUS ROG Zephyrus G16 (GA605WI), AMD Ryzen AI 9 HX 370: 12 cores / 24 threads;
  CPUs 0–7 Zen 5 (CCX0, 16 MiB L3), CPUs 8–23 Zen 5c (CCX1, 8 MiB L3); 32 GB RAM
- Radeon 890M integrated GPU (driver 32.0.13022.1001) used by every arm; the RTX 4070 is never touched
- Windows 11 Home 10.0.26300, Balanced power scheme
- Python 3.12 with numpy; WPR from Windows; clang/llvm-objdump 22.1.1; ffmpeg 8.1.1 (asset generation only)

The exact conditions of each arm (AC/battery, power scheme, temperatures, idle wait, GPU, versions,
hashes) are in `results/results.json` and `results/build-manifest.json`. Per-window ETW counter summaries and
Energy Meter samples are gzip-compressed JSON (`results/*.json.gz`; read with Python's `gzip` module).

## Usage

```
python -m bench prepare             # once: assets, calib.exe, Speedometer export, doc.pdf (no network)
python -m bench test                # unit tests (add Z5_BROWSER_SMOKE=1 for a 2-minute browser smoke test)
python -m bench smoke --arm B       # one arm, short work, no ETW, no elevation
python -m bench run --arms A,B,C    # the real run: elevated PowerShell, ~25 minutes, unattended
python -m bench run --arms A,B,C --repeat 5   # publication mode, rotated order, paired statistics (~80 minutes)
python -m bench run --arms B,W --repeat 5     # 512- vs 256-bit vectors (plan amendment 2) -> w512/ (~55 minutes)
python -m bench analyze <run dir>   # re-analyze a run (ETL files are re-read only with --reparse)
python -m bench census              # static vector-instruction census of each arm's chrome.dll
```

`run` checks preconditions, calibrates the counters, runs each arm, analyzes, writes `RESULTS.md`,
`results/` and charts into this repository. Raw data (ETL, per-run JSON, logs) stays in
`C:\z5-artifacts\bench\runs\<run id>` and `C:\z5-artifacts\bench\raw\<run id>`.

## What the harness does and does not do

- Each arm runs on a new disposable `--user-data-dir` under `C:\z5-artifacts\bench\udd\`, deleted afterwards.
  The installed Thorium, its profile, the registry and the default browser are not touched; an open everyday
  Thorium is a separate instance and is left alone.
- Only processes the harness started (its Job object, its user-data-dir) are ever closed.
- No sandbox, site-isolation, CFG/CET, VBS/HVCI or GPU setting is changed; no affinity or EcoQoS is set.
- Remote debugging binds to 127.0.0.1 on the disposable profiles only. No web request is made during
  measurement; all workloads are served from 127.0.0.1.
- When elevated (for ETW counters), the browsers still run at medium integrity (DECISIONS D9).

## Layout

```
bench/        orchestrator, phases, CDP client, browser launch, statistics, analysis, report, schema
collectors/   ETW (WPR profile + ETL reader + attribution), Energy Meter, system monitor, SIMD census
workloads/    asset generator and the static pages/probes served locally
configs/      arms.json (paths, pinned hashes, build facts), plan.json (pre-registration)
tools/calib/  counter-calibration program (C)
scripts/      fetch_deps.py (Speedometer 3.1 at the pinned commit)
tests/        unit tests and smoke tests
results/      scrubbed results, power samples, ETW summaries, build manifest, charts (after a run)
```
