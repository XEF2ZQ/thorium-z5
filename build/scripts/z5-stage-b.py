"""Stage b of the Zen 5 Thorium build: training -> profile -> final build -> package.

    python -u -B C:\\src\\build-runtime\\z5-stage-b.py

Runs natively on Windows (Python 3.12, standard library only). Resumable: every
finished step is recorded in C:\\z5-artifacts\\state.json under "stage_b" and is
skipped on the next run. Build steps go through C:\\src\\run-thorium-step.py
(keep-awake, battery guard, hard-stop deadline, download allowlist).

Steps
  1 train      S1..S5 with the instrumented browser (visible window, real GPU path)
  2 profile    per-scenario merge, weighted merge -> C:\\z5-artifacts\\z5.profdata
               (second failed attempt -> Chromium's fallback profile, logged)
  3 cleanup    delete out\\z5_instr and raw profiles (keeps z5.profdata)
  4 final      gn gen + flag audit + ThinLTO/PGO build of out\\z5_final
  5 validate   check_simd, version, headless smoke, profile-consumed check
  6 package    C:\\z5-artifacts\\Thorium-Z5 portable folder, launchers, shortcuts
  7 report     REPORT.md; then informational AVX-512 instruction count
"""
from __future__ import annotations

import base64
from datetime import datetime
import ctypes
import glob
import hashlib
import http.server
import json
import os
from pathlib import Path
import random
import re
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time
import urllib.request

# ----------------------------------------------------------------------------
# Paths and policy
# ----------------------------------------------------------------------------
WORK = Path(r"C:\src")
OUT = Path(r"C:\z5-artifacts")
RUNTIME = WORK / "build-runtime"
SRC = WORK / "chromium" / "src"
WRAPPER = WORK / "run-thorium-step.py"
STATE = OUT / "state.json"
INSTR = SRC / "out" / "z5_instr"
FINAL = SRC / "out" / "z5_final"
LLVM_BIN = SRC / "third_party" / "llvm-build" / "Release+Asserts" / "bin"
PROFDATA = LLVM_BIN / "llvm-profdata.exe"
OBJDUMP = LLVM_BIN / "llvm-objdump.exe"
TRAIN_ROOT = OUT / "train"
PROFILE = OUT / "z5.profdata"
PACKAGE = OUT / "Thorium-Z5"
YT_PROFILE_DIR = OUT / "train" / "yt-profile"   # persistent, signed in by the user
EXISTING_THORIUM = Path(os.environ.get("LOCALAPPDATA", r"C:\Users\Default\AppData\Local")) / "Thorium" / "Application"
JOBS = os.environ.get("Z5_JOBS", "14")  # 20 ran one PGO compile out of memory on 32 GB

TRAIN_BUDGET_MIN = 40
MIX = {"S1": 0.25, "S2": 0.35, "S3": 0.15, "S4": 0.10, "S5": 0.15}
REQUIRED_SCENARIOS = ("S1", "S2")      # without these the profile is not representative
MAX_WEIGHT = 100000

# Same feature switches Chromium's tools/pgo/generate_profile.py uses on Windows
# (spare renderers dump profiles too early; hang watcher creates dumps).
TRAIN_DISABLED_FEATURES = [
    "SpareRendererForSitePerProcess", "AndroidWarmUpSpareRendererWithTimeout",
    "EnableHangWatcher", "EnableHangWatcherOnGpuProcess", "SessionRestoreInfobar",
]

# Allowlisted live sites (public pages only; no logins, carts, forms, ads, consent clicks).
S2_SITES = [
    "https://www.notebookcheck.com/",
    "https://www.notebookcheck.net/",
    "https://www.amazon.de/s?k=laptop",
    "https://www.amazon.de/s?k=kopfh%C3%B6rer",
    "https://www.amazon.de/gp/bestsellers/computers",
    "https://en.wikipedia.org/wiki/Main_Page",
    "https://en.wikipedia.org/wiki/Special:Random",
    "https://commons.wikimedia.org/wiki/Main_Page",
    "https://www.theguardian.com/international",
    "https://www.bbc.com/news",
]
S3_SITES = [
    "https://github.com/gz83/thorium",
    "https://github.com/gz83/thorium/issues",
    "https://github.com/chromium/chromium/blob/main/README.md",
    "https://developer.mozilla.org/en-US/docs/Web/JavaScript",
    "https://www.openstreetmap.org/#map=12/47.4979/19.0402",
]
S4_YOUTUBE_WATCH = "https://www.youtube.com/watch?v=aqz-KE-bpKQ"   # Big Buck Bunny 4K60 (Blender)
S4_YOUTUBE = "https://www.youtube-nocookie.com/embed/aqz-KE-bpKQ?autoplay=1&mute=1"
S4_LOCAL_MEDIA = [  # Chromium test clips: H.264, VP8/VP9, AV1, HEVC (platform decoder)
    "bear-1280x720.mp4", "bear-1280x720.webm", "bear-av1-640x480.webm",
    "bear-1280x720-hevc.mp4", "bbb-320x240-2video-2audio.mp4",
]
FOLLOW_DENY = re.compile(
    r"login|signin|sign-in|logout|account|register|cart|checkout|basket|wishlist|"
    r"/ap/|/gp/cart|subscribe|consent|privacy|cookie|/ads?/|doubleclick|redirect|"
    r"\.pdf$|\.zip$|\.exe$|download|mailto:|javascript:", re.I)


# ----------------------------------------------------------------------------
# Small utilities
# ----------------------------------------------------------------------------
def stamp():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def log(message):
    print(f"{stamp()} [stage-b] {message}", flush=True)


def load_state():
    return json.loads(STATE.read_text(encoding="utf-8-sig"))


def save_state(state):
    state["updated_local"] = stamp()
    tmp = STATE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, STATE)


def sb(state):
    return state.setdefault("stage_b", {})


def mark(state, key, value=True):
    sb(state)[key] = value
    save_state(state)


def free_gib():
    return round(shutil.disk_usage(str(WORK)).free / 2**30, 2)


def deadline(state):
    return datetime.fromisoformat(state["hard_stop_local"])


def past_deadline(state):
    return datetime.now().astimezone() >= deadline(state)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def write_status(state, headline, bullets=()):
    lines = ["# Thorium Zen 5 build status", "", headline, ""]
    lines += [f"- {b}" for b in bullets]
    lines += ["", f"Updated {stamp()}. Free space on C: {free_gib()} GiB. Hard stop: {state['hard_stop_local']}.",
              "", "Resume: `powershell -ExecutionPolicy Bypass -File C:\\src\\build-runtime\\launch-pipeline.ps1 b`", ""]
    (OUT / "STATUS.md").write_text("\n".join(lines), encoding="utf-8")


def tail(path, count=40):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").splitlines()[-count:]
    except OSError as exc:
        return [f"(log unreadable: {exc})"]


def block(state, step, detail, logfile=None, fix=""):
    body = [f"# Blocked in stage b at `{step}`", "", f"Time: {stamp()}", "", "## What happened", detail, ""]
    if fix:
        body += ["## One-step fix", fix, ""]
    if logfile:
        body += ["## Last 40 log lines", "```", *tail(logfile), "```", ""]
    body += ["## Resume", "`powershell -ExecutionPolicy Bypass -File C:\\src\\build-runtime\\launch-pipeline.ps1 b`", ""]
    (OUT / "BLOCKED.md").write_text("\n".join(body), encoding="utf-8")
    state["status"] = "blocked"
    state["step"] = f"stage b blocked at {step}"
    save_state(state)
    write_status(state, f"Blocked at `{step}`. Details are in BLOCKED.md.", [detail])
    log(f"BLOCKED at {step}: {detail}")


