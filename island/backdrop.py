"""Real blur behind the island on Windows 10/11.

Windows can blur what is behind a window, but only for the window's full rectangle.
To get a rounded shape, the island is backed by a stack of thin rectangular blur
windows that together approximate the rounded rectangle. They always stay just
inside the island's outline; the island paints its antialiased edge on top.
"""
import ctypes
import math
import sys
from ctypes import wintypes

STRIPS_PER_CORNER = 6          # when the island is at rest
MOVING_STRIPS_PER_CORNER = 3   # while it animates: moving a blur window is slow, so fewer of them

_available = sys.platform == "win32"
if _available:
    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    kernel32 = ctypes.windll.kernel32

    WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

    class WNDCLASS(ctypes.Structure):
        _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                    ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HANDLE),
                    ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HANDLE),
                    ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]

    class ACCENT_POLICY(ctypes.Structure):
        _fields_ = [("AccentState", ctypes.c_int), ("AccentFlags", ctypes.c_int),
                    ("GradientColor", ctypes.c_uint), ("AnimationId", ctypes.c_int)]

    class WINCOMPATTRDATA(ctypes.Structure):
        _fields_ = [("Attribute", ctypes.c_int), ("Data", ctypes.c_void_p), ("SizeOfData", ctypes.c_size_t)]

    user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.DefWindowProcW.restype = ctypes.c_ssize_t
    user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASS)]
    user32.RegisterClassW.restype = wintypes.ATOM
    user32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                                       ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                       wintypes.HWND, wintypes.HANDLE, wintypes.HINSTANCE, ctypes.c_void_p]
    user32.CreateWindowExW.restype = wintypes.HWND
    user32.DestroyWindow.argtypes = [wintypes.HWND]
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.SetWindowCompositionAttribute.argtypes = [wintypes.HWND, ctypes.POINTER(WINCOMPATTRDATA)]
    user32.SetWindowCompositionAttribute.restype = wintypes.BOOL
    user32.SetLayeredWindowAttributes.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_ubyte, wintypes.DWORD]
    user32.BeginDeferWindowPos.argtypes = [ctypes.c_int]
    user32.BeginDeferWindowPos.restype = wintypes.HANDLE
    user32.DeferWindowPos.argtypes = [wintypes.HANDLE, wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                      ctypes.c_int, ctypes.c_int, wintypes.UINT]
    user32.DeferWindowPos.restype = wintypes.HANDLE
    user32.EndDeferWindowPos.argtypes = [wintypes.HANDLE]
    user32.EndDeferWindowPos.restype = wintypes.BOOL
    kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    kernel32.GetModuleHandleW.restype = wintypes.HINSTANCE
    gdi32.GetStockObject.argtypes = [ctypes.c_int]
    gdi32.GetStockObject.restype = wintypes.HANDLE

    WS_POPUP = 0x80000000
    WS_EX_TOPMOST = 0x00000008
    WS_EX_TRANSPARENT = 0x00000020
    WS_EX_TOOLWINDOW = 0x00000080
    WS_EX_LAYERED = 0x00080000
    WS_EX_NOACTIVATE = 0x08000000
    LWA_ALPHA = 0x2
    SWP_NOACTIVATE = 0x0010
    SWP_SHOWWINDOW = 0x0040
    SWP_HIDEWINDOW = 0x0080
    SWP_NOMOVE = 0x0002
    SWP_NOSIZE = 0x0001
    SWP_NOZORDER = 0x0004
    BLACK_BRUSH = 4
    WCA_ACCENT_POLICY = 19
    ACCENT_ENABLE_BLURBEHIND = 3
    ACCENT_ENABLE_ACRYLICBLURBEHIND = 4

    _CLASS_NAME = "QuranIslandBackdrop"
    # The windows need no behaviour of their own: Windows' default procedure, with no Python per message
    _wndproc = ctypes.cast(user32.DefWindowProcW, WNDPROC)
    _class_registered = False


def _register_class():
    global _class_registered
    if _class_registered:
        return True
    hinstance = kernel32.GetModuleHandleW(None)
    wc = WNDCLASS(0, _wndproc, 0, 0, hinstance, None, None, gdi32.GetStockObject(BLACK_BRUSH), None, _CLASS_NAME)
    _class_registered = bool(user32.RegisterClassW(ctypes.byref(wc)))
    return _class_registered


