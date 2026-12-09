# Thorium Zen 5 build report

Finished 2026-12-09T05:01:36+01:00.

## Result
- Portable browser: `C:\z5-artifacts\Thorium-Z5` (start with the **Thorium Z5** desktop shortcut or `C:\z5-artifacts\Thorium-Z5\launch-thorium-z5.ps1`). Profile folder: `C:\z5-artifacts\profile`. The installed Thorium and its profile were not touched.
- Version: 159.0.8154.74
- PGO profile: OWN TRAINING v2 (validated: pilot gate + 20 profile quality gates; train2\gates.json) (489592392 bytes, sha256 ae49c3b8ab948f0b572983e0cad357aeaab2a6d89e2cab57f08663a096755a57)
- Scenario weights: {'S1': 8, 'S2': 7, 'S3': 1, 'S4': 11, 'S5': 8, 'S6': 8}
- Package: file-type layout, 0.74 GiB, smoke test {'data_url': {'exit': 0, 'dom_seen': True, 'ok': True}, 'local_file': {'exit': 0, 'dom_seen': True, 'ok': True}}
- Desktop shortcuts: created

## Versions
- Thorium 6ccaf073b2d8f7a5d8265355651e1c0ac429124a (gz83/thorium), Chromium 159.0.8154.74 (56b8dfb1212020fb234dd3e7f006197e4f520d06), LLVM c3223914b50811fb3be915840f06456acb83d096

## Build configuration
- `-march=znver5 -mprefer-vector-width=256` through Thorium's GN SIMD policy (profile `znver5`); 12 runtime-dispatched targets keep their own /arch flags.
- ThinLTO + PGO (final). Optimization levels as upstream Chromium + Thorium's x64 policy (-O2; -O3 only where Chromium's optimize_speed opts in: V8, zlib, Opus, PartitionAlloc, ...).
- Intel Jcc-erratum branch padding removed for znver5 (see DECISIONS.md D2).
- Final link memory limits added: none

## Validation (the only tests run)
- check_simd.py: {'exit': 0, 'output': 'Host: Windows AMD64\nThorium profile: znver5\n[PASS] AMD CPUID family 0x1A\n[PASS] SSE3\n[PASS] AVX with operating-system state support\n[PASS] AVX2\n[PASS] FMA\n[PASS] F16C\n[PASS] AVX-512 Foundation\n[PASS] AVX-512 Conflict Detection\n[PASS] AVX-512 Vector Length\n[PASS] AVX-512 Byte and Word\n[PASS] AVX-512 Doubleword and Quadword\nSUPPORTED: this machine can run the znver5 build.'}
- Compile-flag audit (final): {'pass': 42}; profile-use flag on sampled compiles: 42/42
- Headless smoke in build dir: {'data_url': {'exit': 0, 'dom_seen': True, 'ok': True}, 'local_file': {'exit': 0, 'dom_seen': True, 'ok': True}}
- AVX-512 instructions in chrome.dll (informational): {'skipped': 'llvm-objdump not found'}

## Training
- attempt v2: ~120 min of sessions (see TRAINING_REPORT.md section 6), gates all_pass=True; totals {'S1': 197393625402, 'S2': 124749658018, 'S3': 645794704572, 'S4': 60175602170, 'S5': 51693101873, 'S6': 26685264899}

## CCX topology (from preflight)
- CCX0 L3 16 MiB mask 0xFF; CCX1 L3 8 MiB mask 0xFFFF00

## Decisions and deviations
See `DECISIONS.md` (D1-D19) for every deviation from the prompt and why.

## Optional experiments NOT performed
- Battery drain A/B: launcher modes auto vs ccx1 vs ccx0 on a fixed scroll script.
- Battery/perf A/B: this build vs the official Thorium AVX2 release.
- Removing Thorium's remaining unmeasured ThinLTO -mllvm flags (import-hot-multiplier, gvn-hoist/sink, ...).
- Clang 23 toolchain trial; Linux build with BOLT/Propeller.

## Rebuild
A newer Thorium/Chromium needs a new sync, a new profile (profiles are commit-specific) and both builds again.
