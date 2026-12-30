"""The HD look: painted room layers with the little people and furniture stood on them.

Everything is placed in the game's 640x400 coordinates and drawn at twice that, so
furniture, taps and arrange mode work the same as in the classic look. The scene
goes on its own 1280x800 surface; menus and words are drawn over it by the game.
"""
import math
import random
import sys
from pathlib import Path

import pygame

import art
import avatar
import clock
import daylight
import wind
import furniture
from state import ITEMS, RUGS

HERE = Path(__file__).resolve().parent
FOLDERS = [p for p in (HERE / "hd", HERE.parent / "assets" / "hd") if p.is_dir()]
SIZE = 1280, 800
LAYERS = ([f"floor_{n}" for n in art.FLOORS] + [f"wall_{n}" for n in art.WALLS]
          + [f"counter_{n}" for n in range(3)]
          + [f"curtain_{n}" for n, colour in art.CURTAINS.items() if colour] + ["gate", "chandelier", "vignette"])
GOLD_D, GOLD_L = (150, 106, 60), (255, 214, 120)
INK = avatar.INK
LAMPS = {"amber": (255, 170, 70), "blue": (110, 170, 255), "pink": (255, 130, 190), "green": (110, 240, 130),
         "violet": (180, 120, 255), "white": (230, 232, 255), "red": (255, 90, 80), "aqua": (90, 240, 230)}
_cache = {}

# ---- the camera. It matches tools/paint_rooms.py -----------------------------------
EYE = (0.0, 14.6, -14.2)
_f = (0.0, 0.6 - 14.6, 5.2 + 14.2)
_n = math.hypot(*_f[1:])
FWD = (0.0, _f[1] / _n, _f[2] / _n)
UP = (0.0, FWD[2], -FWD[1])
FOCAL = 640 / math.tan(math.radians(23))
ZB = 12.0
WIDE, TIGHT = 2.15, 1.86        # screen pixels per game pixel across: the cafe, and arrange mode
SIGN_LIFT = 44                  # the sign stands on the counter's edge, above the back row
ROW_Z, ROW_Y, PER_Y = 6.7, 128, 2.6 / 90     # game row 128 stands this deep in the room
CHANDELIER = [(719, 60), (672, 49), (607, 49), (560, 60), (559, 76), (605, 88), (674, 88), (720, 76)]


def project(x, y, z):
    """A point in the room to the 1280x800 picture."""
    dy, dz = y - EYE[1], z - EYE[2]
    depth = dy * FWD[1] + dz * FWD[2]
    return 640 + FOCAL * x / depth, 400 - FOCAL * (dy * UP[1] + dz * UP[2]) / depth


def per_unit(y, z):
    """Screen pixels to one step of the room, this far away."""
    return FOCAL / ((y - EYE[1]) * FWD[1] + (z - EYE[2]) * FWD[2])


def depth_of(row):
    return ROW_Z - (row - ROW_Y) * PER_Y


def across(x, spread):
    return 640 + (x - 320) * spread


def floor_z(sy):
    """How deep the floor is at this screen row."""
    dy = FWD[1] * FOCAL - UP[1] * (sy - 400)
    dz = FWD[2] * FOCAL - UP[2] * (sy - 400)
    return EYE[2] + dz * (-EYE[1] / min(dy, -1e-6))


def floor_point(pos, spread=TIGHT):
    """The game point under a tap on the menu canvas."""
    x = 320 + (pos[0] * 2 - 640) / spread
    return x, ROW_Y + (ROW_Z - floor_z(pos[1] * 2)) / PER_Y


def available():
    """Whether the painted layers are all there; without them the game uses the classic look."""
    if "available" not in _cache:
        _cache["available"] = bool(FOLDERS) and all((FOLDERS[0] / f"{n}.png").is_file() for n in LAYERS)
    return _cache["available"]


def made(key, make):
    if key not in _cache:
        if len(_cache) > 2000:     # a full, busy cafe holds about 800
            _cache.clear()
        _cache[key] = make()
    return _cache[key]


