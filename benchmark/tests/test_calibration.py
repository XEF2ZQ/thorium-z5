"""Counter-calibration rule: median over repetitions, tolerance unchanged."""
import json
import unittest
from pathlib import Path

from bench.orchestrator import check_calibration

TOL = json.loads((Path(__file__).resolve().parents[1] / "configs" / "plan.json").read_text(encoding="utf-8"))["calibration"]


def cal(loop_ins_factors, random_ins_factor=1.004):
    runs, whole = [], {}
    k = 0
    for f in loop_ins_factors:
        for mode in ("loop", "random", "icache"):
            k += 1
            if mode == "loop":
                e = {"n": 3e9, "loop_instructions": 6e9, "loop_branches": 3e9}
                w = {"InstructionRetired": 6e9 * f, "FRRetiredBranches": 3e9 * 1.001, "TotalCycles": 3e9,
                     "FRRetiredBranchesMispredicted": 2e5, "ICMiss": 2e5, "ICFetch": 5e6}
            elif mode == "random":
                e = {"n": 3e8, "loop_instructions": 4.05e9, "loop_branches": 6e8}
                w = {"InstructionRetired": 4.05e9 * random_ins_factor, "FRRetiredBranches": 6e8 * 1.01,
                     "TotalCycles": 5e9, "FRRetiredBranchesMispredicted": 1.5e8, "ICMiss": 3e5, "ICFetch": 7e6}
            else:
                e = {"n": 1e4}
                w = {"InstructionRetired": 2.2e9, "FRRetiredBranches": 7e7, "TotalCycles": 1.7e9,
                     "FRRetiredBranchesMispredicted": 2e7, "ICMiss": 2.2e7, "ICFetch": 2.6e8}
            runs.append({"mode": mode, "expected": e})
            whole[f"calib{k}"] = w
    return {"sets": {"main": {"runs": runs, "whole": whole, "stats": {"cswitch": 1000, "no_pmc": 0},
                              "header": {"events_lost": 0, "buffers_lost": 0}}}}


class Calibration(unittest.TestCase):
    def test_one_transient_burst_does_not_decide(self):
        r = check_calibration(cal([1.004, 1.026, 1.003]), TOL)
        self.assertTrue(r["ok"], r["failures"])
        self.assertEqual(r["summary"]["loop"]["reps_instr_err_pct"], [0.4, 2.6, 0.3])

    def test_persistent_error_fails(self):
        r = check_calibration(cal([1.03, 1.026, 1.004]), TOL)
        self.assertFalse(r["ok"])
        self.assertTrue(any("loop instructions" in f for f in r["failures"]))

    def test_wrong_slot_mapping_fails(self):
        r = check_calibration(cal([1e-5, 1e-5, 1e-5]), TOL)
        self.assertFalse(r["ok"])

    def test_plan_asks_for_repetitions(self):
        self.assertGreaterEqual(TOL["repetitions"], 3)
        self.assertEqual(TOL["instr_tolerance"], 0.02)


if __name__ == "__main__":
    unittest.main()
