"""The six phases (A-F). Each returns a dict; a phase that fails sets ok=False and an error, and the
analysis then produces no value for it (never a substitute)."""
from __future__ import annotations

import json
import time
import traceback
from pathlib import Path

from . import winproc as wp
from .browser import Browser, BrowserError, fresh_udd
from .foreground import bring_to_front


class PhaseError(RuntimeError):
    pass


def _ensure_visible(ctx, tab, where):
    st = tab.js("({vis: document.visibilityState, focus: document.hasFocus()})")
    ctx.visibility.append({"where": where, **st})
    if st["vis"] != "visible":
        raise PhaseError(f"{where}: page not visible ({st})")
    return st


def run_phase(ctx, name, fn):
    ctx.log(f"[{ctx.arm}] phase {name} start")
    ctx.clock_pairs.append(wp.clock_pair())
    q0 = wp.qpc()
    res = {"phase": name, "ok": False}
    try:
        out = fn(ctx)
        res.update(out)
        res["ok"] = out.get("ok", True)
    except Exception as exc:
        res["ok"] = False
        res["error"] = f"{type(exc).__name__}: {exc}"
        res["traceback"] = traceback.format_exc()[-3000:]
        ctx.log(f"[{ctx.arm}] phase {name} FAILED: {res['error']}")
    q1 = wp.qpc()
    ctx.window("phase", name, q0, q1)
    res["qpc"] = [q0, q1]
    res["seconds"] = round((q1 - q0) / wp.QPC_FREQ, 2)
    res["server_log"] = ctx.server.take_log()
    bad = [r for r in res["server_log"] if r["status"] >= 400 and "favicon" not in r["path"]]
    if bad:
        res["ok"] = False
        res.setdefault("error", f"{len(bad)} failed local requests, e.g. {bad[0]['path']}")
    ctx.clock_pairs.append(wp.clock_pair())
    ctx.log(f"[{ctx.arm}] phase {name} {'ok' if res['ok'] else 'FAILED'} in {res['seconds']} s")
    return res


# ---------------------------------------------------------------------------------------------------
# A: startup (1 fresh launch, 2 warm launches), process creation -> FCP of a local page
# ---------------------------------------------------------------------------------------------------
def _fcp(tab, timeout=30):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        try:
            r = tab.js("(() => { const e = performance.getEntriesByName('first-contentful-paint')[0];"
                       " return e ? {fcp: performance.timeOrigin + e.startTime, origin: performance.timeOrigin,"
                       " href: location.href} : null; })()", timeout=10)
            if r:
                return r
        except Exception:
            pass
        time.sleep(0.05)
    raise PhaseError("no first-contentful-paint entry")


def phase_a(ctx):
    udd = fresh_udd(ctx.udd_root, "startup")
    url = ctx.server.url("/static/startup.html")
    launches = []
    for kind in ("fresh", "warm1", "warm2"):
        b = Browser(ctx.exe, udd, ctx.job, ctx.log)
        info = b.start(url)
        try:
            # Find our page target (a first-run profile may open other tabs).
            tab = None
            end = time.monotonic() + 30
            while time.monotonic() < end and tab is None:
                for t in b.cdp.call("Target.getTargets")["targetInfos"]:
                    if t["type"] == "page" and t["url"].startswith(url):
                        tab = b.attach(t["targetId"])
                        break
                time.sleep(0.05)
            if tab is None:
                raise PhaseError("startup page target not found")
            f = _fcp(tab)
            created = info["process_created_filetime"]
            ms = f["fcp"] - wp.filetime_to_epoch_ms(created)
            ver = b.version()
            ident = b.verify_identity()
            ctx.check_version(ver)
            q_created = ctx.filetime_to_qpc(created)
            q_fcp = ctx.epoch_to_qpc(f["fcp"])
            ctx.window("task", f"A/{kind}", q_created, q_fcp)
            launches.append({"kind": kind, "startup_ms": round(ms, 2),
                             "navigation_after_creation_ms": round(f["origin"] - wp.filetime_to_epoch_ms(created), 2),
                             "identity": ident, "handoff": ident["handoff"]})
            ctx.log(f"[{ctx.arm}]   {kind} launch: FCP after {ms:.1f} ms")
            if kind == "warm2":
                ctx.gpu_checks.append({"where": "A/warm2", **b.gpu_info()})
        finally:
            closed = b.close()
        if launches and launches[-1]["kind"] == kind:
            launches[-1]["close"] = closed
        time.sleep(2.0)
    return {"launches": launches}


