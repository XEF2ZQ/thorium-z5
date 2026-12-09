"""Win32 helpers: clocks, process snapshots, Job objects, per-process accounting, TCP table.

stdlib + ctypes only. Nothing here terminates a process that the harness did not start:
`Job.terminate_all` only acts on the processes inside the harness's own Job object, and
`terminate_owned` re-checks that a PID still names a process whose command line carries the
arm's disposable --user-data-dir.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import json
import socket
import struct
import subprocess
import time

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)
iphlp = ctypes.WinDLL("iphlpapi", use_last_error=True)

TH32CS_SNAPPROCESS = 0x2
SYNCHRONIZE = 0x00100000
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PROCESS_SET_QUOTA = 0x0100
PROCESS_TERMINATE = 0x0001
PROCESS_VM_READ = 0x0010
STILL_ACTIVE = 259
INVALID_HANDLE = ctypes.c_void_p(-1).value


# ---------------------------------------------------------------------------
# Clocks
# ---------------------------------------------------------------------------
_qpc_freq = ctypes.c_int64()
k32.QueryPerformanceFrequency(ctypes.byref(_qpc_freq))
QPC_FREQ = _qpc_freq.value


def qpc() -> int:
    """Raw QueryPerformanceCounter ticks (same clock as ETW traces with ClockType=QPC)."""
    v = ctypes.c_int64()
    k32.QueryPerformanceCounter(ctypes.byref(v))
    return v.value


def filetime_now() -> int:
    """GetSystemTimePreciseAsFileTime as an int (100 ns units since 1601-01-01 UTC)."""
    ft = wintypes.FILETIME()
    k32.GetSystemTimePreciseAsFileTime(ctypes.byref(ft))
    return (ft.dwHighDateTime << 32) | ft.dwLowDateTime


FILETIME_UNIX_EPOCH = 116444736000000000


def filetime_to_epoch_ms(ft: int) -> float:
    return (ft - FILETIME_UNIX_EPOCH) / 10_000.0


def epoch_ms_to_filetime(ms: float) -> int:
    return int(round(ms * 10_000.0)) + FILETIME_UNIX_EPOCH


def clock_pair() -> dict:
    """A (qpc, filetime) pair taken as close together as possible (best of 5 by bracket width)."""
    best = None
    for _ in range(5):
        a = qpc()
        ft = filetime_now()
        b = qpc()
        if best is None or b - a < best[2]:
            best = ((a + b) // 2, ft, b - a)
    return {"qpc": best[0], "filetime": best[1], "bracket_ticks": best[2]}


# ---------------------------------------------------------------------------
# Snapshots and per-process info
# ---------------------------------------------------------------------------
class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", wintypes.LONG),
                ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260)]


k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
k32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
k32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
k32.OpenProcess.restype = wintypes.HANDLE
k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
k32.CloseHandle.argtypes = [wintypes.HANDLE]
k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
k32.WaitForSingleObject.restype = wintypes.DWORD
k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
k32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                           ctypes.POINTER(wintypes.DWORD)]
k32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
k32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]


def snapshot() -> dict:
    """{pid: (ppid, exe_name)} for every process."""
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snap or snap == INVALID_HANDLE:
        raise ctypes.WinError(ctypes.get_last_error())
    out = {}
    try:
        e = PROCESSENTRY32W()
        e.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = k32.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            out[e.th32ProcessID] = (e.th32ParentProcessID, e.szExeFile)
            ok = k32.Process32NextW(snap, ctypes.byref(e))
    finally:
        k32.CloseHandle(snap)
    return out


def _ft(ft) -> int:
    return (ft.dwHighDateTime << 32) | ft.dwLowDateTime


class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
                ("PrivateUsage", ctypes.c_size_t)]


psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]


class Proc:
    """A process we hold a handle to, so that PID reuse cannot fool us."""

    def __init__(self, pid: int):
        self.pid = pid
        self.handle = k32.OpenProcess(SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        self.image = None
        self.created = None
        if self.handle:
            buf = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(1024)
            if k32.QueryFullProcessImageNameW(self.handle, 0, buf, ctypes.byref(size)):
                self.image = buf.value
            self.created = self.times()["created"]

    @property
    def valid(self) -> bool:
        return bool(self.handle)

    def alive(self) -> bool:
        return bool(self.handle) and k32.WaitForSingleObject(self.handle, 0) != 0

    def wait(self, timeout_s: float) -> bool:
        if not self.handle:
            return True
        return k32.WaitForSingleObject(self.handle, int(timeout_s * 1000)) == 0

    def exit_code(self):
        if not self.handle:
            return None
        c = wintypes.DWORD()
        if k32.GetExitCodeProcess(self.handle, ctypes.byref(c)):
            return None if c.value == STILL_ACTIVE else c.value
        return None

    def times(self) -> dict:
        c, e, kt, ut = (wintypes.FILETIME() for _ in range(4))
        if not self.handle or not k32.GetProcessTimes(self.handle, ctypes.byref(c), ctypes.byref(e),
                                                      ctypes.byref(kt), ctypes.byref(ut)):
            return {"created": None, "exited": None, "kernel_100ns": None, "user_100ns": None}
        return {"created": _ft(c), "exited": _ft(e) or None, "kernel_100ns": _ft(kt), "user_100ns": _ft(ut)}

    def memory(self) -> dict | None:
        m = PROCESS_MEMORY_COUNTERS_EX()
        m.cb = ctypes.sizeof(m)
        if self.handle and psapi.GetProcessMemoryInfo(self.handle, ctypes.byref(m), m.cb):
            return {"working_set": m.WorkingSetSize, "private": m.PrivateUsage}
        return None

    def close(self):
        if self.handle:
            k32.CloseHandle(self.handle)
            self.handle = None


def command_lines(image_name: str) -> list[dict]:
    """Command lines of all processes with this image name (PowerShell CIM, ~1 s)."""
    ps = (f"Get-CimInstance Win32_Process -Filter \"Name='{image_name}'\" | "
          "Select-Object ProcessId,ParentProcessId,ExecutablePath,CommandLine | ConvertTo-Json -Compress")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True,
                             text=True, errors="replace", timeout=90).stdout.strip()
    except subprocess.TimeoutExpired:
        return []
    if not out:
        return []
    data = json.loads(out)
    if isinstance(data, dict):
        data = [data]
    return [{"pid": d["ProcessId"], "ppid": d["ParentProcessId"], "path": d.get("ExecutablePath") or "",
             "cmd": d.get("CommandLine") or ""} for d in data]


def terminate_owned(pid: int, udd: str, image_path: str) -> bool:
    """Terminate `pid` only if it is still the arm's own browser process (image + --user-data-dir)."""
    for p in command_lines(image_path.split("\\")[-1]):
        if p["pid"] == pid and udd.lower() in p["cmd"].lower().replace('"', "") \
                and p["path"].lower() == image_path.lower():
            h = k32.OpenProcess(PROCESS_TERMINATE, False, pid)
            if h:
                k32.TerminateProcess(h, 1)
                k32.CloseHandle(h)
                return True
    return False


