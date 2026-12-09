"""ETW hardware-counter collection (WPR) and a streaming ETL parser (ctypes, no dependencies).

Collection: one WPR profile, NT Kernel Logger, keywords ProcessThread + CSwitch, six PMC sources
attached to the CSwitch event (no multiplexing: 6 = the machine's maximum selectable sources).

Attribution: each CSwitch carries the per-CPU running counter values at the switch. The delta
between two consecutive CSwitch events on the same CPU is what the CPU executed in between, and it
belongs to the thread that was switched OUT by the later event (OldThreadId). Thread -> process
comes from Thread DCStart/Start events; process identity (image, command line) from Process events.
Deltas are pro-rated into time windows by overlap.
"""
from __future__ import annotations

import bisect
import ctypes
from ctypes import wintypes
from dataclasses import dataclass, field
import struct
import subprocess
from pathlib import Path
import uuid

PMC_SET = ["TotalCycles", "InstructionRetired", "FRRetiredBranches", "FRRetiredBranchesMispredicted",
           "ICMiss", "ICFetch"]
AUX_SET = ["TotalCycles", "InstructionRetired", "IcacheMisses", "ICMiss", "FRRetiredx86Instructions",
           "DcacheMisses"]

WPR = r"C:\Windows\System32\wpr.exe"


def wprp_xml(counters: list[str], name: str = "Z5PMC") -> str:
    ctr = "\n".join(f'        <Counter Value="{c}"/>' for c in counters)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<WindowsPerformanceRecorder Version="1.0" Author="z5-bench" Comments="CSwitch + PMC, no multiplexing">
  <Profiles>
    <SystemCollector Id="SC_{name}" Name="NT Kernel Logger">
      <BufferSize Value="1024"/>
      <Buffers Value="256"/>
    </SystemCollector>
    <SystemProvider Id="SP_{name}">
      <Keywords>
        <Keyword Value="ProcessThread"/>
        <Keyword Value="CSwitch"/>
      </Keywords>
    </SystemProvider>
    <HardwareCounter Id="HC_{name}">
      <Counters>
{ctr}
      </Counters>
      <Events>
        <Event Value="CSwitch"/>
      </Events>
    </HardwareCounter>
    <Profile Id="{name}.Verbose.File" Name="{name}" Description="z5-bench {name}" LoggingMode="File" DetailLevel="Verbose">
      <Collectors>
        <SystemCollectorId Value="SC_{name}">
          <SystemProviderId Value="SP_{name}"/>
          <HardwareCounterId Value="HC_{name}"/>
        </SystemCollectorId>
      </Collectors>
    </Profile>
  </Profiles>