# Keep the machine (and the display, during training) awake.
ES_CONTINUOUS, ES_SYSTEM_REQUIRED, ES_DISPLAY_REQUIRED = 0x80000000, 0x1, 0x2


def keep_awake(display=False):
    if os.name != "nt":
        return
    flags = ES_CONTINUOUS | ES_SYSTEM_REQUIRED | (ES_DISPLAY_REQUIRED if display else 0)
    ctypes.windll.kernel32.SetThreadExecutionState(flags)


def on_battery_low():
    if os.name != "nt":
        return False
    raw = ctypes.create_string_buffer(12)
    if not ctypes.windll.kernel32.GetSystemPowerStatus(raw):
        return False
    ac, charge = raw.raw[0], raw.raw[2]
    return ac == 0 and charge != 255 and charge < 40


def run_wrapped(state, name, cmdline):
    """Run a build command through run-thorium-step.py. Returns (rc, logfile)."""
    logfile = OUT / f"stage-b-{name}.log"
    log(f"START {name}: {cmdline}")
    state["step"] = f"stage b: {name} running"
    state["status"] = "running"
    save_state(state)
    with open(logfile, "w", encoding="utf-8", errors="replace") as handle:
        rc = subprocess.call([sys.executable, str(WRAPPER), str(SRC), cmdline],
                             stdout=handle, stderr=subprocess.STDOUT)
    log(f"END   {name}: exit {rc}; free {free_gib()} GiB")
    return rc, logfile


def run_plain(args, timeout=None, cwd=None):
    proc = subprocess.run([str(a) for a in args], capture_output=True, text=True,
                          errors="replace", timeout=timeout, cwd=cwd)
    return proc.returncode, proc.stdout + proc.stderr