def strip_rects(x, y, w, h, radius, per_corner=STRIPS_PER_CORNER):
    """Rectangles (x, y, w, h) that fill a rounded rectangle from the inside.

    All values are integers in physical pixels. Each corner band uses the inset of
    its narrowest row, so no strip ever reaches outside the rounded outline.
    """
    radius = max(0, min(radius, w // 2, h // 2))
    if w <= 0 or h <= 0:
        return []
    if radius < 2:
        return [(x, y, w, h)]

    # Band edges measured down from the top of the corner, at equal angle steps
    edges = [round(radius * (1 - math.cos(k * (math.pi / 2) / per_corner))) for k in range(per_corner + 1)]
    rects = []
    for k in range(per_corner):
        top, bottom = edges[k], edges[k + 1]
        if bottom <= top:
            continue
        # Inset of the band's top row: r - sqrt(r^2 - (r - top)^2), rounded inwards
        inset = math.ceil(radius - math.sqrt(max(radius * radius - (radius - top) ** 2, 0)))
        width = w - 2 * inset
        if width <= 0:
            continue
        rects.append((x + inset, y + top, width, bottom - top))               # top corner band
        rects.append((x + inset, y + h - bottom, width, bottom - top))        # mirrored bottom band
    middle_h = h - 2 * radius
    if middle_h > 0:
        rects.append((x, y + radius, w, middle_h))
    return rects


class BlurBackdrop:
    """A set of click-through blur windows kept directly under the island window."""

    def __init__(self, acrylic=False):
        self.windows = []
        self._shown = set()   # strips that are currently on screen
        self.visible = False
        self.ok = False
        if not _available or not _register_class():
            return
        hinstance = kernel32.GetModuleHandleW(None)
        ex_style = WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE | WS_EX_TOPMOST | WS_EX_LAYERED | WS_EX_TRANSPARENT
        state = ACCENT_ENABLE_ACRYLICBLURBEHIND if acrylic else ACCENT_ENABLE_BLURBEHIND
        policy = ACCENT_POLICY(state, 0, 0x01000000, 0)
        data = WINCOMPATTRDATA(WCA_ACCENT_POLICY, ctypes.cast(ctypes.pointer(policy), ctypes.c_void_p),
                               ctypes.sizeof(policy))
        accent_ok = True
        for _ in range(STRIPS_PER_CORNER * 2 + 1):
            hwnd = user32.CreateWindowExW(ex_style, _CLASS_NAME, "", WS_POPUP, 0, 0, 1, 1, None, None, hinstance, None)
            if not hwnd:
                accent_ok = False
                break
            user32.SetLayeredWindowAttributes(hwnd, 0, 255, LWA_ALPHA)
            accent_ok = accent_ok and bool(user32.SetWindowCompositionAttribute(hwnd, ctypes.byref(data)))
            self.windows.append(hwnd)
        self.ok = accent_ok and bool(self.windows)
        if not self.ok:
            self.destroy()

    def update(self, owner_hwnd, x, y, w, h, radius, moving=False):
        """Lay the strips out for a rounded rectangle given in physical screen pixels.

        moving=True uses fewer strips, for the frames of an animation.
        """
        if not self.ok:
            return
        rects = strip_rects(x, y, w, h, radius, MOVING_STRIPS_PER_CORNER if moving else STRIPS_PER_CORNER)
        batch = user32.BeginDeferWindowPos(len(self.windows))
        for index, hwnd in enumerate(self.windows):
            if batch is None:
                break
            if index < len(rects):
                rx, ry, rw, rh = rects[index]
                batch = user32.DeferWindowPos(batch, hwnd, owner_hwnd, rx, ry, rw, rh, SWP_NOACTIVATE | SWP_SHOWWINDOW)
                self._shown.add(hwnd)
            elif hwnd in self._shown:
                batch = user32.DeferWindowPos(batch, hwnd, None, 0, 0, 0, 0,
                                              SWP_NOACTIVATE | SWP_HIDEWINDOW | SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER)
                self._shown.discard(hwnd)
        if batch:
            user32.EndDeferWindowPos(batch)
        self.visible = True

    def hide(self):
        if not self.ok or not self.visible:
            return
        for hwnd in self.windows:
            user32.ShowWindow(hwnd, 0)
        self._shown.clear()
        self.visible = False

    def destroy(self):
        for hwnd in self.windows:
            user32.DestroyWindow(hwnd)
        self.windows = []
        self.ok = False
