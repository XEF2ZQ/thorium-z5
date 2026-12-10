"""z5-bench command line.

  python -m bench prepare                 build calib.exe, assets, Speedometer checkout, doc.pdf
  python -m bench smoke --arm B           short phases, no ETW, no elevation (validates the harness)
  python -m bench run --arms A,B,C        the real run (elevated: ETW PMC + calibration), then analysis
  python -m bench run --arms A,B,C --repeat 5     publication mode (rotated order)
  python -m bench run --arms B,W --repeat 5       512- vs 256-bit vectors (plan amendment 2) -> w512/
  python -m bench analyze <run-dir>       (re)analyze raw.json + ETL files -> results + reports
  python -m bench census                  static SIMD census of each arm's chrome.dll
  python -m bench test                    unit tests
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ART = Path(r"C:\z5-artifacts\bench")


def cmd_prepare(args):
    from bench import winproc as wp
    from bench.browser import Browser, fresh_udd
    from bench.server import Server, ASSETS
    from workloads import generate
    tools = ART / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    clang = Path(r"C:\Program Files\LLVM\bin\clang.exe")
    calib = tools / "calib.exe"
    if not calib.exists() or args.force:
        subprocess.run([str(clang), "-O2", str(REPO / "tools" / "calib" / "calib.c"), "-o", str(calib)], check=True)
        print(f"built {calib}")
    if not (ASSETS / "manifest.json").exists() or args.force:
        generate.main(force=True)
    subprocess.run([sys.executable, str(REPO / "scripts" / "fetch_deps.py")], check=True)
    pdf = ASSETS / "doc.pdf"
    if not pdf.exists() or args.force:
        # Generated once with arm B's Page.printToPDF; every arm then renders the same file.
        arms = json.loads((REPO / "configs" / "arms.json").read_text(encoding="utf-8"))["arms"]
        srv = Server()
        job = wp.Job()
        b = Browser(Path(arms["B"]["exe"]), fresh_udd(ART / "udd", "prepare-pdf"), job)
        try:
            b.start("about:blank")
            tab = b.first_tab()
            tab.navigate(srv.url("/static/pdfsrc.html"))
            import base64
            data = tab.call("Page.printToPDF", {"printBackground": True}, timeout=120)["data"]
            pdf.write_bytes(base64.b64decode(data))
        finally:
            b.close()
            srv.stop()
            job.close()
            shutil.rmtree(ART / "udd" / "prepare-pdf", ignore_errors=True)
        man_path = ASSETS / "manifest.json"
        man = json.loads(man_path.read_text(encoding="utf-8"))
        from bench.orchestrator import sha256
        man["files"]["doc.pdf"] = {"sha256": sha256(pdf), "bytes": pdf.stat().st_size,
                                   "note": "Page.printToPDF of /static/pdfsrc.html by arm B (once)"}
        man_path.write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"wrote {pdf} ({pdf.stat().st_size} bytes)")
    print("prepare: done")


def cmd_smoke(args):
    from bench.orchestrator import Run
    run = Run([args.arm], short=not args.full, etw_on=False, phases_sel=args.phases, wait_between=False)
    raw_path = run.execute()
    print(f"raw: {raw_path}")
    from bench import analyze
    res = analyze.analyze_run(raw_path.parent, write=True)
    print(json.dumps(analyze.smoke_summary(res), indent=1))


def _publish(run_dir, res, no_publish):
    """A run with arm W is the vector-width experiment (plan amendment 2): its report goes to w512/,
    never over the A/B/C publication. Returns the published RESULTS.md path."""
    from bench import report, report_w512
    if "W" in res["arms"]:
        dest = REPO / "w512"
        report_w512.write_reports(run_dir, res, publish_dir=None if no_publish else dest)
    else:
        dest = REPO
        report.write_reports(run_dir, res, publish_dir=None if no_publish else dest)
    return dest / "RESULTS.md"


def cmd_run(args):
    from bench.orchestrator import Run
    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    run = Run(arms, repeat=args.repeat, etw_on=not args.no_etw)
    raw_path = run.execute()
    print(f"raw: {raw_path}")
    from bench import analyze
    res = analyze.analyze_run(raw_path.parent, write=True)
    out = _publish(raw_path.parent, res, args.no_publish)
    if res.get("aborted"):
        print(f"ABORTED: {res['aborted']}")
        sys.exit(2)
    if (res.get("verdict") or {}).get("w512"):
        print(f"w512 decision: {res['verdict']['w512']['decision']}")
    print(f"done: {out}")


def cmd_analyze(args):
    from bench import analyze
    d = Path(args.run_dir)
    res = analyze.analyze_run(d, write=True, reparse=args.reparse)
    _publish(d, res, args.no_publish)


def cmd_census(args):
    arms = json.loads((REPO / "configs" / "arms.json").read_text(encoding="utf-8"))["arms"]
    import os
    for a, cfg in arms.items():
        exe = Path(os.path.expandvars(cfg["exe"]))
        dll = exe.parent / cfg["files"]["chrome.dll"]
        out = ART / "census" / f"{a}.json"
        if out.exists() and not args.force:
            print(f"{a}: exists")
            continue
        subprocess.run([sys.executable, "-m", "collectors.census", a, str(dll), str(out)], cwd=REPO, check=True)


def cmd_test(args):
    import unittest
    suite = unittest.defaultTestLoader.discover(str(REPO / "tests"), top_level_dir=str(REPO))
    r = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if r.wasSuccessful() else 1)


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m bench")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("prepare"); s.add_argument("--force", action="store_true"); s.set_defaults(fn=cmd_prepare)
    s = sub.add_parser("smoke"); s.add_argument("--arm", default="B"); s.add_argument("--phases", default="ABCDEF")
    s.add_argument("--full", action="store_true", help="full work amounts (for iteration-count calibration)")
    s.set_defaults(fn=cmd_smoke)
    s = sub.add_parser("run"); s.add_argument("--arms", default="A,B,C"); s.add_argument("--repeat", type=int, default=1)
    s.add_argument("--no-etw", action="store_true"); s.add_argument("--no-publish", action="store_true")
    s.set_defaults(fn=cmd_run)
    s = sub.add_parser("analyze"); s.add_argument("run_dir"); s.add_argument("--reparse", action="store_true")
    s.add_argument("--no-publish", action="store_true"); s.set_defaults(fn=cmd_analyze)
    s = sub.add_parser("census"); s.add_argument("--force", action="store_true"); s.set_defaults(fn=cmd_census)
    s = sub.add_parser("test"); s.set_defaults(fn=cmd_test)
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