# ---------------------------------------------------------------------------------------------------
# Main session helpers
# ---------------------------------------------------------------------------------------------------
def start_main(ctx):
    udd = fresh_udd(ctx.udd_root, "main")
    b = Browser(ctx.exe, udd, ctx.job, ctx.log)
    b.start("about:blank")
    ctx.browser = b
    ctx.check_version(b.version())
    ctx.identity.append(b.verify_identity())
    tab = b.first_tab()
    ctx.tabs = {"main": tab}
    tab.navigate(ctx.server.url("/static/idle.html"))
    ctx.foreground.append(bring_to_front(b.browser_pid, ctx.log))
    gi = b.gpu_info()
    ctx.gpu_checks.append({"where": "main", **gi})
    ctx.check_gpu(gi)
    time.sleep(3)
    return b


# ---------------------------------------------------------------------------------------------------
# B: Speedometer 3.1 (trained-on), fixed iteration count
# ---------------------------------------------------------------------------------------------------
SPEEDO_HOOK = """(() => {
  window.__z5 = { ends: [], error: null };
  const c = window.benchmarkClient;
  const orig = c.didRunSuites.bind(c);
  c.didRunSuites = (mv) => { window.__z5.ends.push(performance.timeOrigin + performance.now()); return orig(mv); };
  const oerr = c.handleError.bind(c);
  c.handleError = (e) => { window.__z5.error = String(e && e.message || e); return oerr(e); };
  window.__z5.start = performance.timeOrigin + performance.now();
  c.start();
  return true;
})()"""


def phase_b(ctx):
    n = ctx.plan["work"]["speedometer_iterations"]
    tab = ctx.tabs["main"]
    tab.navigate(ctx.server.url(f"/speedometer/index.html?iterationCount={n}"))
    tab.wait_ready(30, "typeof benchmarkClient !== 'undefined' && document.readyState === 'complete'")
    _ensure_visible(ctx, tab, "B/start")
    tab.js(SPEEDO_HOOK)
    end = time.monotonic() + ctx.plan["work"]["speedometer_timeout_s"]
    done = None
    while time.monotonic() < end:
        time.sleep(1.0)
        done = tab.js("(() => ({has: benchmarkClient._hasResults, running: benchmarkClient._isRunning,"
                      " n: benchmarkClient._measuredValuesList.length, err: window.__z5.error}))()")
        if done["has"] and not done["running"]:
            break
    if not done or not done["has"]:
        raise PhaseError(f"Speedometer did not finish ({done})")
    if done["err"]:
        raise PhaseError(f"Speedometer reported an error: {done['err']}")
    r = tab.js("(() => ({scores: benchmarkClient._measuredValuesList.map((m) => m.score),"
               " totals: benchmarkClient._measuredValuesList.map((m) => m.total),"
               " score_mean: benchmarkClient.metrics.Score ? benchmarkClient.metrics.Score.mean : null,"
               " start: window.__z5.start, ends: window.__z5.ends, hash: location.hash}))()")
    if len(r["scores"]) != n or len(r["ends"]) != n:
        raise PhaseError(f"Speedometer produced {len(r['scores'])} of {n} iterations")
    _ensure_visible(ctx, tab, "B/end")
    edges = [r["start"]] + r["ends"]
    for i in range(n):
        ctx.window("task", f"B/iter{i:02d}", ctx.epoch_to_qpc(edges[i]), ctx.epoch_to_qpc(edges[i + 1]))
    return {"iterations": n, "scores": r["scores"], "totals_ms": r["totals"], "score_mean": r["score_mean"],
            "iteration_ms": [edges[i + 1] - edges[i] for i in range(n)]}


