"""Bring the arm's browser window to the foreground (so no arm is throttled as occluded/hidden)."""
from __future__ import annotations

import ctypes
from ctypes import wintypes

u32 = ctypes.WinDLL("user32", use_last_error=True)
WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
u32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
u32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
u32.IsWindowVisible.argtypes = [wintypes.HWND]
u32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
u32.SetForegroundWindow.argtypes = [wintypes.HWND]
u32.GetForegroundWindow.restype = wintypes.HWND
u32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
u32.keybd_event.argtypes = [ctypes.c_ubyte, ctypes.c_ubyte, wintypes.DWORD, ctypes.c_size_t]
SW_RESTORE = 9
VK_MENU = 0x12
KEYEVENTF_KEYUP = 0x2


def browser_windows(pid: int) -> list[int]:
    found = []

    def cb(hwnd, _):
        p = wintypes.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and u32.IsWindowVisible(hwnd):
            buf = ctypes.create_unicode_buffer(256)
            u32.GetClassNameW(hwnd, buf, 256)
            if buf.value == "Chrome_WidgetWin_1":
                found.append(hwnd)
        return True

    u32.EnumWindows(WNDENUMPROC(cb), 0)
    return found


def bring_to_front(pid: int, log=print) -> dict:
    wins = browser_windows(pid)
    if not wins:
        return {"ok": False, "reason": "no visible browser window"}
    hwnd = wins[0]
    u32.ShowWindow(hwnd, SW_RESTORE)
    ok = bool(u32.SetForegroundWindow(hwnd)) and u32.GetForegroundWindow() == hwnd
    method = "SetForegroundWindow"
    if not ok:
        # Foreground-lock workaround: a synthetic ALT tap lets this process set the foreground window.
        u32.keybd_event(VK_MENU, 0, 0, 0)
        u32.keybd_event(VK_MENU, 0, KEYEVENTF_KEYUP, 0)
        ok = bool(u32.SetForegroundWindow(hwnd)) and u32.GetForegroundWindow() == hwnd
        method = "SetForegroundWindow+alt"
    if not ok:
        log("could not bring the browser window to the foreground")
    return {"ok": ok, "method": method, "windows": len(wins)}


def is_foreground(pid: int) -> bool:
    fg = u32.GetForegroundWindow()
    p = wintypes.DWORD()
    u32.GetWindowThreadProcessId(fg, ctypes.byref(p))
    return p.value == pid
