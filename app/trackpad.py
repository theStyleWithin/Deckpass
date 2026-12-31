"""The Steam Deck's right trackpad as a mouse.

The library that reads the Deck's buttons switches both trackpads off for as long as the game has
them, so the pointer they normally drive goes dead. This reads the right pad's own reports from the
system (a second listener: it takes nothing away from the first) and moves a pointer of our own.
Press the pad, or tap it, to click; hold it pressed to drag.

Only for the Deck's real controller. When Steam hands the game a stand-in pad, Steam's own
controller layout already says what the trackpads do.
"""
import glob
import os
import struct
import time

DECK = "000028DE:00001205"      # Valve, the Deck's controller
STATE = 9                       # the report that says where everything is
TOUCH, CLICK = 0x10, 0x04       # right pad, in byte 10
PUSH = 3500                     # pressure that counts as a press, the click itself being switched off
LET_GO = 2500
SCALE = 1280 / 42000            # the whole pad's width crosses the whole screen
TAP = .22                       # seconds: a touch shorter than this, that hardly moved, is a click
TAP_SLOP = 1500
LOOK_AGAIN = 2.0                # seconds between looks for a pad that has gone, or come back as new


class Pad:
    def __init__(self, paths=None):
        self.paths = self.find if paths is None else lambda: paths
        self.files, self.opened, self.looked = [], {}, None
        self.open()
        self.at = None              # where the finger was
        self.down = False           # pressed hard enough to be holding the button
        self.touched, self.travel = 0.0, 0.0

    @staticmethod
    def find(root="/sys/class/hidraw"):
        out = []
        for node in sorted(glob.glob(f"{root}/hidraw*")):
            try:
                with open(f"{node}/device/uevent") as f:
                    if DECK in f.read().upper():
                        out.append("/dev/" + os.path.basename(node))
            except OSError:
                pass
        return out

    @staticmethod
    def node(found):
        """Which device this is: one made again under an old name is a new one."""
        return found.st_dev, found.st_ino, found.st_rdev

    def open(self):
        """Open every pad we have not got already; the ones we have are left as they are."""
        self.seen = self.present()
        have = [path for path, _ in self.opened.values()]
        for path in self.seen:
            if path in have:
                continue
            try:
                fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
            except OSError:
                continue
            self.files.append(fd)
            self.opened[fd] = path, self.node(os.fstat(fd))

    def close(self):
        for fd in self.files:
            os.close(fd)
        self.files, self.opened = [], {}

    def present(self):
        now = {}
        for path in self.paths():
            try:
                now[path] = self.node(os.stat(path))
            except OSError:
                pass
        return now

    def stale(self):
        """Has a pad gone, come, or been made again (as after sleep) since we last looked?"""
        return self.present() != self.seen

    def lost(self, out):
        """The pad went away: whatever it was holding is let go."""
        if self.down:
            out.append(("up",))
        self.at, self.down = None, False

    def poll(self, now=None):
        """What has happened since last time: ("move", dx, dy), ("down",) and ("up",), in order."""
        out = []
        clock = time.monotonic() if now is None else now
        if self.looked is None:
            self.looked = clock
        elif clock - self.looked >= LOOK_AGAIN:
            self.looked = clock
            if self.stale():
                self.lost(out)
                self.close()
            self.open()                 # and try again any that would not open, or dropped out
        for fd in list(self.files):
            for _ in range(64):     # catch up, but never stall the game on it
                try:
                    report = os.read(fd, 64)
                except BlockingIOError:
                    break
                except OSError:     # unplugged, or taken away
                    self.files.remove(fd)
                    del self.opened[fd]
                    os.close(fd)
                    self.lost(out)
                    break
                if not report:
                    break
                self.read(report, out, time.monotonic() if now is None else now)
        return out

    def read(self, report, out, now):
        if len(report) < 60 or report[0] != 1 or report[2] != STATE:
            return
        bits = report[10]
        if not bits & TOUCH:
            if self.down:
                out.append(("up",))
            elif self.at is not None and now - self.touched < TAP and self.travel < TAP_SLOP:
                out += [("down",), ("up",)]
            self.at, self.down = None, False
            return
        x, y = struct.unpack_from("<hh", report, 20)
        pressure = struct.unpack_from("<H", report, 58)[0]
        if self.at is None:
            self.touched, self.travel = now, 0.0
        else:
            dx, dy = x - self.at[0], self.at[1] - y         # the pad counts upward
            self.travel += abs(dx) + abs(dy)
            if dx or dy:
                out.append(("move", dx * SCALE, dy * SCALE))
        self.at = x, y
        pressed = bool(bits & CLICK) or pressure > (LET_GO if self.down else PUSH)
        if pressed != self.down:
            self.down = pressed
            self.travel = TAP_SLOP          # it was a press, so lifting off is not a tap as well
            out.append(("down",) if pressed else ("up",))
