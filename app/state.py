"""The cafe's saved layout and the rules for changing it. No drawing here."""
import copy
import json
import os
from pathlib import Path

from recipes import INGREDIENTS, NAMES, STAMPS

# kind: (title, price, half width, height, y lowest, y highest, category)
ITEMS = {
    "oak": ("OAK", 40, 46, 42, 80, 314, "tables"), "square": ("SQUARE", 40, 46, 42, 80, 314, "tables"),
    "bench": ("BENCH", 90, 46, 42, 80, 314, "tables"), "marble": ("MARBLE", 120, 46, 42, 80, 314, "tables"),
    "plant": ("BUSH", 15, 9, 30, 72, 326, "plants"), "palm": ("PALM", 35, 12, 40, 62, 316, "plants"),
    "flowers": ("FLOWERS", 25, 9, 30, 72, 326, "plants"),
    "jukebox": ("JUKEBOX", 150, 13, 40, 62, 316, "decor"), "shelf": ("BOOKS", 80, 24, 36, 62, 320, "decor"),
    "lamp": ("LAMP", 45, 8, 40, 62, 316, "decor"), "rug": ("RUG", 60, 40, 48, 76, 308, "decor"),
}
# looks bought once: {group: [(key, title, price)]}; the first is free
STYLES = {
    "chairs": [("rose", "ROSE", 0), ("teal", "TEAL", 60), ("gold", "GOLD", 90)],
    "floors": [("oak", "OAK", 0), ("walnut", "WALNUT", 150), ("checker", "CHECKER", 200)],
    "walls": [("brick", "COCOA", 0), ("navy", "NIGHT", 150), ("sage", "SAGE", 150)],
    "lights": [("amber", "AMBER", 0), ("blue", "BLUE", 80), ("pink", "PINK", 80)],
}
CATEGORIES = ["tables", "chairs", "floors", "walls", "lights", "plants", "decor", "music"]
COUNTER = [("COUNTER", 200), ("COUNTER", 500)]   # the two upgrades
PAINTS = 4
GRID = 16
X_EDGE = 82, 558
UNDO_LIMIT = 50
SLOTS = 3


def default_state():
    pieces = [{"kind": "oak", "x": x, "y": y, "paint": 0}
              for y in (128, 218, 308) for x in (142, 240, 400, 498)]
    pieces += [{"kind": "plant", "x": x, "y": 78, "paint": 0} for x in (98, 196, 444, 542)]
    return {"version": 2, "coins": 200, "pieces": pieces, "stored": {},
            "grid": True, "mirror": False, "track": 0, "music": 6, "rain": 3, "pad": "auto",
            "shuffle": False, "repeat": "all", "look": "hd", "styles": {g: o[0][0] for g, o in STYLES.items()},
            "owned": [], "counter": 0, "staff": "npc", "layouts": [None] * SLOTS,
            "pantry": [], "recipes": [], "stamps": [], "awards": [], "notify": False}


def bounds(kind):
    _, _, half, _, top, bottom, _ = ITEMS[kind]
    return X_EDGE[0] + half, X_EDGE[1] - half, top, bottom


def valid_piece(p):
    return (isinstance(p, dict) and p.get("kind") in ITEMS
            and all(isinstance(p.get(k), int) for k in ("x", "y")))


def clamp_piece(p):
    x0, x1, y0, y1 = bounds(p["kind"])
    paint = p.get("paint", 0)
    return {"kind": p["kind"], "x": min(x1, max(x0, p["x"])), "y": min(y1, max(y0, p["y"])),
            "paint": paint % PAINTS if isinstance(paint, int) else 0}


