"""How you have the kitchen: where everything stands, its decorations, walls and floor.

Plain data, kept in the cafe's save. Decorations are the cafe's own, bought with its coins and
shared with its storage.
"""
STATIONS = ("fridge", "oven", "stove", "sink", "island")
HOME = {"fridge": (95, 76), "oven": (200, 76), "stove": (330, 76), "sink": (430, 76), "island": (350, 252)}
# name, price, and its two colours
WALLS = (("MINT TILE", 0, (170, 204, 200)), ("BUTTER TILE", 60, (240, 214, 140)), ("ROSE TILE", 60, (228, 170, 176)),
         ("SKY TILE", 60, (164, 192, 232)), ("SUBWAY WHITE", 80, (240, 238, 232)))
FLOORS = (("TERRACOTTA CHECK", 0, (222, 204, 180), (150, 92, 80)), ("BLACK AND WHITE", 60, (232, 230, 224), (62, 58, 66)),
          ("MINT CHECK", 60, (226, 236, 224), (120, 170, 150)), ("OAK BOARDS", 80, (176, 122, 72), (160, 108, 62)),
          ("BLUE CHECK", 60, (220, 226, 240), (96, 120, 170)))
MOST_PIECES = 24
STEP = 10
BOUNDS = (60, 580, 72, 400)             # left, right, back, front: for the five stations
NOOKS = (26, 614, 60, 436)              # and for decorations, which fit right up to the walls


def clamp(x, z, small=False):
    left, right, back, front = NOOKS if small else BOUNDS
    return int(min(right, max(left, x))), int(min(front, max(back, z)))


def cleaned(value):
    """A whole, safe layout from whatever was saved."""
    from state import ITEMS, PAINTS, RUGS
    value = value if isinstance(value, dict) else {}

    def number(n):
        return type(n) in (int, float) and -10000 < n < 10000

    def index(key, options):
        n = value.get(key)
        return n if type(n) is int and 0 <= n < len(options) else 0

    spots = value.get("spots") if isinstance(value.get("spots"), dict) else {}
    out = {"walls": index("walls", WALLS), "floor": index("floor", FLOORS), "spots": {}, "pieces": []}
    for name in STATIONS:
        at = spots.get(name)
        ok = isinstance(at, (list, tuple)) and len(at) == 2 and all(number(n) for n in at)
        out["spots"][name] = list(clamp(*at)) if ok else list(HOME[name])
    pieces = value.get("pieces") if isinstance(value.get("pieces"), list) else []
    for p in pieces[:MOST_PIECES]:
        if isinstance(p, dict) and isinstance(p.get("kind"), str) and p["kind"] in ITEMS and p["kind"] not in RUGS \
                and ITEMS[p["kind"]][6] != "tables" and number(p.get("x")) and number(p.get("y")):
            x, y = clamp(p["x"], p["y"], True)
            paint = p.get("paint") if type(p.get("paint")) is int else 0
            out["pieces"].append({"kind": p["kind"], "x": x, "y": y, "paint": paint % PAINTS})
            if type(p.get("turn")) is int:
                out["pieces"][-1]["turn"] = p["turn"] % 4
    turns = value.get("turns") if isinstance(value.get("turns"), dict) else {}
    out["turns"] = {n: turns[n] % 4 for n in STATIONS if type(turns.get(n)) is int}
    return out


def of(data):
    """The layout in a save, made whole the first time it is wanted."""
    layout = data.get("kitchen")
    if not isinstance(layout, dict) or "spots" not in layout:
        layout = data["kitchen"] = cleaned(layout)
    return layout