# ---------------------------------------------------------------------------------------------------
# C: held-out rendering rounds
# ---------------------------------------------------------------------------------------------------
def _activate(ctx, tab, key):
    t = wp.filetime_to_epoch_ms(wp.filetime_now())
    ctx.browser.activate(tab)
    end = time.monotonic() + 10
    while time.monotonic() < end:
        v = tab.js("window.z5vis.length ? window.z5vis[window.z5vis.length - 1] : null")
        if v and v["visible"] >= t - 5:
            return v["frame"] - t
        time.sleep(0.01)
    raise PhaseError(f"tab {key} did not become visible after activation")


def _settle_scroll(tab, timeout=10):
    """Wait until smooth scrolling has finished (scrollY unchanged for 10 frames)."""
    end = time.monotonic() + timeout
    last, same = None, 0
    while time.monotonic() < end:
        y = tab.js("z5.raf().then(() => window.scrollY)")
        same = same + 1 if y == last else 0
        last = y
        if same >= 10:
            return y
    return last


def _wait_seq(tab, name, before, timeout=30):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        r = tab.js(f"(window.z5last['{name}'] && window.z5last['{name}'].seq > {before}) ? window.z5last['{name}'] : null")
        if r:
            return r
        time.sleep(0.01)
    raise PhaseError(f"{name} did not complete")


def phase_c_setup(ctx):
    b = ctx.browser
    tabs = ctx.tabs
    main = tabs["main"]
    main.navigate(ctx.server.url("/static/table.html"))
    tabs["table"] = main
    for key, path in (("thrash", "/static/thrash.html"), ("scroll", "/static/scroll.html"),
                      ("grid", "/static/tab.html?i=1"), ("pdf", "/static/idle.html")):
        t = b.new_tab("about:blank")
        b.activate(t)
        t.navigate(ctx.server.url(path))
        tabs[key] = t
        if key == "scroll":
            # Wait while the tab is in front: background tabs may defer image decoding (seen on 138).
            n_img = t.js("z5ready()", timeout=60)
            if n_img != 120:
                raise PhaseError(f"scroll page decoded {n_img}/120 images")
    # End on the PDF tab so that round 0 starts with a real switch to the table tab.
    b.activate(tabs["pdf"])
    time.sleep(1.0)


