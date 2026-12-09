"""Minimal Chrome DevTools Protocol client (stdlib only).

Reused from the PGO training driver (build-runtime/z5_cdp.py, WebSocket + CDP part only);
the NativeProfiling calls of the training driver are not used here (they exist only in instrumented
builds). Changes: Network.requestWillBeSent and Runtime.exceptionThrown are kept as events.
"""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import re
import socket
import struct
import time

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
               "Page.javascriptDialogOpening", "Target.targetDestroyed", "Network.requestWillBeSent",
               "Runtime.exceptionThrown")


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
            try:
                data = json.loads(self.ws.recv())
            except (socket.timeout, TimeoutError):
                raise TimeoutError(f"CDP {method} timed out after {timeout} s") from None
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