# ---------------------------------------------------------------------------
# Job objects
# ---------------------------------------------------------------------------
class IO_COUNTERS(ctypes.Structure):
    _fields_ = [(n, ctypes.c_uint64) for n in ("ReadOperationCount", "WriteOperationCount",
                                               "OtherOperationCount", "ReadTransferCount",
                                               "WriteTransferCount", "OtherTransferCount")]


class JOBOBJECT_BASIC_ACCOUNTING_INFORMATION(ctypes.Structure):
    _fields_ = [("TotalUserTime", ctypes.c_int64), ("TotalKernelTime", ctypes.c_int64),
                ("ThisPeriodTotalUserTime", ctypes.c_int64), ("ThisPeriodTotalKernelTime", ctypes.c_int64),
                ("TotalPageFaultCount", wintypes.DWORD), ("TotalProcesses", wintypes.DWORD),
                ("ActiveProcesses", wintypes.DWORD), ("TotalTerminatedProcesses", wintypes.DWORD)]


class JOBOBJECT_BASIC_AND_IO_ACCOUNTING_INFORMATION(ctypes.Structure):
    _fields_ = [("BasicInfo", JOBOBJECT_BASIC_ACCOUNTING_INFORMATION), ("IoInfo", IO_COUNTERS)]


JobObjectBasicAndIoAccountingInformation = 8
JobObjectBasicProcessIdList = 3

