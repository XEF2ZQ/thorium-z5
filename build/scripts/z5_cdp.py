"""Win32 process tracking + minimal Chrome DevTools Protocol client (stdlib only).

Used by z5-train.py. Nothing here kills processes it did not identify as belonging to
the current training session (instrumented thorium.exe whose command line carries the
session's --user-data-dir, or a descendant of that session's browser process).
"""
from __future__ import annotations

import base64
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import re
import socket
import struct
import subprocess
import time

# ----------------------------------------------------------------------------
# Win32
# ----------------------------------------------------------------------------
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
TH32CS_SNAPPROCESS = 0x2
SYNCHRONIZE = 0x00100000
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PROCESS_TERMINATE = 0x0001
STILL_ACTIVE = 259
INVALID_HANDLE = ctypes.c_void_p(-1).value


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


def snapshot():
    """{pid: (ppid, exe_name)} for every process."""
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snap or snap == INVALID_HANDLE:
        raise ctypes.WinError(ctypes.get_last_error())
    out = {}
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = k32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            out[entry.th32ProcessID] = (entry.th32ParentProcessID, entry.szExeFile)
            ok = k32.Process32NextW(snap, ctypes.byref(entry))
    finally:
        k32.CloseHandle(snap)
    return out


def _filetime(ft):
    return (ft.dwHighDateTime << 32) | ft.dwLowDateTime


