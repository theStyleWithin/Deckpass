"""The guest book: everyone you have really passed."""
import hashlib
import time
from pathlib import Path

import card
import recipes
from store import read_kept, write_json

LIMIT = 500


def sound(key, g):
    """Is this saved entry complete enough to use?"""
    kinds = {"id": str, "name": str, "status": str, "last": str, "fav": list, "most": list,
             "count": int, "last_day": str, "last_seen": (int, float), "revealed": bool, "approved": bool}
    return isinstance(g, dict) and all(isinstance(g.get(k), t) for k, t in kinds.items()) and g["id"] == key \
        and len(key) == 16 and all(c in "0123456789abcdef" for c in key)


def mended(g):
    """The rest of an entry, put right: a damaged or hand-edited book must not stop the game."""
    for key in ("fav", "most"):
        g[key] = [v for v in g[key][:3] if isinstance(v, str) and v]
    for key in ("device", "os", "bring", "picture_mark"):
        if key in g and not isinstance(g[key], str):
            g[key] = ""
    if g.get("bring", "") not in ("", *recipes.INGREDIENTS):     # from another version, or damaged
        g["bring"] = ""
    if "record" in g:
        g["record"] = card.totals(g["record"])
    return g


class Guests:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.path = self.folder / "guests.json"
        saved = read_kept(self.path, {})
        self.all = {k: mended(v) for k, v in saved.items() if sound(k, v)} if isinstance(saved, dict) else {}

    def save(self):
        write_json(self.path, self.all)

    def picture_path(self, guest_id):
        return self.folder / "pictures" / f"{guest_id}.jpg"

    def collect(self, blocked):
        """Take new cards from the inbox.

        Returns ([(guest, is_new_encounter)], how many blocked people were turned away).
        """
        met, turned = [], 0
        for path in (self.folder / "inbox").glob("*.turned"):
            turned += path.name.split(".")[0] in blocked
            path.unlink(missing_ok=True)
        for path in sorted((self.folder / "inbox").glob("*.card")):
            try:
                seen = path.stat().st_mtime         # when you passed, not when you looked
                if path.stat().st_size > card.MAX_CARD:
                    raise ValueError("too large")
                data = card.parse(path.read_bytes())
            except (OSError, ValueError):
                data = None
            path.unlink(missing_ok=True)
            if not data or data["id"] in blocked:
                turned += bool(data)
                continue
            met.append(self.meet(data, seen))
        if met:
            self.save()
        return met, turned

    def meet(self, data, now=None):
        now = now or time.time()
        day = time.strftime("%Y-%m-%d", time.localtime(now))
        gid = data["id"]
        old = self.all.get(gid)
        counted = not old or old["last_day"] != day
        guest = old or {"id": gid, "count": 0, "revealed": False, "approved": False,
                        "seat": None, "staff": False, "first": now}
        mark = hashlib.sha256(data["picture"]).hexdigest()[:16]
        if old and (old.get("name") != data["name"] or old.get("picture_mark") != mark):
            guest["revealed"] = guest["approved"] = False       # changed: look again
        guest.update({k: data[k] for k in ("name", "status", "last", "fav", "most")})
        guest["device"], guest["os"] = data.get("device", ""), data.get("os", "")
        guest["bring"] = data.get("bring", "")
        guest["look"] = data.get("look")
        guest["cafe"] = data.get("cafe")
        guest["record"] = data.get("record")
        guest["pots"] = data.get("pots")
        guest["has_picture"], guest["picture_mark"] = bool(data["picture"]), mark
        path = self.picture_path(gid)
        if data["picture"]:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data["picture"])
        else:
            path.unlink(missing_ok=True)
        if counted:
            guest["count"] += 1
            guest["waiting"], guest["since"] = True, now      # to be greeted at the gate
        guest["last_day"], guest["last_seen"] = day, now
        self.all[gid] = guest
        while len(self.all) > LIMIT:
            oldest = min((g for g in self.all.values() if g["id"] != gid),
                         key=lambda g: (g["count"], g["last_seen"]))
            self.forget(oldest["id"])
        return guest, counted

    def forget(self, gid):
        self.all.pop(gid, None)
        self.picture_path(gid).unlink(missing_ok=True)

    def at_gate(self):
        """Who is waiting to be greeted, longest first."""
        return sorted((g for g in self.all.values() if g.get("waiting") is True),
                      key=lambda g: g.get("since") if isinstance(g.get("since"), (int, float)) else 0)

    def ordered(self):
        return sorted(self.all.values(), key=lambda g: -g["last_seen"])


def seating(guests, seats):
    """{seat number: guest}. Regulars come first and keep their favorite seat."""
    chosen = sorted(guests, key=lambda g: (-g["count"], -g["last_seen"]))[:seats]
    taken = {}
    for g in chosen:
        want = g.get("seat")
        if isinstance(want, int) and 0 <= want < seats and want not in taken:
            taken[want] = g
    free = (n for n in range(seats) if n not in taken)
    placed = {id(g) for g in taken.values()}
    for g in chosen:
        if id(g) not in placed:
            n = next(free)
            taken[n] = g
            if g.get("seat") is None:
                g["seat"] = n
    return taken


def ordinal(n):
    words = {2: "SECOND", 3: "THIRD", 4: "FOURTH", 5: "FIFTH"}
    if n in words:
        return words[n]
    suffix = "TH" if 10 <= n % 100 <= 20 else {1: "ST", 2: "ND", 3: "RD"}.get(n % 10, "TH")
    return f"{n}{suffix}"
