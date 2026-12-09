"""1 Hz system monitor during an arm: browser-tree memory, network guard, CPU busy, power source."""
from __future__ import annotations

import threading
import time

from bench import winproc as wp


class SysMon:
    def __init__(self, tree_pids_fn, period_s=1.0):
        self.tree = tree_pids_fn
        self.period = period_s
        self.samples = []
        self.remote = {}          # (pid, remote, port) -> first seen qpc
        self._stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self._procs = {}

    def _mem(self, pids):
        tot_ws = tot_priv = 0
        for pid in pids:
            p = self._procs.get(pid)
            if p is None or not p.alive():
                p = self._procs[pid] = wp.Proc(pid)
            m = p.memory()
            if m:
                tot_ws += m["working_set"]
                tot_priv += m["private"]
        return tot_ws, tot_priv

    def _run(self):
        last = wp.system_times()
        while not self._stop.wait(self.period):
            try:
                pids = set(self.tree())
                ws, priv = self._mem(pids)
                conns = wp.tcp_connections(pids)
                for c in conns:
                    if not wp.is_loopback(c["remote"]):
                        self.remote.setdefault((c["pid"], c["remote"], c["port"]), wp.qpc())
                now = wp.system_times()
                ps = wp.power_status()
                self.samples.append({"qpc": wp.qpc(), "pids": len(pids), "working_set": ws, "private": priv,
                                     "cpu_busy": round(wp.cpu_busy_fraction(last, now), 4),
                                     "ac_online": ps["ac_online"], "battery_percent": ps["battery_percent"]})
                last = now
            except Exception as exc:  # keep sampling; record the failure
                self.samples.append({"qpc": wp.qpc(), "error": repr(exc)[:200]})

    def start(self):
        self.thread.start()
        return self

    def stop(self):
        self._stop.set()
        self.thread.join(5)
        for p in self._procs.values():
            p.close()
        return {"samples": self.samples,
                "non_loopback_tcp": [{"pid": k[0], "remote": k[1], "port": k[2], "first_qpc": v}
                                     for k, v in self.remote.items()]}


def wait_idle(threshold=0.05, quiet_s=30, min_wait_s=120, max_wait_s=900, log=print) -> dict:
    """Wait at least min_wait_s, and until CPU busy < threshold for quiet_s consecutive seconds."""
    t0 = time.monotonic()
    quiet = 0
    last = wp.system_times()
    trace = []
    while True:
        time.sleep(1)
        now = wp.system_times()
        busy = wp.cpu_busy_fraction(last, now)
        last = now
        trace.append(round(busy, 3))
        quiet = quiet + 1 if busy < threshold else 0
        el = time.monotonic() - t0
        if el >= min_wait_s and quiet >= quiet_s:
            return {"waited_s": round(el), "idle_reached": True, "last_30s_busy_mean": round(sum(trace[-30:]) / 30, 4)}
        if el >= max_wait_s:
            log(f"system did not become idle within {max_wait_s} s; continuing and flagging the arm")
            return {"waited_s": round(el), "idle_reached": False,
                    "last_30s_busy_mean": round(sum(trace[-30:]) / max(1, len(trace[-30:])), 4)}


def thermal_zones() -> list | None:
    """ACPI thermal zone temperatures (deg C); needs elevation on most systems. None if unreadable."""
    import json
    import subprocess
    ps = ("Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature -ErrorAction Stop | "
          "Select-Object InstanceName,CurrentTemperature | ConvertTo-Json -Compress")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                             timeout=30).stdout.strip()
        if not out:
            return None
        d = json.loads(out)
        d = [d] if isinstance(d, dict) else d
        return [{"zone": z["InstanceName"].split("\\")[-1], "celsius": round(z["CurrentTemperature"] / 10 - 273.15, 1)}
                for z in d]
    except Exception:
        return None


def battery_state() -> dict | None:
    import json
    import subprocess
    ps = ("Get-CimInstance -Namespace root/wmi -ClassName BatteryStatus -ErrorAction Stop | "
          "Select-Object PowerOnline,Discharging,DischargeRate,RemainingCapacity,Voltage | ConvertTo-Json -Compress")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                             timeout=30).stdout.strip()
        d = json.loads(out) if out else None
        return d[0] if isinstance(d, list) else d
    except Exception:
        return None
