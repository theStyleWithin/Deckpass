"""Pots and the weekly auction. Rules only, no drawing. Gentle on purpose: a pot cannot be ruined."""
import datetime
import hashlib
import re
import secrets

RINGS = 12                  # ring 0 is the bottom
LOW, HIGH = .15, 1.0        # how narrow and how wide a ring may get
BANDS = 4                   # the base coat: stripes, bottom up, each a colour number
ROWS, COLS = 24, 16         # the painted squares on the front, row 0 at the foot
CELLS = ROWS * COLS
SHORT, TALLEST = .2, 1.0    # how squat and how tall
LIPS = ("PLAIN", "ROLLED", "FLARED", "WAVY", "SPOUT")
FEET = ("FLAT", "RING", "STAND", "PAWS")
HANDLES = ("NONE", "ONE", "TWO")
STYLES = (("lip", LIPS), ("foot", FEET), ("handles", HANDLES))
FORM = ("shape", "height", "lip", "foot", "handles", "bands", "paint")      # what UNDO puts back
# ready-made shapes to start from: widths from the foot up, height, lip, foot, handles
PRESETS = {
    "BOWL": ((.4, .55, .68, .77, .84, .89, .93, .96, .97, .98, .99, 1.0), .42, 1, 1, 0),
    "VASE": ((.46, .62, .76, .82, .8, .7, .54, .4, .31, .3, .36, .46), 1.0, 2, 0, 0),
    "JUG": ((.56, .7, .79, .81, .77, .69, .58, .5, .47, .49, .54, .59), .85, 4, 0, 1),
    "MUG": ((.55, .59, .6, .6, .6, .6, .6, .6, .6, .6, .6, .61), .55, 0, 0, 1),
    "PLATE": ((.55, .68, .78, .85, .9, .93, .95, .97, .98, .99, 1.0, 1.0), .2, 1, 0, 0),
    "LUMP": ((.5,) * 12, .75, 0, 0, 0),
}
MOST = 60                   # pots kept, shelf and crate together
COLOURS = [("BARE CLAY", (184, 112, 76)), ("CREAM", (240, 226, 196)), ("WHITE", (250, 248, 240)),
           ("ROSE", (214, 110, 128)), ("RED", (178, 58, 54)), ("SUNNY", (232, 184, 62)),
           ("SAGE", (138, 164, 110)), ("TEAL", (54, 142, 140)), ("SKY", (120, 170, 214)),
           ("NAVY", (52, 68, 128)), ("PLUM", (126, 78, 134)),
           # added later: keep the order, saved pots hold the numbers
           ("BLACK", (48, 40, 46)), ("SLATE", (110, 112, 124)), ("SILVER", (182, 184, 190)),
           ("COCOA", (112, 72, 52)), ("SAND", (206, 172, 122)), ("PEACH", (244, 172, 134)),
           ("ORANGE", (230, 124, 44)), ("BUTTER", (250, 228, 132)), ("LIME", (166, 200, 70)),
           ("FOREST", (46, 108, 68)), ("MINT", (164, 220, 190)), ("LILAC", (184, 160, 214)),
           ("BERRY", (158, 52, 108))]
MARKS = "abcdefghijklmnopqrstuvwx"      # a painted square is its colour's letter, "." is the base coat
BRUSHES = ("small", "big", "ring", "stripe", "dots", "erase")
DAYS = ("MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY")    # as date.weekday()
PLAIN = .5                  # a fresh lump's width
FRESH = .35                 # how uneven a fresh lump is: 0 is machine round, 1 is very homemade
# what comes out of the cupboard as pots are made: (pots fired, what to call it, what it opens)
LADDER = (
    (1, "THE STRIPE BRUSH", (("brush", "stripe"),)),
    (2, "BLACK, SLATE AND SILVER", (("colour", 11), ("colour", 12), ("colour", 13))),
    (3, "THE WAVY RIM", (("lip", 3),)),
    (4, "COCOA, SAND AND PEACH", (("colour", 14), ("colour", 15), ("colour", 16))),
    (5, "THE DOTS BRUSH", (("brush", "dots"),)),
    (6, "PAW FEET", (("foot", 3),)),
    (7, "ORANGE, BUTTER AND LIME", (("colour", 17), ("colour", 18), ("colour", 19))),
    (8, "THE POURING SPOUT", (("lip", 4),)),
    (10, "THE TALL STAND", (("foot", 2),)),
    (12, "TWO HANDLES", (("handles", 2),)),
    (15, "FOREST, MINT AND LILAC", (("colour", 20), ("colour", 21), ("colour", 22))),
    (20, "BERRY", (("colour", 23),)),
)
SPREAD = ((0, 1.0), (1, .6), (2, .25))      # how much of a push each near ring feels


