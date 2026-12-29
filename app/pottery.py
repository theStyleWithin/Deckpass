"""Pots and the weekly auction. Rules only, no drawing. Gentle on purpose: a pot cannot be ruined."""
import hashlib
import re
import secrets

RINGS = 12                  # ring 0 is the bottom
LOW, HIGH = .15, 1.0        # how narrow and how wide a ring may get
BANDS = 4                   # painted stripes, bottom up, each a colour number
MOST = 60                   # pots kept, shelf and crate together
COLOURS = [("BARE CLAY", (184, 112, 76)), ("CREAM", (240, 226, 196)), ("WHITE", (250, 248, 240)),
           ("ROSE", (214, 110, 128)), ("RED", (178, 58, 54)), ("SUNNY", (232, 184, 62)),
           ("SAGE", (138, 164, 110)), ("TEAL", (54, 142, 140)), ("SKY", (120, 170, 214)),
           ("NAVY", (52, 68, 128)), ("PLUM", (126, 78, 134))]
DAYS = ("MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY")    # as date.weekday()
PLAIN = .5                  # a fresh lump's width
SPREAD = ((0, 1.0), (1, .6), (2, .25))      # how much of a push each near ring feels


def default():
    return {"draft": None, "pots": [], "day": 5, "last_auction": ""}


def new_pot():
    return {"id": secrets.token_hex(6), "shape": [PLAIN] * RINGS, "bands": [0] * BANDS, "where": "shelf"}


def _width(value):
    if type(value) not in (int, float) or value != value:      # not a number, or NaN
        return PLAIN
    return float(min(HIGH, max(LOW, value)))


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
    return {"id": key, "shape": shape, "bands": bands, "where": "crate" if saved.get("where") == "crate" else "shelf"}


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
    day, last = saved.get("day"), saved.get("last_auction")
    if type(day) is int and 0 <= day < len(DAYS):
        data["day"] = day
    if isinstance(last, str) and re.fullmatch(r"[0-9]{4}-W[0-9]{2}", last):
        data["last_auction"] = last
    return data


def push(pot, ring, amount):
    """Widen (+) or narrow (-) at a ring. The rings beside it follow a little, so it stays smooth."""
    if amount != amount:
        return
    amount = min(1.0, max(-1.0, amount))
    ring = min(RINGS - 1, max(0, int(ring)))
    for away, share in SPREAD:
        for i in {ring - away, ring + away}:
            if 0 <= i < RINGS:
                pot["shape"][i] = round(min(HIGH, max(LOW, pot["shape"][i] + amount * share)), 4)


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


def set_where(data, pot_id, where):
    pot = _find(data, pot_id)
    if pot is None or where not in ("shelf", "crate"):
        return False
    pot["where"] = where
    return True


def remove(data, pot_id):
    """Smashed: gone for good."""
    pot = _find(data, pot_id)
    if pot is not None:
        data["pots"].remove(pot)
    return pot


def _week(date):
    year, week, _ = date.isocalendar()
    return f"{year:04d}-W{week:02d}"


def is_auction_day(data, date):
    return date.weekday() == data["day"]


def auction_ready(data, date):
    return (is_auction_day(data, date) and data["last_auction"] != _week(date)
            and any(p["where"] == "crate" for p in data["pots"]))


def price(pot, week):
    """15 to 60 coins: a little for each colour used, the rest the week's bidders. Always the same answer."""
    colours = len(set(pot["bands"]) - {0})
    seed = f"{pot['id']}|{week}|{pot['shape']}|{pot['bands']}".encode()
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


# -- on a profile card: up to three pots, as small numbers ------------------
def packed(value):
    """The pots of a card as received, or None if it is anything else."""
    if isinstance(value, list) and 0 < len(value) <= 3 and all(
            isinstance(p, list) and len(p) == RINGS + BANDS and all(type(n) is int for n in p)
            and all(0 <= n <= 100 for n in p[:RINGS]) and all(0 <= n < len(COLOURS) for n in p[RINGS:])
            for p in value):
        return value
    return None


def pack(data):
    """Your newest three from the shelf."""
    shelf = [p for p in data["pots"] if p["where"] == "shelf"][-3:]
    return [[round(w * 100) for w in p["shape"]] + list(p["bands"]) for p in shelf] or None


def unpack(value):
    return [{"id": "", "shape": [n / 100 for n in p[:RINGS]], "bands": p[RINGS:], "where": "shelf"}
            for p in packed(value) or ()]
