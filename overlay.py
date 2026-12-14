"""A picture floating on the Windows desktop: no frame, always on top, never takes the keyboard focus.

Windows itself passes clicks on fully clear pixels to whatever is underneath.
"""
import ctypes
import time
from ctypes import wintypes as w

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)

WS_POPUP = 0x80000000
WS_EX_TOPMOST, WS_EX_TOOLWINDOW, WS_EX_LAYERED, WS_EX_NOACTIVATE = 0x8, 0x80, 0x80000, 0x08000000
SW_SHOWNOACTIVATE = 4
SWP_NOSIZE, SWP_NOACTIVATE = 0x1, 0x10
HWND_TOPMOST = -1
WM_LBUTTONDOWN, WM_RBUTTONUP = 0x201, 0x205
TPM_NONOTIFY, TPM_RETURNCMD = 0x80, 0x100
SPI_GETWORKAREA = 0x30
ULW_ALPHA = 2
IDC_HAND = 32649


class WNDCLASS(ctypes.Structure):
    _fields_ = [("style", w.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int), ("hInstance", w.HINSTANCE), ("hIcon", w.HICON),
                ("hCursor", w.HANDLE), ("hbrBackground", w.HBRUSH), ("lpszMenuName", w.LPCWSTR),
                ("lpszClassName", w.LPCWSTR)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", w.DWORD), ("biWidth", w.LONG), ("biHeight", w.LONG), ("biPlanes", w.WORD),
                ("biBitCount", w.WORD), ("biCompression", w.DWORD), ("biSizeImage", w.DWORD),
                ("biXPelsPerMeter", w.LONG), ("biYPelsPerMeter", w.LONG), ("biClrUsed", w.DWORD),
                ("biClrImportant", w.DWORD)]


def declare(function, result, *arguments):
    """Without this, ctypes cuts 64-bit handles in half."""
    function.restype, function.argtypes = result, arguments


declare(user32.DefWindowProcW, ctypes.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
declare(user32.LoadCursorW, w.HANDLE, w.HINSTANCE, ctypes.c_void_p)
declare(user32.CreateWindowExW, w.HWND, w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID)
declare(user32.ShowWindow, w.BOOL, w.HWND, ctypes.c_int)
declare(user32.SetWindowPos, w.BOOL, w.HWND, w.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.UINT)
declare(user32.UpdateLayeredWindow, w.BOOL, w.HWND, w.HDC, ctypes.c_void_p, ctypes.POINTER(w.SIZE), w.HDC,
        ctypes.POINTER(w.POINT), w.COLORREF, ctypes.c_void_p, w.DWORD)
declare(user32.FindWindowW, w.HWND, w.LPCWSTR, w.LPCWSTR)
declare(user32.GetWindowRect, w.BOOL, w.HWND, ctypes.POINTER(w.RECT))
declare(user32.GetForegroundWindow, w.HWND)
declare(user32.SetForegroundWindow, w.BOOL, w.HWND)
declare(user32.CreatePopupMenu, w.HMENU)
declare(user32.AppendMenuW, w.BOOL, w.HMENU, w.UINT, ctypes.c_size_t, w.LPCWSTR)
declare(user32.TrackPopupMenu, w.BOOL, w.HMENU, w.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND, w.LPVOID)
declare(user32.SetProcessDpiAwarenessContext, w.BOOL, ctypes.c_void_p)
declare(gdi32.CreateCompatibleDC, w.HDC, w.HDC)
declare(gdi32.CreateDIBSection, w.HBITMAP, w.HDC, ctypes.c_void_p, w.UINT, ctypes.POINTER(ctypes.c_void_p),
        w.HANDLE, w.DWORD)
declare(gdi32.SelectObject, w.HANDLE, w.HDC, w.HANDLE)
declare(kernel32.GetModuleHandleW, w.HMODULE, w.LPCWSTR)

user32.SetProcessDpiAwarenessContext(-4)  # per monitor, v2: we scale the picture ourselves


def scale():
    """1.0 at 100% display scaling, 1.5 at 150%, and so on."""
    return user32.GetDpiForSystem() / 96


def cursor():
    point = w.POINT()
    user32.GetCursorPos(ctypes.byref(point))
    return point.x, point.y


# shortcut: primary monitor only, use EnumDisplayMonitors here if the cat should roam across several.
def desktop():
    """(left, top, right, bottom) above the taskbar, even while an auto-hiding taskbar slides in or out."""
    area, taskbar = w.RECT(), w.RECT()
    user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(area), 0)
    bottom = area.bottom
    if user32.GetWindowRect(user32.FindWindowW("Shell_TrayWnd", None), ctypes.byref(taskbar)):
        if taskbar.top > (area.top + area.bottom) / 2:
            bottom = min(bottom, taskbar.top)
    return area.left, area.top, area.right, bottom