def default():
    return {"draft": None, "two_hands": False, "pots": [], "day": 5, "day_set": "", "last_auction": "", "fans": {},
            "album": [], "last_sold": [], "carrying": ""}     # album: photos of sold pots; carrying: the pot in your hands


def needed(made, kind, key):
    """How many more pots until this is yours to use; 0 if it already is."""
    for at, _, things in LADDER:
        if (kind, key) in things:
            return max(0, at - made)
    return 0


def unlocked_at(made):
    """What the pot that made the count `made` opened, or ""."""
    return next((name for at, name, _ in LADDER if at == made), "")


def new_pot():
    return {"id": secrets.token_hex(6), "shape": [PLAIN] * RINGS, "height": .75, "lip": 0, "foot": 0,
            "handles": 0, "bands": [0] * BANDS, "paint": "", "where": "shelf",
            "wobble": FRESH, "seed": secrets.randbelow(1000)}


def _width(value):
    if type(value) not in (int, float) or value != value:      # not a number, or NaN
        return PLAIN
    return float(min(HIGH, max(LOW, value)))


def _height(value):
    if type(value) not in (int, float) or value != value:      # pots from before had one height
        return TALLEST
    return float(min(TALLEST, max(SHORT, value)))


STICKERS_MOST = 8
NAME_MOST = 16
NAME_LETTERS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 '.,!?-")


def good_day(value):
    try:
        return datetime.date.fromisoformat(value).isoformat() == value
    except (TypeError, ValueError):
        return False


def clean_name(value):
    """A pot's name as it may be kept: capitals the pixel font has, and not too long. "" for none."""
    if not isinstance(value, str):
        return ""
    return "".join(c for c in value.upper() if c in NAME_LETTERS)[:NAME_MOST].strip()


def set_name(data, pot_id, name):
    pot = _find(data, pot_id)
    if pot is None:
        return False
    if clean_name(name):
        pot["name"] = clean_name(name)
    else:
        pot.pop("name", None)
    return True


def add_sticker(data, pot_id, key, up, across):
    pot = _find(data, pot_id)
    if pot is None or len(pot.get("stickers", ())) >= STICKERS_MOST:
        return False
    pot["stickers"] = [*pot.get("stickers", ()), [key, min(1.0, max(0.0, up)), min(1.0, max(-1.0, across))]]
    return True


def peel_sticker(data, pot_id):
    """Take off the one stuck on last."""
    pot = _find(data, pot_id)
    if pot is None or not pot.get("stickers"):
        return False
    pot["stickers"] = pot["stickers"][:-1]
    if not pot["stickers"]:
        del pot["stickers"]
    return True


def toggle_star(data, pot_id):
    """Mark or unmark a favourite, wherever its picture is kept."""
    found = [p for key in ("pots", "album", "last_sold") for p in data[key] if p["id"] == pot_id]
    on = not (found and found[0].get("star"))
    for pot in found:
        if on:
            pot["star"] = True
        else:
            pot.pop("star", None)
    return bool(found) and on