def cleaned(saved):
    """Saved data laid over the defaults, dropping anything that is not the right shape."""
    data = default_state()
    for key, fallback in data.items():
        value = saved.get(key)
        if key not in ("version", "pieces", "styles", "layouts") and type(value) is type(fallback):
            data[key] = value
    if isinstance(saved.get("pieces"), list):
        data["pieces"] = [clamp_piece(p) for p in saved["pieces"][:200] if valid_piece(p)]
    for group, options in STYLES.items():
        chosen = (saved.get("styles") or {}).get(group) if isinstance(saved.get("styles"), dict) else None
        if chosen in [o[0] for o in options]:
            data["styles"][group] = chosen
    if isinstance(saved.get("layouts"), list):
        for n, layout in enumerate(saved["layouts"][:SLOTS]):
            if isinstance(layout, list):
                data["layouts"][n] = [clamp_piece(p) for p in layout[:200] if valid_piece(p)]
    data["coins"] = max(0, data["coins"])
    if data["pad"] not in ("auto", "deck", "xbox", "playstation", "nintendo", "keyboard"):
        data["pad"] = "auto"
    data["counter"] = max(0, min(len(COUNTER), data["counter"]))
    data["music"], data["rain"] = max(0, min(8, data["music"])), max(0, min(8, data["rain"]))
    data["stored"] = {k: v for k, v in data["stored"].items() if k in ITEMS and isinstance(v, int) and v > 0}
    data["owned"] = [o for o in data["owned"] if isinstance(o, str)]
    if data["staff"] not in ("npc", "guests"):
        data["staff"] = "npc"
    if data["look"] not in ("hd", "classic"):
        data["look"] = "hd"
    if data["repeat"] not in ("all", "one", "off"):
        data["repeat"] = "all"
    for key, known in (("pantry", INGREDIENTS), ("recipes", NAMES), ("stamps", [s[0] for s in STAMPS])):
        data[key] = [v for v in known if v in data[key]]
    data["awards"] = list(dict.fromkeys(a for a in data["awards"] if isinstance(a, str)))[:100]
    return data


