"""Local HTTP server (127.0.0.1 only) for every workload. Logs every request it serves.

Routes: /static/* -> workloads/static, /assets/* -> generated assets, /speedometer/* -> pinned
Speedometer 3.1 checkout. Single-range requests are supported (media elements use them).
"""
from __future__ import annotations

import http.server
import mimetypes
import os
from pathlib import Path
import threading
import time

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "workloads" / "static"
ASSETS = Path(r"C:\z5-artifacts\bench\assets")
SPEEDOMETER = Path(r"C:\z5-artifacts\bench\deps\speedometer-3.1")

TYPES = {".mjs": "text/javascript", ".js": "text/javascript", ".wasm": "application/wasm",
         ".webm": "video/webm", ".mp4": "video/mp4", ".avif": "image/avif", ".webp": "image/webp",
         ".svg": "image/svg+xml", ".pdf": "application/pdf", ".json": "application/json",
         ".html": "text/html; charset=utf-8", ".css": "text/css", ".png": "image/png", ".jpg": "image/jpeg"}


class Server:
    def __init__(self, routes: dict | None = None):
        self.routes = routes or {"/static/": STATIC, "/assets/": ASSETS, "/speedometer/": SPEEDOMETER}
        self.log = []
        self.lock = threading.Lock()
        server = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):
                pass

            def _resolve(self):
                path = self.path.split("?", 1)[0].split("#", 1)[0]
                for prefix, root in server.routes.items():
                    if path.startswith(prefix):
                        rel = path[len(prefix):]
                        target = (root / rel).resolve()
                        if root.resolve() in target.parents or target == root.resolve():
                            if target.is_dir():
                                target = target / "index.html"
                            return target
                return None

            def _record(self, status, nbytes):
                with server.lock:
                    server.log.append({"t": time.time(), "path": self.path[:200], "status": status,
                                       "bytes": nbytes, "client": self.client_address[0]})

            def do_HEAD(self):
                self.do_GET(head=True)

            def do_GET(self, head=False):
                if self.path.split("?", 1)[0] == "/favicon.ico":
                    self.send_response(204)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    self._record(204, 0)
                    return
                target = self._resolve()
                if target is None or not target.is_file():
                    body = b"not found"
                    self.send_response(404)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    if not head:
                        self.wfile.write(body)
                    self._record(404, 0)
                    return
                size = target.stat().st_size
                ctype = TYPES.get(target.suffix.lower()) or mimetypes.guess_type(str(target))[0] or "application/octet-stream"
                start, end, status = 0, size - 1, 200
                rng = self.headers.get("Range")
                if rng and rng.startswith("bytes="):
                    a, _, b = rng[6:].split(",")[0].partition("-")
                    try:
                        if a:
                            start = int(a)
                            end = int(b) if b else size - 1
                        else:
                            start = max(0, size - int(b))
                        end = min(end, size - 1)
                        status = 206 if start <= end else 416
                    except ValueError:
                        status = 416
                if status == 416:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    self._record(416, 0)
                    return
                length = end - start + 1
                self.send_response(status)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(length))
                self.send_header("Accept-Ranges", "bytes")
                if status == 206:
                    self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                if ctype.startswith("text/html") or target.suffix in (".js", ".json"):
                    self.send_header("Cache-Control", "no-store")
                self.end_headers()
                sent = 0
                if not head:
                    try:
                        with open(target, "rb") as f:
                            f.seek(start)
                            left = length
                            while left > 0:
                                chunk = f.read(min(1 << 20, left))
                                if not chunk:
                                    break
                                self.wfile.write(chunk)
                                sent += len(chunk)
                                left -= len(chunk)
                    except (ConnectionError, OSError):
                        pass
                self._record(status, sent)

        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.daemon_threads = True
        self.httpd.handle_error = lambda request, client_address: None  # aborted connections are normal
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def url(self, path: str) -> str:
        return f"http://127.0.0.1:{self.port}{path}"

    def take_log(self) -> list:
        with self.lock:
            out, self.log = self.log, []
        return out

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()
