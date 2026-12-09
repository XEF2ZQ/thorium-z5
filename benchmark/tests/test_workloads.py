"""Reference checksums of the generated workloads, the local server, and per-workload browser smoke tests.

The browser smoke tests launch arm B on a disposable profile (short work, no ETW). They take ~2 minutes
and are skipped unless Z5_BROWSER_SMOKE=1, so `python -m bench test` stays fast.
"""
import json
import os
import struct
import unittest
import urllib.request
from pathlib import Path

from workloads import generate as g

MANIFEST = g.ASSETS / "manifest.json"


class References(unittest.TestCase):
    def test_wasm_closed_form_matches_brute_force(self):
        for n in (0, 1, 2, 7, 64, 1000):
            lanes = [1, 2, 3, 4]
            for _ in range(n):
                lanes = [(1664525 * v + 1013904223) & g.MASK for v in lanes]
            self.assertEqual(g.wasm_expected(n), g.s32(lanes[0] ^ lanes[1] ^ lanes[2] ^ lanes[3]), n)

    def test_fnv_utf16(self):
        self.assertEqual(g.fnv1a_utf16(""), 0x811C9DC5)
        self.assertEqual(g.fnv1a_utf16("a"), ((0x811C9DC5 ^ 0x61) * 0x01000193) & g.MASK)

    def test_s32(self):
        self.assertEqual(g.s32(0xFFFFFFFF), -1)
        self.assertEqual(g.s32(5), 5)

    def test_wasm_module_header(self):
        m = g.wasm_module()
        self.assertEqual(m[:8], b"\0asm" + struct.pack("<I", 1))

    def test_table_and_thrash_references(self):
        t = g.table_expected()
        self.assertEqual(len(t["first20_asc"]), 20)
        self.assertNotEqual(t["first20_asc"], t["first20_desc"])
        self.assertEqual(g.thrash_expected(), sum(50 + (i * k) % 200 for k in range(g.THRASH_PASSES)
                                                  for i in range(g.THRASH_BOXES)))

    @unittest.skipUnless(MANIFEST.exists(), "assets not generated (python -m bench prepare)")
    def test_manifest_matches_generators(self):
        ref = json.loads(MANIFEST.read_text(encoding="utf-8"))["ref"]
        self.assertEqual(ref["wasm"]["expected"], g.wasm_expected(ref["wasm"]["n"]))
        self.assertEqual(ref["table"], g.table_expected())


@unittest.skipUnless(MANIFEST.exists(), "assets not generated")
class ServerSmoke(unittest.TestCase):
    def test_serves_local_files_on_loopback_only(self):
        from bench.server import Server
        s = Server()
        try:
            self.assertEqual(s.httpd.server_address[0], "127.0.0.1")
            for path in ("/static/probes.html", "/static/table.html", "/assets/kernel.wasm"):
                with urllib.request.urlopen(s.url(path), timeout=10) as r:
                    self.assertEqual(r.status, 200)
                    self.assertGreater(len(r.read()), 100)
            req = urllib.request.Request(s.url("/assets/h264_1080p60.mp4"), headers={"Range": "bytes=0-99"})
            with urllib.request.urlopen(req, timeout=10) as r:
                self.assertEqual((r.status, len(r.read())), (206, 100))
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen(s.url("/static/../bench/server.py"), timeout=10)
            log = s.take_log()
            self.assertTrue(all(e["client"] == "127.0.0.1" for e in log))
        finally:
            s.stop()


@unittest.skipUnless(os.environ.get("Z5_BROWSER_SMOKE") == "1", "set Z5_BROWSER_SMOKE=1 to launch a browser")
class BrowserSmoke(unittest.TestCase):
    """Each workload phase and the non-elevated collectors (EMI, SysMon, job accounting) on arm B."""

    def test_all_phases_short(self):
        from bench import analyze
        from bench.orchestrator import Run
        raw = Run(["B"], short=True, etw_on=False, wait_between=False).execute()
        res = analyze.analyze_run(Path(raw).parent, write=True)
        r = res["arms"]["B"]["rounds"][0]
        self.assertTrue(r["valid"], r["invalid_reasons"])
        self.assertEqual(r["phase_status"], {p: "ok" for p in "ABCDEF"})
        self.assertEqual(res["schema_errors"], [])
        for mid in ("speedometer_score", "render_throughput", "probe_json", "probe_ctl_sha256",
                    "video_dropped_pct_1080p", "energy_j_per_task_C"):
            self.assertIsNotNone(r["metrics"][mid]["value"], mid)


if __name__ == "__main__":
    unittest.main()
