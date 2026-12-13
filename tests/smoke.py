"""Run with Python 3.11+ and an absolute path to a fresh portable Notepad++.

The supplied directory must contain the plugin and is disposable. All messages
go to windows owned by the test subprocess. No simulated global input is used.
"""

import ctypes as c
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from ctypes import wintypes as w
from pathlib import Path

user32 = c.WinDLL("user32", use_last_error=True)
callback = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
WM_CHAR, WM_COMMAND, WM_CLOSE = 0x102, 0x111, 0x10
FILE_NEW, FILE_CLOSE = 41001, 41003
SCI_GETLENGTH, SCI_GETCHARAT, SCI_GETCURRENTPOS = 2006, 2007, 2008
SCI_GETLINECOUNT, SCI_GETMODIFY, SCI_UNDO = 2154, 2159, 2176


def api(name, result, *args):
    func = getattr(user32, name)
    func.restype, func.argtypes = result, args
    return func


enum = api("EnumWindows", w.BOOL, callback, w.LPARAM)
children = api("EnumChildWindows", w.BOOL, w.HWND, callback, w.LPARAM)
owner = api("GetWindowThreadProcessId", w.DWORD, w.HWND, c.POINTER(w.DWORD))
get_class = api("GetClassNameW", c.c_int, w.HWND, w.LPWSTR, c.c_int)
get_title = api("GetWindowTextW", c.c_int, w.HWND, w.LPWSTR, c.c_int)
style = api("GetWindowLongW", w.LONG, w.HWND, c.c_int)
control = api("GetDlgItem", w.HWND, w.HWND, c.c_int)
send = api("SendMessageTimeoutW", c.c_ssize_t, w.HWND, w.UINT, w.WPARAM,
           w.LPARAM, w.UINT, w.UINT, c.POINTER(c.c_size_t))
post = api("PostMessageW", w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
idle = api("WaitForInputIdle", w.DWORD, w.HANDLE, w.DWORD)
get_menu = api("GetMenu", w.HMENU, w.HWND)
submenu = api("GetSubMenu", w.HMENU, w.HMENU, c.c_int)
menu_size = api("GetMenuItemCount", c.c_int, w.HMENU)
menu_id = api("GetMenuItemID", w.UINT, w.HMENU, c.c_int)
label = api("GetMenuStringW", c.c_int, w.HMENU, w.UINT, w.LPWSTR, c.c_int, w.UINT)


def pid(hwnd):
    value = w.DWORD()
    owner(hwnd, c.byref(value))
    return value.value


def text(hwnd, read=get_title):
    buf = c.create_unicode_buffer(256)
    read(hwnd, buf, len(buf))
    return buf.value


def plugin_menu(menu):
    """Find Settings by its sibling so other plugins' commands are ignored."""
    commands = {}
    buf = c.create_unicode_buffer(256)
    for pos in range(menu_size(menu)):
        if sub := submenu(menu, pos):
            if found := plugin_menu(sub):
                return found
        elif label(menu, pos, buf, len(buf), 0x400):  # MF_BYPOSITION
            name = buf.value.replace("&", "").split("\t")[0]
            commands[name] = menu_id(menu, pos)
    if "Enable for new tabs" in commands and "Settings..." in commands:
        return commands


class Editor:
    def __init__(self, proc):
        self.proc = proc
        self.main = None

    def windows(self, parent=None):
        handles = []

        @callback
        def visit(hwnd, unused):
            if pid(hwnd) == self.proc.pid:
                handles.append(hwnd)
            return True

        if parent:
            children(parent, visit, 0)
        else:
            enum(visit, 0)
        return handles

    def wait(self, condition, description):
        deadline = time.monotonic() + 15
        while self.proc.poll() is None and time.monotonic() < deadline:
            if result := condition():
                return result
            time.sleep(0.05)
        titles = [text(h) for h in self.windows()]
        raise RuntimeError(f"Missing {description}, exit={self.proc.poll()}, windows={titles}")

    def ready(self):
        self.main = next((h for h in self.windows() if text(h, get_class) == "Notepad++"), None)
        if not self.main or not (menu := get_menu(self.main)):
            return False
        # Check WS_VISIBLE on the control itself, even if its parent is hidden.
        editors = [h for h in self.windows(self.main)
                   if text(h, get_class) == "Scintilla" and style(h, -16) & 0x10000000]
        if len(editors) == 1:
            self.sci = editors[0]
            self.commands = plugin_menu(menu)
            return self.commands

    def msg(self, hwnd, code, a=0, b=0):
        if self.proc.poll() is not None or pid(hwnd) != self.proc.pid:
            raise RuntimeError("Lost the test window")
        result = c.c_size_t()
        if not send(hwnd, code, a, b, 2, 5000, c.byref(result)):  # SMTO_ABORTIFHUNG
            raise RuntimeError(f"Message {code} failed, Win32 error {c.get_last_error()}")
        return result.value

    def expect(self, name, data, dirty=False, caret=0):
        size = self.msg(self.sci, SCI_GETLENGTH)
        lines = self.msg(self.sci, SCI_GETLINECOUNT)
        changed = self.msg(self.sci, SCI_GETMODIFY)
        pos = self.msg(self.sci, SCI_GETCURRENTPOS)
        print(f"{name}: {lines} lines, {size} bytes, modified={changed}, caret={pos}", flush=True)
        assert (size, lines, changed, pos) == (len(data), data.count(b"\n") + 1, dirty, caret)
        assert bytes(self.msg(self.sci, SCI_GETCHARAT, i) for i in range(size)) == data

    def new(self):
        current_buffer = 2024 + 60  # NPPM_GETCURRENTBUFFERID
        before = self.msg(self.main, current_buffer)
        self.msg(self.main, WM_COMMAND, FILE_NEW)
        assert self.msg(self.main, current_buffer) != before

    def configure(self, lines):
        def dialog():
            return next((h for h in self.windows() if text(h) == "Blank Lines Settings"
                         and control(h, 1001) and control(h, 1)), None)

        # Post asynchronously because the menu command runs a modal dialog.
        if pid(self.main) != self.proc.pid or not post(self.main, WM_COMMAND, self.commands["Settings..."], 0):
            raise RuntimeError("Could not open Settings")
        hwnd = self.wait(dialog, "settings dialog")
        edit = control(hwnd, 1001)
        self.msg(edit, 0xB1, 0, -1)  # EM_SETSEL
        for digit in str(lines):
            self.msg(edit, WM_CHAR, ord(digit))
        self.msg(hwnd, WM_COMMAND, 1, control(hwnd, 1))  # IDOK
        self.wait(lambda: not dialog(), "settings dialog dismissal")


@contextmanager
def launch(root, *paths):
    info = subprocess.STARTUPINFO()
    info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow = subprocess.SW_HIDE
    proc = subprocess.Popen([root / "notepad++.exe", "-multiInst", "-nosession", *paths],
                            cwd=root, startupinfo=info)
    app = Editor(proc)
    try:
        idle(int(proc._handle), 5000)
        app.wait(app.ready, "editor and Blank Lines menu")
        yield app
        if proc.poll() is None and pid(app.main) == proc.pid:
            post(app.main, WM_CLOSE, 0, 0)
        if code := proc.wait(timeout=10):
            raise RuntimeError(f"Notepad++ exited with {code}")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)