def _pot(saved, used):
    """A good copy of one saved pot, or None if there is no shape to save."""
    if not isinstance(saved, dict) or not isinstance(saved.get("shape"), list) or not saved["shape"]:
        return None
    shape = [_width(v) for v in saved["shape"][:RINGS]]
    shape += [shape[-1]] * (RINGS - len(shape))
    bands = saved.get("bands") if isinstance(saved.get("bands"), list) else []
    bands = [b if type(b) is int and 0 <= b < len(COLOURS) else 0 for b in bands[:BANDS]]
    bands += [0] * (BANDS - len(bands))
    key = saved.get("id")
    if not isinstance(key, str) or not 0 < len(key) <= 32 or not key.isascii() or key in used:
        key = secrets.token_hex(6)
    used.add(key)
    paint = saved.get("paint")
    if not (isinstance(paint, str) and len(paint) == CELLS and set(paint) <= set("." + MARKS)):
        paint = ""
    pot = {"id": key, "shape": shape, "height": _height(saved.get("height")), "bands": bands, "paint": paint,
           "where": "crate" if saved.get("where") == "crate" else "shelf"}
    if clean_name(saved.get("name")):
        pot["name"] = clean_name(saved.get("name"))
    if saved.get("star") is True:
        pot["star"] = True
    stuck = saved.get("stickers")         # passport stickers stuck on: [which, how far up, how far across]
    if isinstance(stuck, list):
        good = [[s[0], float(s[1]), float(s[2])] for s in stuck
                if isinstance(s, list) and len(s) == 3 and isinstance(s[0], str) and 0 < len(s[0]) <= 32
                and all(type(n) in (int, float) for n in s[1:]) and 0 <= s[1] <= 1 and -1 <= s[2] <= 1]
        if good:
            pot["stickers"] = good[-STICKERS_MOST:]
    wobble, seed = saved.get("wobble"), saved.get("seed")
    pot["wobble"] = float(min(1.0, max(0.0, wobble))) if type(wobble) in (int, float) and wobble == wobble else 0.0
    pot["seed"] = seed if type(seed) is int and 0 <= seed < 1000 else 0
    wall = saved.get("wall")              # which shelf indoors: [room, shelf, place]
    if (pot["where"] == "shelf" and isinstance(wall, list) and len(wall) == 3 and wall[0] in ("cafe", "kitchen")
            and all(type(n) is int and 0 <= n < 12 for n in wall[1:])):
        pot["wall"] = list(wall)
    down = saved.get("floor")             # set down on a floor indoors: [room, x, z]
    if (pot["where"] == "shelf" and "wall" not in pot and isinstance(down, list) and len(down) == 3
            and down[0] in ("cafe", "kitchen") and all(type(n) in (int, float) and -1000 < n < 1000 for n in down[1:])):
        pot["floor"] = [down[0], float(down[1]), float(down[2])]
    spot = saved.get("x"), saved.get("z")
    if saved.get("where") in OUT and all(type(n) in (int, float) and -1000 < n < 1000 for n in spot):
        pot.update(where=saved["where"], x=float(spot[0]), z=float(spot[1]))
    for style, names in STYLES:
        n = saved.get(style)
        pot[style] = n if type(n) is int and 0 <= n < len(names) else 0
    return pot


ALBUM_MOST = 200


def _photo(saved):
    """A good copy of one remembered sale: the pot as it looked, what it fetched, who took it and when."""
    pot = _pot(saved, set())
    if not pot:
        return None
    price_, winner, day = saved.get("price"), saved.get("winner"), saved.get("day")
    pot["price"] = price_ if type(price_) is int and 0 <= price_ < 10 ** 6 else 0
    pot["winner"] = winner[:16] if isinstance(winner, str) else ""
    stars = saved.get("stars")
    pot["stars"] = stars if type(stars) is int and 1 <= stars <= 5 else 0
    pot["day"] = day if isinstance(day, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day) else ""
    return pot


def in_album(data, pot_id):
    return any(p["id"] == pot_id for p in data["album"])


def keep_photo(data, pot_id):
    """Save a pot from the last auction into the album. True if it went in."""
    shot = next((p for p in data["last_sold"] if p["id"] == pot_id), None)
    if shot is None or in_album(data, pot_id):
        return False
    data["album"].append(dict(shot))
    del data["album"][:-ALBUM_MOST]
    return True


