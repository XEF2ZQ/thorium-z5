"""Generate the deterministic workload assets once (outside the timed run).

Output: C:\\z5-artifacts\\bench\\assets\\ (not in git). Everything is either computed here from a
formula or encoded by the installed ffmpeg from such a formula. assets/manifest.json records the
SHA-256 of every file plus the reference values the probes check against.

Run: python -m workloads.generate [--force]
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zlib

import numpy as np

ASSETS = Path(r"C:\z5-artifacts\bench\assets")
MASK = 0xFFFFFFFF

# --- fixed work definitions (also read by the pages through manifest.json) -------------------------
JS_LOOP_N = 50_000_000
WASM_N = 20_000_000
SHA_BUF = 4 * 1024 * 1024
SHA_CHAIN = 16
IMG = 1024
TABLE_ROWS = 10_000
THRASH_BOXES = 400
THRASH_PASSES = 10


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def s32(v: int) -> int:
    v &= MASK
    return v - (1 << 32) if v & 0x80000000 else v


def fnv1a_utf16(s: str) -> int:
    """FNV-1a 32 over UTF-16 code units (what JS sees with charCodeAt)."""
    h = 0x811C9DC5
    b = s.encode("utf-16-le")
    units = np.frombuffer(b, dtype="<u2")
    for u in units.tolist():
        h = ((h ^ u) * 0x01000193) & MASK
    return h


# --- payload ------------------------------------------------------------------------------------------
WORDS = ["alpha", "beta", "gamma", "delta", "Zürich", "naïve", "東京", "データ", "ελληνικά", "кириллица",
         "emoji\U0001F600", "quote\"d", "back\\slash", "tab\tsep", "line\nbreak", "zen5", "znver5", "pgo"]


def payload() -> tuple[str, dict]:
    items = []
    x = 0x2545F491
    i = 0
    while True:
        x = (x * 1103515245 + 12345) & 0x7FFFFFFF
        words = [WORDS[(x >> k) % len(WORDS)] for k in (3, 7, 11, 13)]
        items.append({"id": i, "key": (i * 7919) % 10007, "v": x, "neg": -(x % 100000),
                      "ok": bool(x & 1), "none": None, "name": f"item-{i:06d}", "tags": words,
                      "text": " ".join(words * 3), "nested": {"a": [x % 97, x % 89, x % 83], "b": {"c": i % 7}}})
        i += 1
        if i % 1000 == 0 and len(json.dumps(items, ensure_ascii=False, separators=(",", ":"))) > 5_000_000:
            break
    doc = {"schema": "z5-bench payload v1", "count": len(items), "items": items}
    s = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    return s, {"count": len(items), "utf16_length": len(s.encode("utf-16-le")) // 2,
               "fnv1a_utf16": fnv1a_utf16(s), "last_id": items[-1]["id"]}


# --- reference values for the negative controls -----------------------------------------------------------
def js_loop_expected(n: int) -> int:
    x, s = 0x12345678, 0
    for _ in range(n):
        x ^= (x << 13) & MASK
        x ^= x >> 17
        x ^= (x << 5) & MASK
        s = (s + s32(x)) & MASK
    return s32(s)


def wasm_expected(n: int) -> int:
    lanes = [1, 2, 3, 4]
    a, c = 1664525, 1013904223
    # v_{k+1} = a*v_k + c  (mod 2^32), closed form by repeated squaring of the affine map
    mul, add = 1, 0
    base_mul, base_add, e = a, c, n
    while e:
        if e & 1:
            mul, add = (mul * base_mul) & MASK, (add * base_mul + base_add) & MASK
        base_mul, base_add = (base_mul * base_mul) & MASK, (base_add * base_mul + base_add) & MASK
        e >>= 1
    out = [(mul * v + add) & MASK for v in lanes]
    return s32(out[0] ^ out[1] ^ out[2] ^ out[3])


def wasm_module() -> bytes:
    def leb(n):
        out = bytearray()
        while True:
            b = n & 0x7F
            n >>= 7
            if n:
                out.append(b | 0x80)
            else:
                out.append(b)
                return bytes(out)

    def section(sid, body):
        return bytes([sid]) + leb(len(body)) + body

    def v128(vals):
        return b"\xfd" + leb(0x0C) + b"".join(struct.pack("<I", v & MASK) for v in vals)

    simd = lambda op: b"\xfd" + leb(op)
    code = (v128([1, 2, 3, 4]) + b"\x21\x01" +
            b"\x03\x40" +
            b"\x20\x01" + v128([1664525] * 4) + simd(0xB5) + v128([1013904223] * 4) + simd(0xAE) + b"\x21\x01" +
            b"\x20\x02\x41\x01\x6a\x22\x02" + b"\x20\x00\x49" + b"\x0d\x00" +
            b"\x0b" +
            b"\x20\x01" + simd(0x1B) + b"\x00" +
            b"\x20\x01" + simd(0x1B) + b"\x01" + b"\x73" +
            b"\x20\x01" + simd(0x1B) + b"\x02" + b"\x73" +
            b"\x20\x01" + simd(0x1B) + b"\x03" + b"\x73" +
            b"\x0b")
    body = b"\x02\x01\x7b\x01\x7f" + code
    func = leb(len(body)) + body
    return (b"\x00asm\x01\x00\x00\x00" +
            section(1, b"\x01\x60\x01\x7f\x01\x7f") +
            section(3, b"\x01\x00") +
            section(7, b"\x01\x01k\x00\x00") +
            section(10, b"\x01" + func))


def sha_expected() -> str:
    buf = bytearray((i * 31 + 7) & 255 for i in range(SHA_BUF))
    buf[0:32] = bytes(32)
    d = b""
    for _ in range(SHA_CHAIN):
        d = hashlib.sha256(buf).digest()
        buf[0:32] = d
    return d.hex()


# --- images -------------------------------------------------------------------------------------------------
def pattern(n=IMG) -> np.ndarray:
    """RGB pattern, same integer formula as workloads/static/common.js:z5Pattern."""
    y, x = np.mgrid[0:n, 0:n]
    r = (x >> 2) & 255
    g = (y >> 2) & 255
    b = ((x + y) >> 3) & 255
    inside = (x - n // 2) ** 2 + (y - n // 2) ** 2 < (n * 3 // 10) ** 2
    r = np.where(inside, 255 - r, r)
    return np.stack([r, g, b], axis=-1).astype(np.uint8)


def write_png(path: Path, rgb: np.ndarray):
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[row].tobytes() for row in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & MASK)

    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
                     chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def fnv1a_bytes(b: bytes) -> int:
    h = 0x811C9DC5
    for v in np.frombuffer(b, dtype=np.uint8).tolist():
        h = ((h ^ v) * 0x01000193) & MASK
    return h


def ffmpeg(*args):
    exe = shutil.which("ffmpeg")
    if not exe:
        raise SystemExit("ffmpeg not found on PATH")
    subprocess.run([exe, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def ffmpeg_version() -> str:
    exe = shutil.which("ffmpeg")
    out = subprocess.run([exe, "-version"], capture_output=True, text=True).stdout
    return out.splitlines()[0] if out else "unknown"


def table_expected() -> dict:
    keys = sorted(range(TABLE_ROWS), key=lambda i: ((i * 7919) % 10007, i))
    first_asc = keys[:20]
    first_desc = sorted(range(TABLE_ROWS), key=lambda i: (-((i * 7919) % 10007), i))[:20]
    return {"rows": TABLE_ROWS, "first20_asc": first_asc, "first20_desc": first_desc}


def thrash_expected() -> int:
    return sum(50 + (i * k) % 200 for k in range(THRASH_PASSES) for i in range(THRASH_BOXES))


def main(force=False):
    ASSETS.mkdir(parents=True, exist_ok=True)
    man_path = ASSETS / "manifest.json"
    if man_path.exists() and not force:
        print("assets exist; use --force to regenerate")
        return json.loads(man_path.read_text(encoding="utf-8"))
    ref = {}
    s, pinfo = payload()
    (ASSETS / "payload.json").write_bytes(s.encode("utf-8"))
    ref["payload"] = pinfo
    ref["js_loop"] = {"n": JS_LOOP_N, "expected": js_loop_expected(JS_LOOP_N)}
    (ASSETS / "kernel.wasm").write_bytes(wasm_module())
    ref["wasm"] = {"n": WASM_N, "expected": wasm_expected(WASM_N)}
    ref["sha256_chain"] = {"bytes": SHA_BUF, "chain": SHA_CHAIN, "expected": sha_expected()}
    rgb = pattern()
    write_png(ASSETS / "probe.png", rgb)
    ref["png_rgba_fnv"] = fnv1a_bytes(np.concatenate([rgb, np.full((IMG, IMG, 1), 255, np.uint8)], -1).tobytes())
    ffmpeg("-i", str(ASSETS / "probe.png"), "-q:v", "3", "-pix_fmt", "yuvj420p", str(ASSETS / "probe.jpg"))
    ffmpeg("-i", str(ASSETS / "probe.png"), "-c:v", "libwebp", "-quality", "85", str(ASSETS / "probe.webp"))
    ffmpeg("-i", str(ASSETS / "probe.png"), "-c:v", "libaom-av1", "-still-picture", "1", "-crf", "28",
           "-pix_fmt", "yuv420p", "-frames:v", "1", str(ASSETS / "probe.avif"))
    ref["image"] = {"size": IMG, "lossy_min_psnr_db": 30.0}
    # Scroll page images: 24 distinct 800x450 JPEGs from ffmpeg's test pattern.
    imgdir = ASSETS / "img"
    imgdir.mkdir(exist_ok=True)
    ffmpeg("-f", "lavfi", "-i", "testsrc2=size=800x450:rate=1:duration=24", "-q:v", "5",
           str(imgdir / "s%02d.jpg"))
    # Media: high-motion, temporally noisy content (noise defeats inter prediction), short clips looped.
    noise = "noise=alls=24:allf=t+u,hue=H=2*PI*t/3"
    ffmpeg("-f", "lavfi", "-i", f"testsrc2=size=1920x1080:rate=60:duration=5,{noise}", "-c:v", "libx264",
           "-profile:v", "high", "-preset", "medium", "-b:v", "12M", "-maxrate", "12M", "-bufsize", "12M",
           "-g", "120", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(ASSETS / "h264_1080p60.mp4"))
    ffmpeg("-f", "lavfi", "-i", f"testsrc2=size=3840x2160:rate=60:duration=5,{noise}", "-c:v", "libsvtav1",
           "-preset", "10", "-b:v", "25M", "-g", "120", "-pix_fmt", "yuv420p", "-an",
           str(ASSETS / "av1_2160p60.webm"))
    ref["media"] = {"h264_1080p60.mp4": {"codec": "h264", "w": 1920, "h": 1080, "fps": 60, "seconds": 5,
                                         "target_kbps": 12000},
                    "av1_2160p60.webm": {"codec": "av1", "w": 3840, "h": 2160, "fps": 60, "seconds": 5,
                                         "target_kbps": 25000}}
    ref["table"] = table_expected()
    ref["thrash"] = {"boxes": THRASH_BOXES, "passes": THRASH_PASSES, "expected_sum": thrash_expected()}
    files = {p.relative_to(ASSETS).as_posix(): {"sha256": sha256_file(p), "bytes": p.stat().st_size}
             for p in sorted(ASSETS.rglob("*")) if p.is_file() and p.name not in ("manifest.json", "doc.pdf")}
    man = {"generator": "workloads/generate.py v1", "ffmpeg": ffmpeg_version(), "files": files, "ref": ref}
    man_path.write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
    total = sum(f["bytes"] for f in files.values())
    print(f"assets: {len(files)} files, {total / 1e6:.1f} MB")
    return man


if __name__ == "__main__":
    main(force="--force" in sys.argv)
