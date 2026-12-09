"""Windows Energy Meter (EMI) sampler via PDH raw counters, plus window integration.

Units, verified on this machine (see DECISIONS.md): '\\Energy Meter(*)\\Energy' raw value is
cumulative energy in picowatt-hours; '\\Energy Meter(*)\\Time' is the channel's timestamp in ms.
Channel names are the EMI provider's (e.g. 'APU Power', 'CPU Power', 'GPU Power',
'RAPL_Package0_PKG'). These are SoC/package telemetry channels, never whole-laptop energy.
"""
from __future__ import annotations

import bisect
import ctypes
from ctypes import wintypes
import threading
import time

pdh = ctypes.WinDLL("pdh")
PWH_TO_J = 3.6e-9  # 1 pWh = 3.6e-9 J


class PDH_RAW_COUNTER(ctypes.Structure):
    _fields_ = [("CStatus", wintypes.DWORD), ("TimeStamp", wintypes.FILETIME),
                ("FirstValue", ctypes.c_int64), ("SecondValue", ctypes.c_int64), ("MultiCount", wintypes.DWORD)]


pdh.PdhOpenQueryW.argtypes = [wintypes.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
pdh.PdhAddEnglishCounterW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_void_p,
                                      ctypes.POINTER(ctypes.c_void_p)]
pdh.PdhCollectQueryData.argtypes = [ctypes.c_void_p]
pdh.PdhGetRawCounterValue.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD),
                                      ctypes.POINTER(PDH_RAW_COUNTER)]
pdh.PdhCloseQuery.argtypes = [ctypes.c_void_p]
pdh.PdhExpandWildCardPathW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p,
                                       ctypes.POINTER(wintypes.DWORD), wintypes.DWORD]

CHANNELS = ["APU Power", "CPU Power", "GPU Power", "RAPL_Package0_PKG", "System Power", "Socket Power"]


def available_channels() -> list[str]:
    size = wintypes.DWORD(0)
    pdh.PdhExpandWildCardPathW(None, "\\Energy Meter(*)\\Energy", None, ctypes.byref(size), 0)
    if not size.value:
        return []
    buf = ctypes.create_unicode_buffer(size.value + 2)
    if pdh.PdhExpandWildCardPathW(None, "\\Energy Meter(*)\\Energy", buf, ctypes.byref(size), 0):
        return []
    paths = [p for p in ctypes.wstring_at(ctypes.addressof(buf), size.value).split("\x00") if p]
    names = [p.split("(", 1)[1].rsplit(")", 1)[0] for p in paths]
    return [n for n in names if n.lower() != "_total"]


class EmiSampler:
    """Background sampler. samples: [(qpc, {channel: (energy_pwh, time_ms)})]."""

    def __init__(self, qpc_fn, period_s=0.25, channels=None):
        self.qpc = qpc_fn
        self.period = period_s
        avail = {c.lower(): c for c in available_channels()}
        want = channels or CHANNELS
        self.channels = [avail[c.lower()] for c in want if c.lower() in avail]
        self.samples = []
        self._stop = threading.Event()
        self.query = ctypes.c_void_p()
        self.counters = {}
        if self.channels and pdh.PdhOpenQueryW(None, None, ctypes.byref(self.query)) == 0:
            for c in self.channels:
                he, ht = ctypes.c_void_p(), ctypes.c_void_p()
                if pdh.PdhAddEnglishCounterW(self.query, f"\\Energy Meter({c})\\Energy", None, ctypes.byref(he)) == 0 \
                        and pdh.PdhAddEnglishCounterW(self.query, f"\\Energy Meter({c})\\Time", None, ctypes.byref(ht)) == 0:
                    self.counters[c] = (he, ht)
        self.thread = threading.Thread(target=self._run, daemon=True)

    @property
    def ok(self) -> bool:
        return bool(self.counters)

    def sample(self):
        if pdh.PdhCollectQueryData(self.query) != 0:
            return None
        t = self.qpc()
        vals = {}
        for c, (he, ht) in self.counters.items():
            re, rt = PDH_RAW_COUNTER(), PDH_RAW_COUNTER()
            if pdh.PdhGetRawCounterValue(he, None, ctypes.byref(re)) == 0 and \
                    pdh.PdhGetRawCounterValue(ht, None, ctypes.byref(rt)) == 0:
                vals[c] = (re.FirstValue, rt.FirstValue)
        return (t, vals)

    def _run(self):
        while not self._stop.is_set():
            s = self.sample()
            if s:
                self.samples.append(s)
            self._stop.wait(self.period)

    def start(self):
        if self.ok:
            self.thread.start()
        return self

    def stop(self):
        self._stop.set()
        if self.thread.is_alive():
            self.thread.join(5)
        if self.query:
            pdh.PdhCloseQuery(self.query)
            self.query = ctypes.c_void_p()


def channel_series(samples, channel):
    """[(qpc, energy_J, time_ms)] for one channel, keeping only samples where the channel updated."""
    out = []
    last_t = None
    for q, vals in samples:
        if channel not in vals:
            continue
        e, tm = vals[channel]
        if tm != last_t:
            out.append((q, e * PWH_TO_J, tm))
            last_t = tm
    return out


def energy_in_window(series, q0, q1, qpc_freq):
    """Energy (J) in [q0, q1] using the channel's own millisecond clock and linear interpolation.

    Each sample is placed on the QPC axis at the time it was read; the energy between two reads is
    attributed uniformly over that interval. Returns None if the window is not covered.
    """
    if len(series) < 2 or q0 < series[0][0] or q1 > series[-1][0] or q1 <= q0:
        return None
    qs = [s[0] for s in series]

    def at(q):
        i = bisect.bisect_right(qs, q) - 1
        i = min(max(i, 0), len(series) - 2)
        (qa, ea, _), (qb, eb, _) = series[i], series[i + 1]
        return ea + (eb - ea) * (q - qa) / (qb - qa) if qb > qa else ea

    return at(q1) - at(q0)
