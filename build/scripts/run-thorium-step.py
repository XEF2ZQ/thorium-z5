from datetime import datetime
import ctypes
import json
import os
from pathlib import Path
import select
import signal
import socket
import socketserver
import subprocess
import sys
import threading
import time
from urllib.parse import urlsplit

WORK = Path(r"C:\src")
OUT = Path(r"C:\z5-artifacts")
DEPOT = WORK / "depot_tools"
RUNTIME = WORK / "build-runtime"
CONTINUOUS = 0x80000000
SYSTEM_REQUIRED = 1
kernel = ctypes.WinDLL("kernel32", use_last_error=True)
kernel.SetThreadExecutionState.argtypes = [ctypes.c_uint32]
kernel.SetThreadExecutionState.restype = ctypes.c_uint32


def log(message):
    print(f"{datetime.now().astimezone().isoformat(timespec='seconds')} {message}", flush=True)


class NetworkGate(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(30)
        fields = self.rfile.readline(4096).decode("ascii", "replace").split()
        if len(fields) != 3:
            return
        try:
            target = urlsplit("https://" + fields[1])
            host = target.hostname
            allowed = (fields[0] == "CONNECT" and host in self.server.hosts
                       and target.port == 443 and not target.username)
        except ValueError:
            allowed = False
            host = None
        for line in iter(lambda: self.rfile.readline(4096), b""):
            if line in (b"\r\n", b"\n"):
                break
        if not allowed:
            log(f"Download allowlist blocked: {fields[1]}")
            self.wfile.write(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
            return
        try:
            with socket.create_connection((host, 443), timeout=25) as upstream:
                self.wfile.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                peers = {self.connection: upstream, upstream: self.connection}
                while True:
                    readable, _, _ = select.select(list(peers), [], [], 180)
                    if not readable:
                        return
                    for source in readable:
                        block = source.recv(65536)
                        if not block:
                            return
                        peers[source].sendall(block)
        except OSError:
            return


class NetworkServer(socketserver.ThreadingTCPServer):
    daemon_threads = True
    request_queue_size = 64


def power():
    raw = ctypes.create_string_buffer(12)
    if not kernel.GetSystemPowerStatus(raw):
        raise ctypes.WinError(ctypes.get_last_error())
    return raw.raw[0], raw.raw[2]


def low_battery():
    ac, charge = power()
    return ac == 0 and charge != 255 and charge < 40


def wait_for_ac(deadline):
    log("AC offline below 40%; waiting up to 60 minutes for AC.")
    limit = time.monotonic() + 3600
    while datetime.now().astimezone() < deadline and time.monotonic() < limit:
        if power()[0] == 1:
            log("AC returned.")
            return True
        time.sleep(20)
    return False


def environment(proxy):
    env = os.environ.copy()
    for name in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "NO_PROXY"):
        env.pop(name, None)
    env.update(HTTPS_PROXY=proxy, HTTP_PROXY=proxy, ALL_PROXY=proxy, NO_PROXY="",
               DEPOT_TOOLS_UPDATE="0", DEPOT_TOOLS_WIN_TOOLCHAIN="0",
               DEPOT_TOOLS_COLLECT_METRICS="0", GIT_TERMINAL_PROMPT="0",
               GIT_CONFIG_GLOBAL="NUL", GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_0="core.longpaths",
               GIT_CONFIG_VALUE_0="true", GIT_CONFIG_KEY_1="credential.helper",
               GIT_CONFIG_VALUE_1="", PYTHONDONTWRITEBYTECODE="1", PYTHONUNBUFFERED="1")
    for name, folder in {
        "TEMP": "temp", "TMP": "temp", "CIPD_CACHE_DIR": "cipd",
        "VPYTHON_VIRTUALENV_ROOT": "vpython", "UV_CACHE_DIR": "uv",
        "XDG_CACHE_HOME": "xdg", "CLOUDSDK_CONFIG": "gcloud",
        "BOTO_CONFIG": None,
    }.items():
        if folder is None:
            continue
        path = RUNTIME / folder
        path.mkdir(parents=True, exist_ok=True)
        env[name] = str(path)
    env["BOTO_CONFIG"] = str(RUNTIME / "boto.cfg")
    env["DEPOT_TOOLS_GSUTIL_BIN_DIR"] = str(RUNTIME / "gsutil")
    env["PATH"] = os.pathsep.join((str(DEPOT), str(Path(sys.executable).parent), env["PATH"]))
    return env


def run(cmdline, cwd, deadline, env):
    comspec = env.get("ComSpec", r"C:\Windows\System32\cmd.exe")
    while datetime.now().astimezone() < deadline:
        if low_battery() and not wait_for_ac(deadline):
            return 125
        log(f"Starting in {cwd}: {cmdline}")
        proc = subprocess.Popen(f'"{comspec}" /d /s /c "{cmdline}"',
                                cwd=cwd, env=env, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
        poll_at = time.monotonic() + 300
        while proc.poll() is None:
            expired = datetime.now().astimezone() >= deadline
            if expired or (time.monotonic() >= poll_at and low_battery()):
                log("Stopping at the hard-stop deadline." if expired else "Stopping for low battery.")
                proc.send_signal(signal.CTRL_BREAK_EVENT)
                proc.wait(timeout=45)
                if expired:
                    return 124
                if not wait_for_ac(deadline):
                    return 125
                break
            if time.monotonic() >= poll_at:
                poll_at = time.monotonic() + 300
            time.sleep(2)
        else:
            log(f"Command exited with {proc.returncode}.")
            return proc.returncode
    return 124


def main():
    auth = json.loads((OUT / "resume-authorization.json").read_text(encoding="utf-8-sig"))
    state = json.loads((OUT / "state.json").read_text(encoding="utf-8-sig"))
    deadline = datetime.fromisoformat(state["hard_stop_local"])
    if not kernel.SetThreadExecutionState(CONTINUOUS | SYSTEM_REQUIRED):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        with NetworkServer(("127.0.0.1", 0), NetworkGate) as proxy:
            proxy.hosts = set(auth["additional_hosts"]) | {
                "chromium.googlesource.com", "storage.googleapis.com",
            }
            server_thread = threading.Thread(target=proxy.serve_forever)
            server_thread.start()
            try:
                env = environment(f"http://127.0.0.1:{proxy.server_address[1]}")
                return run(sys.argv[2], sys.argv[1], deadline, env)
            finally:
                proxy.shutdown()
                server_thread.join()
    finally:
        kernel.SetThreadExecutionState(CONTINUOUS)


if __name__ == "__main__":
    sys.exit(main())
