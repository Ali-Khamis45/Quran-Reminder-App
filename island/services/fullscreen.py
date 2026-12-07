"""Detects a fullscreen app in the foreground (video, game, presentation)."""
import ctypes
import sys
from ctypes import wintypes

SHELL_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}

if sys.platform == "win32":
    user32 = ctypes.windll.user32

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    user32.MonitorFromWindow.restype = wintypes.HANDLE
    user32.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MONITORINFO)]
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongW.restype = ctypes.c_long

GWL_STYLE = -16
WS_MAXIMIZE = 0x01000000
WS_THICKFRAME = 0x00040000


def is_maximized_window(style):
    """An ordinary maximized window. With an auto-hiding taskbar it covers the whole
    monitor too, but it is not a fullscreen app."""
    return bool(style & WS_MAXIMIZE) and bool(style & WS_THICKFRAME)


def foreground_is_fullscreen(own_hwnds=()):
    """True when the foreground window covers its whole monitor and is not the desktop."""
    if sys.platform != "win32":
        return False
    hwnd = user32.GetForegroundWindow()
    if not hwnd or hwnd in own_hwnds or not user32.IsWindowVisible(hwnd):
        return False

    class_name = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, class_name, 256)
    if class_name.value in SHELL_CLASSES:
        return False

    if is_maximized_window(user32.GetWindowLongW(hwnd, GWL_STYLE)):
        return False

    rect = wintypes.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return False
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(MONITORINFO)
    monitor = user32.MonitorFromWindow(hwnd, 2)  # MONITOR_DEFAULTTONEAREST
    if not monitor or not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        return False
    m = info.rcMonitor
    return rect.left <= m.left and rect.top <= m.top and rect.right >= m.right and rect.bottom >= m.bottom
