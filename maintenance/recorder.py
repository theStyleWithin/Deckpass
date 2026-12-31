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
from pathlib import Path

import hardware
import radio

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
        self.keeps = {"hardware": True, "os": True}     # what you may leave out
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
        out = ["DECKPASS MAINTENANCE"]
        if self.keeps["hardware"]:
            out.append(f"GAME ACTIVE ON: {hardware.device().upper()}")
        if self.keeps["os"]:
            out.append(f"SYSTEM: {hardware.system()}, {versions()}")
        return "\n".join(out)

    def choose(self, what):
        """Keep this or leave it out. Leaving it out removes the log, so none of it stays behind."""
        self.keeps[what] = not self.keeps[what]
        if not self.keeps[what]:
            for file in self.folder.glob("debug-log*.txt.gz"):
                file.unlink(missing_ok=True)
        if self.on:
            self.write("tool", self.header())

    def start(self):
        if self.on:
            return
        self.folder.mkdir(parents=True, exist_ok=True)
        self.place.unlink(missing_ok=True)              # left behind if the tool was killed
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        sock.bind(str(self.place))
        sock.setblocking(False)
        self.sock, self.until = sock, time.monotonic() + LASTS
        self.write("tool", "RECORDING ON for 10 minutes\n" + self.header())
        self.watcher = radio.Watcher(self.folder)
        self.watcher.start()

    def stop(self):
        if not self.on:
            return
        self.watcher.done.set()
        self.watcher.join(2)
        self.listen()
        self.write("tool", "RECORDING OFF")
        self.sock.close()
        self.sock = None
        self.place.unlink(missing_ok=True)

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
        self.listen()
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
        except (OSError, EOFError, ValueError):
            old = []
        lines = (old + new)[-KEEP:]
        self.lines = len(lines)
        tmp = self.folder / f".debug-{os.getpid()}.tmp"
        tmp.write_bytes(gzip.compress(("\n".join(lines) + "\n").encode()))
        os.replace(tmp, self.path)
