"""The cafe's saved layout and the rules for changing it. No drawing here."""
import pads
import copy
import time

import clock
import json
import os
from pathlib import Path

import looks
from recipes import INGREDIENTS, NAMES, STAMPS

# kind: (title, price, half width, height, y lowest, y highest, category)
ITEMS = {
    "oak": ("OAK", 40, 46, 42, 80, 314, "tables"), "square": ("SQUARE", 40, 46, 42, 80, 314, "tables"),
    "bench": ("BENCH", 90, 46, 42, 80, 314, "tables"), "marble": ("MARBLE", 120, 46, 42, 80, 314, "tables"),
    "plant": ("BUSH", 15, 9, 30, 72, 326, "plants"), "palm": ("PALM", 35, 12, 40, 62, 316, "plants"),
    "flowers": ("FLOWERS", 25, 9, 30, 72, 326, "plants"),
    "cherry": ("CHERRY", 70, 46, 42, 80, 314, "tables"), "glass": ("GLASS", 140, 46, 42, 80, 314, "tables"),
    "cloth": ("LINEN", 90, 46, 42, 80, 314, "tables"), "picnic": ("PICNIC", 80, 46, 42, 80, 314, "tables"),
    "mushroom": ("SHROOM", 160, 46, 42, 80, 314, "tables"), "barrel": ("BARREL", 110, 46, 42, 80, 314, "tables"),
    "sakura": ("SAKURA", 180, 46, 42, 80, 314, "tables"), "gold": ("GOLDEN", 300, 46, 42, 80, 314, "tables"),
    "night": ("NEON", 220, 46, 42, 80, 314, "tables"),
    "cactus": ("CACTUS", 30, 9, 30, 72, 326, "plants"), "bonsai": ("BONSAI", 60, 10, 30, 72, 326, "plants"),
    "fern": ("FERN", 30, 10, 30, 72, 326, "plants"), "sunflower": ("SUNNY", 35, 9, 40, 62, 316, "plants"),
    "tulips": ("TULIPS", 30, 9, 30, 72, 326, "plants"), "bamboo": ("BAMBOO", 45, 9, 40, 62, 316, "plants"),
    "succulent": ("SUCCU.", 20, 9, 24, 78, 332, "plants"), "blossom": ("BLOOM", 120, 14, 42, 60, 314, "plants"),
    "roundrug": ("ROUND", 70, 40, 48, 76, 308, "decor"), "heartrug": ("HEART", 90, 40, 48, 76, 308, "decor"),
    "arcade": ("ARCADE", 200, 13, 40, 62, 316, "decor"), "aquarium": ("FISH", 180, 20, 34, 66, 322, "decor"),
    "fireplace": ("HEARTH", 240, 24, 36, 62, 320, "decor"), "clock": ("CLOCK", 130, 9, 42, 60, 314, "decor"),
    "catbed": ("KITTY", 100, 14, 24, 78, 332, "decor"), "globe": ("GLOBE", 90, 10, 32, 70, 324, "decor"),
    "records": ("VINYL", 120, 15, 30, 72, 326, "decor"), "easel": ("EASEL", 70, 12, 40, 62, 316, "decor"),
    "bear": ("PLUSH", 80, 11, 30, 72, 326, "decor"), "telescope": ("SCOPE", 150, 13, 36, 66, 320, "decor"),
    "jukebox": ("JUKEBOX", 150, 13, 40, 62, 316, "decor"), "shelf": ("BOOKS", 80, 24, 36, 62, 320, "decor"),
    "lamp": ("LAMP", 45, 8, 40, 62, 316, "decor"), "rug": ("RUG", 60, 40, 48, 76, 308, "decor"),
    # for the time of year, though nobody minds a snowman in July
    "snowman": ("SNOWMAN", 90, 11, 38, 62, 320, "season"), "pine": ("PINE", 160, 15, 44, 60, 314, "season"),
    "gifts": ("GIFTS", 60, 13, 24, 78, 332, "season"), "eggs": ("EGGS", 50, 11, 24, 78, 332, "season"),
    "birdhouse": ("BIRDIE", 70, 10, 42, 60, 314, "season"), "parasol": ("PARASOL", 90, 18, 42, 60, 314, "season"),
    "surfboard": ("SURF", 100, 8, 44, 60, 314, "season"), "gelato": ("GELATO", 180, 16, 36, 66, 320, "season"),
    "pumpkins": ("PUMPKIN", 60, 14, 26, 76, 330, "season"), "scarecrow": ("CROW", 120, 13, 44, 60, 314, "season"),
    "haybale": ("HAY", 50, 14, 24, 78, 332, "season"),
}
# looks bought once: {group: [(key, title, price)]}; the first is free
STYLES = {
    "chairs": [("rose", "ROSE", 0), ("teal", "TEAL", 60), ("gold", "GOLD", 90), ("plum", "PLUM", 60),
               ("navy", "NAVY", 60), ("sage", "SAGE", 60), ("cream", "CREAM", 80), ("coral", "CORAL", 80),
               ("coal", "COAL", 80), ("sky", "SKY", 80)],
    "floors": [("oak", "OAK", 0), ("walnut", "WALNUT", 150), ("checker", "CHECKER", 200), ("cherry", "CHERRY", 150),
               ("ebony", "EBONY", 180), ("pale", "BIRCH", 150), ("bluetile", "BLUE", 220), ("mono", "MONO", 220),
               ("pinktile", "PINK", 220), ("mint", "MINT", 220)],
    "walls": [("brick", "COCOA", 0), ("navy", "NIGHT", 150), ("sage", "SAGE", 150), ("plum", "PLUM", 150),
              ("teal", "TEAL", 150), ("blush", "BLUSH", 180), ("cream", "CREAM", 180), ("clay", "CLAY", 150),
              ("forest", "FOREST", 180), ("coal", "COAL", 200)],
    "curtains": [("red", "RED", 0), ("none", "NONE", 0), ("navy", "NAVY", 80), ("emerald", "EMERALD", 80),
                 ("plum", "PLUM", 80), ("gold", "GOLD", 120), ("cream", "CREAM", 80), ("pink", "PINK", 80)],
    "lights": [("amber", "AMBER", 0), ("blue", "BLUE", 80), ("pink", "PINK", 80), ("green", "GREEN", 80),
               ("violet", "VIOLET", 80), ("white", "WHITE", 80), ("red", "RED", 80), ("aqua", "AQUA", 80)],
}
# things for the counter: bought once, then put out or away
GEAR = [("register", "TILL", 80), ("tipjar", "TIPS", 30), ("cakestand", "CAKES", 90), ("vase", "VASE", 40),
        ("bell", "BELL", 25), ("luckycat", "KITTY", 150), ("teapot", "TEAPOT", 60), ("cookies", "COOKIES", 50),
        ("candles", "CANDLES", 45), ("blender", "BLENDER", 110)]