def layer(name):
    """A painted layer and where its painted part is, so empty space is never blitted."""
    def load():
        image = pygame.image.load(str(FOLDERS[0] / f"{name}.png"))
        if name.startswith("floor_"):
            return image.convert(), (0, 0)
        image = image.convert_alpha()
        box = image.get_bounding_rect()
        return image.subsurface(box).copy(), box.topleft

    return made(("layer", name), load)


def sized(key, make, factor):
    factor = round(factor * 20) / 20

    def build():
        image = made(("plain", key), make)
        return pygame.transform.scale(image, (round(image.get_width() * factor), round(image.get_height() * factor)))

    return made(("sized", key, factor), build)


def lit(key, make, factor, sx, sy):
    """A sprite at its size in the room, dimmed a little the further it is from the lamps."""
    step = int(min(1.0, math.hypot((sx - 640) / 640, (sy - 420) / 460)) * 4)

    def build():
        image = sized(key, make, factor).copy()
        k = step / 4
        image.fill((int(255 - 48 * k), int(246 - 58 * k), int(236 - 36 * k), 255),
                   special_flags=pygame.BLEND_RGBA_MULT)
        return image

    return made(("lit", key, round(factor * 20), step), build)


def stand(s, key, make, sx, sy, factor):
    """Blit a sprite with the middle of its bottom edge at screen point (sx, sy)."""
    image = lit(key, make, factor, sx, sy)
    s.blit(image, (round(sx - image.get_width() / 2), round(sy - image.get_height())))


def place(s, sprite, x, y, z, per, sx=None):
    """Stand a (key, make) sprite in the room; per is how many of its pixels make one step."""
    px, sy = project(x, y, z)
    stand(s, *sprite, px if sx is None else sx, sy, per_unit(y, z) / per)