k32.CreateJobObjectW.restype = wintypes.HANDLE
k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
k32.QueryInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
                                          ctypes.POINTER(wintypes.DWORD)]
k32.IsProcessInJob.argtypes = [wintypes.HANDLE, wintypes.HANDLE, ctypes.POINTER(wintypes.BOOL)]


class Job:
    """A plain Job object without limits: used for accounting and membership only.

    No JOB_OBJECT_LIMIT_* flags are set (no kill-on-close, no breakaway changes, no CPU or
    memory limits), so the job does not change how the browser or its sandbox behave.
    """

    def __init__(self):
        self.handle = k32.CreateJobObjectW(None, None)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())

    def assign(self, pid: int) -> bool:
        h = k32.OpenProcess(PROCESS_SET_QUOTA | PROCESS_TERMINATE | PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not h:
            return False
        try:
            return bool(k32.AssignProcessToJobObject(self.handle, h))
        finally:
            k32.CloseHandle(h)

    def contains(self, pid: int) -> bool:
        h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not h:
            return False
        try:
            r = wintypes.BOOL()
            return bool(k32.IsProcessInJob(h, self.handle, ctypes.byref(r))) and bool(r.value)
        finally:
            k32.CloseHandle(h)

    def pids(self) -> list[int]:
        n = 4096
        buf = (ctypes.c_uint8 * (8 + 8 * n))()
        if not k32.QueryInformationJobObject(self.handle, JobObjectBasicProcessIdList, buf, len(buf), None):
            raise ctypes.WinError(ctypes.get_last_error())
        assigned, listed = struct.unpack_from("<II", buf, 0)
        return [int(x) for x in struct.unpack_from(f"<{listed}Q", buf, 8)]

    def accounting(self) -> dict:
        info = JOBOBJECT_BASIC_AND_IO_ACCOUNTING_INFORMATION()
        if not k32.QueryInformationJobObject(self.handle, JobObjectBasicAndIoAccountingInformation,
                                             ctypes.byref(info), ctypes.sizeof(info), None):
            raise ctypes.WinError(ctypes.get_last_error())
        b = info.BasicInfo
        return {"user_100ns": b.TotalUserTime, "kernel_100ns": b.TotalKernelTime,
                "total_processes": b.TotalProcesses, "active_processes": b.ActiveProcesses,
                "page_faults": b.TotalPageFaultCount}

    def close(self):
        if self.handle:
            k32.CloseHandle(self.handle)
            self.handle = None



class JobSet:
    """One Job object per browser launch, summed for the arm.

    Processes started with CreateProcessWithTokenW (the de-elevated path) are placed by the Secondary
    Logon service in a job of their own; assigning one to our job nests our job under that service job.
    A job belongs to one hierarchy only, so a second launch (in a different service job) cannot join the
    same job (ERROR_ACCESS_DENIED, seen in run 20261209-143805). Every launch therefore gets a new job.
    """

    def __init__(self):
        self.jobs = []

    def new(self) -> "Job":
        j = Job()
        self.jobs.append(j)
        return j

    def pids(self) -> list[int]:
        out = []
        for j in self.jobs:
            if j.handle:
                out += j.pids()
        return out

    def accounting(self) -> dict:
        tot = {}
        for j in self.jobs:
            if j.handle:
                for k, v in j.accounting().items():
                    tot[k] = tot.get(k, 0) + v
        tot["jobs"] = len(self.jobs)
        return tot

    def close(self):
        for j in self.jobs:
            j.close()

# ---------------------------------------------------------------------------
# TCP table (network guard): remote endpoints of given PIDs
# ---------------------------------------------------------------------------
iphlp.GetExtendedTcpTable.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD), wintypes.BOOL,
                                      wintypes.ULONG, ctypes.c_int, wintypes.ULONG]