RUGS = ("rug", "roundrug", "heartrug")
POLISH = 40          # coins for a day's shine
CHEATS = ("free", "infinite", "sales", "turbo", "bigheads", "disco")     # the switches
CATEGORIES = ["tables", "chairs", "floors", "walls", "curtains", "lights", "plants", "decor", "counter", "season", "music"]
COUNTER = [("COUNTER", 200), ("COUNTER", 500)]   # the two upgrades
PAINTS = 10
GRID = 16
X_EDGE = 82, 558
UNDO_LIMIT = 50
SLOTS = 3


SHARED_PIECES = 60


def pack(data):
    """A layout as a few small numbers, for your card."""
    kinds = list(ITEMS)
    return {"p": [[kinds.index(p["kind"]), p["x"], p["y"], p["paint"]] for p in data["pieces"][:SHARED_PIECES]],
            "s": [[o[0] for o in options].index(data["styles"][group]) for group, options in STYLES.items()],
            "c": data["counter"], "g": [n for n, g in enumerate(GEAR) if g[0] in data["gear"]]}


def unpack(value):
    """{"pieces", "styles", "counter"} from a packed layout, or None. Only known things get through."""
    kinds = list(ITEMS)
    try:
        gear = value.get("g", []) if isinstance(value, dict) else []
        if not isinstance(value, dict) or len(value["p"]) > SHARED_PIECES or len(value["s"]) != len(STYLES) \
                or len(gear) > len(GEAR):
            return None
        numbers = [n for row in value["p"] for n in row] + list(value["s"]) + [value["c"]] + list(gear)
        if any(type(n) is not int or not 0 <= n <= 1000 for n in numbers):
            return None
        pieces = [clamp_piece({"kind": kinds[k], "x": x, "y": y, "paint": paint}) for k, x, y, paint in value["p"]]
        styles = {group: options[n][0] for (group, options), n in zip(STYLES.items(), value["s"])}
        return {"pieces": pieces, "styles": styles, "counter": min(len(COUNTER), value["c"]),
                "gear": [GEAR[n][0] for n in sorted(set(gear))]}
    except (KeyError, TypeError, ValueError, IndexError, AttributeError):
        return None