def run(root):
    if not root.is_absolute():
        raise ValueError("An absolute portable directory is required")
    for path in ("notepad++.exe", "doLocalConf.xml", "plugins/NppBlankLines/NppBlankLines.dll"):
        if not (root / path).is_file():
            raise FileNotFoundError(root / path)
    if (root / "plugins/Config/NppBlankLines.ini").exists():
        raise ValueError("Use a fresh portable directory without existing plugin settings")
    (root / "disableNppAutoUpdate.xml").touch(exist_ok=True)

    blank, custom = b"\r\n" * 29, b"\r\n" * 46
    with launch(root) as app:
        app.expect("Startup", blank)
        app.new()
        app.expect("File New", blank)
        app.msg(app.sci, WM_CHAR, ord("x"))
        app.expect("Typing", b"x" + blank, dirty=True, caret=1)
        app.msg(app.sci, SCI_UNDO)
        app.expect("Undo typing", blank)
        app.configure(47)
        app.expect("Existing tab unchanged", blank)
        app.new()
        app.expect("Custom line count", custom)
    with launch(root) as app:
        app.expect("Setting persisted", custom)
        app.configure(30)
        toggle = app.commands["Enable for new tabs"]
        app.msg(app.main, WM_COMMAND, toggle)
        app.new()
        app.expect("Disabled", b"")
        app.msg(app.main, WM_COMMAND, toggle)
        app.new()
        app.expect("Re-enabled", blank)
        app.msg(app.main, WM_COMMAND, FILE_CLOSE)
        app.expect("Disabled tab stays empty", b"")
    with tempfile.TemporaryDirectory(dir=root) as temp:
        for data in (b"", b"existing\r\ntext"):
            path = Path(temp) / "input.txt"
            path.write_bytes(data)
            with launch(root, path) as app:
                app.expect("File on disk", data)
                app.new()
                app.expect("New beside file", blank)
                app.msg(app.main, WM_COMMAND, FILE_CLOSE)
                app.expect("Return to file", data)
            assert path.read_bytes() == data
    print("Blank Lines smoke test passed")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Usage: python -B tests/smoke.py <absolute portable directory>")
    run(Path(sys.argv[1]))
