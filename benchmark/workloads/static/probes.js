// Native-path probes. Each probe runs a fixed amount of work per iteration, checks every output
// against a reference (outside the timed region), and returns per-iteration times and epoch stamps.
"use strict";

const P = { ready: false };

async function z5setup() {
  P.man = await (await fetch("/assets/manifest.json", { cache: "no-store" })).json();
  const ref = P.ref = P.man.ref;
  P.bytes = new Uint8Array(await (await fetch("/assets/payload.json", { cache: "no-store" })).arrayBuffer());
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", P.bytes));
  const hex = [...digest].map((b) => b.toString(16).padStart(2, "0")).join("");
  if (hex !== P.man.files["payload.json"].sha256) throw new Error("payload sha256 mismatch");
  P.S = new TextDecoder().decode(P.bytes);
  if (P.S.length !== ref.payload.utf16_length || z5.fnv(P.S) !== ref.payload.fnv1a_utf16)
    throw new Error("payload text reference mismatch");
  P.obj = JSON.parse(P.S);
  P.bytesFnv = z5.fnvBytes(P.bytes);
  P.blobs = {};
  for (const f of ["png", "jpg", "webp", "avif"]) {
    const ab = await (await fetch("/assets/probe." + f, { cache: "no-store" })).arrayBuffer();
    P.blobs[f] = new Blob([ab], { type: { png: "image/png", jpg: "image/jpeg", webp: "image/webp", avif: "image/avif" }[f] });
  }
  P.pattern = z5.pattern(ref.image.size);
  const wasmBytes = await (await fetch("/assets/kernel.wasm", { cache: "no-store" })).arrayBuffer();
  if (!WebAssembly.validate(wasmBytes)) throw new Error("kernel.wasm does not validate");
  P.wasm = (await WebAssembly.instantiate(wasmBytes)).instance.exports;
  const n = ref.image.size;
  P.src = new OffscreenCanvas(n, n);
  P.src.getContext("2d").putImageData(new ImageData(new Uint8ClampedArray(P.pattern), n, n), 0, 0);
  P.dst = document.createElement("canvas"); P.dst.width = n; P.dst.height = n;
  P.dctx = P.dst.getContext("2d", { willReadFrequently: true });   // CPU (software) canvas
  P.shaBuf = new Uint8Array(ref.sha256_chain.bytes);
  for (let i = 0; i < P.shaBuf.length; i++) P.shaBuf[i] = (i * 31 + 7) & 255;
  P.ready = true;
  return { payload_bytes: P.bytes.length, items: P.obj.items.length };
}

function jsLoop(n) {
  let x = 0x12345678 | 0, s = 0;
  for (let i = 0; i < n; i++) { x ^= x << 13; x ^= x >>> 17; x ^= x << 5; s = (s + x) | 0; }
  return s;
}

async function gzipRoundTrip(bytes) {
  const cs = new Blob([bytes]).stream().pipeThrough(new CompressionStream("gzip"));
  const gz = new Uint8Array(await new Response(cs).arrayBuffer());
  const ds = new Blob([gz]).stream().pipeThrough(new DecompressionStream("gzip"));
  return { gzBytes: gz.length, out: new Uint8Array(await new Response(ds).arrayBuffer()) };
}

function interiorStats(data, n, border) {
  let s = 0, s2 = 0, k = 0;
  for (let y = border; y < n - border; y += 2) for (let x = border; x < n - border; x += 2) {
    const o = (y * n + x) * 4; const v = (data[o] + data[o + 1] + data[o + 2]) / 3; s += v; s2 += v * v; k++;
  }
  const m = s / k; return { mean: m, var: s2 / k - m * m };
}