def made_up(rng):
    """A layout for a pretend visitor's cafe."""
    state = default_state()
    tables = rng.choice(["oak", "square", "bench", "marble"])
    state["pieces"] = [{"kind": tables, "x": x, "y": y, "paint": rng.randrange(PAINTS)}
                       for x, y in rng.sample(TABLE_SPOTS, rng.randint(5, 8))]
    green = rng.choice(["plant", "palm", "flowers", "lamp"])
    state["pieces"] += [{"kind": green, "x": x, "y": 78, "paint": 0} for x in (98, 196, 444, 542)]
    state["styles"] = {group: rng.choice(options)[0] for group, options in STYLES.items()}
    state["counter"] = rng.randrange(len(COUNTER) + 1)
    state["gear"] = [g[0] for g in GEAR if rng.random() < .3]
    return pack(state)


# four tables each side of the aisle
TABLE_SPOTS = [(x, y) for y in (146, 284) for x in (136, 230, 410, 504)]
PLANTS = [{"kind": "plant", "x": x, "y": 78, "paint": 0} for x in (98, 196, 444, 542)]
# the start before version 3: six a side
OLD_START = [{"kind": "oak", "x": x, "y": y, "paint": 0}
             for y in (128, 218, 308) for x in (142, 240, 400, 498)] + PLANTS


# what the activity page counts, and about whom
DEEDS = ("picked", "dropped", "punched", "left", "right", "ordered", "thanked")
WHO = ("doorman", "waitress", "barista", "staff", "guest")
# moments the activity page and the achievements count; all kept on this device
MOMENTS = ("porch_visits", "porch_seconds", "views", "chess_games", "chess_won", "chess_lost", "chess_drawn",
           "cups_thrown", "windows_punched", "windows_cup", "case_punched", "case_cup", "pats", "bounces", "cooked")


