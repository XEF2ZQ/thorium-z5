# Z5 CPU suite: a SPEC CPU 2017-style comparison of 256- and 512-bit vectorization

**Question:** the browser-level A/B ([`benchmark/w512/`](../../benchmark/w512)) chose to keep 256-bit. Does that hold
for whole programs too, measured the way SPEC CPU 2017 measures a compiler change: integer and floating-point groups,
speed (one copy) and rate (one copy per logical CPU), geometric means?

**This is not SPEC CPU 2017.** SPEC CPU is licensed, and its run rules forbid calling non-compliant results "SPEC".
This is an open suite in the same style, built only from code that is already in Chromium's `third_party` tree, so
every program is one the browser actually ships.

**Answer (measured, 408 runs, 0 checksum mismatches):** a draw. Suite geomean **×1.000** at speed on a Zen 5 core,
**×0.994** on a Zen 5c core, **×0.999** at rate (24 copies); energy per task ×1.002–1.003. 512-bit wins on long rows
(libyuv **+3.1 %**, libjpeg-turbo **+1.8 %**) and loses on code with short inner loops (dav1d **−3.8 %**, PFFFT
**−6.0 %**). 14 of 17 pre-registered predictions were inside their range. Full table: [`RESULTS.md`](RESULTS.md);
discussion and charts: the [front page](../../README.md#-whole-programs-a-spec-cpu-2017-style-suite).

<p align="center"><img src="../../docs/charts/16-cpu-suite-speed.svg" width="100%" alt="CPU suite speed and rate"></p>

## The programs

| Program | Group | Code (Chromium `third_party/`) | Work per run | SPEC CPU 2017 counterpart or domain |
|---|---|---|---|---|
| sqlite | int | `sqlite` amalgamation, Chromium's options | in-memory database: 25k customers, 120k orders per repetition, indexed joins, aggregates, correlated subqueries, updates | none (database engine) |
| lzma | int | `lzma_sdk` (LZMA encoder/decoder) | 15.4 MB corpus compressed and decompressed, round trip verified | 557.xz |
| zstd | int | `zstd` | the corpus at levels 1, 3, 9, 15, eight decompressions each | 557.xz domain |
| brotli | int | `brotli` | the corpus at quality 5 and 9, an eighth of it at 11, six decompressions each | 557.xz domain |
| zlib | int | `zlib` (Chromium's fork, portable path) | the corpus at levels 1, 6, 9 | 557.xz domain |
| harfbuzz | int | `harfbuzz` | HarfBuzz's own shaping benchmark: 7 font and text pairs (Latin, Arabic, Devanagari, CJK…) shaped line by line | none (text shaping) |
| xslt | int | `libxml` + `libxslt` (Chromium's XML stack) | 9 MB generated catalog parsed and transformed to HTML: keys, grouping, sorting, number formatting | 523.xalancbmk |
| av1dec | int | `dav1d` | 90 frames of 2160p AV1, one thread | 525.x264 domain (video) |
| h264enc | int | `openh264` | 1280×720 synthetic video, real-time camera mode, high complexity, one thread | 525.x264 |
| jpeg | int | `libjpeg_turbo` (C paths) | 4096×3072 image: baseline q90 and progressive q75 encode, two decode modes | image codecs |
| libyuv | int | `libyuv` (C row functions) | 3840×2160 I420 scaling, ARGB conversion, rotation | 538.imagick domain |
| eigen_cg | fp | `eigen3` (sparse) | 64³ variable-coefficient Poisson problem: conjugate gradient with incomplete Cholesky and with a diagonal preconditioner | 510.parest |
| eigen_dense | fp | `eigen3` (dense) | 768² matrix product, LU solve, 320² symmetric eigenproblem | 508.namd / 544.nab domain |
| opus | fp | `opus` (float build) | 40 s of stereo music at 128 kbit/s and 40 s of speech at 24 kbit/s, encoded and decoded | none (audio codec) |
| skcms | fp | `skia/modules/skcms` | 2048² image through four colour-space transforms (sRGB, Display P3, Rec. 2020 PQ and HLG) | 538.imagick domain |
| fft2d | fp | `fft2d` (Ooura) | 1024² real 2-D FFT and DCT, 65,536-point complex FFT | 549.fotonik3d / 554.roms domain |
| pffft | fp | `pffft` (scalar build) | real and complex FFTs of 256–16,384 points, convolution | none (audio DSP) |

Every program has a small driver in [`drivers/`](drivers) that builds its input (or reads the fixed inputs from
`prep.py`), runs a fixed task `scale` times, and prints its time and an FNV-1a checksum of the output. The two widths
must give the same checksum, which every run checks.

## Rules (the SPEC-style part)

- **Portable builds.** Hand-written SIMD and assembly are switched off in every library (`ZSTD_DISABLE_ASM`,
  `LIBYUV_DISABLE_X86`, `SKCMS_PORTABLE`, `PFFFT_SIMD_DISABLE`, `EIGEN_DONT_VECTORIZE`, dav1d and openh264 without
  their assembly, libjpeg-turbo without `WITH_SIMD`, Opus without its intrinsics…). Whatever is vectorized is
  vectorized by the compiler, which is the thing under test. (Chromium itself ships some of these libraries with
  hand-written SIMD, which the vector-width flag does not touch.)
- **One difference between the two builds:** `-mprefer-vector-width=256` or `=512`. Everything else is the same:
  Chromium's bundled clang 24, `-march=znver5 /O2 /MT /GS-`, the same sources, defines and link. `build.py` records
  the compiler, flags, source list and executable hashes in [`results/build.json`](results/build.json).
- **Run length.** Each program repeats its task so that one run takes about 5 s on a Zen 5 core. The repetition counts
  were chosen on the 256-bit build only ([`results/calibrate-*.jsonl`](results)).
- **Speed:** one copy pinned to logical CPU 2 (Zen 5) and, separately, CPU 12 (Zen 5c). **Rate:** 24 copies, one
  pinned to each logical CPU; the run time is the time until the last copy finishes. 4 repetitions of each, the two
  widths alternated (256 then 512, then 512 then 256: ABBA), with a 1 s pause before every run.
- **Score:** for each program the median of the per-repetition ratios t256 / t512 (> 1 means 512-bit is faster);
  group scores are geometric means, as in SPEC.
- **Energy:** RAPL counters through Windows Energy Meter, no elevation: the loaded core's channel in speed runs
  (`RAPL_Package0_Core1_CORE` for CPU 2, `Core10` for CPU 12) and the package channel in rate runs, integrated over
  each run window.
- **"Measured" vs "within noise":** a difference counts as measured only when every paired ratio is on the same side
  of 1.00 and the median is at least 1 % away from it.
- **Predictions first.** Per-program expected ratios with ranges were committed in
  [`predictions.json`](predictions.json) (commit `c1a7e41`) before any timed comparison.

**Disclosed deviation:** before the predictions were written, a correctness smoke test ran seven programs (sqlite,
lzma, zstd, brotli, zlib, fft2d, pffft) once at both widths at scale 1 (under 3.1 s each). Its purpose was to check
that the checksums agree, and they did. Its times were printed, so the predictions for those seven programs were not
written fully blind. All other comparisons were made only after the predictions were committed.

## Machine

ROG Zephyrus G16 (GA605WI), AMD Ryzen AI 9 HX 370 (Strix Point): CPUs 0–7 are Zen 5 (4 cores, 16 MiB L3), CPUs 8–23
are Zen 5c (8 cores, 8 MiB L3). AVX-512 runs on a 256-bit datapath (double pumping). 32 GB RAM, Windows 11 26300,
Balanced power scheme, AC power (every run records it).

## Reproduce

```powershell
# needs a Chromium checkout (CHROMIUM_SRC, default C:\src\chromium\src) and ffmpeg for the AV1 input
python prep.py                # fixed inputs + inputs.json
python build.py               # 17 programs x 2 widths -> <OUT>\w256, <OUT>\w512, build.json
python census.py              # static zmm/ymm instruction counts -> census.json
python run.py calibrate       # 256-bit only
python run.py speed 4
python run.py rate 4
python analyze.py collect     # copies logs and manifests into results\
python analyze.py             # summary.json, RESULTS.md, docs\charts\16-*.svg, 17-*.svg
```

`<OUT>` is `C:\z5-artifacts\cpu-suite` (or `Z5_SUITE_OUT`). Binaries and inputs are not in the repository.

## Files

| File | What |
|---|---|
| `harness.h` | shared timing, pinning, checksum and RNG for the drivers |
| `drivers/*.c, *.cc` | one driver per program |
| `build.py` | source lists (read from Chromium's own `BUILD.gn`/`.gni` files where possible), defines, compile and link |
| `prep.py` | fixed inputs: text-and-font corpus from the Chromium tree, AV1 clip, HarfBuzz test fonts and texts |
| `census.py` | static count of instructions that use zmm, ymm and xmm registers |
| `run.py` | calibrate, speed and rate modes with RAPL energy |
| `analyze.py` | paired ratios, geometric means, charts, `RESULTS.md` |
| `predictions.json` | pre-registered expectations |
| `remarks.py` | recompiles a program with `-Rpass=loop-vectorize` at both widths; per loop: vector width and interleave count (`results/remarks-*.json`) |
| `investigate/` | follow-up on the largest loss: PFFFT timed per transform size with the suite's own objects (`pffft_sizes.c`, `pffft_sizes.py`, chart 20) |
| `results/` | raw run logs (`speed.jsonl`, `rate.jsonl`), manifests, census |

## Licences

The suite's own files follow the repository's licences (see [`COPYRIGHT.md`](../../COPYRIGHT.md)). The programs are
built from Chromium's checkout and are not included here; each keeps its own licence: SQLite and LZMA SDK (public
domain), zstd and dav1d and openh264 and libyuv and Opus and skcms (BSD-style), brotli and HarfBuzz and libxml2 and
libxslt (MIT), zlib (zlib licence), libjpeg-turbo (IJG and BSD-style), Eigen (MPL 2.0), Ooura's FFT (permissive
notice), PFFFT (FFTPACK-style BSD).
