"""results.json schema validation, plan pre-registration integrity, report and privacy scrub."""
import copy
import json
import os
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from bench import report, schema

REPO = Path(__file__).resolve().parents[1]
PLAN = json.loads((REPO / "configs" / "plan.json").read_text(encoding="utf-8"))


def sample_results():
    metrics = {m["id"]: {"value": 10.0 + i, "n": 5, "why": None} for i, m in enumerate(PLAN["metrics"])}
    rnd = {"round": 0, "position": 0, "valid": True, "invalid_reasons": [], "phase_status": {"A": "ok"},
           "metrics": metrics, "supplementary": {}, "manifest": {"hashes": {"exe": "00"}}}
    cmp = {m["id"]: {"delta": 1.0, "delta_pct": 2.0, "ci95": [1.0, 3.0], "quality": "measured"} for m in PLAN["metrics"]}
    arms = {}
    for k, f in (("A", 1.0), ("B", 0.95), ("C", 1.1)):
        r = copy.deepcopy(rnd)
        for v in r["metrics"].values():
            v["value"] *= f
        arms[k] = {"label": k, "rounds": [r]}
    return {"schema_version": 1, "run_id": "t", "mode": "screening", "short": False, "etw": True,
            "plan_sha256": "ab", "aborted": None, "rounds": [{"round": 0, "order": ["A", "B", "C"]}],
            "arms": arms, "comparisons": {"B_vs_A": {"label": "x", "control_drift_pct": None, "metrics": cmp},
                                          "B_vs_C": {"label": "y", "metrics": copy.deepcopy(cmp)}},
            "verdict": {"pgo": "within noise"}}


class Schema(unittest.TestCase):
    def test_valid_document(self):
        d = sample_results()
        self.assertEqual(schema.validate(d), [])
        self.assertEqual(schema.check_plan_consistency(d, PLAN), [])

    def test_detects_problems(self):
        d = sample_results()
        d["arms"]["A"]["rounds"][0]["metrics"]["ipc_C"]["value"] = float("nan")   # NaN is never allowed
        d["comparisons"]["B_vs_A"]["metrics"]["ipc_C"]["quality"] = "great"
        del d["verdict"]
        d["mode"] = "whatever"
        errs = schema.validate(d)
        self.assertEqual(len(errs), 4, errs)
        del d["arms"]["B"]["rounds"][0]["metrics"]["ipc_C"]
        self.assertTrue(schema.check_plan_consistency(d, PLAN))


class Plan(unittest.TestCase):
    def test_plan_is_complete(self):
        ids = [m["id"] for m in PLAN["metrics"]]
        self.assertEqual(len(ids), len(set(ids)))
        for m in PLAN["metrics"]:
            self.assertIn(m["better"], ("higher", "lower", "info"), m["id"])
            self.assertIn("label", m, m["id"])
        self.assertIn(PLAN["primary_comparison"]["primary_endpoint"], ids)
        self.assertTrue(any(m.get("control") for m in PLAN["metrics"]))
        self.assertTrue({m["id"] for m in PLAN["metrics"] if m.get("control")} <=
                        {f"probe_{p}" for p in PLAN["work"]["probe_iterations"]})

    def test_every_metric_has_an_extractor(self):
        from bench import analyze
        reg = analyze.registry()
        self.assertEqual(sorted(reg), sorted(m["id"] for m in PLAN["metrics"]))


class Report(unittest.TestCase):
    def test_tables_and_charts(self):
        d = sample_results()
        md = report.results_md(d, PLAN, [])
        self.assertIn("| B vs A (Δ, %) |", md)
        self.assertEqual(md.count("\n| "), len(PLAN["metrics"]) + 4)   # header + metrics + census/top-down/GPU
        csv = report.results_csv(d, PLAN)
        self.assertEqual(len(csv.strip().splitlines()), len(PLAN["metrics"]) + 1)

    def test_charts_at_most_six_and_axes_from_zero(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            names = report.charts(sample_results(), PLAN, Path(tmp))
            self.assertLessEqual(len(names), 6)
            for n in names:
                root = ET.parse(Path(tmp) / n).getroot()
                ticks = [t.text for t in root.iter("{http://www.w3.org/2000/svg}text")
                         if t.get("text-anchor") == "middle" and t.text and t.text[0].isdigit()]
                self.assertEqual(ticks[0], "0", n)

    def test_nice_steps(self):
        self.assertEqual([report.nice_step(x) for x in (0.7, 3, 26, 240)], [1, 5, 50, 250])

    def test_scrub(self):
        home = os.path.expanduser("~")
        user = os.environ.get("USERNAME", "someone")
        s = report.scrub_text(f"{home}\\AppData x {user} y {os.environ.get('COMPUTERNAME', 'HOST')}")
        self.assertNotIn(home, s)
        self.assertNotIn(user, s)
        self.assertIn("%USERPROFILE%", s)


if __name__ == "__main__":
    unittest.main()


class TrafficRule(unittest.TestCase):
    def test_non_loopback_tcp_invalidates_only_with_proxy_flag(self):
        from bench.analyze import arm_validity
        tcp = {"non_loopback_tcp": [{"remote": "142.251.1.1", "port": 443, "first_qpc": 1}]}
        flag = PLAN["validity"]["arm_invalid_if_non_loopback_tcp_when_flag"]
        with_flag = {"argv_flags": ["--no-first-run", flag], "sysmon": tcp}
        without = {"argv_flags": ["--no-first-run"], "sysmon": tcp}   # run 20261209-144302 stays as analyzed
        clean = {"argv_flags": [flag], "sysmon": {"non_loopback_tcp": []}}
        self.assertTrue(any("non-loopback" in r for r in arm_validity(with_flag, None, PLAN)))
        self.assertEqual(arm_validity(without, None, PLAN), [])
        self.assertEqual(arm_validity(clean, None, PLAN), [])
