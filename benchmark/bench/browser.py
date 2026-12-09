"""Launch one arm's thorium.exe directly, track its real process tree, drive tabs over CDP.

Launch: CreateProcessW(CREATE_SUSPENDED) -> AssignProcessToJobObject -> ResumeThread, so every
process the browser starts (renderers, GPU, utilities, crashpad) is created inside the harness's
own Job object before the browser runs a single instruction. The job has no limits; it is used
only for membership and CPU accounting. The real browser process is identified through CDP
SystemInfo.getProcessInfo (type=browser) and cross-checked against job membership and the
disposable --user-data-dir on its command line (singleton handoff finding from training).
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import shutil
import time

from . import cdp as cdpmod
from . import winproc as wp

# Benchmark-only flags (identical for every arm; recorded in the manifest).
WINDOW = {"x": 0, "y": 0, "w": 1600, "h": 1000}
# Approved by the owner after run 20261209-144302 (DECISIONS D30): every non-loopback request goes to a
# proxy on 127.0.0.1:9 where nothing listens, so it fails immediately. Chromium never proxies loopback
# addresses, so the 127.0.0.1 workload server is reached directly.
NO_INTERNET_PROXY = "--proxy-server=127.0.0.1:9"


def browser_args(udd: Path) -> list[str]:
    return [f"--user-data-dir={udd}", "--remote-debugging-port=0", "--no-first-run",
            "--no-default-browser-check", "--disable-background-networking", NO_INTERNET_PROXY,
            f"--window-size={WINDOW['w']},{WINDOW['h']}", f"--window-position={WINDOW['x']},{WINDOW['y']}"]


class STARTUPINFOW(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("lpReserved", wintypes.LPWSTR), ("lpDesktop", wintypes.LPWSTR),
                ("lpTitle", wintypes.LPWSTR), ("dwX", wintypes.DWORD), ("dwY", wintypes.DWORD),
                ("dwXSize", wintypes.DWORD), ("dwYSize", wintypes.DWORD), ("dwXCountChars", wintypes.DWORD),
                ("dwYCountChars", wintypes.DWORD), ("dwFillAttribute", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("wShowWindow", wintypes.WORD), ("cbReserved2", wintypes.WORD),
                ("lpReserved2", ctypes.c_void_p), ("hStdInput", wintypes.HANDLE),
                ("hStdOutput", wintypes.HANDLE), ("hStdError", wintypes.HANDLE)]


class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [("hProcess", wintypes.HANDLE), ("hThread", wintypes.HANDLE),
                ("dwProcessId", wintypes.DWORD), ("dwThreadId", wintypes.DWORD)]


CREATE_SUSPENDED = 0x4
CREATE_UNICODE_ENVIRONMENT = 0x400
wp.k32.CreateProcessW.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.c_void_p, ctypes.c_void_p,
                                  wintypes.BOOL, wintypes.DWORD, ctypes.c_void_p, wintypes.LPCWSTR,
                                  ctypes.POINTER(STARTUPINFOW), ctypes.POINTER(PROCESS_INFORMATION)]
wp.k32.ResumeThread.argtypes = [wintypes.HANDLE]
wp.k32.ResumeThread.restype = wintypes.DWORD


advapi = ctypes.WinDLL("advapi32", use_last_error=True)
advapi.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
advapi.DuplicateTokenEx.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                    ctypes.POINTER(wintypes.HANDLE)]
advapi.CreateProcessWithTokenW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPWSTR,
                                           wintypes.DWORD, ctypes.c_void_p, wintypes.LPCWSTR,
                                           ctypes.POINTER(STARTUPINFOW), ctypes.POINTER(PROCESS_INFORMATION)]
u32 = ctypes.WinDLL("user32", use_last_error=True)
u32.GetShellWindow.restype = wintypes.HWND
u32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
PROCESS_QUERY_INFORMATION = 0x0400
TOKEN_ASSIGN_PRIMARY, TOKEN_DUPLICATE, TOKEN_QUERY = 0x1, 0x2, 0x8
TOKEN_ADJUST_DEFAULT, TOKEN_ADJUST_SESSIONID = 0x80, 0x100
SecurityImpersonation, TokenPrimary = 2, 1


def medium_token():
    """Primary token of the desktop shell (explorer.exe) of this session, or None."""
    hwnd = u32.GetShellWindow()
    if not hwnd:
        return None
    pid = wintypes.DWORD()
    u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    hp = wp.k32.OpenProcess(PROCESS_QUERY_INFORMATION, False, pid.value)
    if not hp:
        return None
    tok, dup = wintypes.HANDLE(), wintypes.HANDLE()
    try:
        if not advapi.OpenProcessToken(hp, TOKEN_DUPLICATE | TOKEN_QUERY | TOKEN_ASSIGN_PRIMARY, ctypes.byref(tok)):
            return None
        access = TOKEN_QUERY | TOKEN_DUPLICATE | TOKEN_ASSIGN_PRIMARY | TOKEN_ADJUST_DEFAULT | TOKEN_ADJUST_SESSIONID
        ok = advapi.DuplicateTokenEx(tok, access, None, SecurityImpersonation, TokenPrimary, ctypes.byref(dup))
        wp.k32.CloseHandle(tok)
        return dup.value if ok else None
    finally:
        wp.k32.CloseHandle(hp)


advapi.GetTokenInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
                                       ctypes.POINTER(wintypes.DWORD)]
advapi.GetSidSubAuthorityCount.argtypes = [ctypes.c_void_p]
advapi.GetSidSubAuthorityCount.restype = ctypes.POINTER(ctypes.c_ubyte)
advapi.GetSidSubAuthority.argtypes = [ctypes.c_void_p, wintypes.DWORD]
advapi.GetSidSubAuthority.restype = ctypes.POINTER(wintypes.DWORD)
TokenIntegrityLevel = 25
INTEGRITY = {0x1000: "low", 0x2000: "medium", 0x2100: "medium-plus", 0x3000: "high", 0x4000: "system"}


def process_integrity(h_process) -> str:
    """Mandatory integrity level of a process handle ('medium', 'high', ...)."""
    tok = wintypes.HANDLE()
    if not advapi.OpenProcessToken(h_process, TOKEN_QUERY, ctypes.byref(tok)):
        return "unknown"
    try:
        buf = (ctypes.c_ubyte * 256)()
        n = wintypes.DWORD()
        if not advapi.GetTokenInformation(tok, TokenIntegrityLevel, buf, 256, ctypes.byref(n)):
            return "unknown"
        sid = ctypes.c_void_p.from_buffer(buf).value          # TOKEN_MANDATORY_LABEL.Label.Sid
        count = advapi.GetSidSubAuthorityCount(sid)[0]
        rid = advapi.GetSidSubAuthority(sid, count - 1)[0]
        return INTEGRITY.get(rid, hex(rid))
    finally:
        wp.k32.CloseHandle(tok)


def launch_in_job(exe: Path, cmdline: str, job: wp.Job):
    """Create `exe` suspended, assign it to `job`, resume. De-elevates when the harness is elevated.

    Returns (PROCESS_INFORMATION, integrity level, in_job). The thread handle is closed; the caller
    owns pi.hProcess and closes it (keeping it open pins the PID and creation time).
    """
    si = STARTUPINFOW()
    si.cb = ctypes.sizeof(si)
    pi = PROCESS_INFORMATION()
    buf = ctypes.create_unicode_buffer(cmdline)
    elevated = wp.is_elevated()
    token = medium_token() if elevated else None
    if token:
        # Elevated harness (needed for ETW PMC): start the program with the interactive user's
        # normal (medium-integrity) shell token, never as administrator.
        ok = advapi.CreateProcessWithTokenW(token, 0, str(exe), buf,
                                            CREATE_SUSPENDED | CREATE_UNICODE_ENVIRONMENT, None,
                                            str(Path(exe).parent), ctypes.byref(si), ctypes.byref(pi))
        err = ctypes.get_last_error()
        wp.k32.CloseHandle(token)
    elif elevated:
        raise BrowserError("elevated harness but no shell token to de-elevate the browser")
    else:
        ok = wp.k32.CreateProcessW(str(exe), buf, None, None, False,
                                   CREATE_SUSPENDED | CREATE_UNICODE_ENVIRONMENT, None,
                                   str(Path(exe).parent), ctypes.byref(si), ctypes.byref(pi))
        err = ctypes.get_last_error()
    if not ok:
        raise ctypes.WinError(err)
    try:
        integrity = process_integrity(pi.hProcess)
        if integrity not in ("medium", "low"):
            wp.k32.TerminateProcess(pi.hProcess, 1)  # our own, still-suspended process
            raise BrowserError(f"refusing to run {Path(exe).name} at integrity level {integrity}")
        in_job = bool(wp.k32.AssignProcessToJobObject(job.handle, pi.hProcess))
        if not in_job:
            err = ctypes.get_last_error()
            wp.k32.TerminateProcess(pi.hProcess, 1)
            raise BrowserError(f"AssignProcessToJobObject failed ({err})")
        wp.k32.ResumeThread(pi.hThread)
    except BaseException:
        wp.k32.CloseHandle(pi.hProcess)
        raise
    finally:
        wp.k32.CloseHandle(pi.hThread)
    return pi, integrity, in_job


def launch_selftest() -> dict:
    """Preflight: start cmd.exe /c exit 0 exactly the way the browser is started; check integrity and job."""
    import os
    exe = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "cmd.exe"
    jobs = wp.JobSet()
    res = {"elevated_harness": wp.is_elevated(), "launches": []}
    try:
        for _ in range(3):  # several launches in a row, exactly like phase A (one job per launch)
            pi, integrity, in_job = launch_in_job(exe, f'"{exe}" /c exit 0', jobs.new())
            proc_ok = wp.k32.WaitForSingleObject(pi.hProcess, 10_000) == 0
            wp.k32.CloseHandle(pi.hProcess)
            res["launches"].append({"integrity": integrity, "in_job": in_job, "exited": proc_ok})
        res["ok"] = all(x["integrity"] == "medium" and x["in_job"] and x["exited"] for x in res["launches"])
    except Exception as exc:  # reported by preflight
        res.update(ok=False, error=f"{type(exc).__name__}: {exc}")
    finally:
        jobs.close()
    return res


def _quote(a: str) -> str:
    if a and not any(c in a for c in ' \t"'):
        return a
    return '"' + a.replace('"', '\\"') + '"'


class BrowserError(RuntimeError):
    pass


class Browser:
    def __init__(self, exe: Path, udd: Path, job: wp.Job, log=print):
        self.exe, self.udd, self.job, self.log = Path(exe), Path(udd), job, log
        self.cdp = None
        self.launcher_pid = None
        self.browser_pid = None
        self.launch = {}
        self.tabs = {}
        self.handoffs = []
        self.seen_pids = {}
        self.ws_url = None
        self.integrity = None

    # -- launch / connect -------------------------------------------------------
    def start(self, url: str, connect_timeout: float = 60) -> dict:
        self.udd.mkdir(parents=True, exist_ok=True)
        (self.udd / "DevToolsActivePort").unlink(missing_ok=True)
        argv = [str(self.exe), *browser_args(self.udd), url]
        cmdline = " ".join(_quote(a) for a in argv)
        before = wp.clock_pair()
        pi, self.integrity, in_job = launch_in_job(self.exe, cmdline, self.job)
        self.launcher_pid = pi.dwProcessId
        launcher = wp.Proc(pi.dwProcessId)
        wp.k32.CloseHandle(pi.hProcess)
        self.launch = {"argv": argv[1:], "launcher_pid": self.launcher_pid, "clock_before": before,
                       "process_created_filetime": launcher.created, "in_job": in_job,
                       "integrity": self.integrity}
        self._launcher = launcher
        self._connect(connect_timeout)
        return self.launch

    def _connect(self, timeout: float):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            pf = cdpmod.read_port_file(self.udd)
            if pf:
                try:
                    self.ws_url = f"ws://127.0.0.1:{pf[0]}{pf[1]}"
                    self.cdp = cdpmod.CDP(self.ws_url)
                    self.port = pf[0]
                    return
                except OSError:
                    pass
            code = self._launcher.exit_code()
            if code not in (None, 0) and not self.job.pids():
                raise BrowserError(f"browser exited early with {code}")
            time.sleep(0.05)
        raise BrowserError("browser did not open its DevTools port")

    # -- identity ------------------------------------------------------------------
    def version(self) -> dict:
        return self.cdp.call("Browser.getVersion")

    def process_info(self) -> list[dict]:
        infos = self.cdp.call("SystemInfo.getProcessInfo", timeout=30)["processInfo"]
        for p in infos:
            if p["type"] == "browser":
                if self.browser_pid and p["id"] != self.browser_pid:
                    self.handoffs.append({"old": self.browser_pid, "new": p["id"], "time": time.time()})
                self.browser_pid = p["id"]
            self.seen_pids[p["id"]] = p["type"]
        return infos

    def verify_identity(self) -> dict:
        """The DevTools browser must be in our job, run our exe and carry our --user-data-dir."""
        self.process_info()
        if not self.browser_pid:
            raise BrowserError("no browser process in SystemInfo.getProcessInfo")
        in_job = self.job.contains(self.browser_pid)
        cmd = [p for p in wp.command_lines(self.exe.name) if p["pid"] == self.browser_pid]
        bound = bool(cmd) and str(self.udd).lower() in cmd[0]["cmd"].lower().replace('"', "")
        same_exe = bool(cmd) and Path(cmd[0]["path"]).resolve() == self.exe.resolve()
        rec = {"browser_pid": self.browser_pid, "launcher_pid": self.launcher_pid,
               "handoff": self.browser_pid != self.launcher_pid, "in_job": in_job,
               "udd_on_cmdline": bound, "exe_matches": same_exe}
        if not (in_job and bound and same_exe):
            raise BrowserError(f"browser identity check failed: {rec}")
        return rec

    def tree_pids(self) -> set[int]:
        pids = set(self.job.pids())
        if self.browser_pid:
            snap = wp.snapshot()
            frontier = {self.browser_pid}
            seen = set(frontier)
            while frontier:
                nxt = {pid for pid, (ppid, _) in snap.items() if ppid in frontier and pid not in seen}
                seen |= nxt
                frontier = nxt
            pids |= seen
        return pids

    def gpu_info(self) -> dict:
        info = self.cdp.call("SystemInfo.getInfo", timeout=60)
        gpu = info.get("gpu", {})
        devs = [{"vendorId": d.get("vendorId"), "deviceId": d.get("deviceId"),
                 "vendor": d.get("vendorString"), "device": d.get("deviceString"),
                 "driver": d.get("driverVersion")} for d in gpu.get("devices", [])]
        fs = gpu.get("featureStatus", {})
        return {"devices": devs, "featureStatus": {k: fs.get(k) for k in
                ("gpu_compositing", "rasterization", "video_decode", "webgl", "webgpu", "canvas_oop_rasterization")
                if k in fs}, "driverBugWorkarounds_count": len(gpu.get("driverBugWorkarounds", []))}

    # -- tabs --------------------------------------------------------------------------
    def first_tab(self) -> "Tab":
        targets = self.cdp.call("Target.getTargets")["targetInfos"]
        pages = [t for t in targets if t["type"] == "page" and not t["url"].startswith("chrome-extension")]
        if not pages:
            return self.new_tab("about:blank")
        return self.attach(pages[0]["targetId"])

    def attach(self, target_id: str) -> "Tab":
        if target_id in self.tabs:
            return self.tabs[target_id]
        sess = self.cdp.call("Target.attachToTarget", {"targetId": target_id, "flatten": True})["sessionId"]
        tab = Tab(self, target_id, sess)
        self.tabs[target_id] = tab
        return tab

    def new_tab(self, url="about:blank", background=False) -> "Tab":
        tid = self.cdp.call("Target.createTarget", {"url": url, "background": background})["targetId"]
        return self.attach(tid)

    def activate(self, tab: "Tab"):
        self.cdp.call("Target.activateTarget", {"targetId": tab.target})

    def close_tab(self, tab: "Tab"):
        try:
            self.cdp.call("Target.closeTarget", {"targetId": tab.target})
        finally:
            self.tabs.pop(tab.target, None)

    def window_bounds(self, tab: "Tab") -> dict:
        win = self.cdp.call("Browser.getWindowForTarget", {"targetId": tab.target})
        return win.get("bounds", {})

    def pump(self, seconds: float):
        self.cdp.pump(seconds)

    # -- shutdown --------------------------------------------------------------------------
    def close(self, timeout: float = 60) -> dict:
        """Browser.close, then wait for every process in our job to exit.

        Anything still alive after `timeout` is terminated only if it is in our job (so it is a
        process this harness started, or a descendant of one) and is not the harness itself.
        """
        t0 = time.monotonic()
        try:
            self.cdp.call("Browser.close", timeout=20)
        except Exception:
            pass
        try:
            self.cdp.close()
        except Exception:
            pass
        killed = []
        while time.monotonic() - t0 < timeout:
            if not self.job.pids():
                break
            time.sleep(0.1)
        left = self.job.pids()
        for pid in left:
            h = wp.k32.OpenProcess(wp.PROCESS_TERMINATE | wp.PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
            if h:
                if self.job.contains(pid):
                    wp.k32.TerminateProcess(h, 1)
                    killed.append(pid)
                wp.k32.CloseHandle(h)
        if killed:
            time.sleep(1.0)
        return {"close_s": round(time.monotonic() - t0, 2), "killed": killed,
                "launcher_exit": self._launcher.exit_code(), "handoffs": self.handoffs}


class Tab:
    def __init__(self, browser: Browser, target: str, sess: str):
        self.b, self.target, self.sess = browser, target, sess

    def call(self, method, params=None, timeout=60):
        return self.b.cdp.call(method, params, session=self.sess, timeout=timeout)

    def js(self, expr: str, timeout: float = 60):
        r = self.call("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True},
                      timeout=timeout)
        if r.get("exceptionDetails"):
            ed = r["exceptionDetails"]
            desc = (ed.get("exception") or {}).get("description") or ed.get("text")
            raise RuntimeError("js: " + str(desc)[:500])
        return r.get("result", {}).get("value")

    def navigate(self, url: str, timeout: float = 60, wait_load: bool = True) -> dict:
        t0 = time.monotonic()
        r = self.call("Page.navigate", {"url": url}, timeout=timeout)
        if r.get("errorText"):
            raise RuntimeError(f"navigate {url}: {r['errorText']}")
        if wait_load:
            self.wait_ready(timeout - (time.monotonic() - t0))
        return {"url": url, "seconds": round(time.monotonic() - t0, 3)}

    def wait_ready(self, timeout: float = 60, expr: str = "document.readyState === 'complete'"):
        end = time.monotonic() + max(timeout, 1)
        while time.monotonic() < end:
            try:
                if self.js(expr, timeout=10):
                    return True
            except Exception:
                pass
            self.b.pump(0.05)
        raise TimeoutError(f"page not ready: {expr}")

    def click_xy(self, x, y):
        self.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x, "y": y})
        self.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1})
        self.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1})

    def click_selector(self, selector: str):
        r = self.js(f"(() => {{ const e = document.querySelector({json.dumps(selector)}); if (!e) return null;"
                    " const r = e.getBoundingClientRect(); return {x: r.x + r.width / 2, y: r.y + r.height / 2}; })()")
        if not r:
            raise RuntimeError(f"selector not found: {selector}")
        self.click_xy(r["x"], r["y"])

    def key(self, key: str, code: str, vk: int, text: str | None = None):
        base = {"key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk}
        down = dict(base, type="keyDown" if text else "rawKeyDown")
        if text:
            down.update(text=text, unmodifiedText=text)
        self.call("Input.dispatchKeyEvent", down)
        self.call("Input.dispatchKeyEvent", dict(base, type="keyUp"))

    def wheel(self, notches: int, delta: int = 100, interval_s: float = 0.04, x=800, y=500):
        """Mouse-wheel input at a fixed cadence (deterministic total distance = notches x delta)."""
        t_next = time.perf_counter()
        for _ in range(abs(notches)):
            self.call("Input.dispatchMouseEvent", {"type": "mouseWheel", "x": x, "y": y, "deltaX": 0,
                                                   "deltaY": delta if notches > 0 else -delta})
            t_next += interval_s
            left = t_next - time.perf_counter()
            if left > 0:
                time.sleep(left)

    def scroll_gesture(self, distance: int, speed: int, x=800, y=500, timeout=120):
        # yDistance < 0 scrolls down. preventFling keeps the distance deterministic.
        self.call("Input.synthesizeScrollGesture",
                  {"x": x, "y": y, "yDistance": -distance, "speed": speed, "gestureSourceType": "mouse",
                   "preventFling": True, "repeatCount": 1}, timeout=timeout)


def fresh_udd(root: Path, name: str) -> Path:
    udd = root / name
    if udd.exists():
        shutil.rmtree(udd)
    udd.mkdir(parents=True)
    return udd
