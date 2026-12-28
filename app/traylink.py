"""How the cafe and the tray icon talk. They are two programs, so they leave each other notes.

The cafe says whether its window is put away; the tray says it is really there; the tray (or a
second launch) asks the cafe to hide, show itself or close. Nothing here leaves the device.
"""
import json
import os
import time
from pathlib import Path

from store import read_json, replace

ASKS = ("tray", "window", "show", "sound", "close")


def _write(folder, name, value):
    path = Path(folder) / name
    try:        # whole or not at all, but never forced to disk: these are only worth a few seconds
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{name}.{os.getpid()}")
        tmp.write_text(json.dumps(value))
        replace(tmp, path)
    except OSError:
        pass                        # a full disk: the buttons do nothing, and nothing else breaks


def _fresh(folder, name, within):
    """What was last written there, if that was a moment ago."""
    saved = read_json(Path(folder) / name, {})
    at = saved.get("at") if isinstance(saved, dict) else None
    return saved if isinstance(at, (int, float)) and -5 <= time.time() - at < within else None


def ask(folder, what):
    _write(folder, "window.cmd", {"ask": what, "at": time.time()})


def asked(folder):
    """The latest request, taken once. Old ones, left from before, are ignored."""
    path = Path(folder) / "window.cmd"
    if not path.exists():
        return None
    saved = _fresh(folder, "window.cmd", 30)
    path.unlink(missing_ok=True)
    return saved["ask"] if saved and saved.get("ask") in ASKS else None


def cafe_says(folder, hidden, quiet):
    _write(folder, "window.json", {"at": time.time(), "hidden": hidden, "quiet": quiet})


def cafe_gone(folder):
    for name in ("window.json", "window.cmd"):
        (Path(folder) / name).unlink(missing_ok=True)


def cafe(folder):
    """{"hidden", "quiet"} while the cafe is open, else None."""
    return _fresh(folder, "window.json", 6)


def tray_says(folder):
    _write(folder, "tray.json", {"at": time.time()})


def tray_there(folder):
    return _fresh(folder, "tray.json", 15) is not None
