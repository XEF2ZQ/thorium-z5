"""Structural validation of results.json (no third-party dependency).

A schema is a nested description: dict -> required keys, list[x] -> items, tuple -> allowed types, callable -> check.
"""
from __future__ import annotations

import math

NUM = (int, float)
OPT_NUM = (int, float, type(None))
OPT_STR = (str, type(None))
QUALITY_PREFIXES = ("measured", "within noise", "indicative", "informational", "N/A")


def _quality(v):
    return isinstance(v, str) and v.startswith(QUALITY_PREFIXES)


def _finite_or_none(v):
    return v is None or (isinstance(v, NUM) and not isinstance(v, bool) and math.isfinite(v))


def _ci(v):
    return v is None or (isinstance(v, list) and len(v) == 2 and all(_finite_or_none(x) for x in v))


METRIC_VALUE = {"value": _finite_or_none, "n": int, "why": OPT_STR}
COMPARISON = {"delta_pct": _finite_or_none, "ci95": _ci, "quality": _quality}
ROUND = {"round": int, "valid": bool, "invalid_reasons": [str], "phase_status": dict,
         "metrics": {"*": METRIC_VALUE}, "supplementary": dict, "manifest": {"hashes": (dict, type(None))}}
RESULTS = {
    "schema_version": int, "run_id": str, "mode": ("screening", "publication", "smoke"), "short": (bool, type(None)),
    "etw": (bool, type(None)), "plan_sha256": OPT_STR, "aborted": OPT_STR,
    "rounds": [{"round": int, "order": [str]}],
    "arms": {"*": {"label": str, "rounds": [ROUND]}},
    "comparisons": {"*": {"label": str, "metrics": {"*": COMPARISON}}},
    "verdict": {"pgo": str},
}


def validate(doc, schema=RESULTS, path="$"):
    """Return a list of error strings (empty = valid)."""
    errs = []
    if isinstance(schema, dict):
        if not isinstance(doc, dict):
            return [f"{path}: expected object, got {type(doc).__name__}"]
        if "*" in schema:
            for k, v in doc.items():
                errs += validate(v, schema["*"], f"{path}.{k}")
        for k, sub in schema.items():
            if k == "*":
                continue
            if k not in doc:
                errs.append(f"{path}: missing key '{k}'")
            else:
                errs += validate(doc[k], sub, f"{path}.{k}")
    elif isinstance(schema, list):
        if not isinstance(doc, list):
            return [f"{path}: expected array, got {type(doc).__name__}"]
        for i, item in enumerate(doc):
            errs += validate(item, schema[0], f"{path}[{i}]")
    elif isinstance(schema, tuple) and all(isinstance(s, str) for s in schema):
        if doc not in schema:
            errs.append(f"{path}: {doc!r} not in {schema}")
    elif isinstance(schema, tuple) or isinstance(schema, type):
        types = schema if isinstance(schema, tuple) else (schema,)
        if isinstance(doc, bool) and bool not in types:
            errs.append(f"{path}: unexpected boolean")
        elif not isinstance(doc, types):
            errs.append(f"{path}: expected {'/'.join(t.__name__ for t in types)}, got {type(doc).__name__}")
    elif callable(schema):
        if not schema(doc):
            errs.append(f"{path}: invalid value {doc!r}")
    return errs


def check_plan_consistency(doc, plan):
    """Every pre-registered metric appears for every arm round and in every comparison."""
    errs = []
    ids = [m["id"] for m in plan["metrics"]]
    for arm, a in doc.get("arms", {}).items():
        for r in a["rounds"]:
            missing = [i for i in ids if i not in r["metrics"]]
            if missing:
                errs.append(f"arm {arm} round {r['round']}: metrics missing {missing}")
    for k, c in doc.get("comparisons", {}).items():
        missing = [i for i in ids if i not in c["metrics"]]
        if missing:
            errs.append(f"comparison {k}: metrics missing {missing}")
    return errs