def phase_c(ctx):
    w = ctx.plan["work"]
    ref = ctx.assets["ref"]
    tabs = ctx.tabs
    rounds = []
    expected_filter = {q: sum(1 for i in range(ref["table"]["rows"]) if q in f"row-{i:05d}") for q in ("1", "12", "")}
    for r in range(w["render_rounds"]):
        q0 = wp.qpc()
        rec = {"round": r, "switch_ms": {}}
        t = tabs["table"]
        rec["switch_ms"]["table"] = _activate(ctx, t, "table")
        _ensure_visible(ctx, t, f"C/{r}/table")
        rec["style_ms"] = t.js("z5style()")["ms"]
        rec["layout_ms"] = t.js("z5layout()")["ms"]
        # Sort twice (asc, desc) through real input events -> Event Timing entries.
        sorts = []
        for _ in range(2):
            seq = t.js("z5seq()")
            t.click_selector("#sort")
            s = _wait_seq(t, "sort", seq)
            sorts.append(s)
        for s in sorts:
            exp = ref["table"]["first20_asc"] if s["result"]["dir"] == 1 else ref["table"]["first20_desc"]
            if s["result"]["first20"] != exp:
                raise PhaseError("table sort checksum mismatch")
        rec["sort_ms"] = [s["ms"] for s in sorts]
        t.click_selector("#filter")
        filt = []
        for key, code, vk, text in (("1", "Digit1", 49, "1"), ("2", "Digit2", 50, "2"),
                                    ("Backspace", "Backspace", 8, None), ("Backspace", "Backspace", 8, None)):
            seq = t.js("z5seq()")
            t.key(key, code, vk, text)
            f = _wait_seq(t, "filter", seq)
            if f["result"]["shown"] != expected_filter[f["result"]["q"]]:
                raise PhaseError(f"filter checksum mismatch for '{f['result']['q']}'")
            filt.append(f["ms"])
        rec["filter_ms"] = filt
        rec["events"] = t.js("z5.takeEvents()")
        rec["interactions"] = 7   # focus click + 2 sort clicks + 4 keystrokes
        t = tabs["thrash"]
        rec["switch_ms"]["thrash"] = _activate(ctx, t, "thrash")
        th = t.js("z5thrash()")
        if th["sum"] != ref["thrash"]["expected_sum"]:
            raise PhaseError("thrash checksum mismatch")
        rec["thrash_ms"] = th["ms"]
        t = tabs["scroll"]
        rec["switch_ms"]["scroll"] = _activate(ctx, t, "scroll")
        t.js("window.scrollTo(0, 0), z5.frames(3)")
        t.js("z5.startFrames(), true")
        t.wheel(w["scroll_px"] // w["wheel_delta"], w["wheel_delta"], w["wheel_interval_s"])
        y = _settle_scroll(t)
        frames = t.js("z5.stopFrames()")
        if abs(y - w["scroll_px"]) > w["scroll_tolerance_px"]:
            raise PhaseError(f"scroll ended at {y}, expected {w['scroll_px']}")
        rec["frame_deltas_ms"] = [round(b - a, 3) for a, b in zip(frames, frames[1:])]
        t = tabs["grid"]
        rec["switch_ms"]["grid"] = _activate(ctx, t, "grid")
        time.sleep(0.3)
        t = tabs["pdf"]
        ctx.browser.activate(t)
        t.navigate(ctx.server.url(f"/assets/doc.pdf?r={r}"), wait_load=False)
        t.wait_ready(30, "document.readyState === 'complete'")
        ctype = t.js("document.contentType")
        if ctype != "application/pdf":
            raise PhaseError(f"PDF tab content type {ctype}")
        time.sleep(w["pdf_dwell_s"])
        q1 = wp.qpc()
        rec["work_ms"] = (rec["style_ms"] + rec["layout_ms"] + sum(rec["sort_ms"]) + sum(rec["filter_ms"]) +
                          rec["thrash_ms"] + sum(rec["switch_ms"].values()))
        rec["seconds"] = (q1 - q0) / wp.QPC_FREQ
        ctx.window("task", f"C/round{r:02d}", q0, q1)
        rounds.append(rec)
    pdf_served = [x for x in ctx.server.log if x["path"].startswith("/assets/doc.pdf")]
    return {"rounds": rounds, "pdf_requests": len(pdf_served)}


# ---------------------------------------------------------------------------------------------------
# D: native probes (held-out), fixed iterations, checksummed
# ---------------------------------------------------------------------------------------------------
def phase_d_setup(ctx):
    for key in ("thrash", "scroll", "grid", "pdf"):
        if key in ctx.tabs:
            ctx.browser.close_tab(ctx.tabs.pop(key))
    tab = ctx.tabs["main"]
    ctx.browser.activate(tab)
    tab.navigate(ctx.server.url("/static/probes.html"))
    ctx.probe_setup = tab.js("z5setup()", timeout=120)


def phase_d(ctx):
    tab = ctx.tabs["main"]
    _ensure_visible(ctx, tab, "D/start")
    out = []
    for name, iters in ctx.plan["work"]["probe_iterations"].items():
        r = tab.js(f"z5probe({json.dumps(name)}, {int(iters)})", timeout=300)
        if not r["ok"]:
            raise PhaseError(f"probe {name}: {r.get('error')}")
        for i, (a, b) in enumerate(zip(r["t0"], r["t1"])):
            ctx.window("task", f"D/{name}/i{i:03d}", ctx.epoch_to_qpc(a), ctx.epoch_to_qpc(b))
        out.append({k: r[k] for k in r if k not in ("t0", "t1")})
    _ensure_visible(ctx, tab, "D/end")
    return {"probes": out, "setup": ctx.probe_setup}


# ---------------------------------------------------------------------------------------------------
# E: media (hardware decode verified)
# ---------------------------------------------------------------------------------------------------
def _media_props(events):
    props = {}
    for e in events:
        if e["method"] == "Media.playerPropertiesChanged":
            for p in e["params"].get("properties", []):
                props[p["name"]] = p["value"]
    return props


def phase_e(ctx):
    w = ctx.plan["work"]
    tab = ctx.tabs["main"]
    ctx.browser.activate(tab)
    clips = []
    for clip in w["media_clips"]:
        ctx.browser.cdp.take("Media.")
        tab.call("Media.enable")
        tab.navigate(ctx.server.url(f"/static/media.html?clip={clip}"))
        _ensure_visible(ctx, tab, f"E/{clip}")
        dims = tab.js("z5play()")
        time.sleep(w["media_warmup_s"])
        samples = [tab.js("z5quality()")]
        t_next = time.monotonic()
        for s in range(w["media_seconds"]):
            t_next += 1.0
            while time.monotonic() < t_next:
                ctx.browser.pump(min(0.2, max(0.0, t_next - time.monotonic())))
            samples.append(tab.js("z5quality()"))
        ctx.browser.pump(0.2)
        events = ctx.browser.cdp.take("Media.")
        props = _media_props(events)
        errors = [e for e in events if e["method"] == "Media.playerErrorsRaised" and e["params"].get("errors")]
        tab.call("Media.disable")
        for i in range(len(samples) - 1):
            ctx.window("task", f"E/{clip}/s{i:02d}", ctx.epoch_to_qpc(samples[i]["t"]),
                       ctx.epoch_to_qpc(samples[i + 1]["t"]))
        info = ctx.assets["ref"]["media"][clip]
        decoder = str(props.get("kVideoDecoderName", "")).strip('"')
        platform = str(props.get("kIsPlatformVideoDecoder", "")).strip('"').lower() == "true"
        frames = samples[-1]["total"] - samples[0]["total"]
        expected_frames = info["fps"] * w["media_seconds"]
        rec = {"clip": clip, "decoder": decoder, "platform_decoder": platform, "dims": dims,
               "samples": samples, "errors": errors[:5], "frames": frames, "expected_frames": expected_frames,
               "props": {k: props[k] for k in props if k.startswith(("kVideo", "kIsPlatform", "kFramerate",
                                                                     "kResolution", "kHardware"))}}
        clips.append(rec)
        if not platform:
            raise PhaseError(f"{clip}: software video decoder ({decoder or 'unknown'})")
        if errors:
            raise PhaseError(f"{clip}: media errors {errors[0]['params']}")
        if dims["w"] != info["w"] or dims["h"] != info["h"]:
            raise PhaseError(f"{clip}: resolution {dims} != {info['w']}x{info['h']}")
        if frames < 0.8 * expected_frames:
            raise PhaseError(f"{clip}: only {frames} of ~{expected_frames} frames presented")
    return {"clips": clips}


# ---------------------------------------------------------------------------------------------------
# F: idle (30 s steady, then 10 s burst excluded from idle stats)
# ---------------------------------------------------------------------------------------------------
def phase_f(ctx):
    w = ctx.plan["work"]
    tab = ctx.tabs["main"]
    ctx.browser.activate(tab)
    tab.navigate(ctx.server.url("/static/idle.html"))
    _ensure_visible(ctx, tab, "F/start")
    time.sleep(w["idle_settle_s"])
    q = wp.qpc()
    for s in range(w["idle_seconds"]):
        nxt = q + wp.QPC_FREQ
        wp.sleep_until_qpc(nxt)          # no CDP traffic during steady idle
        ctx.window("task", f"F/idle/s{s:02d}", q, nxt)
        q = nxt
    q0 = wp.qpc()
    end = time.monotonic() + w["burst_seconds"]
    k = 0
    while time.monotonic() < end:
        tab.click_selector(f"#btns button:nth-child({k % 6 + 1})")
        tab.wheel(4 if k % 2 == 0 else -4, 100, 0.04)
        k += 1
    q1 = wp.qpc()
    ctx.window("task", "F/burst", q0, q1)
    clicks = tab.js("z5clicks()")
    _ensure_visible(ctx, tab, "F/end")
    return {"idle_seconds": w["idle_seconds"], "burst_actions": k, "clicks": clicks}