// Each probe: work() -> output (timed);  check(output, iterIndex) -> true or error string (untimed).
const PROBES = {
  json: {
    kind: "scalar",
    work() { const o = JSON.parse(P.S); return JSON.stringify(o); },
    check(out) { return out === P.S || "JSON round trip differs from payload"; },
  },
  clone: {
    kind: "scalar",
    work() { return structuredClone(P.obj); },
    check(c, i, last) {
      const n = P.ref.payload.count;
      if (c.items.length !== n || c.items[n - 1].id !== P.ref.payload.last_id) return "clone shape mismatch";
      if ((i === 0 || last) && JSON.stringify(c) !== P.S) return "clone content mismatch";
      return true;
    },
  },
  textdecoder: {
    kind: "scalar",
    work() { const d = new TextDecoder("utf-8"); let s; for (let k = 0; k < 4; k++) s = d.decode(P.bytes); return s; },
    check(s) { return s === P.S || "decoded text differs"; },
  },
  canvas_blur: {
    kind: "simd",
    work() {
      // 6 passes; each getImageData forces the (software) raster of the blurred draw.
      const n = P.ref.image.size; let data;
      for (let k = 0; k < 6; k++) {
        P.dctx.filter = "blur(6px)"; P.dctx.clearRect(0, 0, n, n);
        P.dctx.drawImage(P.src, 0, 0); P.dctx.filter = "none";
        data = P.dctx.getImageData(0, 0, n, n).data;
      }
      return data;
    },
    check(data, i) {
      const n = P.ref.image.size, h = z5.fnvBytes(data);
      if (i === 0) {
        const a = interiorStats(P.pattern, n, 48), b = interiorStats(data, n, 48);
        if (Math.abs(a.mean - b.mean) > 1.5 || !(b.var < a.var)) return `blur invariants failed ${JSON.stringify([a, b])}`;
        P.blurHash = h;
      }
      return h === P.blurHash || "blur output not deterministic";
    },
  },
  gzip: {
    kind: "simd",
    async work() { return gzipRoundTrip(P.bytes); },
    check(r) {
      P.gzBytes = r.gzBytes;
      return (r.out.length === P.bytes.length && z5.fnvBytes(r.out) === P.bytesFnv) || "gzip round trip differs";
    },
  },
  ctl_js_int: {
    kind: "control",
    work() { return jsLoop(P.ref.js_loop.n); },
    check(v) { return v === P.ref.js_loop.expected || `js loop ${v} != ${P.ref.js_loop.expected}`; },
  },
  ctl_wasm_simd: {
    kind: "control",
    work() { return P.wasm.k(P.ref.wasm.n); },
    check(v) { return v === P.ref.wasm.expected || `wasm ${v} != ${P.ref.wasm.expected}`; },
  },
  ctl_sha256: {
    kind: "control",
    async work() {
      const buf = P.shaBuf; buf.fill(0, 0, 32); let d;
      for (let k = 0; k < P.ref.sha256_chain.chain; k++) { d = new Uint8Array(await crypto.subtle.digest("SHA-256", buf)); buf.set(d, 0); }
      return [...d].map((b) => b.toString(16).padStart(2, "0")).join("");
    },
    check(hex) { return hex === P.ref.sha256_chain.expected || "sha256 chain mismatch"; },
  },
};
for (const f of ["png", "jpg", "webp", "avif"]) {
  PROBES["decode_" + f] = {
    kind: "simd",
    async work() {
      let bm;
      for (let k = 0; k < 4; k++) {
        if (bm) bm.close();
        bm = await createImageBitmap(P.blobs[f], { colorSpaceConversion: "none", premultiplyAlpha: "none" });
      }
      return bm;
    },
    check(bm, i) {
      const n = P.ref.image.size;
      if (bm.width !== n || bm.height !== n) { bm.close(); return "bitmap size mismatch"; }
      if (i === 0) {
        P.dctx.clearRect(0, 0, n, n); P.dctx.drawImage(bm, 0, 0);
        const px = P.dctx.getImageData(0, 0, n, n).data;
        bm.close();
        if (f === "png") return z5.fnvBytes(px) === P.ref.png_rgba_fnv || "PNG pixels differ from reference";
        const db = z5.psnr(px, P.pattern);
        P["psnr_" + f] = db;
        return db >= P.ref.image.lossy_min_psnr_db || `PSNR ${db.toFixed(1)} dB below threshold`;
      }
      bm.close();
      return true;
    },
  };
}

async function z5probe(name, iters) {
  const p = PROBES[name];
  if (!P.ready) throw new Error("z5setup not run");
  const res = { name, kind: p.kind, iters, ok: true, times: [], t0: [], t1: [], warmup_ms: null };
  const run = async (i, last) => {
    const t0 = performance.now();
    const out = await p.work();
    const t1 = performance.now();
    const c = p.check(out, i, last);
    if (c !== true) throw new Error(`${name} iteration ${i}: ${c}`);
    return [t0, t1];
  };
  try {
    const w = await run(0, false);                 // warm-up iteration (validated, not counted)
    res.warmup_ms = w[1] - w[0];
    for (let i = 1; i <= iters; i++) {
      const [t0, t1] = await run(i, i === iters);
      res.times.push(t1 - t0); res.t0.push(performance.timeOrigin + t0); res.t1.push(performance.timeOrigin + t1);
    }
  } catch (e) { res.ok = false; res.error = String(e && e.message || e); }
  if (name.startsWith("decode_")) res.psnr = P["psnr_" + name.slice(7)] ?? null;
  if (name === "gzip") res.gz_bytes = P.gzBytes;
  res.state = z5.state();
  return res;
}
window.z5setup = z5setup; window.z5probe = z5probe; window.z5probeNames = () => Object.keys(PROBES);