</WindowsPerformanceRecorder>
"""


def write_profile(path: Path, counters: list[str], name: str = "Z5PMC") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(wprp_xml(counters, name), encoding="utf-8")
    return path


def wpr(*args, timeout=600) -> dict:
    r = subprocess.run([WPR, *args], capture_output=True, text=True, errors="replace", timeout=timeout)
    return {"args": list(args), "rc": r.returncode, "out": (r.stdout + r.stderr).strip()[-4000:]}


def start(profile: Path, name: str, tempdir: Path) -> dict:
    tempdir.mkdir(parents=True, exist_ok=True)
    return wpr("-start", f"{profile}!{name}", "-filemode", "-recordtempto", str(tempdir))


def stop(etl: Path) -> dict:
    etl.parent.mkdir(parents=True, exist_ok=True)
    return wpr("-stop", str(etl), "-skipPdbGen")


def cancel() -> dict:
    return wpr("-cancel")


# ---------------------------------------------------------------------------
# ETL reading
# ---------------------------------------------------------------------------
class TIME_ZONE_INFORMATION(ctypes.Structure):
    _fields_ = [("Bias", wintypes.LONG), ("StandardName", wintypes.WCHAR * 32),
                ("StandardDate", wintypes.WORD * 8), ("StandardBias", wintypes.LONG),
                ("DaylightName", wintypes.WCHAR * 32), ("DaylightDate", wintypes.WORD * 8),
                ("DaylightBias", wintypes.LONG)]


class TRACE_LOGFILE_HEADER(ctypes.Structure):
    _fields_ = [("BufferSize", wintypes.ULONG), ("Version", wintypes.ULONG),
                ("ProviderVersion", wintypes.ULONG), ("NumberOfProcessors", wintypes.ULONG),
                ("EndTime", ctypes.c_int64), ("TimerResolution", wintypes.ULONG),
                ("MaximumFileSize", wintypes.ULONG), ("LogFileMode", wintypes.ULONG),
                ("BuffersWritten", wintypes.ULONG), ("StartBuffers", wintypes.ULONG),
                ("PointerSize", wintypes.ULONG), ("EventsLost", wintypes.ULONG),
                ("CpuSpeedInMHz", wintypes.ULONG), ("LoggerName", ctypes.c_void_p),
                ("LogFileName", ctypes.c_void_p), ("TimeZone", TIME_ZONE_INFORMATION),
                ("BootTime", ctypes.c_int64), ("PerfFreq", ctypes.c_int64), ("StartTime", ctypes.c_int64),
                ("ReservedFlags", wintypes.ULONG), ("BuffersLost", wintypes.ULONG)]


class EVENT_TRACE(ctypes.Structure):
    _fields_ = [("Header", ctypes.c_uint8 * 48), ("InstanceId", wintypes.ULONG),
                ("ParentInstanceId", wintypes.ULONG), ("ParentGuid", ctypes.c_uint8 * 16),
                ("MofData", ctypes.c_void_p), ("MofLength", wintypes.ULONG), ("ClientContext", wintypes.ULONG)]


EVENT_RECORD_CALLBACK = ctypes.WINFUNCTYPE(None, ctypes.c_void_p)
BUFFER_CALLBACK = ctypes.WINFUNCTYPE(wintypes.ULONG, ctypes.c_void_p)


class EVENT_TRACE_LOGFILEW(ctypes.Structure):
    _fields_ = [("LogFileName", wintypes.LPWSTR), ("LoggerName", wintypes.LPWSTR),
                ("CurrentTime", ctypes.c_int64), ("BuffersRead", wintypes.ULONG),
                ("ProcessTraceMode", wintypes.ULONG), ("CurrentEvent", EVENT_TRACE),
                ("LogfileHeader", TRACE_LOGFILE_HEADER), ("BufferCallback", BUFFER_CALLBACK),
                ("BufferSize", wintypes.ULONG), ("Filled", wintypes.ULONG), ("EventsLost", wintypes.ULONG),
                ("EventRecordCallback", EVENT_RECORD_CALLBACK), ("IsKernelTrace", wintypes.ULONG),
                ("Context", ctypes.c_void_p)]


assert ctypes.sizeof(TRACE_LOGFILE_HEADER) == 280, ctypes.sizeof(TRACE_LOGFILE_HEADER)
assert ctypes.sizeof(EVENT_TRACE) == 88, ctypes.sizeof(EVENT_TRACE)
assert ctypes.sizeof(EVENT_TRACE_LOGFILEW) == 448, ctypes.sizeof(EVENT_TRACE_LOGFILEW)

advapi = ctypes.WinDLL("advapi32", use_last_error=True)
advapi.OpenTraceW.restype = ctypes.c_uint64
advapi.OpenTraceW.argtypes = [ctypes.POINTER(EVENT_TRACE_LOGFILEW)]
advapi.ProcessTrace.argtypes = [ctypes.POINTER(ctypes.c_uint64), wintypes.ULONG, ctypes.c_void_p, ctypes.c_void_p]
advapi.CloseTrace.argtypes = [ctypes.c_uint64]

PROCESS_TRACE_MODE_RAW_TIMESTAMP = 0x00001000
PROCESS_TRACE_MODE_EVENT_RECORD = 0x10000000
INVALID_PROCESSTRACE_HANDLE = 0xFFFFFFFFFFFFFFFF

THREAD_GUID = uuid.UUID("3d6fa8d1-fe05-11d0-9dda-00c04fd7ba7c").bytes_le
PROCESS_GUID = uuid.UUID("3d6fa8d0-fe05-11d0-9dda-00c04fd7ba7c").bytes_le
EXT_PMC_COUNTERS = 8
# PerfInfo provider: opcode 48 lists the PMC source names in the order the kernel writes them into each
# event's PMC extended data item (opcode 49 repeats the source ids per CPU). That order is NOT the order of
# the WPR profile (seen on 26300: profile [TotalCycles, InstructionRetired, ...] -> data [FRRetiredBranches,
# ..., InstructionRetired, TotalCycles]), so slots are always mapped by name from this event.
PERFINFO_GUID = uuid.UUID("ce1dbfb4-137e-4da6-87b0-3f59aa102cbc").bytes_le
PMC_CONFIG_OPCODE = 48
CLOCK_TYPES = {1: "QPC", 2: "SystemTime", 3: "CpuCycle"}


# ---------------------------------------------------------------------------
# Payload parsers (pure functions, unit-tested with synthetic bytes)
# ---------------------------------------------------------------------------
def parse_cswitch(data: bytes) -> tuple[int, int, int]:
    """-> (new_tid, old_tid, old_thread_state)"""
    new_tid, old_tid = struct.unpack_from("<II", data, 0)
    return new_tid, old_tid, data[14] if len(data) > 14 else -1


def parse_thread(data: bytes) -> tuple[int, int]:
    """Thread TypeGroup1 (Start/End/DCStart/DCEnd) -> (pid, tid)."""
    return struct.unpack_from("<II", data, 0)


def parse_pmc_config(data: bytes) -> list[str]:
    """PerfInfo opcode 48 payload: ULONG count, then `count` NUL-terminated UTF-16 source names."""
    n = struct.unpack_from("<I", data, 0)[0]
    names = data[4:].decode("utf-16-le", errors="replace").split("\0")
    return names[:n]


def slot_order(config_names: list[str] | None, profile: list[str]) -> tuple[list[str], str]:
    """Names of the PMC data slots, in data order, and how they were established."""
    if config_names:
        if sorted(config_names) != sorted(profile):
            raise ValueError(f"PMC configuration in the trace {config_names} does not match the profile {profile}")
        return list(config_names), "trace PMC configuration event"
    raise ValueError("trace has no PMC configuration event; counter slots cannot be identified")


def _skip_sid(data: bytes, off: int, ptr: int) -> int:
    if struct.unpack_from("<I", data, off)[0] == 0:
        return off + 4
    off += 2 * ptr
    n = data[off + 1]
    return off + 8 + 4 * n


def parse_process(data: bytes, version: int, ptr: int = 8) -> dict:
    """Process TypeGroup1 (V3/V4) -> pid, ppid, image, command line."""
    off = ptr
    pid, ppid, session, exit_status = struct.unpack_from("<IIIi", data, off)
    off += 16 + ptr  # DirectoryTableBase
    if version >= 4:
        off += 4  # Flags
    off = _skip_sid(data, off, ptr)
    end = data.index(b"\x00", off)
    image = data[off:end].decode("latin-1")
    off = end + 1
    cmd = ""
    if off < len(data):
        e = off
        while e + 1 < len(data) and data[e:e + 2] != b"\x00\x00":
            e += 2
        cmd = data[off:e].decode("utf-16-le", errors="replace")
    return {"pid": pid, "ppid": ppid, "session": session, "exit_status": exit_status, "image": image,
            "cmd": cmd}


# ---------------------------------------------------------------------------
# Attribution
# ---------------------------------------------------------------------------
@dataclass
class Acc:
    """Accumulator for one (window, group)."""
    n: int = 0
    counters: list = field(default_factory=lambda: [0.0] * 6)
    run_ticks: float = 0.0
    switch_ins: int = 0

    def add(self, deltas, frac, ticks):
        c = self.counters
        for i, d in enumerate(deltas):
            c[i] += d * frac
        self.run_ticks += ticks * frac
        self.n += 1


class Attributor:
    """Streams CSwitch records and fills accumulators per window level x group.

    groups: function pid -> group name or None (e.g. 'tree' for the arm's browser tree, 'calib').
    windows: {level: [(t0, t1, name), ...]} non-overlapping within a level, in ETW clock ticks.
    ccx_of_cpu: list mapping CPU index -> 'ccx0'/'ccx1'.
    """

    def __init__(self, n_counters, windows, ccx_of_cpu, is_target_pid):
        self.nc = n_counters
        self.levels = {}
        for level, wins in windows.items():
            wins = sorted(wins)
            self.levels[level] = ([w[0] for w in wins], wins)
        self.ccx = ccx_of_cpu
        self.is_target = is_target_pid
        self.acc = {}           # (level, window_name, group, ccx) -> Acc
        self.prev = {}          # cpu -> (ts, counters, new_tid)
        self.tid_pid = {}       # tid -> pid (current mapping)
        self.pmc_cpus = set()
        self.stats = {"cswitch": 0, "no_pmc": 0, "no_pmc_startup": 0, "negative_delta": 0, "unknown_tid_ticks": 0,
                      "tid_mismatch": 0, "target_intervals": 0}
        self.whole = {}         # group -> Acc over the whole trace

    def thread(self, pid, tid, ended=False):
        if ended:
            # Keep the mapping: late CSwitch-out records of an exiting thread still belong to pid.
            self.tid_pid.setdefault(tid, pid)
        else:
            self.tid_pid[tid] = pid

    def _acc(self, key):
        a = self.acc.get(key)
        if a is None:
            a = self.acc[key] = Acc(counters=[0.0] * self.nc)
        return a

    def _distribute(self, t0, t1, deltas, ticks, group, ccx):
        if t1 <= t0:
            return
        span = t1 - t0
        for level, (starts, wins) in self.levels.items():
            i = bisect.bisect_right(starts, t0) - 1
            if i < 0:
                i = 0
            while i < len(wins) and wins[i][0] < t1:
                w0, w1, name = wins[i]
                lo, hi = max(t0, w0), min(t1, w1)
                if hi > lo:
                    frac = (hi - lo) / span
                    self._acc((level, name, group, ccx)).add(deltas, frac, ticks)
                    self._acc((level, name, group, "all")).add(deltas, frac, ticks)
                i += 1

    def _switch_in(self, ts, group):
        for level, (starts, wins) in self.levels.items():
            i = bisect.bisect_right(starts, ts) - 1
            if 0 <= i < len(wins) and wins[i][0] <= ts < wins[i][1]:
                self._acc((level, wins[i][2], group, "all")).switch_ins += 1

    def cswitch(self, ts, cpu, new_tid, old_tid, counters):
        st = self.stats
        st["cswitch"] += 1
        if counters is None:
            # Before a CPU's first record with PMC data the kernel has not programmed its counters yet
            # (observed: all such records within ~25 ms of trace start). Counted apart from real gaps.
            st["no_pmc" if cpu in self.pmc_cpus else "no_pmc_startup"] += 1
            self.prev.pop(cpu, None)
            return
        self.pmc_cpus.add(cpu)
        new_pid = self.tid_pid.get(new_tid)
        g_new = self.is_target(new_pid) if new_pid is not None else None
        if g_new:
            self._switch_in(ts, g_new)
        p = self.prev.get(cpu)
        self.prev[cpu] = (ts, counters, new_tid)
        if p is None:
            return
        pts, pc, prev_new_tid = p
        if prev_new_tid != old_tid:
            st["tid_mismatch"] += 1
        if old_tid == 0:
            return  # idle thread
        deltas = [c - q for c, q in zip(counters, pc)]
        if any(d < 0 for d in deltas):
            st["negative_delta"] += 1
            return
        ticks = ts - pts
        pid = self.tid_pid.get(old_tid)
        if pid is None:
            st["unknown_tid_ticks"] += ticks
            group = None
        else:
            group = self.is_target(pid)
        ccx = self.ccx[cpu] if cpu < len(self.ccx) else "other"
        # Whole-system (non-idle) accounting, always.
        self._distribute(pts, ts, deltas, ticks, "system", ccx)
        if group:
            st["target_intervals"] += 1
            self._distribute(pts, ts, deltas, ticks, group, ccx)
            w = self.whole.setdefault(group, Acc(counters=[0.0] * self.nc))
            w.add(deltas, 1.0, ticks)

    def results(self, counter_names):
        out = {}
        for (level, name, group, ccx), a in self.acc.items():
            out.setdefault(level, {}).setdefault(name, {}).setdefault(group, {})[ccx] = {
                **{counter_names[i]: a.counters[i] for i in range(self.nc)},
                "run_ticks": a.run_ticks, "intervals": a.n, "switch_ins": a.switch_ins}
        return out


def read_etl(path: Path, on_header, on_process, on_thread, on_cswitch, on_pmc_config=None):
    """Stream an ETL file. Callbacks receive decoded records; exceptions abort the parse."""
    errors = []
    string_at = ctypes.string_at
    unpack_from = struct.unpack_from
    ptr_size = [8]

    def cb(p):
        if errors:
            return
        try:
            h = string_at(p, 112)
            guid = h[24:40]
            if guid == THREAD_GUID:
                op = h[45]
                ulen, uptr = unpack_from("<H", h, 86)[0], unpack_from("<Q", h, 96)[0]
                if op == 36:
                    data = string_at(uptr, ulen)
                    new_tid, old_tid = unpack_from("<II", data, 0)
                    ts = unpack_from("<q", h, 16)[0]
                    cpu = h[80]
                    counters = None
                    n_ext = unpack_from("<H", h, 84)[0]
                    if n_ext:
                        eptr = unpack_from("<Q", h, 88)[0]
                        for k in range(n_ext):
                            item = string_at(eptr + 16 * k, 16)
                            etype, dsize = unpack_from("<H", item, 2)[0], unpack_from("<H", item, 6)[0]
                            if etype == EXT_PMC_COUNTERS:
                                dptr = unpack_from("<Q", item, 8)[0]
                                counters = list(unpack_from(f"<{dsize // 8}Q", string_at(dptr, dsize), 0))
                    on_cswitch(ts, cpu, new_tid, old_tid, counters)
                elif op in (1, 2, 3, 4):
                    data = string_at(uptr, ulen)
                    pid, tid = unpack_from("<II", data, 0)
                    on_thread(op, pid, tid, unpack_from("<q", h, 16)[0])
            elif guid == PERFINFO_GUID:
                if h[45] == PMC_CONFIG_OPCODE and on_pmc_config:
                    ulen, uptr = unpack_from("<H", h, 86)[0], unpack_from("<Q", h, 96)[0]
                    on_pmc_config(parse_pmc_config(string_at(uptr, ulen)))
            elif guid == PROCESS_GUID:
                op = h[45]
                if op in (1, 2, 3, 4):
                    ulen, uptr = unpack_from("<H", h, 86)[0], unpack_from("<Q", h, 96)[0]
                    data = string_at(uptr, ulen)
                    rec = parse_process(data, h[42], ptr_size[0])
                    on_process(op, rec, unpack_from("<q", h, 16)[0])
        except Exception as exc:  # pragma: no cover - surfaced to caller
            errors.append(repr(exc))

    callback = EVENT_RECORD_CALLBACK(cb)
    lf = EVENT_TRACE_LOGFILEW()
    lf.LogFileName = str(path)
    lf.ProcessTraceMode = PROCESS_TRACE_MODE_EVENT_RECORD | PROCESS_TRACE_MODE_RAW_TIMESTAMP
    lf.EventRecordCallback = callback
    handle = advapi.OpenTraceW(ctypes.byref(lf))
    if handle == INVALID_PROCESSTRACE_HANDLE:
        raise ctypes.WinError(ctypes.get_last_error())
    hdr = lf.LogfileHeader
    ptr_size[0] = hdr.PointerSize or 8
    header = {"clock_type": CLOCK_TYPES.get(hdr.ReservedFlags, hdr.ReservedFlags), "perf_freq": hdr.PerfFreq,
              "start_time_filetime": hdr.StartTime, "end_time_filetime": hdr.EndTime,
              "events_lost": hdr.EventsLost, "buffers_lost": hdr.BuffersLost,
              "buffers_written": hdr.BuffersWritten, "processors": hdr.NumberOfProcessors,
              "pointer_size": hdr.PointerSize, "cpu_mhz": hdr.CpuSpeedInMHz,
              "timer_resolution": hdr.TimerResolution}
    on_header(header)
    h = ctypes.c_uint64(handle)
    rc = advapi.ProcessTrace(ctypes.byref(h), 1, None, None)
    advapi.CloseTrace(handle)
    if errors:
        raise RuntimeError(f"ETL parse error: {errors[0]}")
    header["process_trace_rc"] = rc
    header["events_lost_after"] = lf.EventsLost
    return header


def analyze(etl: Path, windows: dict, ccx_of_cpu: list[str], classify_process, counter_names=PMC_SET):
    """Parse one ETL. classify_process(rec) -> group name or None, called once per process.

    Returns {"header", "stats", "processes", "windows": Attributor.results(...)}.
    """
    groups = {}            # pid -> group (latest process instance with that pid)
    procs = []

    def is_target(pid):
        return groups.get(pid)

    att = Attributor(len(counter_names), windows, ccx_of_cpu, is_target)
    header_box = {}

    def on_header(hd):
        header_box.update(hd)

    def on_process(op, rec, ts):
        if op in (1, 3):
            g = classify_process(rec)
            groups[rec["pid"]] = g
            if g:
                procs.append({"pid": rec["pid"], "ppid": rec["ppid"], "image": rec["image"], "group": g,
                              "start": ts if op == 1 else None})

    def on_thread(op, pid, tid, ts):
        att.thread(pid, tid, ended=op in (2, 4))

    def on_cswitch(ts, cpu, new_tid, old_tid, counters):
        att.cswitch(ts, cpu, new_tid, old_tid, counters)

    configs = []
    header = read_etl(etl, on_header, on_process, on_thread, on_cswitch, configs.append)
    header.update(header_box)
    if len({tuple(c) for c in configs}) > 1:
        raise ValueError(f"PMC configuration changed during the trace: {configs}")
    slots, how = slot_order(configs[0] if configs else None, list(counter_names))
    header["pmc_slots"] = slots
    header["pmc_slots_source"] = how
    return {"header": header, "stats": att.stats, "processes": procs,
            "whole": {g: {**{slots[i]: a.counters[i] for i in range(len(slots))},
                          "run_ticks": a.run_ticks, "intervals": a.n} for g, a in att.whole.items()},
            "windows": att.results(slots)}
