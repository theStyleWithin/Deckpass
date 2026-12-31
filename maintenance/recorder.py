"""What Deckpass Maintenance writes down: a small compressed record of what passing does, for bug reports.

It listens to the game while you play and keeps it in the game's data folder as debug-log-DEVICE.txt.gz; delete it
whenever you like. No names, games, plans or journal go in it, and Bluetooth addresses are blanked. You can leave out
what kind of device this is, and which system it runs. It runs no other program, reads no system log and sends nothing.
"""
import gzip
import os
import platform
import re
import socket
import time
import zlib
from pathlib import Path

import hardware
import radio
from store import lock_file
from version import version

KEEP = 3000                     # lines: it never grows past this
LASTS = 600                     # seconds: it stops by itself after ten minutes
ADDRESS = re.compile(r"(?:dev_)?(?:[0-9A-Fa-f]{2}[:_-]){5}[0-9A-Fa-f]{2}")


def versions():
    """Which release of the system, kernel and Bluetooth software: what bugs depend on, and no more."""
    out = []
    try:
        for line in Path("/etc/os-release").read_text(errors="replace").splitlines():
            key, _, value = line.partition("=")
            if key in ("VERSION_ID", "BUILD_ID"):
                out.append(f"{key.split('_')[0].lower()} {value.strip(chr(34))[:30]}")
    except OSError:
        pass
    out.append(f"kernel {platform.release()}")
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "")
    if desktop:
        out.append("Game Mode" if "gamescope" in desktop.lower() else "desktop mode")
    return ", ".join(out)


class Recorder:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.sock, self.until, self.lines = None, 0.0, 0
        self.lock = None                                # held while recording: one copy at a time
        # what you may leave out; a NO is remembered as a small file beside the log, as DEBUG mode did
        self.keeps = {what: not (self.folder / f"debug-no-{what}").exists() for what in ("hardware", "os")}
        self.latest = []                                # the last few lines, for the window
        self.watcher = None                             # looks at Bluetooth and the helper for itself

    @property
    def place(self):
        return self.folder / "watch.sock"

    @property
    def path(self):
        if not self.keeps["hardware"]:
            return self.folder / "debug-log.txt.gz"
        return self.folder / f"debug-log-{hardware.device().lower().replace(' ', '-')}.txt.gz"

    @property
    def on(self):
        return self.sock is not None

    def left(self):
        return max(0, int(self.until - time.monotonic()))

    def header(self):
        out = [f"DECKPASS MAINTENANCE {version()}"]
        if self.keeps["hardware"]:
            out.append(f"GAME ACTIVE ON: {hardware.device().upper()}")
        if self.keeps["os"]:
            out.append(f"SYSTEM: {hardware.system()}, {versions()}")
        return "\n".join(out)

    def saved(self):
        """Is there a log that leaving something out would delete?"""
        return any(self.folder.glob("debug-log*.txt.gz"))

    def choose(self, what):
        """Keep this or leave it out. Leaving it out removes the log, so none of it stays behind."""
        self.keeps[what] = not self.keeps[what]
        note = self.folder / f"debug-no-{what}"
        try:
            if self.keeps[what]:
                note.unlink(missing_ok=True)
            else:
                self.folder.mkdir(parents=True, exist_ok=True)
                note.touch()
        except OSError:
            pass                                        # the choice still holds until the tool closes
        if not self.keeps[what]:
            try:
                for file in self.folder.glob("debug-log*.txt.gz"):
                    file.unlink(missing_ok=True)
            except OSError as e:
                self.latest = ["COULD NOT REMOVE THE OLD LOG:", e.strerror or str(e)]
                return
        if self.on:
            try:
                self.write("tool", self.header())
            except OSError as e:
                self.fail(e)

    def start(self):
        if self.on:
            return
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            self.lock = open(self.folder / "maintenance.lock", "a")     # let go by itself if the tool is killed
            try:
                lock_file(self.lock)
            except BlockingIOError:                     # its socket must not be taken from under it
                self.close()
                self.latest = ["CANNOT START RECORDING:", "ANOTHER DECKPASS MAINTENANCE IS RECORDING"]
                return
            self.place.unlink(missing_ok=True)          # left behind if the tool was killed
            self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
            self.sock.bind(str(self.place))             # fails if the path is too long for a socket
            self.sock.setblocking(False)
            self.until = time.monotonic() + LASTS
            self.write("tool", "RECORDING ON for 10 minutes\n" + self.header())
        except OSError as e:                            # a full or read-only folder, among others
            self.fail(e, "CANNOT START RECORDING:")
            return
        self.watcher = radio.Watcher(self.folder)
        self.watcher.start()

    def close(self):
        """Let go of the watcher, the socket and the lock. It never fails, whatever state they are in."""
        if self.watcher:
            self.watcher.done.set()
            self.watcher.join(2)
            self.watcher = None
        if self.sock:
            self.sock.close()
            self.sock = None
            try:
                self.place.unlink(missing_ok=True)      # only ever our own
            except OSError:
                pass
        if self.lock:
            self.lock.close()
            self.lock = None

    def fail(self, error, said="RECORDING STOPPED, THE LOG CANNOT BE SAVED:"):
        self.close()
        self.latest = [said, error.strerror or str(error)]     # shown in the window

    def stop(self):
        if not self.on:
            return
        self.watcher.done.set()
        self.watcher.join(2)                            # so its last lines are in
        try:
            self.listen()
            self.write("tool", "RECORDING OFF")
        except OSError as e:
            self.fail(e)
        self.close()

    def listen(self):
        """Take in what the tool has seen, and whatever the game has said since last time."""
        for line in self.watcher.take():
            self.write("tool", line)
        for _ in range(200):
            try:
                said = self.sock.recv(65536).decode("utf-8", "replace")
            except OSError:
                return
            source, _, message = said.partition("\t")
            self.write(source[:6], message)

    def tick(self):
        if not self.on:
            return
        try:
            self.listen()
        except OSError as e:
            self.fail(e)
            return
        if not self.left():
            self.stop()

    def clean(self, text):
        home = str(Path.home())
        text = ADDRESS.sub("[address]", str(text)).replace(str(self.folder), "[data]")
        if len(home) > 1:
            text = text.replace(home, "~")
        return re.sub(r"profiles([/\\])[^/\\'\" ]+", r"profiles\1[one]", text)

    def write(self, source, message):
        stamp = time.strftime("%m-%d %H:%M:%S")
        new = [f"{stamp} {source:6} {line}" for line in self.clean(message).splitlines()]
        if not new:
            return
        self.latest = (self.latest + new)[-8:]
        try:
            old = gzip.decompress(self.path.read_bytes()).decode("utf-8", "replace").splitlines()
        except (OSError, EOFError, ValueError, zlib.error):      # a damaged log is started over
            old = []
        lines = (old + new)[-KEEP:]
        self.lines = len(lines)
        tmp = self.folder / f".debug-{os.getpid()}.tmp"
        try:
            tmp.write_bytes(gzip.compress(("\n".join(lines) + "\n").encode()))
            os.replace(tmp, self.path)
        except OSError:
            try:
                tmp.unlink(missing_ok=True)             # leave no half-written file behind
            except OSError:
                pass
            raise