# ----------------------------------------------------------------------------
# Minimal WebSocket + Chrome DevTools Protocol client (stdlib only)
# ----------------------------------------------------------------------------
class WebSocket:
    def __init__(self, url, timeout=60):
        m = re.match(r"ws://([^/:]+):(\d+)(/.*)", url)
        if not m:
            raise ValueError(f"unsupported websocket url {url}")
        host, port, path = m[1], int(m[2]), m[3]
        self.sock = socket.create_connection((host, port), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        request = (f"GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\n"
                   f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
        self.sock.sendall(request.encode())
        response = b""
        while b"\r\n\r\n" not in response:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("websocket handshake closed")
            response += chunk
        head, self.buffer = response.split(b"\r\n\r\n", 1)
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

    def _send_frame(self, opcode, payload):
        header = bytes([0x80 | opcode])
        n = len(payload)
        if n < 126:
            header += bytes([0x80 | n])
        elif n < 65536:
            header += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            header += bytes([0x80 | 127]) + struct.pack(">Q", n)
        mask = os.urandom(4)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(header + mask + masked)

    def send(self, text):
        self._send_frame(0x1, text.encode("utf-8"))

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
                self._send_frame(0xA, payload)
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
            self._send_frame(0x8, b"")
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass


class CDP:
    """Browser-level connection; page commands go through flattened sessions."""

    def __init__(self, ws_url):
        self.ws = WebSocket(ws_url)
        self.next_id = 0
        self.events = []

    def call(self, method, params=None, session=None, timeout=60):
        self.next_id += 1
        msg = {"id": self.next_id, "method": method, "params": params or {}}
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
            if data.get("id") == self.next_id:
                if "error" in data:
                    raise RuntimeError(f"CDP {method}: {data['error'].get('message')}")
                return data.get("result", {})
            if "method" in data:
                self.events.append(data)
                del self.events[:-500]

    def wait_event(self, method, session=None, timeout=45):
        end = time.monotonic() + timeout
        while True:
            for i, ev in enumerate(self.events):
                if ev["method"] == method and (session is None or ev.get("sessionId") == session):
                    del self.events[: i + 1]
                    return ev
            left = end - time.monotonic()
            if left <= 0:
                return None
            self.ws.settimeout(left)
            try:
                data = json.loads(self.ws.recv())
            except (socket.timeout, TimeoutError):
                return None
            if "method" in data:
                self.events.append(data)

    def close(self):
        self.ws.close()


class Browser:
    """One instrumented browser process driven over CDP."""

    def __init__(self, exe, user_data_dir, profraw_dir, extra_args=(), headless=False):
        self.exe, self.udd = Path(exe), Path(user_data_dir)
        self.udd.mkdir(parents=True, exist_ok=True)
        port_file = self.udd / "DevToolsActivePort"
        port_file.unlink(missing_ok=True)
        env = os.environ.copy()
        if profraw_dir:
            Path(profraw_dir).mkdir(parents=True, exist_ok=True)
            env["LLVM_PROFILE_FILE"] = str(Path(profraw_dir) / "default-%2m.profraw")
        args = [str(self.exe), f"--user-data-dir={self.udd}", "--remote-debugging-port=0",
                "--no-first-run", "--no-default-browser-check", "--disable-search-engine-choice-screen",
                "--disable-backgrounding-occluded-windows",
                f"--disable-features={','.join(TRAIN_DISABLED_FEATURES)}",
                "--window-position=0,0", "--window-size=1600,1000", *extra_args]
        if headless:
            args.append("--headless")
        args.append("about:blank")
        self.proc = subprocess.Popen(args, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        end = time.monotonic() + 90
        while not port_file.exists() or len(port_file.read_text().splitlines()) < 2:
            if self.proc.poll() is not None:
                raise RuntimeError(f"browser exited early with {self.proc.returncode}")
            if time.monotonic() > end:
                self.kill()
                raise TimeoutError("browser did not open its DevTools port")
            time.sleep(0.3)
        port, path = port_file.read_text().splitlines()[:2]
        self.cdp = CDP(f"ws://127.0.0.1:{port}{path}")
        self.session = None
        self.target = None

    # -- tabs ---------------------------------------------------------------
    def attach_first_page(self):
        targets = self.cdp.call("Target.getTargets")["targetInfos"]
        pages = [t for t in targets if t["type"] == "page"]
        if pages:
            self.use_tab(pages[0]["targetId"])
        else:
            self.new_tab("about:blank", focus=True)
        return self.target

    def use_tab(self, target_id):
        session = self.cdp.call("Target.attachToTarget", {"targetId": target_id, "flatten": True})["sessionId"]
        self.cdp.call("Page.enable", session=session)
        self.cdp.call("Runtime.enable", session=session)
        self.session, self.target = session, target_id
        try:
            self.cdp.call("Target.activateTarget", {"targetId": target_id})
        except Exception:
            pass

    def new_tab(self, url="about:blank", focus=True, background=False):
        target = self.cdp.call("Target.createTarget", {"url": url, "background": background})["targetId"]
        if focus:
            self.use_tab(target)
        return target

    def close_tab(self, target_id):
        try:
            self.cdp.call("Target.closeTarget", {"targetId": target_id})
        except Exception:
            pass

    # -- page helpers ---------------------------------------------------------
    def navigate(self, url, timeout=45):
        self.cdp.events.clear()
        result = self.cdp.call("Page.navigate", {"url": url}, session=self.session, timeout=timeout)
        if result.get("errorText"):
            raise RuntimeError(f"navigation failed: {result['errorText']}")
        self.cdp.wait_event("Page.loadEventFired", session=self.session, timeout=timeout)

    def evaluate(self, expression, timeout=30):
        result = self.cdp.call("Runtime.evaluate", {"expression": expression, "returnByValue": True,
                                                    "awaitPromise": True},
                               session=self.session, timeout=timeout)
        return result.get("result", {}).get("value")

    def scroll(self, distance, speed=1400):
        # Negative yDistance scrolls down. Mouse-wheel style, like real desktop use.
        self.cdp.call("Input.synthesizeScrollGesture",
                      {"x": 800, "y": 500, "yDistance": distance, "speed": speed,
                       "gestureSourceType": "mouse", "repeatCount": 1},
                      session=self.session, timeout=120)

    def same_site_links(self, limit=40):
        js = ("(() => { const h = location.hostname; const out = [];"
              " for (const a of document.querySelectorAll('a[href]')) {"
              "  try { const u = new URL(a.href, location.href);"
              "   if (u.hostname === h && u.protocol.startsWith('http') && u.pathname.length > 12"
              "       && u.href !== location.href) out.push(u.href.split('#')[0]); } catch (e) {} }"
              " return [...new Set(out)].slice(0, 400); })()")
        links = self.evaluate(js) or []
        links = [l for l in links if not FOLLOW_DENY.search(l)]
        random.shuffle(links)
        return links[:limit]

    # -- shutdown -------------------------------------------------------------
    def close(self, timeout=90):
        """Clean shutdown so every process writes its profile."""
        try:
            self.cdp.call("Browser.close", timeout=20)
        except Exception:
            pass
        try:
            self.cdp.close()
        except Exception:
            pass
        try:
            self.proc.wait(timeout=timeout)
            return True
        except subprocess.TimeoutExpired:
            log("browser did not exit cleanly; killing it (that session's profile may be partial)")
            self.kill()
            return False

    def kill(self):
        try:
            self.proc.kill()
            self.proc.wait(timeout=30)
        except Exception:
            pass


# ----------------------------------------------------------------------------
# Local HTTP server for benchmarks and media (serves the Chromium checkout)
# ----------------------------------------------------------------------------
MEDIA_PAGE = """<!doctype html><meta charset=utf-8><title>z5 media</title>
<style>body{margin:0;background:#111;color:#eee;font:14px sans-serif}video{width:960px;height:540px;display:block}</style>
<p id=s>media</p><video id=v muted playsinline loop autoplay></video>
<script>
const clips = %s; let i = 0; const v = document.getElementById('v');
function next(){ const c = clips[i++ %% clips.length]; document.getElementById('s').textContent = c;
  v.src = '/media/test/data/' + c; v.play().catch(()=>{}); }
setInterval(next, 25000); next();
</script>"""

IDLE_PAGE = """<!doctype html><meta charset=utf-8><title>z5 idle</title>
<h1>Idle page</h1><p id=t></p><div style="height:3000px;background:linear-gradient(#fff,#ccd)"></div>
<script>setInterval(()=>{document.getElementById('t').textContent=new Date().toLocaleTimeString()},1000)</script>"""


class LocalServer:
    def __init__(self, root):
        root = str(root)

        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a, **k):
                super().__init__(*a, directory=root, **k)

            def log_message(self, *a):
                pass

            def do_GET(self):
                pages = {"/z5/media.html": MEDIA_PAGE % json.dumps(S4_LOCAL_MEDIA),
                         "/z5/idle.html": IDLE_PAGE}
                if self.path in pages:
                    body = pages[self.path].encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                super().do_GET()

        Handler.extensions_map.update({".mjs": "text/javascript", ".js": "text/javascript",
                                       ".wasm": "application/wasm", ".webm": "video/webm",
                                       ".mp4": "video/mp4"})
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def url(self, path):
        return f"http://127.0.0.1:{self.port}{path}"

    def stop(self):
        self.httpd.shutdown()


# ----------------------------------------------------------------------------
# Training scenarios
# ----------------------------------------------------------------------------
def browse_site(b, url, until, pauses=(1.2, 3.5), follow=2):
    """Load a page, scroll through it with reading pauses, follow a few same-site links."""
    queue = [url]
    visited = 0
    while queue and time.monotonic() < until and visited < 1 + follow:
        target = queue.pop(0)
        try:
            b.navigate(target)
        except Exception as exc:
            log(f"  skip {target}: {exc}")
            continue
        visited += 1
        time.sleep(2.0)
        for i in range(random.randint(6, 12)):
            if time.monotonic() >= until:
                break
            try:
                b.scroll(-random.randint(500, 1100) if i % 5 != 4 else random.randint(300, 700))
            except Exception as exc:
                log(f"  scroll failed on {target}: {exc}")
                break
            time.sleep(random.uniform(*pauses))
        if visited == 1 and follow:
            try:
                queue += b.same_site_links(limit=follow)
            except Exception:
                pass


def _run_speedometer(b, server, until):
    b.navigate(server.url("/third_party/speedometer/v3.1/index.html?startAutomatically&iterationCount=10"))
    started = time.monotonic()
    while time.monotonic() < until:
        time.sleep(3)
        try:
            if b.evaluate("location.hash") in ("#summary", "#details"):
                score = b.evaluate("(document.querySelector('#summary')?.innerText || '').replace(/\\s+/g,' ').slice(0,60)")
                log(f"  Speedometer done in {time.monotonic() - started:.0f} s: {score}")
                return True
        except Exception:
            pass
    return False


def _run_jetstream(b, server, until):
    b.navigate(server.url("/third_party/jetstream/v3.0/index.html"))
    time.sleep(3)
    try:
        if not b.evaluate("typeof JetStream !== 'undefined'"):
            log("  JetStream did not load; skipping it")
            return False
        b.evaluate("JetStream.isDone === false && JetStream.start && (JetStream.start(), true)")
    except Exception as exc:
        log(f"  JetStream start failed: {exc}")
        return False
    started = time.monotonic()
    while time.monotonic() < until:
        time.sleep(5)
        try:
            if b.evaluate("JetStream.isDone === true"):
                score = b.evaluate("document.querySelector('.score')?.textContent || ''")
                log(f"  JetStream done in {time.monotonic() - started:.0f} s: score {score}")
                return True
        except Exception:
            pass
    return False


def scenario_s1(exe, udd, raw, server, until):
    """Benchmarks from the local checkout, alternated until the S1 budget is used up."""
    b = Browser(exe, udd, raw)
    try:
        b.attach_first_page()
        rounds, jetstream_ok = 0, True
        while time.monotonic() < until - 20:
            rounds += 1
            log(f"  S1 round {rounds}: Speedometer 3.1")
            _run_speedometer(b, server, until)
            if jetstream_ok and time.monotonic() < until - 60:
                log(f"  S1 round {rounds}: JetStream 3")
                jetstream_ok = _run_jetstream(b, server, until)
    finally:
        b.close()


def scenario_s2(exe, udd, raw, server, until):
    b = Browser(exe, udd, raw)
    try:
        b.attach_first_page()
        sites = S2_SITES[:]
        while time.monotonic() < until:
            random.shuffle(sites)
            for url in sites:
                if time.monotonic() >= until:
                    break
                log(f"  S2 {url}")
                browse_site(b, url, until, follow=2)
    finally:
        b.close()


def scenario_s3(exe, udd, raw, server, until):
    b = Browser(exe, udd, raw)
    try:
        b.attach_first_page()
        while time.monotonic() < until:
            for url in S3_SITES:
                if time.monotonic() >= until:
                    break
                log(f"  S3 {url}")
                browse_site(b, url, until, pauses=(1.0, 2.5), follow=1)
    finally:
        b.close()


YT_PLAY = ("(() => { const v = document.querySelector('video'); if (!v) return 'no-video';"
           " v.muted = true; v.play().catch(()=>{}); return 'ok'; })()")
YT_STATE = ("(() => { const v = document.querySelector('video'); if (!v) return null;"
            " return {t: Math.round(v.currentTime), paused: v.paused, w: v.videoWidth, h: v.videoHeight}; })()")


def _youtube(b, url, until, label):
    try:
        b.navigate(url)
    except Exception as exc:
        log(f"  {label}: {exc}")
        return False
    time.sleep(5)
    host = b.evaluate("location.hostname") or ""
    if "consent" in host:
        log(f"  {label}: landed on a consent page (not signed in); not clicking it")
        return False
    try:
        signed_in = b.evaluate("!!document.querySelector('#avatar-btn, ytd-topbar-menu-button-renderer img')")
        b.evaluate("document.querySelector('.ytp-large-play-button')?.click()")
        b.evaluate(YT_PLAY)
    except Exception:
        signed_in = None
    time.sleep(10)
    st = b.evaluate(YT_STATE)
    log(f"  {label}: signed_in={signed_in} video={st}")
    if not st or st.get("paused") or not st.get("t"):
        return False
    while time.monotonic() < until:
        time.sleep(30)
        try:
            b.evaluate(YT_PLAY)
            st = b.evaluate(YT_STATE)
        except Exception:
            break
    log(f"  {label}: stopped at {st}")
    return True


def scenario_s4(exe, udd, raw, server, until):
    b = Browser(exe, udd, raw)
    try:
        b.attach_first_page()
        yt_end = time.monotonic() + 0.6 * max(0, until - time.monotonic())
        if not _youtube(b, S4_YOUTUBE_WATCH, yt_end, "YouTube watch page"):
            _youtube(b, S4_YOUTUBE, yt_end, "YouTube embed")
        log("  S4 local test clips (H.264, VP8, AV1, HEVC)")
        b.navigate(server.url("/z5/media.html"))
        while time.monotonic() < until:
            time.sleep(5)
    finally:
        b.close()


def scenario_s5(exe, udd, raw, server, until):
    """Startup / tab churn / idle / background tab."""
    budget = max(0, until - time.monotonic())
    cycles_end = time.monotonic() + budget * 0.4
    cycles = 0
    while cycles < 10 and time.monotonic() < cycles_end:
        b = Browser(exe, udd, raw)
        try:
            b.attach_first_page()
            b.navigate(server.url("/z5/idle.html"))
            time.sleep(2)
        except Exception as exc:
            log(f"  launch cycle {cycles} issue: {exc}")
        finally:
            b.close()
        cycles += 1
    log(f"  S5 {cycles} launch/quit cycles")
    b = Browser(exe, udd, raw)
    try:
        b.attach_first_page()
        b.navigate(server.url("/z5/idle.html"))
        rest = max(0, until - time.monotonic())
        tabs_end = time.monotonic() + rest * 0.3
        while time.monotonic() < tabs_end:
            t = b.new_tab("https://en.wikipedia.org/wiki/Special:Random", focus=False)
            time.sleep(3)
            b.close_tab(t)
        idle_end = time.monotonic() + max(0, until - time.monotonic()) / 2
        while time.monotonic() < idle_end:          # visible idle page
            time.sleep(5)
        b.new_tab(server.url("/z5/idle.html"), focus=False, background=True)
        b.new_tab("about:blank", focus=True)        # idle page now sits in a background tab
        while time.monotonic() < until:
            time.sleep(5)
    finally:
        b.close()


SCENARIOS = {"S1": scenario_s1, "S2": scenario_s2, "S3": scenario_s3, "S4": scenario_s4, "S5": scenario_s5}


def run_training(state, exe, attempt):
    """Runs all scenarios; returns {scenario: profraw_dir}."""
    random.seed(20261207 + attempt)
    keep_awake(display=True)
    server = LocalServer(SRC)
    results = {}
    try:
        for name, fn in SCENARIOS.items():
            minutes = TRAIN_BUDGET_MIN * MIX[name]
            raw = TRAIN_ROOT / f"attempt{attempt}" / name / "raw"
            udd = TRAIN_ROOT / f"attempt{attempt}" / name / "user-data"
            keep_udd = False
            if name == "S4" and (YT_PROFILE_DIR / "Default").is_dir():
                udd, keep_udd = YT_PROFILE_DIR, True
            if raw.exists():
                shutil.rmtree(raw, ignore_errors=True)
            log(f"Scenario {name}: {minutes:.0f} min")
            state["step"] = f"stage b: training {name} (attempt {attempt})"
            save_state(state)
            write_status(state, f"Training scenario {name} is running in a visible Thorium window. "
                                "Please don't use the laptop until training ends.")
            until = time.monotonic() + minutes * 60
            try:
                fn(INSTR / "thorium.exe", udd, raw, server, until)
            except Exception as exc:
                log(f"Scenario {name} error: {exc!r}")
            if not keep_udd:
                shutil.rmtree(udd, ignore_errors=True)
            files = glob.glob(str(raw / "*.profraw"))
            log(f"Scenario {name}: {len(files)} profraw files")
            results[name] = raw
            if on_battery_low():
                log("Battery below 40% on DC; stopping training early")
                break
    finally:
        server.stop()
        keep_awake(display=False)
    return results


# ----------------------------------------------------------------------------
# Profile merge and normalization
# ----------------------------------------------------------------------------
def profdata_summary(path):
    rc, out = run_plain([PROFDATA, "show", "--detailed-summary", path], timeout=1800)
    if rc != 0:
        raise RuntimeError(f"llvm-profdata show failed: {out[-500:]}")
    summary = {}
    for key, label in (("functions", "Total functions"), ("max_function", "Maximum function count"),
                       ("max_block", "Maximum internal block count"), ("total", "Total count")):
        m = re.search(rf"^\s*{label}:\s*(\d+)", out, re.M)
        summary[key] = int(m[1]) if m else None
    return summary


def compute_weights(totals, mix, max_weight=MAX_WEIGHT):
    """Integer weights so each scenario's weighted total is proportional to its target share.

    totals: {scenario: total count}, mix: {scenario: target share}. Scenarios with a zero
    total are left out. The smallest weight is 1; weights are capped at max_weight.
    """
    ratios = {s: mix[s] / totals[s] for s in totals if totals[s] and mix.get(s)}
    if not ratios:
        return {}
    base = min(ratios.values())
    return {s: max(1, min(max_weight, round(r / base))) for s, r in ratios.items()}


def build_profile(state, raw_dirs, attempt):
    per = {}
    for name, raw in raw_dirs.items():
        files = sorted(glob.glob(str(Path(raw) / "*.profraw")))
        if not files:
            log(f"{name}: no raw profiles")
            continue
        out = TRAIN_ROOT / f"attempt{attempt}" / f"{name}.profdata"
        rc, text = run_plain([PROFDATA, "merge", "-o", out, *files], timeout=3600)
        if rc != 0 or "invalid profile created" in text:
            log(f"{name}: merge failed: {text[-400:]}")
            continue
        s = profdata_summary(out)
        total = s["total"] or s["max_function"] or 0
        log(f"{name}: functions={s['functions']} total={s['total']} max_function={s['max_function']}")
        if total:
            per[name] = {"file": str(out), "total": total, "summary": s}
    missing = [s for s in REQUIRED_SCENARIOS if s not in per]
    if missing:
        return False, f"required scenarios produced no profile: {missing}", per, {}
    weights = compute_weights({s: v["total"] for s, v in per.items()}, MIX)
    args = [PROFDATA, "merge", "-o", PROFILE]
    args += [f"--weighted-input={weights[s]},{per[s]['file']}" for s in per]
    rc, text = run_plain(args, timeout=3600)
    if rc != 0 or "invalid profile created" in text:
        return False, f"weighted merge failed: {text[-400:]}", per, weights
    final = profdata_summary(PROFILE)
    if not final["functions"] or final["functions"] < 10000 or not final["max_function"]:
        return False, f"merged profile looks too small: {final}", per, weights
    return True, f"ok: {final}", per, weights


# ----------------------------------------------------------------------------
# Steps
# ----------------------------------------------------------------------------
def step_train_and_profile(state):
    s = sb(state)
    if s.get("profile_ready"):
        return True
    exe = INSTR / "thorium.exe"
    if not exe.exists():
        block(state, "train", f"{exe} is missing; stage a must finish first.")
        return False
    attempt = s.get("train_attempts", 0) + 1
    while attempt <= 2:
        s["train_attempts"] = attempt
        save_state(state)
        start = time.monotonic()
        raw_dirs = run_training(state, exe, attempt)
        ok, why, per, weights = build_profile(state, raw_dirs, attempt)
        s.setdefault("training_runs", []).append({
            "attempt": attempt, "minutes": round((time.monotonic() - start) / 60, 1),
            "result": why, "weights": weights,
            "scenario_totals": {k: v["total"] for k, v in per.items()}})
        save_state(state)
        if ok:
            s.update(profile_ready=True, profile_source="own training", profile_weights=weights,
                     profile_sha256=sha256(PROFILE), profile_bytes=PROFILE.stat().st_size)
            save_state(state)
            log(f"Profile ready: {why}")
            return True
        log(f"Training attempt {attempt} not usable: {why}")
        attempt += 1
    fallback = Path(state["fallback_pgo_path"])
    shutil.copyfile(fallback, PROFILE)
    s.update(profile_ready=True, profile_source=f"FALLBACK (Chromium default profile {fallback.name})",
             profile_sha256=sha256(PROFILE), profile_bytes=PROFILE.stat().st_size)
    save_state(state)
    log("Using Chromium's fallback profile after two failed training attempts")
    return True


def step_cleanup(state):
    s = sb(state)
    if s.get("instr_deleted") or s.get("keep_instr"):   # retrain v2 decides about z5_instr itself
        return True
    if not s.get("profile_ready") or not PROFILE.exists():
        return False
    before = free_gib()
    shutil.rmtree(INSTR, ignore_errors=True)
    for d in TRAIN_ROOT.glob("attempt*/*/raw"):
        shutil.rmtree(d, ignore_errors=True)
    s.update(instr_deleted=True, freed_gib=round(free_gib() - before, 1))
    save_state(state)
    log(f"Deleted out\\z5_instr and raw profiles; freed {s['freed_gib']} GiB")
    return True


def _known_args():
    text = (OUT / "gn-args-list.log").read_text(encoding="utf-8-sig", errors="replace")
    return set(re.findall(r"(?m)^([a-z][a-z0-9_]*)\s*=", text))


def step_final_build(state):
    s = sb(state)
    if s.get("final_built"):
        return True
    args = (FINAL / "args.gn").read_text(encoding="utf-8")
    if 'pgo_data_path = "C:/z5-artifacts/z5.profdata"' not in args or "chrome_pgo_phase = 2" not in args:
        block(state, "final_args", "out\\z5_final\\args.gn does not point at C:/z5-artifacts/z5.profdata.")
        return False
    for name, cmd in (("gn_gen_final", r"buildtools\win\gn.exe gen out\z5_final --fail-on-unused-args"),
                      ("audit_final", r"python -B C:\src\build-runtime\audit-z5-objects.py z5_final")):
        if s.get(name):
            continue
        rc, logfile = run_wrapped(state, name, cmd)
        if rc in (124, 125):
            return pause(state, name, rc)
        if rc != 0:
            block(state, name, f"{name} failed (exit {rc}).", logfile,
                  "Read the log tail. For the audit, FAIL lines name the exact object and flag.")
            return False
        mark(state, name)
    tries = s.get("final_build_tries", 0)
    while True:
        tries += 1
        s["final_build_tries"] = tries
        save_state(state)
        jobs = JOBS if tries == 1 else "8"
        rc, logfile = run_wrapped(state, f"build_final_{tries}",
                                  rf"third_party\ninja\ninja.exe -C out\z5_final -j {jobs} -k 10 thorium")
        if rc in (124, 125):
            return pause(state, "build_final", rc)
        if rc == 0:
            mark(state, "final_built", stamp())
            return True
        text = "\n".join(tail(logfile, 400)).lower()
        oom = any(k in text for k in ("out of memory", "not enough memory", "bad_alloc",
                                      "allocation failed", "0xc0000017", "paging file is too small"))
        if tries >= 3:
            block(state, "build_final", f"Final build failed {tries} times.", logfile,
                  "If the log shows memory errors, raise the Windows pagefile (to ~32 GB) and resume.")
            return False
        if oom:
            known = _known_args()
            extra = [a for a in ("max_jobs_per_link = 4", "concurrent_links = 1")
                     if a.split()[0] in known and a.split()[0] not in args]
            if extra:
                args = args.rstrip("\n") + "\n" + "\n".join(extra) + "\n"
                (FINAL / "args.gn").write_text(args, encoding="utf-8", newline="\n")
                s["final_link_memory_limits"] = extra
                save_state(state)
                log(f"Memory pressure: added {extra} to z5_final args (link settings only)")
                rc2, lf2 = run_wrapped(state, f"gn_regen_final_{tries}",
                                       r"buildtools\win\gn.exe gen out\z5_final --fail-on-unused-args")
                if rc2 != 0:
                    block(state, "gn_regen_final", "gn gen failed after adding link memory limits.", lf2)
                    return False
        log(f"Final build attempt {tries} failed (oom={oom}); retrying with fewer jobs")


def pause(state, name, rc):
    why = "the hard-stop deadline" if rc == 124 else "low battery"
    state["status"] = "paused"
    state["step"] = f"stage b paused during {name} ({why})"
    save_state(state)
    write_status(state, f"Paused during `{name}` because of {why}. Run the resume command to continue.")
    log(state["step"])
    return False


def headless_smoke(exe, workdir):
    udd = Path(workdir) / "smoke-user-data"
    shutil.rmtree(udd, ignore_errors=True)
    page = Path(workdir) / "smoke.html"
    page.write_text("<!doctype html><title>z5</title><p id=x>local-ok</p>", encoding="utf-8")
    results = {}
    for label, url in (("data_url", "data:text/html,<p>data-ok</p>"), ("local_file", page.as_uri())):
        try:
            proc = subprocess.run([str(exe), "--headless", f"--user-data-dir={udd}", "--no-first-run",
                                   "--dump-dom", url], capture_output=True, text=True,
                                  errors="replace", timeout=180)
            expect = "data-ok" if label == "data_url" else "local-ok"
            seen = expect in proc.stdout
            # A GUI-subsystem exe may not print to a redirected stdout; a clean exit
            # with no output still counts, a wrong page or a crash does not.
            results[label] = {"exit": proc.returncode, "dom_seen": seen,
                              "ok": proc.returncode == 0 and (seen or not proc.stdout.strip())}
        except subprocess.TimeoutExpired:
            results[label] = {"exit": None, "ok": False}
    shutil.rmtree(udd, ignore_errors=True)
    page.unlink(missing_ok=True)
    return results


def file_version(exe):
    rc, out = run_plain(["powershell", "-NoProfile", "-Command",
                         f"(Get-Item -LiteralPath '{exe}').VersionInfo.ProductVersion"], timeout=60)
    return out.strip() if rc == 0 else None


def step_validate(state):
    s = sb(state)
    if s.get("validated"):
        return True
    v = {}
    rc, out = run_plain([sys.executable, "-B", WORK / "thorium" / "check_simd.py",
                         "--args-file", FINAL / "args.gn"], timeout=120)
    v["check_simd"] = {"exit": rc, "output": out.strip()[-400:]}
    audit = json.loads((OUT / "z5_final-commands-audit.json").read_text(encoding="utf-8"))
    cmds = audit["commands"]
    v["flag_audit"] = audit["summary"]
    v["pgo_use_in_sampled_commands"] = f"{sum(1 for c in cmds if c['info']['pgo_use'])}/{len(cmds)}"
    v["version"] = file_version(FINAL / "thorium.exe")
    v["smoke_build_dir"] = headless_smoke(FINAL / "thorium.exe", OUT)
    s["validation"] = v
    s["validated"] = True
    save_state(state)
    log(f"Validation: {json.dumps(v)[:600]}")
    return True


PACKAGE_SKIP = re.compile(r"(^|/)(obj|gen|pyproto|resources/inspector_overlay)/|\.(pdb|lib|exp|ilk|ninja|"
                          r"runtime_deps|stamp|d|rsp|cc|h|gn|gni|py|pyc|json\.tmp)$|^\.|initialexe/", re.I)
PACKAGE_EXTS = {".exe", ".dll", ".pak", ".bin", ".dat", ".json", ".manifest", ".png"}
PACKAGE_DIRS = ("locales", "WidevineCdm", "MEIPreload", "PrivacySandboxAttestationsPreloaded")
HOST_TOOLS = re.compile(r"^(mksnapshot|torque|gen-regexp-special-case|bytecode_builtins_list_generator|"
                        r"protoc|transport_security_state_generator|character_data_generator|"
                        r"make_top_domain_list_variables|.*_unittests|.*_tests|v8_context_snapshot_generator|"
                        r"flatc|clang_x64|gn|ninja|brotli|top_domain_generator)", re.I)


def _runtime_deps():
    files = set()
    for label in ("//:thorium", "//chrome:chrome"):
        rc, out = run_plain([SRC / "buildtools" / "win" / "gn.exe", "desc", FINAL, label, "runtime_deps"],
                            timeout=300, cwd=SRC)
        if rc == 0:
            files |= {l.strip().replace("\\", "/").removeprefix("./") for l in out.splitlines() if l.strip()}
    return sorted(f for f in files if not f.startswith("..") and not PACKAGE_SKIP.search(f))


def _copy_into(package, rel_paths):
    copied = 0
    for rel in rel_paths:
        src = FINAL / rel
        dst = package / rel
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
            copied += 1
        elif src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            copied += 1
    return copied


def _fallback_layout():
    rels = []
    for p in FINAL.iterdir():
        if p.is_file() and p.suffix.lower() in PACKAGE_EXTS and not HOST_TOOLS.match(p.stem) \
                and not PACKAGE_SKIP.search(p.name) and p.name.lower() not in ("args.gn",):
            rels.append(p.name)
        elif p.is_dir() and p.name in PACKAGE_DIRS:
            rels.append(p.name)
    return rels


def step_package(state):
    s = sb(state)
    if s.get("packaged"):
        return True
    shutil.rmtree(PACKAGE, ignore_errors=True)
    PACKAGE.mkdir(parents=True)
    method = "gn runtime_deps"
    rels = _runtime_deps()
    if "thorium.exe" not in rels:
        method, rels = "file-type layout", _fallback_layout()
    _copy_into(PACKAGE, rels)
    for extra in PACKAGE_DIRS:                      # make sure the data folders came along
        if (FINAL / extra).is_dir() and not (PACKAGE / extra).exists():
            shutil.copytree(FINAL / extra, PACKAGE / extra)
    if not (PACKAGE / "WidevineCdm").exists() and EXISTING_THORIUM.is_dir():
        for cdm in sorted(EXISTING_THORIUM.glob("*/WidevineCdm")):
            shutil.copytree(cdm, PACKAGE / "WidevineCdm")      # copy only; the install is untouched
            s["widevine_copied_from"] = str(cdm)
            break
    smoke = headless_smoke(PACKAGE / "thorium.exe", OUT)
    if not all(r["ok"] for r in smoke.values()) and method != "file-type layout":
        log(f"Package smoke failed with {method}; retrying with the file-type layout")
        shutil.rmtree(PACKAGE, ignore_errors=True)
        PACKAGE.mkdir(parents=True)
        method = "file-type layout"
        _copy_into(PACKAGE, _fallback_layout())
        smoke = headless_smoke(PACKAGE / "thorium.exe", OUT)
    write_launchers(state)
    s.update(packaged=True, package_method=method, package_smoke=smoke,
             package_gib=round(sum(f.stat().st_size for f in PACKAGE.rglob("*") if f.is_file()) / 2**30, 2))
    save_state(state)
    log(f"Packaged with {method}: smoke {smoke}")
    return True


CCX_TOPOLOGY_PS1 = r'''# Lists the L3 cache groups (CCX) of this CPU with their logical-processor masks.
# CCX0 = group with the larger L3 (Zen 5 cores), CCX1 = smaller L3 (Zen 5c cores).
Add-Type -TypeDefinition @"
using System; using System.Runtime.InteropServices;
public static class Z5Topo {
  [DllImport("kernel32.dll", SetLastError=true)]
  static extern bool GetLogicalProcessorInformationEx(int rel, IntPtr buf, ref int len);
  public static string[] L3() {
    int len = 0; GetLogicalProcessorInformationEx(2, IntPtr.Zero, ref len);
    IntPtr buf = Marshal.AllocHGlobal(len);
    try {
      if (!GetLogicalProcessorInformationEx(2, buf, ref len)) throw new System.ComponentModel.Win32Exception();
      var list = new System.Collections.Generic.List<string>(); int off = 0;
      while (off < len) {
        IntPtr p = IntPtr.Add(buf, off); int size = Marshal.ReadInt32(p, 4);
        byte level = Marshal.ReadByte(p, 8); int cacheSize = Marshal.ReadInt32(p, 12); int type = Marshal.ReadInt32(p, 16);
        long mask = Marshal.ReadInt64(p, 40); short group = Marshal.ReadInt16(p, 48);
        if (level == 3 && (type == 0)) list.Add(String.Format("{0};{1};{2}", cacheSize, mask, group));
        off += size;
      }
      return list.ToArray();
    } finally { Marshal.FreeHGlobal(buf); }
  }
}
"@ -ErrorAction SilentlyContinue
function Get-Z5Ccx {
  $groups = [Z5Topo]::L3() | ForEach-Object {
    $f = $_ -split ';'
    [pscustomobject]@{ L3MiB = [int64]$f[0] / 1MB; Mask = [int64]$f[1]; Group = [int]$f[2];
                       LogicalCPUs = ([Convert]::ToString([int64]$f[1], 2) -replace '0','').Length }
  } | Sort-Object L3MiB -Descending
  $i = 0
  foreach ($g in $groups) { $g | Add-Member Name ("CCX$i") -PassThru; $i++ }
}
if ($MyInvocation.InvocationName -ne '.') {
  $ccx = Get-Z5Ccx
  $ccx | Format-Table Name, L3MiB, LogicalCPUs, @{n='Mask';e={'0x{0:X}' -f $_.Mask}}, Group -AutoSize
  if ($ccx.Count -ne 2 -or $ccx[0].L3MiB -ne 16 -or $ccx[1].L3MiB -ne 8) {
    Write-Warning 'Topology differs from the expected 16 MiB + 8 MiB L3 layout of the HX 370.'
  }
}
'''

LAUNCH_PS1 = r'''# Launches the Zen 5 Thorium build with its own profile (never the installed Thorium's).
#   -Mode auto  (default) Windows schedules threads freely.
#   -Mode ccx0  pin to the Zen 5 cluster (16 MiB L3).   UNMEASURED EXPERIMENT
#   -Mode ccx1  pin to the Zen 5c cluster (8 MiB L3).   UNMEASURED EXPERIMENT
# Hard affinity can defeat EcoQoS and core parking and may RAISE power draw.
# ccx1 may reduce cross-CCX traffic; ccx0 favors latency and more L3 per core.
param([ValidateSet('auto','ccx0','ccx1')][string]$Mode = 'auto')
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$exe = Join-Path $here 'thorium.exe'
$profileDir = '__PROFILE__'
$browserArgs = @("--user-data-dir=`"$profileDir`"", '--no-default-browser-check')
if ($Mode -eq 'auto') {
  Start-Process -FilePath $exe -ArgumentList $browserArgs
  return
}
. (Join-Path $here 'ccx-topology.ps1')
$fallback = @{ ccx0 = __CCX0__; ccx1 = __CCX1__ }
try { $ccx = Get-Z5Ccx | Where-Object Name -eq ($Mode.ToUpper()) } catch { $ccx = $null }
$mask = if ($ccx) { $ccx.Mask } else { $fallback[$Mode] }
# 'start /affinity' sets the mask before the first thread runs; child processes inherit it.
$hex = '{0:X}' -f [int64]$mask
$cmdline = "start `"`" /affinity $hex `"$exe`" " + ($browserArgs -join ' ')
Start-Process -FilePath cmd.exe -ArgumentList '/c', $cmdline -WindowStyle Hidden
'''


def write_launchers(state):
    p0 = state.get("phase0", {})
    ccx0 = int(str(p0.get("ccx0_mask", "0xFF")), 16)
    ccx1 = int(str(p0.get("ccx1_mask", "0xFFFF00")), 16)
    (PACKAGE / "ccx-topology.ps1").write_text(CCX_TOPOLOGY_PS1, encoding="utf-8-sig")
    launcher = (LAUNCH_PS1.replace("__PROFILE__", str(OUT / "profile"))
                .replace("__CCX0__", hex(ccx0)).replace("__CCX1__", hex(ccx1)))
    (PACKAGE / "launch-thorium-z5.ps1").write_text(launcher, encoding="utf-8-sig")
    (OUT / "profile").mkdir(exist_ok=True)
    ps = (
        "$d=[Environment]::GetFolderPath('Desktop'); $w=New-Object -ComObject WScript.Shell; "
        "foreach($m in @(@('auto','Thorium Z5'),@('ccx1','Thorium Z5 (CCX1 experiment)'))){ "
        "$s=$w.CreateShortcut((Join-Path $d ($m[1]+'.lnk'))); "
        "$s.TargetPath=\"$env:SystemRoot\\System32\\WindowsPowerShell\\v1.0\\powershell.exe\"; "
        f"$s.Arguments='-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File \"{PACKAGE}\\launch-thorium-z5.ps1\" -Mode '+$m[0]; "
        f"$s.IconLocation='{PACKAGE}\\thorium.exe,0'; $s.WorkingDirectory='{PACKAGE}'; $s.Save() }}"
    )
    rc, out = run_plain(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps], timeout=120)
    sb(state)["shortcuts"] = "created" if rc == 0 else f"failed: {out[-300:]}"
    save_state(state)


def avx512_count(binary, budget_s=2400):
    """Informational: count AVX-512 mask-register and zmm instructions in the binary."""
    if not OBJDUMP.exists():
        return {"skipped": "llvm-objdump not found"}
    counts = {"kmov": 0, "k_reg_ops": 0, "zmm": 0, "lines": 0}
    k_ops = re.compile(r"\bk(and|or|xor|not|shift|test|ortest|unpck|add)\w*\s")
    start = time.monotonic()
    proc = subprocess.Popen([str(OBJDUMP), "-d", "--no-show-raw-insn", str(binary)],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors="replace")
    try:
        for line in proc.stdout:
            counts["lines"] += 1
            if "kmov" in line:
                counts["kmov"] += 1
            if "zmm" in line:
                counts["zmm"] += 1
            if k_ops.search(line):
                counts["k_reg_ops"] += 1
            if counts["lines"] % 200000 == 0 and time.monotonic() - start > budget_s:
                counts["truncated"] = True
                proc.kill()
                break
    finally:
        try:
            proc.wait(timeout=30)
        except Exception:
            proc.kill()
    return counts


def write_report(state):
    s = sb(state)
    v = s.get("validation", {})
    lines = [
        "# Thorium Zen 5 build report", "",
        f"Finished {stamp()}.", "",
        "## Result",
        f"- Portable browser: `{PACKAGE}` (start with the **Thorium Z5** desktop shortcut or "
        f"`{PACKAGE}\\launch-thorium-z5.ps1`). Profile folder: `{OUT / 'profile'}`. "
        "The installed Thorium and its profile were not touched.",
        f"- Version: {v.get('version')}",
        f"- PGO profile: {s.get('profile_source')} ({s.get('profile_bytes')} bytes, sha256 {s.get('profile_sha256')})",
        f"- Scenario weights: {s.get('profile_weights')}",
        f"- Package: {s.get('package_method')}, {s.get('package_gib')} GiB, smoke test {s.get('package_smoke')}",
        f"- Desktop shortcuts: {s.get('shortcuts')}", "",
        "## Versions",
        f"- Thorium {state.get('thorium_commit')} (gz83/thorium), Chromium {state.get('chromium_tag')} "
        f"({state.get('chromium_commit')}), LLVM {state.get('llvm_commit')}", "",
        "## Build configuration",
        "- `-march=znver5 -mprefer-vector-width=256` through Thorium's GN SIMD policy (profile `znver5`); "
        "12 runtime-dispatched targets keep their own /arch flags.",
        "- ThinLTO + PGO (final). Optimization levels as upstream Chromium + Thorium's x64 policy "
        "(-O2; -O3 only where Chromium's optimize_speed opts in: V8, zlib, Opus, PartitionAlloc, ...).",
        "- Intel Jcc-erratum branch padding removed for znver5 (see DECISIONS.md D2).",
        f"- Final link memory limits added: {s.get('final_link_memory_limits', 'none')}", "",
        "## Validation (the only tests run)",
        f"- check_simd.py: {v.get('check_simd')}",
        f"- Compile-flag audit (final): {v.get('flag_audit')}; profile-use flag on sampled compiles: "
        f"{v.get('pgo_use_in_sampled_commands')}",
        f"- Headless smoke in build dir: {v.get('smoke_build_dir')}",
        f"- AVX-512 instructions in chrome.dll (informational): {s.get('avx512_count', 'pending')}", "",
        "## Training",
        *[f"- attempt {r['attempt']}: {r['minutes']} min, {r['result']}; totals {r['scenario_totals']}"
          for r in s.get("training_runs", [])],
        "", "## CCX topology (from preflight)",
        f"- CCX0 L3 {state.get('phase0', {}).get('ccx0_l3_mib')} MiB mask {state.get('phase0', {}).get('ccx0_mask')}; "
        f"CCX1 L3 {state.get('phase0', {}).get('ccx1_l3_mib')} MiB mask {state.get('phase0', {}).get('ccx1_mask')}",
        "", "## Decisions and deviations", "See `DECISIONS.md` (D1-D5) for every deviation from the prompt and why.",
        "", "## Optional experiments NOT performed",
        "- Battery drain A/B: launcher modes auto vs ccx1 vs ccx0 on a fixed scroll script.",
        "- Battery/perf A/B: this build vs the official Thorium AVX2 release.",
        "- Removing Thorium's remaining unmeasured ThinLTO -mllvm flags (import-hot-multiplier, gvn-hoist/sink, ...).",
        "- Clang 23 toolchain trial; Linux build with BOLT/Propeller.",
        "", "## Rebuild",
        "A newer Thorium/Chromium needs a new sync, a new profile (profiles are commit-specific) and both builds again.", "",
    ]
    (OUT / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


# ----------------------------------------------------------------------------
def login_mode():
    """Opens the instrumented browser WITHOUT automation so the user can sign in to YouTube."""
    exe = INSTR / "thorium.exe"
    discard = TRAIN_ROOT / "login-discard"
    YT_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["LLVM_PROFILE_FILE"] = str(discard / "default-%2m.profraw")   # not part of the training data
    url = "https://accounts.google.com/ServiceLogin?service=youtube&continue=https%3A%2F%2Fwww.youtube.com%2F"
    print("\nA Thorium window is opening. Sign in to your Google account there, check that")
    print("YouTube shows you as signed in (Premium), then CLOSE THAT WINDOW to continue.\n", flush=True)
    proc = subprocess.Popen([str(exe), f"--user-data-dir={YT_PROFILE_DIR}", "--no-first-run",
                             "--no-default-browser-check", url], env=env)
    proc.wait()
    time.sleep(3)
    shutil.rmtree(discard, ignore_errors=True)
    state = load_state()
    sb(state)["youtube_profile"] = {"path": str(YT_PROFILE_DIR), "prepared": stamp()}
    save_state(state)
    print("Saved. Training will use this signed-in profile for the YouTube part only.", flush=True)
    return 0


def reset_training():
    state = load_state()
    s = sb(state)
    for key in ("train_attempts", "training_runs", "profile_ready", "profile_source", "profile_weights",
                "profile_sha256", "profile_bytes"):
        s.pop(key, None)
    for d in TRAIN_ROOT.glob("attempt*"):
        shutil.rmtree(d, ignore_errors=True)
    PROFILE.unlink(missing_ok=True)
    (OUT / "BLOCKED.md").unlink(missing_ok=True)
    state.update(status="ready_for_training", step="training reset by the user", phase=3)
    save_state(state)
    print("Training state reset (the YouTube sign-in profile is kept).", flush=True)
    return 0


def use_fallback():
    """Switch the final build to Chromium's shipped profile for this exact version."""
    state = load_state()
    s = sb(state)
    fallback = Path(state["fallback_pgo_path"])
    shutil.copyfile(fallback, PROFILE)
    s.update(profile_ready=True, instr_deleted=True,
             profile_source=f"FALLBACK: Chromium's own profile {fallback.name}. Own training (attempt 1) "
                            "was discarded: the instrumented browser relaunched itself, so the script lost track "
                            "of the real browser process and its profile data was not written (DECISIONS D10).",
             profile_sha256=sha256(PROFILE), profile_bytes=PROFILE.stat().st_size)
    for key in ("final_built", "final_build_tries", "validated", "packaged"):
        s.pop(key, None)
    (OUT / "BLOCKED.md").unlink(missing_ok=True)
    state.update(status="ready", step="final build with the fallback profile", phase=4)
    save_state(state)
    for d in (INSTR, *TRAIN_ROOT.glob("attempt*")):
        shutil.rmtree(d, ignore_errors=True)
    print("Final build will use the fallback profile:", fallback.name, flush=True)
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "run"
    if mode == "use-fallback":
        return use_fallback()
    if mode == "login":
        return login_mode()
    if mode == "reset-training":
        return reset_training()
    state = load_state()
    (OUT / "BLOCKED.md").unlink(missing_ok=True)
    state["phase"] = 3
    save_state(state)
    keep_awake()
    steps = [
        ("training and profile", step_train_and_profile, 3),
        ("cleanup", step_cleanup, 3),
        ("final build", step_final_build, 4),
        ("validation", step_validate, 5),
        ("packaging", step_package, 5),
    ]
    for label, fn, phase in steps:
        if past_deadline(state) and label in ("final build",) and not sb(state).get("final_built"):
            pause(state, label, 124)
            return 124
        state["phase"] = phase
        save_state(state)
        log(f"== {label}")
        ok = fn(state)
        state = load_state() if not ok else state
        if not ok:
            return 1 if state.get("status") == "blocked" else 124
    write_report(state)
    state.update(status="done", step="All stages complete; see REPORT.md", phase=6)
    save_state(state)
    write_status(state, "DONE. The Zen 5 Thorium build is ready. See REPORT.md.",
                 [f"Portable browser: {PACKAGE}", "Desktop shortcut: Thorium Z5"])
    log("Done. Counting AVX-512 instructions (informational)...")
    if not sb(state).get("avx512_count"):
        dll = PACKAGE / "chrome.dll" if (PACKAGE / "chrome.dll").exists() else FINAL / "chrome.dll"
        sb(state)["avx512_count"] = avx512_count(dll)
        save_state(state)
        write_report(state)
    log("All done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
