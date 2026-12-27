"""The cafe's saved data and the rules for changing it. No drawing here."""
import copy
import json
import os
from pathlib import Path

ITEMS = {  # kind: (title, price, is_table)
    "oak": ("OAK", 40, True), "square": ("SQUARE", 40, True), "bench": ("BENCH", 90, True),
    "marble": ("MARBLE", 120, True), "plant": ("PLANT", 15, False),
}
GRID = 16
BOUNDS = {True: (128, 512, 80, 322), False: (90, 550, 72, 336)}  # x0, x1, y0, y1
UNDO_LIMIT = 50


def default_state():
    pieces = [{"kind": "oak", "x": x, "y": y}
              for y in (128, 222, 316) for x in (142, 240, 400, 498)]
    pieces += [{"kind": "plant", "x": x, "y": 78} for x in (98, 196, 444, 542)]
    return {"version": 1, "coins": 50, "pieces": pieces, "stored": {},
            "grid": True, "mirror": False, "track": 0, "music": 6, "rain": 3, "pad": "auto",
            "shuffle": False, "repeat": "all"}


class Cafe:
    def __init__(self, path):
        self.path = Path(path)
        self.history = []
        self.data = default_state()
        try:
            saved = json.loads(self.path.read_text())
            if saved.get("version") == 1:
                self.data.update(saved)
                self.data["pieces"] = [p for p in self.data["pieces"] if p["kind"] in ITEMS]
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            # keep the unreadable file for the owner rather than overwrite it
            try:
                self.path.replace(self.path.with_suffix(".broken"))
            except OSError:
                pass
            self.data = default_state()

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data))
        os.replace(tmp, self.path)

    @property
    def pieces(self):
        return self.data["pieces"]

    def remember(self):
        keep = {k: copy.deepcopy(self.data[k]) for k in ("pieces", "stored")}
        keep["coins"] = self.data["coins"]
        self.history.append(keep)
        del self.history[:-UNDO_LIMIT]

    def undo(self):
        if not self.history:
            return False
        before = self.history.pop()
        spent = before["coins"] - self.data["coins"]
        self.data["pieces"], self.data["stored"] = before["pieces"], before["stored"]
        if spent > 0:   # refund a purchase, never take back sales
            self.data["coins"] += spent
        return True

    def partner(self, i):
        """The piece mirroring piece i across the aisle, if there is one."""
        p = self.pieces[i]
        for j, q in enumerate(self.pieces):
            if j != i and q["kind"] == p["kind"] and q["y"] == p["y"] and q["x"] == 640 - p["x"]:
                return j
        return None

    def place(self, i, x, y):
        """Move piece i to (x, y), snapped if the grid is on, kept in the room."""
        p = self.pieces[i]
        x0, x1, y0, y1 = BOUNDS[ITEMS[p["kind"]][2]]
        if self.data["grid"]:
            x = 320 + round((x - 320) / GRID) * GRID if x != p["x"] else x
            y = y0 + round((y - y0) / GRID) * GRID if y != p["y"] else y
        p["x"], p["y"] = int(min(x1, max(x0, x))), int(min(y1, max(y0, y)))

    def move(self, i, x, y, partner=None):
        self.place(i, x, y)
        if partner is not None:
            self.pieces[partner]["x"] = 640 - self.pieces[i]["x"]
            self.pieces[partner]["y"] = self.pieces[i]["y"]

    def add(self, kind, x=192, y=176):
        """Place a piece from storage, or buy one. Returns its index or None."""
        need = 2 if self.data["mirror"] else 1
        have = self.data["stored"].get(kind, 0)
        cost = max(0, need - have) * ITEMS[kind][1]
        if cost > self.data["coins"]:
            return None
        self.remember()
        self.data["coins"] -= cost
        self.data["stored"][kind] = max(0, have - need)
        self.pieces.append({"kind": kind, "x": x, "y": y})
        first = len(self.pieces) - 1
        if need == 2:
            self.pieces.append({"kind": kind, "x": 640 - x, "y": y})
        return first

    def put_away(self, i):
        self.remember()
        doomed = [i]
        if self.data["mirror"] and self.partner(i) is not None:
            doomed.append(self.partner(i))
        for j in sorted(doomed, reverse=True):
            kind = self.pieces.pop(j)["kind"]
            self.data["stored"][kind] = self.data["stored"].get(kind, 0) + 1

    def seats(self):
        """Every chair as (piece index, side), in reading order."""
        order = sorted((p["y"], p["x"], i) for i, p in enumerate(self.pieces)
                       if ITEMS[p["kind"]][2])
        return [(i, side) for _, _, i in order for side in (-1, 1)]
