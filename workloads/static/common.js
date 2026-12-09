// Shared helpers for z5-bench workload pages. No network: every URL is same-origin 127.0.0.1.
"use strict";

const z5 = {
  epoch() { return performance.timeOrigin + performance.now(); },
  raf() { return new Promise((r) => requestAnimationFrame(() => r())); },
  async frames(n) { for (let i = 0; i < n; i++) await z5.raf(); },
  fnv(str) {
    let h = 0x811c9dc5;
    for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 0x01000193); }
    return h >>> 0;
  },
  fnvBytes(u8) {
    let h = 0x811c9dc5;
    for (let i = 0; i < u8.length; i++) { h ^= u8[i]; h = Math.imul(h, 0x01000193); }
    return h >>> 0;
  },
  // Same integer formula as workloads/generate.py:pattern().
  pattern(n) {
    const out = new Uint8ClampedArray(n * n * 4);
    const r2 = Math.floor(n * 3 / 10) ** 2, c = n >> 1;
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      let r = (x >> 2) & 255; const g = (y >> 2) & 255, b = ((x + y) >> 3) & 255;
      if ((x - c) ** 2 + (y - c) ** 2 < r2) r = 255 - r;
      const o = (y * n + x) * 4; out[o] = r; out[o + 1] = g; out[o + 2] = b; out[o + 3] = 255;
    }
    return out;
  },
  psnr(a, b) {  // RGB only
    let se = 0, n = 0;
    for (let i = 0; i < a.length; i += 4) for (let k = 0; k < 3; k++) { const d = a[i + k] - b[i + k]; se += d * d; n++; }
    return se === 0 ? Infinity : 10 * Math.log10(255 * 255 / (se / n));
  },
  state() { return { vis: document.visibilityState, focus: document.hasFocus() }; },
  // Event Timing (INP-style): durations of discrete interactions (click, keydown...).
  events: [],
  observeEvents() {
    try {
      new PerformanceObserver((list) => {
        for (const e of list.getEntries()) {
          if (e.interactionId) z5.events.push({ name: e.name, duration: e.duration, id: e.interactionId,
            start: e.startTime, processing: e.processingEnd - e.processingStart });
        }
      }).observe({ type: "event", durationThreshold: 16, buffered: true });
      return true;
    } catch (e) { return false; }
  },
  takeEvents() { const e = z5.events; z5.events = []; return e; },
  // rAF frame recorder.
  _rec: null,
  startFrames() {
    const rec = z5._rec = { t: [], on: true };
    const tick = (ts) => { if (!rec.on) return; rec.t.push(ts); requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
  },
  stopFrames() { const r = z5._rec; if (!r) return []; r.on = false; z5._rec = null; return r.t; },
};
z5.observeEvents();
// Tab activation latency: first frame after the page becomes visible (two rAFs after the event).
window.z5vis = [];
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState !== "visible") return;
  const tv = z5.epoch();
  requestAnimationFrame(() => requestAnimationFrame(() => window.z5vis.push({ visible: tv, frame: z5.epoch() })));
});
