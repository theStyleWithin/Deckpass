"""DEBUG MODE: a small compressed record of what passing does, for bug reports.

Off unless you switch it on. It stays on this device, in the data folder, as debug-log-DEVICE.txt.gz; delete it
whenever you like. No names, games, plans or journal go in it, and Bluetooth addresses are blanked. You can also leave out what
kind of device this is, and which system it runs. It runs no other program and reads no system log.
The cafe and the passing helper both write here.
"""
import gzip
import os
import platform
import re
import time
import traceback
from pathlib import Path

import hardware
from store import data_dir
from version import version

KEEP = 3000                     # lines: it never grows past this
LASTS = 600                     # seconds: it switches itself off after ten minutes
ADDRESS = re.compile(r"(?:dev_)?(?:[0-9A-Fa-f]{2}[:_-]){5}[0-9A-Fa-f]{2}")


CHOICES = ("hardware", "os")     # what you may leave out of the record


def records(what):
    return not (data_dir() / f"debug-no-{what}").exists()


def path():
    if not records("hardware"):
        return data_dir() / "debug-log.txt.gz"
    return data_dir() / f"debug-log-{hardware.device().lower().replace(' ', '-')}.txt.gz"


def choose(what, wanted):
    """Record this or leave it out. Leaving it out starts the log over, so none of it stays behind."""
    note = data_dir() / f"debug-no-{what}"
    if wanted:
        note.unlink(missing_ok=True)
    else:
        data_dir().mkdir(parents=True, exist_ok=True)
        note.touch()
    old = list(data_dir().glob("debug-log*.txt.gz"))
    if not wanted:
        for file in old:
            file.unlink(missing_ok=True)
    elif what == "hardware":            # the file goes back to being named after the device
        for file in old:
            os.replace(file, path())
    log("game", header())


def on():
    """Switched on, and less than ten minutes ago."""
    try:
        return abs(time.time() - (data_dir() / "debug-on").stat().st_mtime) < LASTS
    except OSError:
        return False


def versions():
    """Which release of the system, kernel and Bluetooth software: what bugs depend on, and no more."""
    if os.name == "nt":
        return f"release {platform.version()}"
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


def header():
    built = time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(__file__)))
    out = [f"DECKPASS {version()}, build of {built}"]
    if records("hardware"):
        out.append(f"GAME ACTIVE ON: {hardware.device().upper()}")
    if records("os"):
        out.append(f"SYSTEM: {hardware.system()}, {versions()}")
    return "\n".join(out)


def clean(text):
    home = str(Path.home())
    text = ADDRESS.sub("[address]", str(text)).replace(str(data_dir()), "[data]")
    if len(home) > 1:
        text = text.replace(home, "~")
    return re.sub(r"profiles([/\\])[^/\\'\" ]+", r"profiles\1[one]", text)


def switch(wanted):
    note = data_dir() / "debug-on"
    if wanted:
        data_dir().mkdir(parents=True, exist_ok=True)
        note.touch()
        log("game", "DEBUG MODE ON for 10 minutes\n" + header())
    else:
        log("game", "DEBUG MODE OFF")
        note.unlink(missing_ok=True)


def log(source, message):
    """Add to the record, if it is on. It must never be the thing that breaks."""
    try:
        if not on():
            return
        stamp = time.strftime("%m-%d %H:%M:%S")
        new = [f"{stamp} {source:6} {line}" for line in clean(message).splitlines()]
        with open(data_dir() / "debug.lock", "a") as lock:
            if os.name != "nt":             # two programs write here: one at a time
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                lines = gzip.decompress(path().read_bytes()).decode("utf-8", "replace").splitlines()
            except (OSError, EOFError, ValueError):
                lines = []
            tmp = path().with_name(f".debug-{os.getpid()}.tmp")
            tmp.write_bytes(gzip.compress(("\n".join((lines + new)[-KEEP:]) + "\n").encode()))
            os.replace(tmp, path())
    except Exception:
        pass


def crash(source):
    log(source, "CRASH\n" + traceback.format_exc())
