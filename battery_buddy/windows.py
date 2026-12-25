"""The few Windows calls needed: battery state and a see-through window."""
import ctypes
from ctypes import wintypes as w

user32, gdi32, kernel32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32"), ctypes.WinDLL("kernel32", use_last_error=True)


class POWER(ctypes.Structure):
    _fields_ = [("ac", ctypes.c_ubyte), ("flag", ctypes.c_ubyte), ("percent", ctypes.c_ubyte),
                ("reserved", ctypes.c_ubyte), ("seconds", w.DWORD), ("full", w.DWORD)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("size", w.DWORD), ("width", w.LONG), ("height", w.LONG), ("planes", w.WORD), ("bits", w.WORD),
                ("compression", w.DWORD), ("image", w.DWORD), ("xppm", w.LONG), ("yppm", w.LONG),
                ("used", w.DWORD), ("important", w.DWORD)]


class BLEND(ctypes.Structure):
    _fields_ = [("op", ctypes.c_ubyte), ("flags", ctypes.c_ubyte), ("alpha", ctypes.c_ubyte), ("format", ctypes.c_ubyte)]


def _sig(function, result, *args):
    function.restype, function.argtypes = result, args


_sig(user32.GetParent, w.HWND, w.HWND)
_sig(user32.GetDC, w.HDC, w.HWND)
_sig(user32.ReleaseDC, ctypes.c_int, w.HWND, w.HDC)
_sig(user32.GetWindowLongW, w.LONG, w.HWND, ctypes.c_int)
_sig(user32.SetWindowLongW, w.LONG, w.HWND, ctypes.c_int, w.LONG)
_sig(user32.UpdateLayeredWindow, w.BOOL, w.HWND, w.HDC, ctypes.POINTER(w.POINT), ctypes.POINTER(w.SIZE), w.HDC,
     ctypes.POINTER(w.POINT), w.COLORREF, ctypes.POINTER(BLEND), w.DWORD)
_sig(gdi32.CreateCompatibleDC, w.HDC, w.HDC)
_sig(gdi32.CreateDIBSection, w.HBITMAP, w.HDC, ctypes.c_void_p, w.UINT, ctypes.POINTER(ctypes.c_void_p), w.HANDLE, w.DWORD)
_sig(gdi32.SelectObject, w.HGDIOBJ, w.HDC, w.HGDIOBJ)
_sig(gdi32.DeleteObject, w.BOOL, w.HGDIOBJ)
_sig(gdi32.DeleteDC, w.BOOL, w.HDC)
_sig(gdi32.GetDeviceCaps, ctypes.c_int, w.HDC, ctypes.c_int)
_sig(user32.SystemParametersInfoW, w.BOOL, w.UINT, w.UINT, ctypes.c_void_p, w.UINT)
_sig(user32.GetForegroundWindow, w.HWND)
_sig(user32.GetClassNameW, ctypes.c_int, w.HWND, w.LPWSTR, ctypes.c_int)
_sig(user32.IsWindowVisible, w.BOOL, w.HWND)
_sig(user32.GetWindowRect, w.BOOL, w.HWND, ctypes.POINTER(w.RECT))
_sig(user32.ShowWindow, w.BOOL, w.HWND, ctypes.c_int)
_sig(kernel32.CreateEventW, w.HANDLE, ctypes.c_void_p, w.BOOL, w.BOOL, w.LPCWSTR)
_sig(kernel32.SetEvent, w.BOOL, w.HANDLE)
_sig(kernel32.WaitForSingleObject, w.DWORD, w.HANDLE, w.DWORD)
_sig(kernel32.CreateMutexW, w.HANDLE, ctypes.c_void_p, w.BOOL, w.LPCWSTR)


def battery():
    """(percent or None, plugged in)"""
    state = POWER()
    if not kernel32.GetSystemPowerStatus(ctypes.byref(state)):
        return None, False
    missing = state.flag == 255 or state.flag & 128 or state.percent > 100
    return (None if missing else state.percent), state.ac == 1


def screen_scale():
    """Use real screen pixels, so the small picture stays sharp, and return the Windows display scaling."""
    user32.SetProcessDPIAware()
    screen = user32.GetDC(None)
    dpi = gdi32.GetDeviceCaps(screen, 88)
    user32.ReleaseDC(None, screen)
    return dpi / 96


def work_area():
    """The screen without the taskbar: left, top, right, bottom."""
    r = w.RECT()
    user32.SystemParametersInfoW(48, 0, ctypes.byref(r), 0)
    return r.left, r.top, r.right, r.bottom


def quick_settings():
    """Left edge of the Quick settings panel (opened by clicking the taskbar battery) or None when closed."""
    window = user32.GetForegroundWindow()
    name = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(window, name, 64)
    if name.value != "ControlCenterWindow" or not user32.IsWindowVisible(window):
        return None
    r = w.RECT()
    user32.GetWindowRect(window, ctypes.byref(r))
    return r.left


def set_visible(handle, visible):
    user32.ShowWindow(handle, 8 if visible else 0)  # 8 shows without taking the keyboard


_call = None


def call_event():
    """A signal that a second start sends to the one already running."""
    global _call
    _call = _call or kernel32.CreateEventW(None, False, False, "BatteryBuddyCall")
    return _call


def call_running_one():
    kernel32.SetEvent(call_event())


def was_called():
    return kernel32.WaitForSingleObject(call_event(), 0) == 0


def already_running():
    kernel32.CreateMutexW(None, False, "BatteryBuddyRunning")
    return ctypes.get_last_error() == 183


def make_see_through(tk_window):
    handle = user32.GetParent(tk_window.winfo_id()) or tk_window.winfo_id()
    # layered (per-pixel transparency) and tool window (no taskbar button)
    user32.SetWindowLongW(handle, -20, user32.GetWindowLongW(handle, -20) | 0x80000 | 0x80)
    return handle


def show(handle, image):
    width, height = image.size
    pixels = image.convert("RGBa").tobytes("raw", "BGRa")
    screen = user32.GetDC(None)
    memory = gdi32.CreateCompatibleDC(screen)
    header = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), width, -height, 1, 32, 0, 0, 0, 0, 0, 0)
    bits = ctypes.c_void_p()
    bitmap = gdi32.CreateDIBSection(screen, ctypes.byref(header), 0, ctypes.byref(bits), None, 0)
    ctypes.memmove(bits, pixels, len(pixels))
    old = gdi32.SelectObject(memory, bitmap)
    ok = user32.UpdateLayeredWindow(handle, screen, None, ctypes.byref(w.SIZE(width, height)), memory,
                                    ctypes.byref(w.POINT(0, 0)), 0, ctypes.byref(BLEND(0, 0, 255, 1)), 2)
    gdi32.SelectObject(memory, old)
    gdi32.DeleteObject(bitmap)
    gdi32.DeleteDC(memory)
    user32.ReleaseDC(None, screen)
    return bool(ok)
