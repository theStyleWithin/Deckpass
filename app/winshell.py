"""The little bits of Windows itself: the tray icon, its menu and notifications.

Plain ctypes, so nothing extra has to be carried. Only ever imported on Windows.
"""
import ctypes
import threading
import time
from ctypes import wintypes as W

user32 = ctypes.WinDLL("user32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, W.HWND, W.UINT, W.WPARAM, W.LPARAM)

WM_DESTROY, WM_CLOSE, WM_NULL, WM_LBUTTONUP, WM_RBUTTONUP, WM_CONTEXTMENU = 0x2, 0x10, 0x0, 0x202, 0x205, 0x7B
WM_ICON, WM_REDRAW = 0x8000 + 1, 0x8000 + 2
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_INFO = 1, 2, 4, 0x10
MF_STRING, MF_GRAYED, MF_CHECKED = 0, 1, 8
TPM_RIGHTBUTTON, TPM_RETURNCMD, TPM_NONOTIFY = 2, 0x100, 0x80


class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", W.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int), ("hInstance", W.HINSTANCE), ("hIcon", W.HICON),
                ("hCursor", W.HANDLE), ("hbrBackground", W.HBRUSH), ("lpszMenuName", W.LPCWSTR),
                ("lpszClassName", W.LPCWSTR)]


class GUID(ctypes.Structure):
    _fields_ = [("a", W.DWORD), ("b", W.WORD), ("c", W.WORD), ("d", ctypes.c_ubyte * 8)]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [("cbSize", W.DWORD), ("hWnd", W.HWND), ("uID", W.UINT), ("uFlags", W.UINT),
                ("uCallbackMessage", W.UINT), ("hIcon", W.HICON), ("szTip", W.WCHAR * 128),
                ("dwState", W.DWORD), ("dwStateMask", W.DWORD), ("szInfo", W.WCHAR * 256),
                ("uVersion", W.UINT), ("szInfoTitle", W.WCHAR * 64), ("dwInfoFlags", W.DWORD),
                ("guidItem", GUID), ("hBalloonIcon", W.HICON)]


class ICONINFO(ctypes.Structure):
    _fields_ = [("fIcon", W.BOOL), ("xHotspot", W.DWORD), ("yHotspot", W.DWORD),
                ("hbmMask", W.HBITMAP), ("hbmColor", W.HBITMAP)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", W.DWORD), ("biWidth", W.LONG), ("biHeight", W.LONG), ("biPlanes", W.WORD),
                ("biBitCount", W.WORD), ("biCompression", W.DWORD), ("biSizeImage", W.DWORD),
                ("x", W.LONG), ("y", W.LONG), ("used", W.DWORD), ("important", W.DWORD)]


def _declare(dll, name, result, *args):
    f = getattr(dll, name)
    f.restype, f.argtypes = result, list(args)
    return f