class Cafe:
    def __init__(self, path):
        self.path = Path(path)
        self.history = []
        self.data = default_state()
        try:
            saved = json.loads(self.path.read_text())
            if not isinstance(saved, dict) or not isinstance(saved.get("pieces"), list):
                raise ValueError("not a cafe")
            self.data = cleaned(saved)
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
            try:    # keep the unreadable file for the owner rather than overwrite it
                self.path.replace(self.path.with_suffix(".broken"))
            except OSError:
                pass
            self.data = default_state()

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data))
            os.replace(tmp, self.path)
            return True
        except OSError:
            return False

    @property
    def pieces(self):
        return self.data["pieces"]

    def remember(self):
        keep = {k: copy.deepcopy(self.data[k]) for k in ("pieces", "stored")}
        keep["spent"] = 0
        self.history.append(keep)
        del self.history[:-UNDO_LIMIT]

    def forget_step(self):
        if self.history:
            self.history.pop()

    def undo(self):
        if not self.history:
            return False
        before = self.history.pop()
        self.data["pieces"], self.data["stored"] = before["pieces"], before["stored"]
        self.data["coins"] += before["spent"]       # give back a purchase, keep the sales
        return True

    def partner(self, i):
        """The piece mirroring piece i across the aisle, if there is one."""
        p = self.pieces[i]
        for j, q in enumerate(self.pieces):
            if j != i and q["kind"] == p["kind"] and q["y"] == p["y"] and q["x"] == 640 - p["x"]:
                return j
        return None

    def move(self, i, x, y, partner=None):
        """Move piece i, snapped if the grid is on and kept in the room."""
        p = self.pieces[i]
        x0, x1, y0, y1 = bounds(p["kind"])
        if self.data["grid"]:
            if x != p["x"]:
                x = 320 + round((x - 320) / GRID) * GRID
            if y != p["y"]:
                y = y0 + round((y - y0) / GRID) * GRID
        p["x"], p["y"] = int(min(x1, max(x0, x))), int(min(y1, max(y0, y)))
        if partner is not None:
            self.pieces[partner]["x"], self.pieces[partner]["y"] = 640 - p["x"], p["y"]

    def free_spot(self, kind):
        """Somewhere near the middle left that no piece of this size covers."""
        x0, x1, y0, y1 = bounds(kind)
        half, height = ITEMS[kind][2], ITEMS[kind][3]
        for y in range(y0, y1 + 1, GRID):
            for x in range(x0, min(x1, 320 - half) + 1, GRID):
                if not any(abs(x - q["x"]) < half + ITEMS[q["kind"]][2] and
                           abs(y - q["y"]) < min(height, ITEMS[q["kind"]][3])
                           for q in self.pieces):
                    return x, y
        return max(x0, 192), min(y1, 176)

    def add(self, kind):
        """Place a piece from storage, or buy one. Returns its index or None."""
        need = 2 if self.data["mirror"] else 1
        have = self.data["stored"].get(kind, 0)
        cost = max(0, need - have) * ITEMS[kind][1]
        if cost > self.data["coins"] or len(self.pieces) + need > 200:
            return None
        x, y = self.free_spot(kind)
        self.remember()
        self.history[-1]["spent"] = cost
        self.data["coins"] -= cost
        if have > need:
            self.data["stored"][kind] = have - need
        else:
            self.data["stored"].pop(kind, None)
        first = len(self.pieces)
        self.pieces.append({"kind": kind, "x": x, "y": y, "paint": 0})
        if need == 2:
            self.pieces.append({"kind": kind, "x": 640 - x, "y": y, "paint": 0})
        return first

    def put_away(self, i):
        self.remember()
        doomed = [i]
        if self.data["mirror"] and self.partner(i) is not None:
            doomed.append(self.partner(i))
        for j in sorted(doomed, reverse=True):
            kind = self.pieces.pop(j)["kind"]
            self.data["stored"][kind] = self.data["stored"].get(kind, 0) + 1

    def paint(self, i):
        self.remember()
        partner = self.partner(i) if self.data["mirror"] else None
        value = (self.pieces[i].get("paint", 0) + 1) % PAINTS
        for j in (i, partner):
            if j is not None:
                self.pieces[j]["paint"] = value

    def style(self, group, key):
        """Choose a look, buying it the first time. False if it costs too much."""
        price = next(p for k, _, p in STYLES[group] if k == key)
        tag = f"{group}:{key}"
        if price and tag not in self.data["owned"]:
            if price > self.data["coins"]:
                return False
            self.data["coins"] -= price
            self.data["owned"].append(tag)
            self.history.clear()        # undo must not hand the money back twice
        self.data["styles"][group] = key
        return True

    def upgrade(self):
        level = self.data["counter"]
        if level >= len(COUNTER) or COUNTER[level][1] > self.data["coins"]:
            return False
        self.data["coins"] -= COUNTER[level][1]
        self.data["counter"] = level + 1
        self.history.clear()
        return True

    def sale_value(self):
        return 3 + self.data["counter"] + len(self.data["recipes"])     # each new dish adds a coin

    def save_layout(self, slot):
        self.data["layouts"][slot] = copy.deepcopy(self.pieces)

    def load_layout(self, slot):
        """Use a saved layout with the furniture you own. Extra pieces go to storage."""
        layout = self.data["layouts"][slot]
        if layout is None:
            return False
        self.remember()
        owned = dict(self.data["stored"])
        for p in self.pieces:
            owned[p["kind"]] = owned.get(p["kind"], 0) + 1
        placed = []
        for p in layout:
            if owned.get(p["kind"], 0) > 0:
                owned[p["kind"]] -= 1
                placed.append(dict(p))
        self.data["pieces"] = placed
        self.data["stored"] = {k: v for k, v in owned.items() if v > 0}
        return True

    def seats(self):
        """Every chair as (piece index, side), in reading order."""
        order = sorted((p["y"], p["x"], i) for i, p in enumerate(self.pieces)
                       if ITEMS[p["kind"]][6] == "tables")
        return [(i, side) for _, _, i in order for side in (-1, 1)]