def shadow(s, sx, z, wide, strength=120):
    """A soft dark patch on the floor, `wide` steps across."""
    w = max(8, round(wide * per_unit(0, z) / 8) * 8)

    def build():
        small = pygame.Surface((w // 4 + 2, w // 9 + 2), pygame.SRCALPHA)
        for n in range(4):
            k = 1 - n * .18
            ring = pygame.Surface(small.get_size(), pygame.SRCALPHA)
            box = pygame.Rect(0, 0, max(1, int(w / 4 * k)), max(1, int(w / 9 * k)))
            box.center = small.get_rect().center
            pygame.draw.ellipse(ring, (10, 2, 14, strength // 4), box)
            small.blit(ring, (0, 0))
        return pygame.transform.smoothscale(small, (w, w * 4 // 9))

    image = made(("shadow", w, strength), build)
    s.blit(image, (round(sx - w / 2), round(project(0, 0, z)[1] - image.get_height() / 2)))


def lie(s, key, make, sx, z, wide, deep):
    """Lay a flat picture on the floor, narrowing with distance."""
    z = round(z * 20) / 20

    def build():
        image = made(("plain", key), make)
        top, foot = project(0, 0, z + deep / 2)[1], project(0, 0, z - deep / 2)[1]
        widest = round(wide * per_unit(0, z - deep / 2))
        out = pygame.Surface((widest, max(1, round(foot - top))), pygame.SRCALPHA)
        for row in range(out.get_height()):
            here = floor_z(top + row + .5)
            v = min(image.get_height() - 1, max(0, int((z + deep / 2 - here) / deep * image.get_height())))
            w = max(1, round(wide * per_unit(0, here)))
            line = pygame.transform.scale(image.subsurface((0, v, image.get_width(), 1)), (w, 1))
            out.blit(line, ((widest - w) // 2, row))
        out.fill((214, 196, 206, 255), special_flags=pygame.BLEND_RGBA_MULT)
        return out, top

    image, top = made(("lie", key, z, wide, deep), build)
    s.blit(image, (round(sx - image.get_width() / 2), round(top)))


def glow(s, x, y, radius, colour, power=1.0, flat=False):
    """Add soft light around screen point (x, y). flat: lying on the floor."""
    step = max(1, int(power * 8))

    def build():
        small = pygame.Surface((24, 24))
        for n in range(12, 0, -1):
            k = (1 - n / 13) ** 2 * step / 8
            pygame.draw.circle(small, tuple(min(255, int(c * k * .55)) for c in colour), (12, 12), n)
        return pygame.transform.smoothscale(small, (radius * 2, radius if flat else radius * 2))

    image = made(("glow", radius, colour, step, flat), build)
    s.blit(image, (round(x - radius), round(y - image.get_height() / 2)), special_flags=pygame.BLEND_RGB_ADD)


def surf(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)


# ---- furniture -------------------------------------------------------------------
def chair(colour):
    def make():
        s = surf(16, 27)
        dark, wood = (74, 44, 30), (112, 70, 42)
        pygame.draw.ellipse(s, wood, (1, 0, 4, 4)); pygame.draw.ellipse(s, wood, (11, 0, 4, 4))
        s.fill(wood, (2, 2, 2, 25)); s.fill(dark, (12, 2, 2, 25))
        s.fill(colour, (3, 2, 10, 11)); s.fill(avatar.mul(colour, 1.35), (3, 2, 10, 2))
        s.fill(avatar.mul(colour, .72), (11, 4, 2, 9)); s.fill(GOLD_L, (7, 6, 2, 3))
        s.fill(colour, (1, 17, 14, 4)); s.fill(avatar.mul(colour, 1.3), (1, 17, 14, 1))
        s.fill(dark, (1, 21, 14, 2))
        return avatar.outlined(s)

    return ("chair", colour), make


def table(kind, paint):
    return ("table", kind, paint), lambda: furniture.table(kind, paint)


def mat():
    """The patterned rug under a table."""
    def make():
        s = surf(120, 80)
        s.fill((106, 38, 52))
        for at, colour, wide in ((0, (206, 156, 80), 4), (5, (58, 40, 66), 3), (11, (206, 156, 80), 3)):
            pygame.draw.rect(s, colour, (at, at, 120 - 2 * at, 80 - 2 * at), wide)
        for k, colour in ((1.0, (206, 156, 80)), (.84, (106, 38, 52)), (.5, (64, 48, 80)), (.2, (214, 120, 90))):
            pygame.draw.polygon(s, colour, [(60 - 40 * k, 40), (60, 40 - 26 * k), (60 + 40 * k, 40), (60, 40 + 26 * k)])
        for x in range(16, 106, 8):
            for y in range(16, 66, 8):
                if abs(x - 60) / 40 + abs(y - 40) / 26 > 1.2:
                    s.fill((150, 72, 70), (x, y, 3, 3))
        return s

    return ("mat",), make


def candle():
    def make():
        s = surf(5, 10)
        s.fill((236, 230, 212), (1, 5, 3, 5)); s.fill((150, 110, 70), (0, 9, 5, 1))
        s.fill((255, 168, 60), (1, 1, 3, 4)); s.fill((255, 240, 180), (2, 2, 1, 2))
        return s

    return ("candle",), make


def bell():
    """The little bell on every table, to call her with."""
    def make():
        s = surf(9, 9)
        s.fill((112, 70, 42), (3, 0, 3, 3))                             # its handle
        pygame.draw.ellipse(s, (240, 190, 70), (1, 2, 7, 8))
        s.fill((240, 190, 70), (0, 6, 9, 2)); s.fill((255, 232, 150), (2, 3, 2, 3)); s.fill((190, 130, 50), (0, 7, 9, 1))
        s.fill((0, 0, 0, 0), (0, 8, 9, 1)); s.fill((190, 130, 50), (4, 8, 1, 1))
        return avatar.outlined(s)

    return ("bell",), make


def cup():
    def make():
        s = surf(9, 7)
        s.fill((240, 232, 220), (0, 1, 6, 6)); s.fill((240, 232, 220), (6, 2, 2, 3))
        s.fill((110, 66, 46), (1, 1, 4, 1))
        return avatar.outlined(s)

    return ("cup",), make


def treat(n):
    def make():
        s = surf(12, 11)
        if n == 3:                      # a breakfast sandwich on its plate
            s.fill((236, 224, 204), (0, 9, 12, 2)); s.fill((206, 148, 80), (2, 7, 8, 2)); s.fill((184, 74, 62), (2, 6, 8, 1))
            s.fill((255, 200, 60), (1, 5, 10, 1)); s.fill((250, 248, 236), (2, 4, 8, 1)); s.fill((222, 164, 90), (2, 1, 8, 3))
        elif n == 0:
            s.fill((236, 224, 204), (0, 9, 12, 2)); s.fill((214, 150, 96), (2, 5, 8, 4))
            s.fill((248, 228, 220), (2, 4, 8, 2)); s.fill((220, 60, 76), (5, 1, 3, 3))
        elif n == 1:
            s.fill((110, 170, 190), (4, 6, 4, 5)); s.fill((86, 140, 80), (5, 3, 1, 4))
            for x, y, c in ((2, 1, (240, 120, 130)), (5, 0, (255, 224, 140)), (6, 3, (240, 240, 250))):
                pygame.draw.ellipse(s, c, (x, y, 4, 4))
        else:
            s.fill((70, 100, 150), (0, 7, 12, 4)); s.fill((170, 70, 70), (1, 4, 11, 3))
            s.fill((240, 232, 214), (1, 9, 11, 1))
        return avatar.outlined(s)

    return ("treat", n), make


def served(item):
    """What is put down for an order: a bake on its plate, or a cup."""
    pastries = ["CAKE", "SCONE", "BROWNIE", "COOKIE", "SANDWICH"]
    if item not in pastries:
        return cup()
    return treat(3 if item == "SANDWICH" else pastries.index(item) % 3)


def leaves(s, rng, count, x0, x1, y0, y1):
    for _ in range(count):
        g = rng.choice([(50, 108, 68), (76, 142, 78), (112, 170, 88), (150, 196, 104)])
        pygame.draw.ellipse(s, g, (rng.randint(x0, x1), rng.randint(y0, y1), 6, 4))


OLDER = ("plant", "flowers", "palm", "jukebox", "shelf", "lamp", "rug")
# where each counter thing stands: across, up, back
GEAR_AT = {"register": (-4.3, 1.25, 9.35), "tipjar": (-2.3, 1.25, 9.2), "cakestand": (2.35, 2.0, 9.4),
           "vase": (-4.75, 1.25, 9.5), "bell": (3.0, 1.25, 9.2), "luckycat": (1.35, 2.0, 9.4),
           "teapot": (-3.25, 2.15, 9.5), "cookies": (4.55, 1.25, 9.2), "candles": (-4.0, .0, 8.3),
           "blender": (3.9, 2.1, 9.6)}


def gear(key):
    return ("gear", key), lambda: furniture.gear(key)


def decor(kind, paint, lights):
    def newer():
        return furniture.decor(kind, paint, LAMPS[lights])

    def make():
        rng = random.Random(len(kind) * 31)
        tint = art.PAINT[paint]
        lamp = LAMPS[lights]
        if kind in ("plant", "flowers"):
            s = surf(20, 33)
            pot = tint or (170, 88, 58)
            pygame.draw.polygon(s, pot, [(4, 23), (15, 23), (13, 32), (6, 32)])
            s.fill(avatar.mul(pot, 1.25), (3, 21, 14, 3)); s.fill(avatar.mul(pot, .7), (12, 24, 2, 8))
            leaves(s, rng, 30, 0, 13, 5, 18)
            if kind == "flowers":
                for x, y, c in ((3, 8, (255, 240, 240)), (11, 5, (255, 204, 90)), (8, 14, (240, 120, 150)),
                                (14, 13, (255, 240, 240)), (7, 3, (240, 120, 150))):
                    pygame.draw.ellipse(s, c, (x, y, 4, 4)); s.fill((250, 200, 80), (x + 1, y + 1, 2, 2))
        elif kind == "palm":
            s = surf(32, 44)
            pot = tint or (184, 120, 70)
            pygame.draw.polygon(s, pot, [(9, 33), (22, 33), (20, 43), (11, 43)])
            s.fill(avatar.mul(pot, 1.25), (8, 31, 16, 3))
            s.fill((128, 90, 52), (15, 13, 3, 19))
            for x, y in ((0, 16), (31, 16), (3, 3), (28, 3), (15, 0), (8, 0), (23, 0)):
                pygame.draw.line(s, (56, 118, 70), (16, 14), (x, y), 3)
                pygame.draw.line(s, (116, 176, 88), (16, 13), ((16 + x * 2) // 3, (13 + y * 2) // 3), 1)
        elif kind == "jukebox":
            s = surf(28, 42)
            body = tint or (172, 66, 76)
            pygame.draw.ellipse(s, body, (0, 0, 28, 24)); s.fill(body, (0, 12, 28, 30))
            pygame.draw.ellipse(s, lamp, (4, 3, 20, 18)); s.fill(body, (4, 13, 20, 9))
            s.fill((40, 24, 30), (4, 14, 20, 9)); s.fill((200, 196, 208), (8, 17, 12, 2))
            for n in range(6):
                s.fill([(255, 120, 90), (255, 214, 120), (110, 200, 180)][n % 3], (4 + n * 4, 26, 2, 12))
            s.fill(GOLD_L, (1, 24, 26, 1)); s.fill((60, 34, 30), (1, 40, 26, 2))
        elif kind == "shelf":
            s = surf(48, 38)
            wood = tint or (118, 76, 48)
            s.fill(wood, (0, 0, 48, 38)); s.fill(avatar.mul(wood, 1.3), (0, 0, 48, 2))
            s.fill((44, 26, 24), (3, 4, 42, 14)); s.fill((44, 26, 24), (3, 21, 42, 14))
            for row in (4, 21):
                x = 4
                while x < 43:
                    w, h = rng.randint(2, 4), rng.randint(8, 13)
                    c = rng.choice([(186, 84, 86), (80, 140, 140), (216, 164, 80), (100, 140, 90), (230, 214, 184)])
                    s.fill(c, (x, row + 14 - h, w, h)); s.fill(avatar.mul(c, 1.3), (x, row + 14 - h, 1, h))
                    x += w + 1
        elif kind == "lamp":
            s = surf(18, 44)
            shade = tint or lamp
            s.fill((74, 62, 70), (8, 11, 2, 30)); pygame.draw.ellipse(s, (74, 62, 70), (3, 39, 12, 5))
            pygame.draw.polygon(s, shade, [(5, 0), (12, 0), (17, 12), (0, 12)])
            pygame.draw.line(s, avatar.mul(shade, 1.35), (6, 1), (2, 11))
            s.fill((255, 244, 200), (3, 12, 12, 1))
        else:       # rug
            s = surf(80, 48)
            base = tint or (78, 96, 112)
            pygame.draw.polygon(s, base, [(5, 0), (74, 0), (79, 47), (0, 47)])
            pygame.draw.polygon(s, (226, 204, 160), [(8, 3), (71, 3), (75, 44), (4, 44)], 1)
            pygame.draw.polygon(s, avatar.mul(base, .6), [(12, 7), (67, 7), (70, 40), (9, 40)], 2)
            pygame.draw.polygon(s, (226, 204, 160), [(40, 12), (60, 24), (40, 35), (20, 24)], 1)
            pygame.draw.polygon(s, avatar.mul(base, 1.35), [(40, 17), (52, 24), (40, 30), (28, 24)])
            return s
        return avatar.outlined(s)

    return ("decor", kind, paint, lights if kind in ("jukebox", "lamp") else ""), make if kind in OLDER else newer


BIG_HEADS = False              # a cheat


def figure(look, **how):
    big = BIG_HEADS
    key = ("figure", big, tuple(sorted(look.items())), tuple(sorted(how.items())))

    def make():
        image = avatar.figure(look, **how)
        if not big:
            return image
        w, h = image.get_size()
        neck = h * 11 // 20
        head = pygame.transform.scale(image.subsurface((0, 0, w, neck)), (w * 3 // 2, neck * 3 // 2))
        out = surf(w * 3 // 2, neck * 3 // 2 + h - neck)
        out.blit(image, (w // 4, neck * 3 // 2), (0, neck, w, h - neck))
        out.blit(head, (0, 0))
        return out

    return key, make


# the cafe's own people
BARISTA = {"skin": 1, "hair": 2, "colour": 2, "eyes": 0, "top": 7, "legs": 6, "hat": 0}
DOORMAN = {"skin": 2, "hair": 0, "colour": 1, "eyes": 1, "top": 2, "legs": 6, "hat": 0}
STRANGER = {"skin": 1, "hair": 0, "colour": 0, "eyes": 0, "top": 6, "legs": 6, "hat": 0}
DOORMAN_CAP, APRON = (58, 82, 110), (58, 138, 128)
# the second one, who has the other half of the day
DOORMEN = ((DOORMAN, DOORMAN_CAP), ({**DOORMAN, "skin": 4, "hair": 2, "eyes": 0}, (116, 46, 62)))
WAITRESS = {"skin": 0, "hair": 1, "colour": 6, "eyes": 2, "top": 1, "legs": 6, "hat": 0}
WAITRESS_APRON, CAT = (244, 236, 224), (190, 90, 140)


def icon(s, kind, cx, y):
    """A catalogue picture, at game size for the side panel."""
    if kind not in ITEMS:
        image = made(("plain", gear(kind)[0]), gear(kind)[1])
    elif ITEMS[kind][6] == "tables":
        image = made(("plain", table(kind, 0)[0]), table(kind, 0)[1])
    else:
        key, make = decor(kind, 0, "amber")
        image = made(("plain", key), make)
    if image.get_width() > 62 or image.get_height() > 35:
        k = min(62 / image.get_width(), 35 / image.get_height())
        image = pygame.transform.scale(image, (int(image.get_width() * k), int(image.get_height() * k)))
    s.blit(image, (cx - image.get_width() // 2, y + 36 - image.get_height()))


# ---- the sign ------------------------------------------------------------------------
def sign(name):
    name = "".join(c if c in art.FONT else "?" for c in name.upper())

    def make():
        w = max(150, art.width(name) + 16)
        s = surf(w, 22)
        s.fill((44, 24, 22)); pygame.draw.rect(s, (208, 156, 72), (0, 0, w, 22), 2)
        art.center(s, w // 2 + 1, 7, name, (16, 6, 10))
        art.center(s, w // 2, 6, name, GOLD_L)
        left, top = project(-2.5, 1.04, 9.06)
        right, foot = project(2.5, .30, 9.06)
        wide = max(right - left, w * (right - left) / 150)
        return pygame.transform.scale(s, (round(wide), round(foot - top))), top - SIGN_LIFT

    return made(("sign", name), make)


# ---- where things are, for taps and the outline (menu canvas coordinates) -----------
def canvas_box(left, top, right, foot):
    return pygame.Rect(int(left / 2), int(top / 2), int((right - left) / 2), int((foot - top) / 2))


def seat_box(p, side, spread=WIDE):
    z = depth_of(p["y"]) + .1
    per = per_unit(0, z)
    sx = across(p["x"], spread) + side * SEAT * per
    foot = project(0, .46, z)[1]
    return canvas_box(sx - .65 * per, foot - 1.75 * per, sx + .65 * per, foot)


def piece_box(p, spread=TIGHT):
    z = depth_of(p["y"])
    per = per_unit(0, z)
    sx, foot = across(p["x"], spread), project(0, 0, z)[1]
    if ITEMS[p["kind"]][6] == "tables":
        return canvas_box(sx - 1.6 * per, foot - 1.7 * per, sx + 1.6 * per, foot + .25 * per)
    if p["kind"] in RUGS:
        return canvas_box(sx - 1.7 * per, project(0, 0, z + 1.0)[1], sx + 1.7 * per, project(0, 0, z - 1.0)[1])
    half, height = ITEMS[p["kind"]][2] / 16, ITEMS[p["kind"]][3] / 17
    return canvas_box(sx - half * per, foot - height * per, sx + half * per, foot + .15 * per)


SEAT = 1.2                      # how far the chairs stand from the middle of a table
WAITING = [(-1.0 - n * 1.15, -.35, -1.45) for n in range(8)]
QUEUE = 5                       # how many are drawn: a sixth would stand behind the CAMERA button
STAFF_X = (-1.6, 1.7, -.4)


def person_box(x, y, z, per_px=27):
    sx, foot = project(x, y, z)
    per = per_unit(y, z)
    return canvas_box(sx - 17 * per / per_px, foot - 50 * per / per_px, sx + 17 * per / per_px, foot)


def staff_box(n):
    return person_box(STAFF_X[n], .45, 10.45, 24)


def waiting_box(n):
    x, y, z = WAITING[n]
    sx, foot = project(x, y, z)
    return canvas_box(sx - .55 * per_unit(y, z), foot - 1.9 * per_unit(y, z), sx + .55 * per_unit(y, z), foot)


def sign_box():
    left, top = project(-2.5, 1.04, 9.06)
    right, foot = project(2.5, .30, 9.06)
    return canvas_box(left, top - SIGN_LIFT, right, foot - SIGN_LIFT)


# ---- the whole room ------------------------------------------------------------------
def curtains(s, styles):
    """Hung over the windows, after the rain."""
    if styles.get("curtains", "red") != "none":
        cloth, at = layer(f"curtain_{styles.get('curtains', 'red')}")
        gust = wind.step()
        if gust is None:
            s.blit(cloth, at)
        else:
            moved, spare = wind.latest(cloth, gust)
            s.blit(moved, (at[0] - spare, at[1]))


def room(s, tick, styles):
    """The floor, walls and windows, with their lamps."""
    def back():                     # floor and wall never move, so join them once
        image = layer(f"floor_{styles['floors']}")[0].copy()
        image.blit(*daylight.wall(sys.modules[__name__], styles["walls"]))
        return image

    s.blit(made(("back", styles["floors"], styles["walls"], clock.phase(), clock.season()), back), (0, 0))
    daylight.outside(sys.modules[__name__], s, tick)
    curtains(s, styles)
    daylight.decorate(sys.modules[__name__], s, tick)
    lamp = LAMPS[styles["lights"]]
    for x in (-7.0, -3.55, 3.55, 7.0):
        def make():
            g = surf(12, 20)
            pygame.draw.ellipse(g, lamp, (1, 0, 10, 13))
            pygame.draw.ellipse(g, (255, 244, 214), (4, 3, 4, 6))
            g.fill((206, 156, 80), (3, 12, 6, 3)); g.fill(GOLD_D, (5, 15, 2, 5))
            return avatar.outlined(g)

        place(s, (("sconce", styles["lights"]), make), x, 2.55, ZB - .3, 26)
        sx, sy = project(x, 3.0, ZB - .3)
        glow(s, sx, sy, 62, lamp, .85)


def case_box():
    """Where the goods show on the painted counter's front."""
    left, top = project(2.22, 1.12, 9.1)
    right, foot = project(4.59, .02, 9.1)
    return pygame.Rect(int(left) + 1, int(top) + 1, int(right - left) - 2, int(foot - top) - 2)


def counter_things(s, styles, level, name, things=(), stock=None):
    s.blit(*layer(f"counter_{level}"))
    if stock is not None and stock < 6:         # not yet stacked full
        cut = made(("case", stock), lambda: pygame.image.load(str(FOLDERS[0] / f"case_{stock}.png")).convert_alpha())
        s.blit(cut, case_box())
    for key in sorted(things, key=lambda k: -GEAR_AT[k][2]):
        x, y, z = GEAR_AT[key]
        if key == "blender" and level < 2:
            y = 1.25                        # no second machine to stand on yet
        if key == "candles":
            y = .75                         # on a stool
        place(s, gear(key), x, y, z, 24)
        if key == "candles":
            glow(s, *project(x, y + .7, z), 30, (255, 168, 66), .8)
    sx, sy = project(1.8, 1.7, 9.4)
    glow(s, sx, sy, 90, (255, 180, 90), .7)
    board, top = sign(name)
    s.blit(board, (640 - board.get_width() // 2, round(top)))


def finish(s, tick, styles, bright=1.0):
    """The chandelier, sparkles, dust, rain outside and darkened corners, over everything."""
    lamp = LAMPS[styles["lights"]]
    if bright:
        glow(s, 640, 70, 230, lamp, .45 * bright)
    s.blit(*layer("chandelier"))
    for n, (x, y) in enumerate(CHANDELIER if bright else ()):
        twinkle = (.75 + .25 * math.sin(tick / 7 + n * 2)) * bright
        glow(s, x, y, 24, lamp, twinkle)
        s.fill((255, 240, 200), (x - round(14 * twinkle), y, round(28 * twinkle), 1), special_flags=pygame.BLEND_RGB_ADD)
        s.fill((150, 130, 100), (x, y - round(9 * twinkle), 1, round(18 * twinkle)), special_flags=pygame.BLEND_RGB_ADD)
    rng = random.Random(11)         # dust turning slowly in the lamplight
    for n in range(40):
        dx = (rng.uniform(160, 1120) + math.sin(tick / 60 + n) * 18) % 1280
        dy = 60 + (rng.uniform(0, 600) + tick * rng.uniform(.16, .44)) % 600
        glow(s, dx, dy, rng.choice((4, 4, 6)), (255, 208, 140), .9)
    daylight.street(s, tick)
    daylight.sun(sys.modules[__name__], s, tick)
    s.blit(*layer("vignette"))


def steam(s, x, y, tick, phase):
    for n in range(4):
        rise = (tick // 2 + n * 4 + phase) % 16
        glow(s, x + math.sin((rise + phase) / 2.5) * 4, y - rise * 2, 7, (210, 200, 210), 1 - rise / 16)


def dim(styles):
    """The empty cafe, soft and dark, behind setup and family menus."""
    def make():
        s = pygame.Surface(SIZE)
        room(s, 0, styles)
        counter_things(s, styles, 0, "Cafe Deckadia")
        finish(s, 0, styles)
        soft = pygame.transform.smoothscale(pygame.transform.smoothscale(s, (213, 133)), SIZE)
        soft.fill((92, 80, 100), special_flags=pygame.BLEND_RGB_MULT)
        return soft

    return made(("dim", tuple(sorted(styles.items())), clock.phase(), clock.season()), make)


def handheld_mark():
    """A little retro handheld that floats over someone you really met by passing."""
    def make():
        s = surf(19, 10)
        s.fill(INK, (1, 0, 17, 10)); s.fill(INK, (0, 2, 19, 6))
        s.fill((70, 74, 90), (1, 1, 17, 8))
        s.fill((120, 220, 210), (6, 2, 7, 5)); s.fill((220, 250, 240), (7, 3, 2, 1))
        s.fill(INK, (2, 3, 3, 1)); s.fill(INK, (3, 2, 1, 3))            # D-pad
        s.fill((240, 120, 130), (15, 2, 1, 1)); s.fill((250, 210, 90), (14, 4, 1, 1))
        s.set_at((3, 7), (170, 176, 190)); s.set_at((15, 7), (170, 176, 190))       # the sticks
        return s
    return ("handheld mark",), make


def mark_over(s, sx, head, factor, tick):
    """Bob it over a head; factor is screen pixels to one sprite pixel."""
    stand(s, *handheld_mark(), sx, head - 3 - (tick // 8 % 2) * 2, max(2.0, factor))