# every handle is 64 bits wide: without these, ctypes would cut them short
DefWindowProc = _declare(user32, "DefWindowProcW", LRESULT, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
RegisterClass = _declare(user32, "RegisterClassW", W.ATOM, ctypes.POINTER(WNDCLASSW))
CreateWindow = _declare(user32, "CreateWindowExW", W.HWND, W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int,
                        ctypes.c_int, ctypes.c_int, ctypes.c_int, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID)
DestroyWindow = _declare(user32, "DestroyWindow", W.BOOL, W.HWND)
PostMessage = _declare(user32, "PostMessageW", W.BOOL, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
PostQuitMessage = _declare(user32, "PostQuitMessage", None, ctypes.c_int)
GetMessage = _declare(user32, "GetMessageW", W.BOOL, ctypes.POINTER(W.MSG), W.HWND, W.UINT, W.UINT)
TranslateMessage = _declare(user32, "TranslateMessage", W.BOOL, ctypes.POINTER(W.MSG))
DispatchMessage = _declare(user32, "DispatchMessageW", LRESULT, ctypes.POINTER(W.MSG))
RegisterWindowMessage = _declare(user32, "RegisterWindowMessageW", W.UINT, W.LPCWSTR)
CreatePopupMenu = _declare(user32, "CreatePopupMenu", W.HMENU)
AppendMenu = _declare(user32, "AppendMenuW", W.BOOL, W.HMENU, W.UINT, ctypes.c_size_t, W.LPCWSTR)
TrackPopupMenu = _declare(user32, "TrackPopupMenu", ctypes.c_int, W.HMENU, W.UINT, ctypes.c_int, ctypes.c_int,
                          ctypes.c_int, W.HWND, W.LPVOID)
DestroyMenu = _declare(user32, "DestroyMenu", W.BOOL, W.HMENU)
SetForegroundWindow = _declare(user32, "SetForegroundWindow", W.BOOL, W.HWND)
GetCursorPos = _declare(user32, "GetCursorPos", W.BOOL, ctypes.POINTER(W.POINT))
CreateIconIndirect = _declare(user32, "CreateIconIndirect", W.HICON, ctypes.POINTER(ICONINFO))
DestroyIcon = _declare(user32, "DestroyIcon", W.BOOL, W.HICON)
NotifyIcon = _declare(shell32, "Shell_NotifyIconW", W.BOOL, W.DWORD, ctypes.POINTER(NOTIFYICONDATAW))
CreateDIBSection = _declare(gdi32, "CreateDIBSection", W.HBITMAP, W.HDC, ctypes.POINTER(BITMAPINFOHEADER), W.UINT,
                            ctypes.POINTER(ctypes.c_void_p), W.HANDLE, W.DWORD)
CreateBitmap = _declare(gdi32, "CreateBitmap", W.HBITMAP, ctypes.c_int, ctypes.c_int, W.UINT, W.UINT, W.LPVOID)
DeleteObject = _declare(gdi32, "DeleteObject", W.BOOL, W.HGDIOBJ)
GetModuleHandle = _declare(kernel32, "GetModuleHandleW", W.HMODULE, W.LPCWSTR)


def make_icon(wide, high, argb):
    """A Windows icon from the same pixels the Linux tray is given (A, R, G, B for each)."""
    head = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), wide, -high, 1, 32, 0, 0, 0, 0, 0, 0)
    bits = ctypes.c_void_p()
    color = CreateDIBSection(None, ctypes.byref(head), 0, ctypes.byref(bits), None, 0)
    if not color:
        return None
    pixels = bytearray(len(argb))
    for i in range(0, len(argb), 4):
        pixels[i:i + 4] = argb[i:i + 4][::-1]           # to B, G, R, A
    ctypes.memmove(bits, bytes(pixels), len(pixels))
    stride = (wide + 15) // 16 * 2
    mask = CreateBitmap(wide, high, 1, 1, bytes(stride * high))
    info = ICONINFO(True, 0, 0, mask, color)
    icon = CreateIconIndirect(ctypes.byref(info))
    DeleteObject(color)
    DeleteObject(mask)
    return icon