def default_state():
    pieces = [{"kind": "oak", "x": x, "y": y, "paint": 0} for x, y in TABLE_SPOTS]
    pieces += [dict(p) for p in PLANTS]
    return {"version": 3, "coins": 200, "pieces": pieces, "stored": {},
            "grid": True, "mirror": False, "track": 0, "music": 6, "rain": 3, "pad": "auto", "layout": "auto", "binds": {},
            "shuffle": False, "repeat": "all", "look": "hd", "styles": {g: o[0][0] for g, o in STYLES.items()},
            "owned": [], "counter": 0, "gear": [], "cheats": {}, "staff": "npc", "layouts": [None] * SLOTS,
            "pantry": [], "recipes": [], "stamps": [], "awards": [], "notify": False, "antics": {}, "deeds": {}, "nature": True, "falls": True, "clock": "auto", "seasonal": True, "effects_off": [], "track_games": True, "played": {}, "gift_day": "", "polish_day": "",
            "kitchen": {}, "dim": 0, "wallet": 0, "takings": 0, "payday": "", "books": {}}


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
    old = saved.get("version")
    if (type(old) is not int or old < 3) and data["pieces"] == OLD_START:
        # never rearranged: take the roomier start, and keep the other four tables in storage
        data["pieces"] = default_state()["pieces"]
        data["stored"]["oak"] = data["stored"].get("oak", 0) + 4 if type(data["stored"].get("oak", 0)) is int else 4
    data["coins"] = max(0, data["coins"])
    data["wallet"], data["takings"] = max(0, data["wallet"]), max(0, data["takings"])
    data["books"] = data["books"] if all(isinstance(data["books"].get(k), int) for k in ("takings", "wages", "salary")) else {}
    data["deeds"] = {k: n for k, n in data["deeds"].items() if k in MOMENTS and type(n) is int and n > 0}
    data["antics"] = {what: {who: n for who, n in counts.items() if who in WHO and type(n) is int and n > 0}
                      for what, counts in data["antics"].items() if what in DEEDS and isinstance(counts, dict)}
    data["seasonal"] = data["seasonal"] is not False
    data["track_games"] = data["track_games"] is not False
    # the calendar remembers one game a day, for a little over a year
    data["played"] = dict(sorted((d, g[:60]) for d, g in data["played"].items() if isinstance(g, str) and len(d) == 10)[-400:])
    data["effects_off"] = [e for e in ("daynight", "sun", "seasons", "holidays") if e in data["effects_off"]]
    if data["clock"] not in ("auto", "12", "24"):
        data["clock"] = "auto"
    if data["pad"] not in ("auto", "deck", "xbox", "playstation", "nintendo", "keyboard"):
        data["pad"] = "auto"
    if data["layout"] not in pads.LAYOUTS:
        data["layout"] = "auto"
    data["binds"] = pads.valid_binds(data["binds"])
    data["counter"] = max(0, min(len(COUNTER), data["counter"]))
    data["gear"] = [g[0] for g in GEAR if g[0] in data["gear"]]
    data["cheats"] = {c: True for c in CHEATS if data["cheats"].get(c) is True}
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
        """Place one piece from storage, or buy it. Returns its index or None.

        Always one, mirror or not: MIRROR is for moving matching pairs, not for making them.
        """
        have = self.data["stored"].get(kind, 0)
        cost = 0 if have else ITEMS[kind][1]
        if not self.affords(cost) or len(self.pieces) >= 200:
            return None
        x, y = self.free_spot(kind)
        self.remember()
        self.history[-1]["spent"] = self.pay(cost)
        if have > 1:
            self.data["stored"][kind] = have - 1
        else:
            self.data["stored"].pop(kind, None)
        self.pieces.append({"kind": kind, "x": x, "y": y, "paint": 0})
        return len(self.pieces) - 1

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
            if not self.affords(price):
                return False
            self.pay(price)
            self.data["owned"].append(tag)
            self.history.clear()        # undo must not hand the money back twice
        self.data["styles"][group] = key
        return True

    def upgrade(self):
        level = self.data["counter"]
        if level >= len(COUNTER) or not self.affords(COUNTER[level][1]):
            return False
        self.pay(COUNTER[level][1])
        self.data["counter"] = level + 1
        self.history.clear()
        return True

    @staticmethod
    def today():
        return time.strftime("%Y-%m-%d", clock.now())

    def gift_waiting(self):
        # only a later day counts, so turning the clock back hands out nothing. A day far ahead
        # was written while the clock was wrong, and must not stop the gifts for good.
        ahead = time.strftime("%Y-%m-%d", time.localtime(time.mktime(clock.now()) + 7 * 86400))
        return self.today() > self.data["gift_day"] or self.data["gift_day"] > ahead

    def take_gift(self):
        """A few coins once a day, for opening the cafe. Twice as many on a holiday."""
        if not self.gift_waiting():
            return 0
        coins = 60 if clock.holiday() else 30
        self.data["gift_day"] = self.today()
        self.data["coins"] += coins
        return coins

    def polished(self):
        return self.data["polish_day"] == self.today()

    def polish(self):
        """Upkeep, if you feel like it: the cafe sparkles and each sale earns a coin more, until midnight.
        Skipping it costs nothing and wears nothing out."""
        if self.polished() or not self.affords(POLISH):
            return False
        self.pay(POLISH)
        self.data["polish_day"] = self.today()
        self.history.clear()
        return True

    def sale_value(self):
        worth = 3 + self.data["counter"] + len(self.data["recipes"])     # each new dish adds a coin
        worth += self.polished()
        return worth * 10 if self.cheat("sales") else worth

    def gear(self, key):
        """Buy a thing for the counter the first time, then put it out or away."""
        price = next(p for k, _, p in GEAR if k == key)
        tag = f"gear:{key}"
        if tag not in self.data["owned"]:
            if not self.affords(price):
                return False
            self.pay(price)
            self.data["owned"].append(tag)
            self.history.clear()
            if key not in self.data["gear"]:
                self.data["gear"].append(key)
        elif key in self.data["gear"]:
            self.data["gear"].remove(key)
        else:
            self.data["gear"].append(key)
        return True

    # ---- money, and cheating with it ----------------------------------------
    def cheat(self, name):
        return bool(self.data["cheats"].get(name))

    def antic(self, what, key):
        """Count something done to or with someone, for the activity page. Kept on this device."""
        who = key if key in WHO else "staff" if key.startswith("staff") else "guest"
        counts = self.data["antics"].setdefault(what, {})
        counts[who] = counts.get(who, 0) + 1

    def count(self, moment, n=1):
        """Add to one of the MOMENTS and keep it."""
        self.data["deeds"][moment] = self.data["deeds"].get(moment, 0) + n
        self.save()

    def affords(self, cost):
        return self.cheat("free") or self.cheat("infinite") or cost <= self.data["coins"]

    def pay(self, cost):
        """Take the money, unless a cheat says otherwise. Returns what was really taken."""
        if self.cheat("free") or self.cheat("infinite"):
            return 0
        self.data["coins"] -= cost
        return cost

    def unlock_everything(self):
        tags = [f"{g}:{o[0]}" for g, options in STYLES.items() for o in options if o[2]]
        tags += [f"gear:{g[0]}" for g in GEAR]
        tags += [looks.tag(key, v) for key, _, count in looks.CHOICES for v in range(count) if looks.price(key, v)]
        self.data["owned"] += [t for t in tags if t not in self.data["owned"]]
        self.data["counter"] = len(COUNTER)
        self.history.clear()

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
