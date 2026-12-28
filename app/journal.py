"""The game journal: moments worth remembering and places you are stuck, with a PNG screenshot.

HARD RULE: like the calendar, the journal is never shared over Bluetooth. No entry, game tag or
screenshot may go into the card or anything else passing sends.

Each player's own, on this device. A screenshot is copied in, smaller if it is huge; the file it
came from is never changed or removed.
"""
import datetime
import os
import re
import struct
from pathlib import Path

from store import read_json, write_json

MOST, LONGEST, NAMED = 500, 150, 48
MARKS = ("", "stuck", "moment")           # an ordinary note, somewhere to get past, something to remember
SHOT = re.compile(r"[0-9a-f]{16}\.png")
FIT = (1280, 800)                       # the most a kept screenshot measures
BIGGEST_FILE, BIGGEST_SIDE = 40_000_000, 8192


def clean(e):
    """One entry as kept, or None if it does not look like one."""
    if not isinstance(e, dict) or not isinstance(e.get("id"), str) or not isinstance(e.get("at"), str):
        return None
    words = lambda key, most: e[key][:most] if isinstance(e.get(key), str) else ""
    shot = words("shot", 20)
    return {"id": e["id"][:16], "at": e["at"][:16], "appid": words("appid", 20), "game": words("game", NAMED),
            "text": words("text", LONGEST), "mark": e["mark"] if e.get("mark") in MARKS else "",
            "shot": shot if SHOT.fullmatch(shot) else ""}


def load(folder):
    """Newest first."""
    saved = read_json(Path(folder) / "journal.json", [])
    good = [c for c in map(clean, saved if isinstance(saved, list) else []) if c]
    return sorted(good, key=lambda e: e["at"], reverse=True)


def new(appid="", game=""):
    return {"id": os.urandom(8).hex(), "at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "appid": appid, "game": game[:NAMED], "text": "", "mark": "", "shot": ""}


def worth_keeping(entry):
    return bool(entry["text"] or entry["shot"])


def save(folder, entry):
    """Add or change one entry. False if the journal is full."""
    entries = load(folder)
    rest = [e for e in entries if e["id"] != entry["id"]]
    if len(rest) >= MOST:
        return False
    Path(folder).mkdir(parents=True, exist_ok=True)
    write_json(Path(folder) / "journal.json", [clean(entry)] + rest)
    return True


def shot_path(folder, name):
    return Path(folder) / "journal" / name


def drop_shot(folder, name):
    if SHOT.fullmatch(name or ""):
        shot_path(folder, name).unlink(missing_ok=True)


def remove(folder, entry):
    write_json(Path(folder) / "journal.json", [e for e in load(folder) if e["id"] != entry["id"]])
    drop_shot(folder, entry["shot"])


def games_in(entries):
    """[(name, how many entries)] for the games that have notes, by name."""
    count = {}
    for e in entries:
        count[e["game"]] = count.get(e["game"], 0) + 1
    return sorted(count.items(), key=lambda g: g[0].lower())


# ---- screenshots ---------------------------------------------------------------
def png_size(path):
    """(wide, high) read from the file's first bytes, or None if it is not a PNG we would open."""
    try:
        if os.path.getsize(path) > BIGGEST_FILE:
            return None
        with open(path, "rb") as f:
            head = f.read(24)
    except OSError:
        return None
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return None
    wide, high = struct.unpack(">II", head[16:24])
    return (wide, high) if 0 < wide <= BIGGEST_SIDE and 0 < high <= BIGGEST_SIDE else None


def find_shots(home=None, limit=120):
    """The PNG pictures you might have taken, newest first."""
    home = Path(home or Path.home())
    tops = [home / "Pictures", home / "Screenshots", home / "Downloads"]
    tops += home.glob(".local/share/Steam/userdata/*/760/remote/*/screenshots")
    if os.name == "nt":         # Xbox Game Bar (Win+Alt+PrtScn) saves PNG to Videos\Captures; OneDrive moves folders
        tops += [home / "Videos/Captures", home / "OneDrive/Pictures"]
    found = {}
    for top in tops:
        for folder, names, files in os.walk(top):
            names[:] = [n for n in names if not n.startswith(".") and n != "thumbnails"]
            if len(Path(folder).relative_to(top).parts) >= 2:
                names[:] = []
            for name in files:
                if name.lower().endswith(".png") and not name.startswith("."):
                    path = Path(folder) / name
                    try:
                        found[path] = path.stat().st_mtime
                    except OSError:
                        pass
            if len(found) > 3000:           # a folder of thousands: enough to choose from
                break
    return sorted(found, key=found.get, reverse=True)[:limit]


def fitted(size, box):
    """size made to fit inside box, never larger than it was."""
    k = min(box[0] / size[0], box[1] / size[1], 1)
    return max(1, round(size[0] * k)), max(1, round(size[1] * k))


def keep_shot(folder, source):
    """Copy a PNG into the journal. Returns its new name; ValueError if it cannot be read."""
    import pygame
    if not png_size(source):
        raise ValueError("not a PNG this can open")
    try:
        image = pygame.image.load(str(source))
        small = pygame.Surface(image.get_size(), 0, 24)
        small.blit(image, (0, 0))
        size = fitted(small.get_size(), FIT)
        if size != small.get_size():
            small = pygame.transform.smoothscale(small, size)
        name = os.urandom(8).hex() + ".png"
        shot_path(folder, name).parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(small, str(shot_path(folder, name)))
    except (pygame.error, OSError, MemoryError) as e:
        raise ValueError(str(e)) from e
    return name