class Proc:
    """A process we hold a handle to (so PID reuse cannot fool us)."""

    def __init__(self, pid, ppid=None, kind=None):
        self.pid, self.ppid, self.kind = pid, ppid, kind
        self.handle = k32.OpenProcess(SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        self.image, self.created, self.exit_code = None, None, None
        self.first_seen = time.time()
        if self.handle:
            buf = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(1024)
            if k32.QueryFullProcessImageNameW(self.handle, 0, buf, ctypes.byref(size)):
                self.image = buf.value
            c, e, kt, ut = (wintypes.FILETIME() for _ in range(4))
            if k32.GetProcessTimes(self.handle, ctypes.byref(c), ctypes.byref(e), ctypes.byref(kt),
                                   ctypes.byref(ut)):
                self.created = _filetime(c)

    @property
    def valid(self):
        return bool(self.handle)

    def alive(self):
        if not self.handle:
            return False
        return k32.WaitForSingleObject(self.handle, 0) != 0

    def wait(self, timeout_s):
        if not self.handle:
            return True
        return k32.WaitForSingleObject(self.handle, int(timeout_s * 1000)) == 0

    def code(self):
        if not self.handle:
            return None
        c = wintypes.DWORD()
        if k32.GetExitCodeProcess(self.handle, ctypes.byref(c)):
            return None if c.value == STILL_ACTIVE else c.value
        return None

    def terminate(self):
        h = k32.OpenProcess(PROCESS_TERMINATE, False, self.pid)
        if h:
            # Make sure the PID still names the same process before terminating it.
            if self.alive():
                k32.TerminateProcess(h, 1)
            k32.CloseHandle(h)

    def close(self):
        if self.handle:
            self.exit_code = self.code()
            k32.CloseHandle(self.handle)
            self.handle = None

    def record(self):
        return {"pid": self.pid, "ppid": self.ppid, "kind": self.kind, "image": self.image,
                "exit_code": self.exit_code if self.handle is None else self.code(),
                "alive": self.alive() if self.handle else False}


def cim_processes(image_name="thorium.exe"):
    """Command lines of all processes with this image name (PowerShell CIM; slow, ~1-2 s)."""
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


def process_type(cmd):
    m = re.search(r"--type=([\w-]+)", cmd or "")
    return m[1] if m else "browser"


# ----------------------------------------------------------------------------
# WebSocket + CDP
# ----------------------------------------------------------------------------
class WebSocket:
    def __init__(self, url, timeout=60):
        m = re.match(r"ws://([^/:]+):(\d+)(/.*)", url)
        if not m:
            raise ValueError(f"unsupported websocket url {url}")
        host, port, path = m[1], int(m[2]), m[3]
        self.sock = socket.create_connection((host, port), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (f"GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\n"
               f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
        self.sock.sendall(req.encode())
        resp = b""
        while b"\r\n\r\n" not in resp:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("websocket handshake closed")
            resp += chunk
        head, self.buffer = resp.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            raise ConnectionError("websocket handshake failed: " + head.decode(errors="replace")[:200])

    def _read(self, n):
        while len(self.buffer) < n:
            chunk = self.sock.recv(max(65536, n - len(self.buffer)))
            if not chunk:
                raise ConnectionError("websocket closed")
            self.buffer += chunk
        data, self.buffer = self.buffer[:n], self.buffer[n:]
        return data

    def _send(self, opcode, payload):
        header = bytes([0x80 | opcode])
        n = len(payload)
        if n < 126:
            header += bytes([0x80 | n])
        elif n < 65536:
            header += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            header += bytes([0x80 | 127]) + struct.pack(">Q", n)
        mask = os.urandom(4)
        self.sock.sendall(header + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def send(self, text):
        self._send(0x1, text.encode("utf-8"))

    def recv(self):
        message = b""
        while True:
            b0, b1 = self._read(2)
            opcode, n = b0 & 0x0F, b1 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            mask = self._read(4) if b1 & 0x80 else None
            payload = self._read(n)
            if mask:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
            if opcode == 0x8:
                raise ConnectionError("websocket closed by peer")
            if opcode == 0x9:
                self._send(0xA, payload)
                continue
            if opcode == 0xA:
                continue
            message += payload
            if b0 & 0x80:
                return message.decode("utf-8", errors="replace")

    def settimeout(self, t):
        self.sock.settimeout(t)

    def close(self):
        try:
            self._send(0x8, b"")
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass


KEEP_EVENTS = ("Media.", "Target.targetCrashed", "Target.detachedFromTarget", "Inspector.",
               "Page.javascriptDialogOpening", "Target.targetDestroyed")


class CDP:
    def __init__(self, ws_url):
        self.url = ws_url
        self.ws = WebSocket(ws_url)
        self.next_id = 0
        self.events = []

    def _keep(self, data):
        if data.get("method", "").startswith(KEEP_EVENTS):
            self.events.append(data)
            del self.events[:-2000]

    def call(self, method, params=None, session=None, timeout=60):
        self.next_id += 1
        my_id = self.next_id
        msg = {"id": my_id, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        self.ws.send(json.dumps(msg))
        end = time.monotonic() + timeout
        while True:
            left = end - time.monotonic()
            if left <= 0:
                raise TimeoutError(f"CDP {method} timed out")
            self.ws.settimeout(left)
            data = json.loads(self.ws.recv())
            if data.get("id") == my_id:
                if "error" in data:
                    raise RuntimeError(f"CDP {method}: {data['error'].get('message')}")
                return data.get("result", {})
            if "method" in data:
                self._keep(data)

    def pump(self, seconds):
        """Read pending events for up to `seconds` (keeps the socket drained)."""
        end = time.monotonic() + seconds
        while True:
            left = end - time.monotonic()
            if left <= 0:
                return
            self.ws.settimeout(left)
            try:
                data = json.loads(self.ws.recv())
            except (socket.timeout, TimeoutError):
                return
            if "method" in data:
                self._keep(data)

    def take(self, prefix):
        got = [e for e in self.events if e["method"].startswith(prefix)]
        self.events = [e for e in self.events if not e["method"].startswith(prefix)]
        return got

    def close(self):
        self.ws.close()


def read_port_file(udd: Path):
    f = Path(udd) / "DevToolsActivePort"
    try:
        lines = f.read_text().splitlines()
        if len(lines) >= 2 and lines[0].strip().isdigit():
            return int(lines[0]), lines[1].strip(), f.stat().st_mtime
    except OSError:
        pass
    return None
