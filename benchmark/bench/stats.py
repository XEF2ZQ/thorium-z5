"""Metric formulas and the pre-registered noise rule (configs/plan.json -> statistics)."""
from __future__ import annotations

import math

import numpy as np

SEED = 20261209
N_BOOT = 10_000


# --- basic statistics ----------------------------------------------------------------------------------
def median(x):
    return float(np.median(np.asarray(x, dtype=float))) if len(x) else math.nan


def p95(x):
    """95th percentile, linear interpolation between order statistics (numpy 'linear')."""
    return float(np.percentile(np.asarray(x, dtype=float), 95)) if len(x) else math.nan


def ratio_of_sums(num, den, scale=1.0):
    d = float(np.sum(den))
    return math.nan if d == 0 else scale * float(np.sum(num)) / d


def ipc(instructions, cycles):
    """IPC = sum(instructions) / sum(cycles) (never the mean of per-task IPCs)."""
    return ratio_of_sums(instructions, cycles)


def mpki(events, instructions):
    """Events per 1,000 instructions = 1000 * sum(events) / sum(instructions)."""
    return ratio_of_sums(events, instructions, 1000.0)


def mispredict_pct(mispredicts, branches):
    return ratio_of_sums(mispredicts, branches, 100.0)


def missed_frames_pct(deltas, factor=1.5):
    """Share of frame intervals longer than factor x the median interval (a missed vsync)."""
    d = np.asarray(deltas, dtype=float)
    if not len(d):
        return math.nan
    return 100.0 * float(np.mean(d > factor * np.median(d)))


def inp_p95(durations, n_interactions, floor_ms=16.0):
    """P95 over all dispatched interactions; those without an Event Timing entry count as floor_ms."""
    vals = list(durations) + [floor_ms] * max(0, n_interactions - len(durations))
    return p95(vals) if vals else math.nan


def throughput(work_ms):
    """Tasks per second from per-task work time (ms): 1000 / median."""
    m = median(work_ms)
    return math.nan if not m or math.isnan(m) else 1000.0 / m


# --- comparisons ---------------------------------------------------------------------------------------------
def pct_better(ref, new, better):
    """Direction-aware % difference of `new` vs `ref`: positive always means `new` is better."""
    if ref is None or new is None or ref == 0 or math.isnan(ref) or math.isnan(new):
        return math.nan
    if better == "higher":
        return 100.0 * (new - ref) / abs(ref)
    if better == "lower":
        return 100.0 * (ref - new) / abs(ref)
    return 100.0 * (new - ref) / abs(ref)  # informational metrics: plain relative difference


def abs_better(ref, new, better):
    """Direction-aware absolute difference (for metrics compared in percentage points)."""
    if ref is None or new is None or math.isnan(ref) or math.isnan(new):
        return math.nan
    return (new - ref) if better == "higher" else (ref - new)


def bootstrap_ci(ref_tasks, new_tasks, stat, better, absolute=False, n=N_BOOT, seed=SEED, alpha=0.05):
    """Percentile bootstrap CI of the direction-aware difference stat(new) vs stat(ref).

    ref_tasks / new_tasks are lists of task records (any object); `stat` maps a list of records to a
    float. Each arm is resampled independently (screening mode: within-run task samples).
    """
    rng = np.random.default_rng(seed)
    a, b = list(ref_tasks), list(new_tasks)
    if len(a) < 2 or len(b) < 2:
        return (math.nan, math.nan)
    diff = abs_better if absolute else pct_better
    out = np.empty(n)
    ia = rng.integers(0, len(a), size=(n, len(a)))
    ib = rng.integers(0, len(b), size=(n, len(b)))
    for k in range(n):
        out[k] = diff(stat([a[i] for i in ia[k]]), stat([b[i] for i in ib[k]]), better)
    out = out[~np.isnan(out)]
    if not len(out):
        return (math.nan, math.nan)
    return (float(np.percentile(out, 100 * alpha / 2)), float(np.percentile(out, 100 * (1 - alpha / 2))))


def paired_ci(diffs, n=N_BOOT, seed=SEED, alpha=0.05):
    """Publication mode: median of per-round paired differences and its bootstrap CI."""
    d = np.asarray([x for x in diffs if not math.isnan(x)], dtype=float)
    if len(d) < 2:
        return (median(d) if len(d) else math.nan, (math.nan, math.nan))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n, len(d)))
    meds = np.median(d[idx], axis=1)
    return (float(np.median(d)), (float(np.percentile(meds, 100 * alpha / 2)),
                                  float(np.percentile(meds, 100 * (1 - alpha / 2)))))


def quality(delta, ci, n_ref, n_new, min_effect, control_drift=None, drift_exempt=False):
    """Pre-registered noise rule -> 'measured' / 'within noise' / 'indicative only (n<3)'."""
    if delta is None or math.isnan(delta):
        return "N/A"
    if n_ref < 3 or n_new < 3:
        return "indicative only (n<3)"
    lo, hi = ci
    if math.isnan(lo) or math.isnan(hi):
        return "within noise"
    excludes_zero = lo > 0 or hi < 0
    if not (excludes_zero and abs(delta) >= min_effect):
        return "within noise"
    if control_drift is not None and not drift_exempt and abs(delta) <= control_drift:
        return "within noise (control drift)"
    return "measured"
