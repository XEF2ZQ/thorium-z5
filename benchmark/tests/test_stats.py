"""Unit tests for every metric formula and the pre-registered noise rule."""
import math
import unittest

from bench import stats as st


class Formulas(unittest.TestCase):
    def test_median_p95(self):
        self.assertEqual(st.median([3, 1, 2]), 2.0)
        self.assertEqual(st.median([1, 2, 3, 4]), 2.5)
        # numpy 'linear': rank 0.95*(n-1) = 18.05 over 1..20 -> 19.05
        self.assertAlmostEqual(st.p95(list(range(1, 21))), 19.05)
        self.assertTrue(math.isnan(st.median([])))

    def test_ratio_metrics_are_ratios_of_sums(self):
        ins, cyc = [100, 300], [100, 100]
        self.assertAlmostEqual(st.ipc(ins, cyc), 2.0)          # not mean(1, 3) == 2 by coincidence:
        self.assertAlmostEqual(st.ipc([100, 300], [50, 200]), 400 / 250)  # mean of ratios would be 1.75
        self.assertAlmostEqual(st.mpki([5, 15], [1000, 9000]), 2.0)
        self.assertAlmostEqual(st.mispredict_pct([1, 3], [100, 100]), 2.0)
        self.assertTrue(math.isnan(st.ipc([1], [0])))

    def test_missed_frames(self):
        d = [16.7] * 18 + [33.4, 50.0]
        self.assertAlmostEqual(st.missed_frames_pct(d), 10.0)
        self.assertEqual(st.missed_frames_pct([16.7] * 10), 0.0)

    def test_inp_floor_for_unreported_interactions(self):
        # 7 interactions dispatched, 2 reported (Event Timing reports only >= 16 ms) -> 5 at 16 ms floor
        v = st.inp_p95([200.0, 40.0], 7)
        self.assertAlmostEqual(v, st.p95([200, 40, 16, 16, 16, 16, 16]))

    def test_throughput(self):
        self.assertAlmostEqual(st.throughput([500, 400, 600]), 2.0)

    def test_direction_aware_percent(self):
        self.assertAlmostEqual(st.pct_better(100, 90, "lower"), 10.0)     # time down = better
        self.assertAlmostEqual(st.pct_better(100, 110, "lower"), -10.0)
        self.assertAlmostEqual(st.pct_better(10, 11, "higher"), 10.0)     # score up = better
        self.assertAlmostEqual(st.abs_better(5.0, 3.0, "lower"), 2.0)
        self.assertTrue(math.isnan(st.pct_better(0, 1, "lower")))


class Statistics(unittest.TestCase):
    def test_bootstrap_detects_clear_difference(self):
        ref = [100 + (i % 5) for i in range(30)]
        new = [90 + (i % 5) for i in range(30)]
        lo, hi = st.bootstrap_ci(ref, new, st.median, "lower", n=2000)
        self.assertGreater(lo, 5)
        self.assertLess(hi, 15)

    def test_bootstrap_is_deterministic(self):
        a, b = list(range(10)), list(range(1, 11))
        self.assertEqual(st.bootstrap_ci(a, b, st.median, "higher", n=500),
                         st.bootstrap_ci(a, b, st.median, "higher", n=500))

    def test_paired(self):
        med, (lo, hi) = st.paired_ci([2.0, 3.0, 2.5, 2.2, 2.8], n=2000)
        self.assertAlmostEqual(med, 2.5)
        self.assertTrue(lo <= med <= hi)

    def test_noise_rule(self):
        self.assertEqual(st.quality(5.0, (2.0, 8.0), 10, 10, 1.0), "measured")
        self.assertEqual(st.quality(5.0, (-1.0, 8.0), 10, 10, 1.0), "within noise")     # CI spans 0
        self.assertEqual(st.quality(0.5, (0.2, 0.8), 10, 10, 1.0), "within noise")      # below min effect
        self.assertEqual(st.quality(5.0, (2.0, 8.0), 2, 10, 1.0), "indicative only (n<3)")
        self.assertEqual(st.quality(5.0, (2.0, 8.0), 10, 10, 1.0, control_drift=6.0), "within noise (control drift)")
        self.assertEqual(st.quality(5.0, (2.0, 8.0), 10, 10, 1.0, control_drift=6.0, drift_exempt=True), "measured")
        self.assertEqual(st.quality(math.nan, (1, 2), 10, 10, 1.0), "N/A")


if __name__ == "__main__":
    unittest.main()