TCP_TABLE_OWNER_PID_ALL = 5
AF_INET, AF_INET6 = 2, 23


def tcp_connections(pids: set[int]) -> list[dict]:
    """Non-listening TCP connections owned by `pids` (IPv4 and IPv6)."""
    out = []
    for family, row_size in ((AF_INET, 24), (AF_INET6, 56)):
        size = wintypes.DWORD(0)
        iphlp.GetExtendedTcpTable(None, ctypes.byref(size), False, family, TCP_TABLE_OWNER_PID_ALL, 0)
        buf = (ctypes.c_uint8 * (size.value + 4096))()
        size = wintypes.DWORD(len(buf))
        if iphlp.GetExtendedTcpTable(buf, ctypes.byref(size), False, family, TCP_TABLE_OWNER_PID_ALL, 0):
            continue
        n = struct.unpack_from("<I", buf, 0)[0]
        for i in range(n):
            off = 4 + i * row_size
            if family == AF_INET:
                state, laddr, lport, raddr, rport, pid = struct.unpack_from("<IIIIII", buf, off)
                remote = socket.inet_ntop(socket.AF_INET, struct.pack("<I", raddr))
            else:
                laddr = bytes(buf[off:off + 16])
                raddr = bytes(buf[off + 24:off + 40])
                rport = struct.unpack_from("<I", buf, off + 44)[0]
                state, pid = struct.unpack_from("<II", buf, off + 48)
                remote = socket.inet_ntop(socket.AF_INET6, raddr)
            if pid in pids and state != 2:  # 2 = LISTEN
                port = socket.ntohs(rport & 0xFFFF)
                out.append({"pid": pid, "remote": remote, "port": port, "state": state})
    return out


def is_loopback(addr: str) -> bool:
    return addr.startswith("127.") or addr in ("::1", "0.0.0.0", "::") or addr.startswith("::ffff:127.")


# ---------------------------------------------------------------------------
# System state
# ---------------------------------------------------------------------------
class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [("ACLineStatus", ctypes.c_uint8), ("BatteryFlag", ctypes.c_uint8),
                ("BatteryLifePercent", ctypes.c_uint8), ("SystemStatusFlag", ctypes.c_uint8),
                ("BatteryLifeTime", wintypes.DWORD), ("BatteryFullLifeTime", wintypes.DWORD)]


def power_status() -> dict:
    s = SYSTEM_POWER_STATUS()
    k32.GetSystemPowerStatus(ctypes.byref(s))
    return {"ac_online": {0: False, 1: True}.get(s.ACLineStatus), "battery_percent":
            None if s.BatteryLifePercent == 255 else s.BatteryLifePercent,
            "energy_saver": bool(s.SystemStatusFlag)}


k32.GetSystemTimes.argtypes = [ctypes.POINTER(wintypes.FILETIME)] * 3


def system_times() -> tuple[int, int, int]:
    """(idle, kernel, user) in 100 ns, summed over all CPUs (kernel includes idle)."""
    i, k, u = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
    k32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
    return _ft(i), _ft(k), _ft(u)


def cpu_busy_fraction(t0, t1) -> float:
    idle = t1[0] - t0[0]
    total = (t1[1] - t0[1]) + (t1[2] - t0[2])
    return 0.0 if total <= 0 else max(0.0, 1.0 - idle / total)


ES_CONTINUOUS, ES_SYSTEM_REQUIRED, ES_DISPLAY_REQUIRED = 0x80000000, 0x1, 0x2
k32.SetThreadExecutionState.argtypes = [ctypes.c_uint32]
k32.SetThreadExecutionState.restype = ctypes.c_uint32


def keep_awake(on: bool = True):
    """Per-thread execution state request (keeps the display on during the run; reverts on exit)."""
    k32.SetThreadExecutionState(ES_CONTINUOUS | ((ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED) if on else 0))


def is_elevated() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def sleep_until_qpc(target: int):
    while True:
        left = (target - qpc()) / QPC_FREQ
        if left <= 0:
            return
        time.sleep(min(left, 0.05))