class Overlay:
    def __init__(self, title, width, height, on_click, menu):
        """menu maps each right-click menu label to what it does."""
        self._size = w.SIZE(width, height)
        self._on_click = on_click
        self._menu = menu
        self._running = True
        self._wndproc = WNDPROC(self._handle)  # Windows keeps calling it, so it must stay alive

        instance = kernel32.GetModuleHandleW(None)
        window_class = WNDCLASS(lpfnWndProc=self._wndproc, hInstance=instance, lpszClassName=title,
                                hCursor=user32.LoadCursorW(None, IDC_HAND))
        user32.RegisterClassW(ctypes.byref(window_class))
        self._window = user32.CreateWindowExW(
            WS_EX_LAYERED | WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE,
            title, title, WS_POPUP, 0, 0, width, height, None, None, instance, None)
        if not self._window:
            raise ctypes.WinError(ctypes.get_last_error())

        # A negative height means the first row of pixels is the top one.
        header = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), width, -height, 1, 32)
        self._pixels = ctypes.c_void_p()
        self._canvas = gdi32.CreateCompatibleDC(None)
        bitmap = gdi32.CreateDIBSection(None, ctypes.byref(header), 0, ctypes.byref(self._pixels), None, 0)
        if not bitmap:
            raise ctypes.WinError(ctypes.get_last_error())
        gdi32.SelectObject(self._canvas, bitmap)
        user32.ShowWindow(self._window, SW_SHOWNOACTIVATE)

    def draw(self, pixels):
        """Show width * height premultiplied BGRA pixels."""
        ctypes.memmove(self._pixels, pixels, self._size.cx * self._size.cy * 4)
        blend = (ctypes.c_ubyte * 4)(0, 0, 255, 1)  # use each pixel's own alpha
        user32.UpdateLayeredWindow(self._window, None, None, ctypes.byref(self._size), self._canvas,
                                   ctypes.byref(w.POINT()), 0, blend, ULW_ALPHA)

    def move(self, x, y):
        # Also re-claims the top spot, which other always-on-top windows can take.
        user32.SetWindowPos(self._window, HWND_TOPMOST, round(x), round(y), 0, 0, SWP_NOSIZE | SWP_NOACTIVATE)

    def close(self):
        self._running = False

    def run(self, tick, fps=60):
        """Call tick(seconds since the last one) until close() is called."""
        message = w.MSG()
        last = time.perf_counter()
        while self._running:
            while user32.PeekMessageW(ctypes.byref(message), None, 0, 0, 1):
                user32.DispatchMessageW(ctypes.byref(message))
            time.sleep(max(0.001, last + 1 / fps - time.perf_counter()))
            now = time.perf_counter()
            tick(now - last)
            last = now

    def _handle(self, window, message, wparam, lparam):
        if message == WM_LBUTTONDOWN:
            self._on_click()
        elif message == WM_RBUTTONUP:
            self._open_menu()
        else:
            return user32.DefWindowProcW(window, message, wparam, lparam)
        return 0

    def _open_menu(self):
        menu = user32.CreatePopupMenu()
        for number, label in enumerate(self._menu, start=1):
            user32.AppendMenuW(menu, 0, number, label)
        focused = user32.GetForegroundWindow()
        user32.SetForegroundWindow(self._window)  # or the menu would not close when clicking elsewhere
        choice = user32.TrackPopupMenu(menu, TPM_RETURNCMD | TPM_NONOTIFY, *cursor(), 0, self._window, None)
        user32.DestroyMenu(w.HMENU(menu))
        if choice:
            user32.SetForegroundWindow(focused)
            list(self._menu.values())[choice - 1]()
