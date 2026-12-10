# Copyright and licensing

**Copyright © 2026 Peter Gabor Kosanyi.** All rights not granted below are reserved.

This repository is **source-available for non-commercial use**. You may read, run, rebuild, reproduce and modify it for personal use, research, education and other non-commercial purposes, provided you keep the copyright notice and the licence. **Commercial use requires a separate licence.** To request one, contact [@XEF2ZQ](https://github.com/XEF2ZQ) through GitHub.

| What | Licence | File |
|---|---|---|
| **Code and build configuration**: `build/` (scripts, GN args, patches), `tools/`, `benchmark/` (harness), `research/` source files, and everything else not listed below | **PolyForm Noncommercial 1.0.0** | [`LICENSE.md`](LICENSE.md) |
| **Documentation, charts and data**: every `*.md` file (except the licence files), `docs/` (including `docs/charts/*.svg`), `training/`, `benchmark/results/`, `benchmark/w512/results/`, and `research/**/*.json` / `*.jsonl` | **Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)** | [`LICENSE-DOCS.txt`](LICENSE-DOCS.txt) |

**Attribution** for documents, charts and data: *"Peter Gabor Kosanyi, thorium-z5, https://github.com/XEF2ZQ/thorium-z5, CC BY-NC 4.0"*, and indicate whether you made changes.

## Third-party material

- **Patches** (`build/patches/`) modify files of [Chromium](https://www.chromium.org/) (© The Chromium Authors) and [Thorium](https://github.com/Alex313031/thorium) (© Alex313031 and contributors). The unchanged upstream lines and context stay under their original **BSD-3-Clause** licences. Only the changes are covered by this repository's licence.
- **The CPU suite** (`research/cpu-suite/`) builds programs from a Chromium checkout (SQLite, LZMA SDK, zstd, brotli, zlib, HarfBuzz, libxml2, libxslt, dav1d, OpenH264, libjpeg-turbo, libyuv, Eigen, Opus, skcms, Ooura FFT, PFFFT). Their code is not included here and keeps its own licences. Only the drivers, build and analysis scripts are covered by this repository's licence.
- **Measured results** are facts, and anyone may cite them. The licences cover how they are expressed: the code, text, tables and charts.
- **Trademarks:** Chromium, Chrome, Thorium, AMD, Ryzen, Zen and Windows belong to their owners. This project is not affiliated with or endorsed by any of them.
- **No binaries, PGO profiles or Widevine components** are distributed here.

## Authorship

Developed by Peter Gabor Kosanyi with AI assistance (Claude, Anthropic). The commit history records this in its co-author trailers.
