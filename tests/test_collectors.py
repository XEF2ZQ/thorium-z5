"""Energy Meter maths, SIMD census classifier, and live smoke tests of the collectors (no elevation)."""
import shutil
import subprocess
import time
import unittest

from collectors import census, emi

J_PER_PWH = 3.6e-9


class EnergyMaths(unittest.TestCase):
    def series(self, watts=2.0, freq=10_000_000, seconds=10, period=1.0):
        samples, k = [], 0
        while k * period <= seconds:
            t = k * period
            samples.append((int(t * freq), {"Apu Power": (watts * t / J_PER_PWH, int(t * 1000))}))
            k += 1
        return emi.channel_series(samples, "Apu Power")

    def test_energy_in_window_is_power_times_time(self):
        s = self.series()
        self.assertAlmostEqual(emi.energy_in_window(s, 2 * 10**7, 5 * 10**7, 10**7), 6.0, places=6)
        self.assertAlmostEqual(emi.energy_in_window(s, int(2.5e7), int(3.25e7), 10**7), 1.5, places=6)

    def test_uncovered_window_is_none(self):
        s = self.series(seconds=3)
        self.assertIsNone(emi.energy_in_window(s, 0, 5 * 10**7, 10**7))

    def test_repeated_samples_without_update_are_dropped(self):
        samples = [(0, {"x": (0.0, 0)}), (5, {"x": (0.0, 0)}), (10, {"x": (1.0, 1000)})]
        self.assertEqual(len(emi.channel_series(samples, "x")), 2)


class Census(unittest.TestCase):
    def count(self, lines):
        c = dict.fromkeys(["total", "zmm", "ymm", "xmm_vector", "xmm_scalar_fp", "evex", "vex", "opmask"], 0)
        for raw, mn, ops in lines:
            census.classify(raw, mn, ops, c)
        return c

    def test_classification(self):
        c = self.count([
            ("62 f1 7c 48 58 c1", "vaddps", "zmm0, zmm0, zmm1"),          # EVEX zmm
            ("c5 fc 58 c1", "vaddps", "ymm0, ymm0, ymm1"),                 # VEX ymm
            ("f3 0f 58 c1", "addss", "xmm0, xmm1"),                        # legacy scalar fp
            ("66 0f 70 c1 00", "pshufd", "xmm0, xmm1, 0x0"),               # packed integer
            ("62 f1 7d 49 6f c1", "vmovdqa32", "zmm0 {k1}, zmm1"),         # masked
            ("48 89 c8", "mov", "rax, rcx"),
        ])
        self.assertEqual((c["total"], c["zmm"], c["ymm"], c["xmm_scalar_fp"], c["xmm_vector"]), (6, 2, 1, 1, 1))
        self.assertEqual((c["evex"], c["vex"], c["opmask"]), (2, 1, 1))


@unittest.skipUnless(emi.available_channels(), "no Energy Meter on this machine")
class EmiSmoke(unittest.TestCase):
    def test_sampler_reads_plausible_power(self):
        from bench import winproc as wp
        s = emi.EmiSampler(wp.qpc, period_s=0.25)
        self.assertTrue(s.ok)
        s.start()
        time.sleep(3.2)
        s.stop()
        samples = s.samples
        ser = emi.channel_series(samples, next(ch for ch in s.channels if ch.lower() == "apu power"))
        e = emi.energy_in_window(ser, ser[0][0], ser[-1][0], wp.QPC_FREQ)
        secs = (ser[-1][0] - ser[0][0]) / wp.QPC_FREQ
        self.assertGreater(secs, 1.0)
        self.assertTrue(0.3 < e / secs < 80, f"implausible APU power {e / secs:.2f} W")


class SystemSmoke(unittest.TestCase):
    def test_ccx_map(self):
        from bench.orchestrator import ccx_map
        cpus, l3 = ccx_map()
        self.assertEqual(len(cpus), len(set(range(len(cpus)))))
        self.assertTrue(set(cpus) <= {"ccx0", "ccx1", "other"})

    def test_job_object_contains_child(self):
        from bench import winproc as wp
        job = wp.Job()
        p = subprocess.Popen(["cmd", "/c", "ping -n 2 127.0.0.1 >NUL"])
        try:
            self.assertTrue(job.assign(p.pid))
            self.assertIn(p.pid, job.pids())
        finally:
            p.wait(10)
            job.close()

    @unittest.skipUnless(shutil.which("wpr"), "wpr.exe not found")
    def test_pmc_sources_available(self):
        from collectors import etw
        out = subprocess.run(["wpr", "-pmcsources"], capture_output=True, text=True, timeout=60).stdout
        for name in set(etw.PMC_SET) | set(etw.AUX_SET):
            self.assertRegex(out, rf"\b{name}\b")


if __name__ == "__main__":
    unittest.main()