class Icon:
    """One tray icon, with its own thread for Windows' messages.

    entries() gives [(number, label, enabled, checked)], picked(number) and clicked() are told what was
    chosen. All three are called on the icon's thread.
    """

    def __init__(self, pixels, tip, entries=None, picked=None, clicked=None):
        self.pixels, self.tip = pixels, tip
        self.entries, self.picked, self.clicked = entries, picked, clicked
        self.hwnd, self.icon, self.added = None, None, False
        self.ready = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        self.ready.wait(5)

    def _data(self, flags):
        data = NOTIFYICONDATAW()
        data.cbSize = ctypes.sizeof(data)
        data.hWnd, data.uID, data.uFlags = self.hwnd, 1, flags
        data.uCallbackMessage, data.hIcon = WM_ICON, self.icon
        data.szTip = self.tip[:127]
        return data

    def _show(self, what):
        data = self._data(NIF_MESSAGE | NIF_ICON | NIF_TIP)
        ok = bool(NotifyIcon(what, ctypes.byref(data)))
        self.added = ok if what == NIM_ADD else self.added
        return ok

    def _run(self):
        try:
            taskbar_back = RegisterWindowMessage("TaskbarCreated")    # Explorer restarted
            self.proc = WNDPROC(lambda *a: self._message(taskbar_back, *a))
            name = f"DeckpassTray{id(self)}"
            cls = WNDCLASSW(lpfnWndProc=self.proc, hInstance=GetModuleHandle(None), lpszClassName=name)
            RegisterClass(ctypes.byref(cls))
            self.hwnd = CreateWindow(0, name, "Deckpass", 0, 0, 0, 0, 0, None, None, cls.hInstance, None)
            self.icon = make_icon(*self.pixels)
            self._show(NIM_ADD)
        finally:
            self.ready.set()
        message = W.MSG()
        while GetMessage(ctypes.byref(message), None, 0, 0) > 0:
            TranslateMessage(ctypes.byref(message))
            DispatchMessage(ctypes.byref(message))

    def _message(self, taskbar_back, hwnd, what, wparam, lparam):
        try:
            if what == WM_ICON:
                event = lparam & 0xFFFF
                if event == WM_LBUTTONUP and self.clicked:
                    self.clicked()
                elif event in (WM_RBUTTONUP, WM_CONTEXTMENU) and self.entries:
                    self._menu()
                return 0
            if what == WM_REDRAW:
                old, self.icon = self.icon, make_icon(*self.pixels)
                self._show(NIM_MODIFY if self.added else NIM_ADD)
                if old:
                    DestroyIcon(old)
                return 0
            if what == taskbar_back:
                self._show(NIM_ADD)
                return 0
            if what == WM_CLOSE:
                self._show(NIM_DELETE)
                self.added = False
                DestroyWindow(hwnd)
                return 0
            if what == WM_DESTROY:
                PostQuitMessage(0)
                return 0
        except Exception as e:      # an icon must never stop the passing
            print(f"tray: {type(e).__name__}: {e}", flush=True)
        return DefWindowProc(hwnd, what, wparam, lparam)

    def _menu(self):
        menu = CreatePopupMenu()
        for number, label, enabled, checked in self.entries():
            flags = MF_STRING | (0 if enabled else MF_GRAYED) | (MF_CHECKED if checked else 0)
            AppendMenu(menu, flags, number, label)
        where = W.POINT()
        GetCursorPos(ctypes.byref(where))
        SetForegroundWindow(self.hwnd)          # or the menu would not close on a click elsewhere
        number = TrackPopupMenu(menu, TPM_RIGHTBUTTON | TPM_RETURNCMD | TPM_NONOTIFY, where.x, where.y, 0,
                                self.hwnd, None)
        PostMessage(self.hwnd, WM_NULL, 0, 0)
        DestroyMenu(menu)
        if number and self.picked:
            self.picked(number)

    def update(self, pixels, tip):
        self.pixels, self.tip = pixels, tip
        PostMessage(self.hwnd, WM_REDRAW, 0, 0)

    def balloon(self, title, text):
        """A system notification from this icon."""
        data = self._data(NIF_INFO)
        data.szInfoTitle, data.szInfo = title[:63], text[:255]
        return bool(NotifyIcon(NIM_MODIFY, ctypes.byref(data)))

    def close(self):
        if self.hwnd:
            PostMessage(self.hwnd, WM_CLOSE, 0, 0)
            self.thread.join(2)


def toast(title, text, pixels):
    """A notification when there is no icon to send it from: one is borrowed for a few seconds."""
    def show():
        try:
            icon = Icon(pixels, "Deckpass")
            icon.balloon(title, text)
            time.sleep(8)
            icon.close()
        except Exception as e:
            print(f"notification: {type(e).__name__}: {e}", flush=True)

    threading.Thread(target=show, daemon=True).start()