def cleaned(saved):
    data = default()
    if not isinstance(saved, dict):
        return data
    used = set()
    if isinstance(saved.get("pots"), list):
        for item in saved["pots"]:
            pot = _pot(item, used)
            if pot:
                data["pots"].append(pot)
            if len(data["pots"]) >= MOST:
                break
    data["draft"] = _pot(saved.get("draft"), used)
    data["two_hands"] = saved.get("two_hands") is True      # shaping: one hand on the clay unless asked
    day, last = saved.get("day"), saved.get("last_auction")
    if type(day) is int and 0 <= day < len(DAYS):
        data["day"] = day
    if isinstance(last, str) and re.fullmatch(r"[0-9]{4}-W[0-9]{2}", last):
        data["last_auction"] = last
    picked = saved.get("day_set")
    if isinstance(picked, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", picked):
        data["day_set"] = picked
    for key in ("album", "last_sold"):
        if isinstance(saved.get(key), list):
            data[key] = [p for p in (_photo(item) for item in saved[key][-ALBUM_MOST:]) if p]
    held = saved.get("carrying")        # only ever one of your own pots that is not waiting to be sold
    if any(p["id"] == held and p["where"] != "crate" for p in data["pots"]):
        data["carrying"] = held
    fans = saved.get("fans")
    if isinstance(fans, dict):
        for who, kept in list(fans.items())[:20]:
            if not (isinstance(who, str) and len(who) <= 16 and isinstance(kept, dict)):
                continue
            n, pot, day = kept.get("n"), kept.get("pot"), kept.get("day")
            if type(n) is int and 0 < n < 10 ** 6 and isinstance(pot, str) and len(pot) <= 30 and isinstance(day, str) \
                    and good_day(day):
                data["fans"][who] = {"n": n, "pot": pot, "day": day}
                stars, total = kept.get("stars"), kept.get("total")
                if type(stars) is int and 1 <= stars <= 5 and type(total) is int and 0 < total < 10 ** 7:
                    data["fans"][who].update(stars=stars, total=total)
    return data


def push(pot, ring, amount):
    """Widen (+) or narrow (-) at a ring. The rings beside it follow a little, so it stays smooth."""
    if amount != amount:
        return
    amount = min(1.0, max(-1.0, amount))
    ring = min(RINGS - 1, max(0, int(ring)))
    _rough(pot, abs(amount) * .6)      # one long push leaves it homemade, not wrecked
    for away, share in SPREAD:
        for i in {ring - away, ring + away}:
            if 0 <= i < RINGS:
                pot["shape"][i] = round(min(HIGH, max(LOW, pot["shape"][i] + amount * share)), 4)


def _rough(pot, amount):
    """Every push leaves the clay a little less even. SMOOTH settles it."""
    pot["wobble"] = round(min(1.0, pot.get("wobble", 0.0) + amount), 4)


def stretch(pot, amount):
    """Taller (+) or shorter (-)."""
    _rough(pot, abs(amount) * .5)
    pot["height"] = round(_height(pot["height"] + amount), 4)


def smooth(pot):
    """Ease every ring toward its neighbours, keeping the foot and the mouth."""
    s = pot["shape"]
    pot["wobble"] = round(pot.get("wobble", 0.0) * .45, 3)
    pot["shape"] = [s[0]] + [round((s[i - 1] + 2 * s[i] + s[i + 1]) / 4, 4) for i in range(1, RINGS - 1)] + [s[-1]]


def preset(pot, name, made=10 ** 6):
    """A ready shape. A rim still in the cupboard at `made` pots comes flared instead."""
    shape, pot["height"], pot["lip"], pot["foot"], pot["handles"] = PRESETS[name]
    if needed(made, "lip", pot["lip"]):
        pot["lip"] = LIPS.index("FLARED")
    pot["shape"], pot["wobble"] = list(shape), FRESH


def snapshot(pot):
    return {k: list(pot[k]) if isinstance(pot[k], list) else pot[k] for k in FORM + ("wobble",)}


def cells(pot):
    """The painted squares as a list, row by row from the foot."""
    return list(pot.get("paint") or "." * CELLS)


def footprint(brush, row, col):
    """The (row, column) squares a brush covers there."""
    if brush == "ring":
        low = min(row, ROWS - 2)
        return [(r, c) for r in (low, low + 1) for c in range(COLS)]
    if brush == "stripe":
        left = min(col, COLS - 2)
        return [(r, c) for r in range(ROWS) for c in (left, left + 1)]
    reach = {"small": 0, "big": 1, "erase": 1, "dots": 3}[brush]
    out = [(r, c) for r in range(row - reach, row + reach + 1) for c in range(col - reach, col + reach + 1)
           if 0 <= r < ROWS and 0 <= c < COLS]
    if brush == "dots":                 # evenly spaced spots, every other line shifted along
        out = [(r, c) for r, c in out if r % 4 in (1, 2) and (c - r // 4 * 2) % 4 in (1, 2)]
    return out


def dab(pot, brush, row, col, colour):
    """One touch of the brush. The eraser goes back to bare clay."""
    colour = 0 if brush == "erase" else colour
    paint = cells(pot)
    for r, c in footprint(brush, min(ROWS - 1, max(0, row)), min(COLS - 1, max(0, col))):
        base = pot["bands"][r * BANDS // ROWS]
        paint[r * COLS + c] = "." if colour == base else MARKS[colour]
    pot["paint"] = "" if paint.count(".") == CELLS else "".join(paint)


def fill(pot, colour):
    """The whole pot one colour."""
    pot["bands"], pot["paint"] = [colour] * BANDS, ""


def used(pot):
    """The colour numbers on a pot, most of it first."""
    count = {}
    for i, mark in enumerate(cells(pot)):
        colour = pot["bands"][i // COLS * BANDS // ROWS] if mark == "." else MARKS.index(mark)
        count[colour] = count.get(colour, 0) + 1
    return sorted(count, key=lambda c: (-count[c], c))


def shards(pot):
    """The colours it breaks into."""
    return [COLOURS[c][1] for c in used(pot)]


def finish(data):
    """Fire the draft onto the shelf. None, and the draft stays, if there is none or no room."""
    pot = data["draft"]
    if pot is None or len(data["pots"]) >= MOST:
        return None
    pot["where"] = "shelf"
    data["pots"].append(pot)
    data["draft"] = None
    return pot


def _find(data, pot_id):
    return next((p for p in data["pots"] if p["id"] == pot_id), None)


OUT = ("rail", "floor")             # set out on the patio as decoration


def pick_up(data, pot_id):
    """In your hands until it is stood somewhere, crated, sold or broken."""
    data["carrying"] = pot_id


def carried(data):
    """The pot you were last holding, or None."""
    pot = _find(data, data.get("carrying"))
    return pot if pot and pot["where"] != "crate" else None


def _let_go(data, pot_id):
    if data.get("carrying") == pot_id:
        data["carrying"] = ""


def place(data, pot_id, where, x, z):
    """Set a kept pot on the patio rail or on the deck."""
    pot = next((p for p in data["pots"] if p["id"] == pot_id), None)
    if pot is None or where not in OUT:
        return False
    _let_go(data, pot_id)
    pot.update(where=where, x=float(x), z=float(z))
    pot.pop("wall", None)
    pot.pop("floor", None)
    return True


def set_where(data, pot_id, where):
    pot = _find(data, pot_id)
    if pot is None or where not in ("shelf", "crate"):
        return False
    _let_go(data, pot_id)
    pot["where"] = where
    pot.pop("wall", None)
    pot.pop("floor", None)
    return True


def stand_on_wall(data, pot_id, room, shelf, place):
    """Put a kept pot on a display shelf indoors."""
    pot = _find(data, pot_id)
    if pot is None:
        return False
    _let_go(data, pot_id)
    pot.update(where="shelf", wall=[room, shelf, place])
    pot.pop("floor", None)
    return True


def stand_on_floor(data, pot_id, room, x, z):
    """Set a kept pot down on a floor indoors."""
    pot = _find(data, pot_id)
    if pot is None:
        return False
    _let_go(data, pot_id)
    pot.update(where="shelf", floor=[room, float(x), float(z)])
    pot.pop("wall", None)
    return True


def take_down(data, pot_id):
    pot = _find(data, pot_id)
    if pot is not None:
        pot.pop("wall", None)
        pot.pop("floor", None)


def remove(data, pot_id):
    """Smashed: gone for good."""
    pot = _find(data, pot_id)
    if pot is not None:
        _let_go(data, pot_id)
        data["pots"].remove(pot)
    return pot


def _week(date):
    year, week, _ = date.isocalendar()
    return f"{year:04d}-W{week:02d}"


def took_home(data, who, name, date, stars=None):
    """Someone won a pot of yours: how many they have now, what the newest is, and when."""
    n = data["fans"].get(who, {}).get("n", 0)
    before = data["fans"].get(who, {})
    data["fans"][who] = {"n": n + 1, "pot": name, "day": date.isoformat()}
    if stars:           # their ratings add up: the higher they run, the more they bring your pots up
        total = before.get("total", 4 * n) + stars
        data["fans"][who].update(stars=stars, total=total)


def set_day(data, step, date):
    """Pick another weekday. It never makes today an auction day: the first one is at least a day off."""
    data["day"] = (data["day"] + step) % len(DAYS)
    data["day_set"] = date.isoformat()


def is_auction_day(data, date):
    return date.weekday() == data["day"] and date.isoformat() != data.get("day_set")


def next_auction(data, date):
    """The date of the coming one, today included if it has not been held."""
    for ahead in range(15):
        day = date + datetime.timedelta(days=ahead)
        if is_auction_day(data, day) and data["last_auction"] != _week(day):
            return day


def auction_ready(data, date):
    return (is_auction_day(data, date) and data["last_auction"] != _week(date)
            and any(p["where"] == "crate" for p in data["pots"]))


def price(pot, week):
    """15 to 60 coins: a little for each colour used, the rest the week's bidders. Always the same answer."""
    colours = len(set(used(pot)) - {0})
    seed = f"{pot['id']}|{week}|{pot['shape']}|{pot['bands']}{pot.get('paint') or ''}{_form(pot)}".encode()
    return 15 + 5 * min(4, colours) + int.from_bytes(hashlib.sha256(seed).digest()[:4], "big") % 26


def run_auction(data, date):
    """Sell the crate. Returns [(pot, price)]; paying the wallet is the caller's job."""
    if not auction_ready(data, date):
        return []
    week = _week(date)
    sold = [(p, price(p, week)) for p in data["pots"] if p["where"] == "crate"]
    data["pots"] = [p for p in data["pots"] if p["where"] != "crate"]
    data["last_auction"] = week
    return sold


# -- on a profile card: up to three pots, as small numbers and a short string -------
_RUNS = re.compile(r"(?:[0-9]{0,3}[.a-x])+")
_PLAIN_FORM = [100, 0, 0, 0]


def _form(pot):
    """Height, lip, foot and handles as small numbers, or "" for the plain old form."""
    form = [round(pot.get("height", 1.0) * 100)] + [pot.get(style, 0) for style, _ in STYLES]
    return "" if form == _PLAIN_FORM else form


def _shorten(paint):
    """Runs of one square written as a count: "aaab" is "3ab"."""
    return re.sub(r"(.)\1*", lambda m: f"{len(m[0]) if len(m[0]) > 1 else ''}{m[1]}", paint)


def _lengthen(short):
    """The squares again, or None unless it is exactly one pot's worth."""
    if not isinstance(short, str) or len(short) > CELLS or not _RUNS.fullmatch(short):
        return None
    runs = [(int(n or 1), mark) for n, mark in re.findall(r"([0-9]*)([.a-x])", short)]
    return "".join(mark * n for n, mark in runs) if sum(n for n, _ in runs) == CELLS else None


def _read(p):
    """One pot off a card, or None. Widths and bands, then maybe the form, then maybe the paint."""
    if not isinstance(p, list) or not RINGS + BANDS <= len(p) <= RINGS + BANDS + 2:
        return None
    numbers, rest = p[:RINGS + BANDS], p[RINGS + BANDS:]
    if not (all(type(n) is int for n in numbers) and all(0 <= n <= 100 for n in numbers[:RINGS])
            and all(0 <= n < len(COLOURS) for n in numbers[RINGS:])):
        return None
    form, paint = _PLAIN_FORM, ""
    if rest and isinstance(rest[0], list):
        form, rest = rest[0], rest[1:]
        limits = [(round(SHORT * 100), 100)] + [(0, len(names) - 1) for _, names in STYLES]
        if len(form) != len(limits) or not all(type(n) is int and a <= n <= b for n, (a, b) in zip(form, limits)):
            return None
    if rest:
        paint = _lengthen(rest[0])
        if paint is None or len(rest) > 1:
            return None
    return {"id": "", "shape": [n / 100 for n in numbers[:RINGS]], "height": form[0] / 100, "lip": form[1],
            "foot": form[2], "handles": form[3], "bands": numbers[RINGS:], "paint": paint, "where": "shelf"}


def packed(value):
    """The pots of a card as received, or None if it is anything else."""
    if isinstance(value, list) and 0 < len(value) <= 3 and all(_read(p) for p in value):
        return value
    return None


def pack(data):
    """Your favourites and newest, three at most. Shapes and paint only: names stay with you."""
    out = []
    kept = [p for p in data["pots"] if p["where"] != "crate"]
    for p in sorted(kept, key=lambda p: bool(p.get("star")))[-3:]:      # favourites first, then the newest
        item = [round(w * 100) for w in p["shape"]] + list(p["bands"])
        item += [_form(p)] if _form(p) else []
        out.append(item + ([_shorten(p["paint"])] if p.get("paint") else []))
    return out or None


def unpack(value):
    return [_read(p) for p in packed(value) or ()]
