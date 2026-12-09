"""ETW payload parsers and per-thread PMC attribution, on synthetic records."""
import struct
import unittest
import xml.etree.ElementTree as ET

from collectors import etw

N = len(etw.PMC_SET)


def cs(at, ts, cpu, new, old, base):
    at.cswitch(ts, cpu, new, old, [base * (i + 1) for i in range(N)])


class Parsers(unittest.TestCase):
    def test_cswitch(self):
        data = struct.pack("<IIbbbbbbbb", 1234, 5678, 0, 0, 0, 0, 0, 0, 5, 0) + b"\0" * 8
        self.assertEqual(etw.parse_cswitch(data), (1234, 5678, 5))

    def test_thread(self):
        self.assertEqual(etw.parse_thread(struct.pack("<II", 42, 4242) + b"\0" * 40), (42, 4242))

    def _process(self, version, sid):
        head = struct.pack("<Q", 0xFFFF) + struct.pack("<IIIi", 4000, 3000, 1, 259) + struct.pack("<Q", 0)
        if version >= 4:
            head += struct.pack("<I", 0)
        if sid:  # TOKEN_USER (2 pointers) + SID with 2 sub-authorities
            head += struct.pack("<QQ", 1, 0) + bytes([1, 2, 0, 0, 0, 0, 0, 5]) + struct.pack("<II", 21, 1001)
        else:
            head += struct.pack("<I", 0)
        cmd = '"C:\\x\\thorium.exe" --user-data-dir=C:\\udd'
        return head + b"thorium.exe\0" + cmd.encode("utf-16-le") + b"\0\0"

    def test_process_v4_with_and_without_sid(self):
        for v in (3, 4):
            for sid in (False, True):
                r = etw.parse_process(self._process(v, sid), v)
                self.assertEqual((r["pid"], r["ppid"], r["image"]), (4000, 3000, "thorium.exe"))
                self.assertIn("--user-data-dir=C:\\udd", r["cmd"])

    def test_profile_is_one_pmc_set_on_cswitch(self):
        root = ET.fromstring(etw.wprp_xml(etw.PMC_SET))
        ctrs = [c.get("Value") for c in root.iter("Counter")]
        self.assertEqual(ctrs, etw.PMC_SET)
        self.assertLessEqual(len(ctrs), 6)  # one set, no multiplexing
        self.assertEqual([e.get("Value") for e in root.iter("Event")], ["CSwitch"])
        self.assertEqual(len(set(etw.AUX_SET)), len(etw.AUX_SET))

    def test_pmc_config_event_defines_slot_order(self):
        names = ["FRRetiredBranches", "FRRetiredBranchesMispredicted", "ICFetch", "ICMiss", "InstructionRetired",
                 "TotalCycles"]   # data order observed on Windows 26300 for etw.PMC_SET
        data = struct.pack("<I", 6) + "".join(n + "\0" for n in names).encode("utf-16-le")
        self.assertEqual(etw.parse_pmc_config(data), names)
        self.assertEqual(etw.slot_order(names, etw.PMC_SET)[0], names)
        with self.assertRaises(ValueError):
            etw.slot_order(names[:5] + ["DcacheMisses"], etw.PMC_SET)
        with self.assertRaises(ValueError):
            etw.slot_order(None, etw.PMC_SET)


class Attribution(unittest.TestCase):
    def setUp(self):
        self.at = etw.Attributor(N, {"task": [(100, 200, "w1"), (200, 400, "w2")]}, ["ccx0", "ccx1"],
                                 lambda pid: "tree" if pid == 10 else None)
        self.at.thread(10, 5)   # browser thread
        self.at.thread(20, 6)   # unrelated thread

    def r(self):
        return self.at.results(etw.PMC_SET)

    def test_delta_goes_to_old_thread_and_is_prorated(self):
        cs(self.at, 50, 0, 5, 6, 0)        # thread 5 switched in at t=50, counters 0
        cs(self.at, 150, 0, 6, 5, 100)     # thread 5 out at t=150: 100 cycles over [50,150]
        w1 = self.r()["task"]["w1"]["tree"]["ccx0"]
        self.assertAlmostEqual(w1["TotalCycles"], 50.0)        # half of the interval lies inside w1
        self.assertAlmostEqual(w1["InstructionRetired"], 100.0)
        self.assertAlmostEqual(w1["run_ticks"], 50.0)
        self.assertNotIn("tree", self.r()["task"].get("w2", {}))

    def test_unrelated_and_idle_threads_not_counted(self):
        cs(self.at, 110, 1, 6, 0, 0)       # idle -> thread 6 on cpu 1
        cs(self.at, 190, 1, 0, 6, 80)      # thread 6 out (not target)
        cs(self.at, 195, 1, 5, 0, 90)      # idle out (old tid 0): ignored
        res = self.r()["task"]["w1"]
        self.assertEqual(res["tree"]["all"]["intervals"], 0)      # only the switch-in of thread 5 is counted
        self.assertEqual(res["tree"]["all"]["switch_ins"], 1)
        self.assertAlmostEqual(res["system"]["ccx1"]["TotalCycles"], 80.0)

    def test_split_across_windows_and_switch_ins(self):
        cs(self.at, 150, 1, 5, 6, 0)
        cs(self.at, 250, 1, 6, 5, 1000)
        r = self.r()["task"]
        self.assertAlmostEqual(r["w1"]["tree"]["ccx1"]["TotalCycles"], 500.0)
        self.assertAlmostEqual(r["w2"]["tree"]["ccx1"]["TotalCycles"], 500.0)
        self.assertEqual(r["w1"]["tree"]["all"]["switch_ins"], 1)

    def test_missing_pmc_and_negative_deltas_dropped(self):
        cs(self.at, 120, 0, 5, 6, 100)
        self.at.cswitch(130, 0, 6, 5, None)    # no PMC payload -> chain broken
        cs(self.at, 140, 0, 5, 6, 200)
        cs(self.at, 150, 0, 6, 5, 150)         # counters went backwards -> dropped
        self.assertEqual(self.at.stats["no_pmc"], 1)
        self.assertEqual(self.at.stats["negative_delta"], 1)
        tree = self.r()["task"]["w1"]["tree"]["all"]
        self.assertEqual((tree["intervals"], tree["TotalCycles"]), (0, 0.0))

    def test_records_before_first_pmc_on_a_cpu_are_startup(self):
        self.at.cswitch(10, 3, 5, 6, None)     # counters not yet programmed on CPU 3
        cs(self.at, 20, 3, 6, 5, 0)
        self.at.cswitch(30, 3, 5, 6, None)     # a real gap
        self.assertEqual((self.at.stats["no_pmc_startup"], self.at.stats["no_pmc"]), (1, 1))

    def test_tid_mismatch_counted(self):
        cs(self.at, 120, 0, 5, 6, 0)
        cs(self.at, 130, 0, 6, 7, 10)          # old tid 7 was not the thread switched in
        self.assertEqual(self.at.stats["tid_mismatch"], 1)


if __name__ == "__main__":
    unittest.main()
