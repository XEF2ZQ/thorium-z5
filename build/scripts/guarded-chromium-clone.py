from datetime import datetime
import ctypes
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

CONTINUOUS = 0x80000000
SYSTEM_REQUIRED = 0x00000001
CHECK_SECONDS = 300
AC_WAIT_SECONDS = 3600
kernel = ctypes.WinDLL("kernel32", use_last_error=True)
kernel.SetThreadExecutionState.argtypes = [ctypes.c_uint32]
kernel.SetThreadExecutionState.restype = ctypes.c_uint32


def log(message):
    print(f"{datetime.now().astimezone().isoformat(timespec='seconds')} {message}", flush=True)


def on_low_battery():
    raw = ctypes.create_string_buffer(12)
    if not kernel.GetSystemPowerStatus(raw):
        raise ctypes.WinError(ctypes.get_last_error())
    return raw.raw[0] == 0 and raw.raw[2] != 255 and raw.raw[2] < 40


def wait_for_ac(deadline):
    log("AC offline with charge below 40%; waiting for AC for up to 60 minutes.")
    wait_until = time.monotonic() + AC_WAIT_SECONDS
    while datetime.now().astimezone() < deadline and time.monotonic() < wait_until:
        raw = ctypes.create_string_buffer(12)
        if not kernel.GetSystemPowerStatus(raw):
            raise ctypes.WinError(ctypes.get_last_error())
        if raw.raw[0] == 1:
            log("AC has returned.")
            return True
        time.sleep(20)
    return False


def main():
    deadline = datetime.fromisoformat(sys.argv[1])
    if not kernel.SetThreadExecutionState(CONTINUOUS | SYSTEM_REQUIRED):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if datetime.now().astimezone() >= deadline:
            log("Hard-stop deadline already reached.")
            return 124
        if on_low_battery() and not wait_for_ac(deadline):
            return 125
        git = Path(r"C:\Program Files\Git\cmd\git.exe")
        env = os.environ.copy()
        env.update(GIT_TERMINAL_PROMPT="0", GIT_CONFIG_GLOBAL="NUL",
                   GIT_CONFIG_NOSYSTEM="1", GIT_LFS_SKIP_SMUDGE="1")
        command = [
            str(git), "-c", "http.followRedirects=false", "clone", "--progress",
            "--depth=1", "--no-tags", "--single-branch", "--branch", "159.0.8154.74",
            "--config", "core.longpaths=true",
            "https://chromium.googlesource.com/chromium/src.git", r"C:\src\chromium\src",
        ]
        comspec = env.get("ComSpec", r"C:\Windows\System32\cmd.exe")
        cmdline = f'"{comspec}" /d /s /c "{subprocess.list2cmdline(command)}"'
        log("Fetching the pinned Chromium source from chromium.googlesource.com.")
        process = subprocess.Popen(cmdline, cwd=r"C:\src\chromium", env=env,
                                   creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
        next_power_poll = time.monotonic() + CHECK_SECONDS
        while process.poll() is None:
            now = datetime.now().astimezone()
            power_check = time.monotonic() >= next_power_poll
            low_battery = power_check and on_low_battery()
            if power_check:
                next_power_poll = time.monotonic() + CHECK_SECONDS
            if now >= deadline or low_battery:
                log("Stopping Git at the hard-stop deadline." if now >= deadline
                    else "Interrupting Git due to charge below 40% while off AC.")
                process.send_signal(signal.CTRL_BREAK_EVENT)
                process.wait(timeout=45)
                if low_battery:
                    wait_for_ac(deadline)
                return 124 if now >= deadline else 125
            time.sleep(2)
        log(f"Chromium source clone exited with code {process.returncode}.")
        return process.returncode
    finally:
        kernel.SetThreadExecutionState(CONTINUOUS)


if __name__ == "__main__":
    sys.exit(main())
