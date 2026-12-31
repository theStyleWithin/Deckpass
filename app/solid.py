"""Furniture that stands in the room facing one way, with sides and a top.

People, plants and round tables still turn to face you. Anything with a front, a back and sides is
drawn here: its picture goes on the front face, and the rest is filled in around it.
"""
import math

import pygame

import state
from art import INK
from turns import FACES, facing, turn_of

# how deep each boxy piece is, front to back, in game points. What is not listed faces you.
DEPTH = {"fridge": 30, "oven": 34, "stove": 30, "sink": 28, "island": 40, "fireplace": 22, "arcade": 30,
         "aquarium": 22, "jukebox": 22, "shelf": 16, "easel": 5, "records": 24, "clock": 14, "haybale": 28,
         "surfboard": 4, "gelato": 26, "planter": 16, "signpost": 5, "potshelf": 16,
         "pinball": 36, "claw": 28, "hockey": 26, "racer": 34}

_shapes, _shaded = {}, {}


def shape(image):
    """(body left, body top, body right, side colour, plain back picture) read from a piece's picture."""
    if image not in _shapes:
        if len(_shapes) > 200:
            _shapes.clear()
            _shaded.clear()
        wide, high = image.get_size()
        rows = [(y, image.subsurface((0, y, wide, 1)).get_bounding_rect()) for y in range(high)]
        most = max(r.w for _, r in rows)
        body = [(y, r) for y, r in rows if r.w >= most * .7]
        top = body[0][0]
        left = sorted(r.x for _, r in body)[len(body) // 2] + 1          # inside the outline
        right = sorted(r.right for _, r in body)[len(body) // 2] - 1
        colour = pygame.transform.average_color(image, (left, top, right - left, high - top), True)[:3]
        back = image.copy()
        back.fill((0, 0, 0), special_flags=pygame.BLEND_RGB_MULT)
        back.fill(tint(colour, .82), special_flags=pygame.BLEND_RGB_MAX)
        for y in (top + (high - top) // 3, top + (high - top) * 2 // 3):     # the boards of its back
            line = back.subsurface((left, y, right - left, 1))
            line.fill((190, 190, 190), special_flags=pygame.BLEND_RGB_MULT)
        _shapes[image] = left, top, right, colour, back
    return _shapes[image]


def tint(colour, by):
    return tuple(min(255, int(c * by)) for c in colour)


class Piece:
    """Something to draw at its place among the other things: call it with the screen picture."""

    def __init__(self, screen, x, z, face):
        self.screen, self.x, self.z, self.face = screen, x, z, face
        self.right = face[1], -face[0]          # to the right of someone looking at its front

    def at(self, u, v):
        """The place u along the front and v out from the middle towards it."""
        return (self.x + self.right[0] * u + self.face[0] * v, self.z + self.right[1] * u + self.face[1] * v)

    def seen(self, u, v, out):
        """Is the camera on the outer side of the face through (u, v) that looks towards `out`?"""
        cx, cz = self.screen.view[:2]
        x, z = self.at(u, v)
        return (cx - x) * out[0] + (cz - z) * out[1] > 0

    def quad(self, corners, colour, edge=True):
        """A flat face from [(u, v, up)]. Left out if any of it is at the lens."""
        points = [self.screen.project(*self.at(u, v), up) for u, v, up in corners]
        if not all(p and p[2] > 8 for p in points):
            return
        flat = [(p[0], p[1]) for p in points]
        pygame.draw.polygon(self.screen.picture, colour, flat)
        if edge:
            pygame.draw.polygon(self.screen.picture, INK, flat, 1)

    def box(self, u0, u1, v0, v1, y0, y1, colour, edge=True):
        """A plain block, with only the faces you can see."""
        x_in, z_in = self.face
        for out, here, ends in (((x_in, z_in), (0, v1), ((u0, v1), (u1, v1))),
                                ((-x_in, -z_in), (0, v0), ((u1, v0), (u0, v0))),
                                (self.right, (u1, 0), ((u1, v1), (u1, v0))),
                                ((-self.right[0], -self.right[1]), (u0, 0), ((u0, v0), (u0, v1)))):
            if self.seen(*here, out):
                (a, b), (c, d) = ends
                shade = .95 if out == (x_in, z_in) else .62 if out[0] else .76
                self.quad(((a, b, y0), (c, d, y0), (c, d, y1), (a, b, y1)), tint(colour, shade), edge)
        if self.screen.view[2] > y1:
            self.quad(((u0, v0, y1), (u1, v0, y1), (u1, v1, y1), (u0, v1, y1)), tint(colour, 1.12), edge)


class Box(Piece):
    """A boxy piece: its picture on the front, a plain back, two sides and a top."""

    def __init__(self, screen, x, z, image, tall, depth, face, on_top=()):
        super().__init__(screen, x, z, face)
        self.image, self.tall, self.depth = image, tall, depth
        self.wide = tall * image.get_width() / image.get_height()
        self.on_top = on_top                    # [(picture, its height, how far along, how high)]

    def __call__(self, s):
        screen = self.screen
        at = screen.project(self.x, self.z)
        near = 46 if screen.mode != "third" else screen.clear_to()
        if not at or at[2] < near:              # against the lens it would hide the whole room
            return
        left, top, right, colour, back = shape(self.image)
        per = self.tall / self.image.get_height()
        u0, u1 = left * per - self.wide / 2, right * per - self.wide / 2
        v1 = self.depth / 2
        high = (self.image.get_height() - top) * per
        shade = int(255 * min(1, max(.5, 1.22 - at[2] / 620)) // 8 * 8)
        self.quad(((u0 - 3, -v1 - 3, 0), (u1 + 3, -v1 - 3, 0), (u1 + 3, v1 + 3, 0), (u0 - 3, v1 + 3, 0)),
                  (26, 14, 20), False)
        lit = tint(colour, shade / 255)
        for out, u in ((self.right, u1), ((-self.right[0], -self.right[1]), u0)):
            if self.seen(u, 0, out):
                side = tint(lit, .66)
                self.quad(((u, -v1, 0), (u, v1, 0), (u, v1, high), (u, -v1, high)), side)
                for y in (high * .34, high * .67):
                    self.quad(((u, -v1 + 3, y), (u, v1 - 3, y), (u, v1 - 3, y + 1.5), (u, -v1 + 3, y + 1.5)),
                              tint(side, .8), False)
        if screen.view[2] > high:
            self.quad(((u0, -v1, high), (u1, -v1, high), (u1, v1, high), (u0, v1, high)), tint(lit, 1.2))
        if self.seen(0, v1, self.face):
            self.picture(s, self.image, shade, self.at(-self.wide / 2, v1), self.at(self.wide / 2, v1))
        elif self.seen(0, -v1, (-self.face[0], -self.face[1])):
            self.picture(s, back, shade, self.at(self.wide / 2, -v1), self.at(-self.wide / 2, -v1))
        for image, tall, along, up in self.on_top:
            where = screen.project(*self.at(along, 0), up)
            if where and where[2] > 20:
                size = screen.lens / where[2]
                h = max(1, int(tall * size))
                big = pygame.transform.scale(image, (max(1, image.get_width() * h // image.get_height()), h))
                s.blit(big, big.get_rect(midbottom=(int(where[0]), int(where[1]))))

    def picture(self, s, image, shade, a, b):
        """A picture on an upright face from a to b, in true perspective, a column at a time."""
        if (image, shade) not in _shaded:
            if len(_shaded) > 400:
                _shaded.clear()
            lit = image.copy()
            lit.fill((shade, int(shade * .95), int(shade * .9)), special_flags=pygame.BLEND_RGB_MULT)
            _shaded[image, shade] = lit
        image = _shaded[image, shade]
        screen = self.screen
        cx, cz, height, yaw = screen.view
        fx, fz = math.sin(yaw), -math.cos(yaw)
        W, H = s.get_size()
        ex, ez = b[0] - a[0], b[1] - a[1]
        ends = [screen.project(*p) for p in (a, b)]
        if all(p and p[2] > 8 for p in ends):
            first, last = sorted(p[0] for p in ends)
        else:
            first, last = 0, W
        for u in range(max(0, int(first) // 2 * 2), min(W, int(last) + 2), 2):
            off = (u + 1 - W / 2) / screen.lens
            dx, dz = fx - fz * off, fz + fx * off
            cross = dx * ez - dz * ex
            if abs(cross) < 1e-6:
                continue
            t = ((a[0] - cx) * ez - (a[1] - cz) * ex) / cross
            along = ((a[0] - cx) * dz - (a[1] - cz) * dx) / cross
            if t <= 8 or not 0 <= along < 1:
                continue
            top = screen.horizon - screen.lens * (self.tall - height) / t
            foot = screen.horizon + screen.lens * height / t
            y0, y1 = max(0.0, top), min(float(H), foot)
            if y1 - y0 < 1:
                continue
            rows = image.get_height()
            v0 = min(rows - 1, int((y0 - top) / (foot - top) * rows))
            v1 = min(rows, max(v0 + 1, math.ceil((y1 - top) / (foot - top) * rows)))
            column = image.subsurface((int(along * image.get_width()), v0, 1, v1 - v0))
            s.blit(pygame.transform.scale(column, (2, int(y1 - y0) + 1)), (u, int(y0)))


class Chair(Piece):
    """Four legs, a seat and a back. `face` is the way whoever sits in it looks."""

    def __init__(self, screen, x, z, colour, face):
        super().__init__(screen, x, z, face)
        self.colour = colour

    def __call__(self, s):
        screen = self.screen
        at = screen.project(self.x, self.z)
        if not at or at[2] < (46 if screen.mode != "third" else screen.clear_to()):
            return
        shade = min(1, max(.5, 1.22 - at[2] / 620))
        wood, cushion = tint((112, 70, 42), shade), tint(self.colour, shade)
        self.quad(((-13, -12, 0), (13, -12, 0), (13, 12, 0), (-13, 12, 0)), (26, 14, 20), False)
        legs = [(u, v) for u in (-10, 10) for v in (-9, 9)]
        cx, cz = screen.view[:2]
        for u, v in sorted(legs, key=lambda p: -math.dist(self.at(*p), (cx, cz))):
            self.box(u - 2, u + 2, v - 2, v + 2, 0, 13, wood, False)
        parts = [lambda: self.box(-12, 12, -11, 11, 13, 18, cushion),
                 lambda: (self.box(-12, -8, -11, -7, 18, 46, wood), self.box(8, 12, -11, -7, 18, 46, wood),
                          self.box(-8, 8, -10, -8, 24, 43, cushion))]
        if not self.seen(0, -11, (-self.face[0], -self.face[1])):     # you see its front: the back goes first
            parts.reverse()
        for part in parts:
            part()


class Parcels(Piece):
    """The gifts: three wrapped boxes with ribbons, one stacked on the other two."""

    def __init__(self, screen, x, z, face):
        super().__init__(screen, x, z, face)

    def parcel(self, u0, u1, deep, low, high, colour):
        ribbon, mid = (250, 214, 112), (u0 + u1) / 2
        self.box(u0, u1, -deep, deep, low, high, colour)
        self.box(mid - 2.5, mid + 2.5, -deep - .8, deep + .8, low, high + .8, ribbon, False)

    def __call__(self, s):
        screen = self.screen
        at = screen.project(self.x, self.z)
        if not at or at[2] < (46 if screen.mode != "third" else screen.clear_to()):
            return
        shade = min(1, max(.5, 1.22 - at[2] / 620))
        self.quad(((-30, -12, 0), (30, -12, 0), (30, 12, 0), (-30, 12, 0)), (26, 14, 20), False)
        red = lambda: (self.parcel(-28, 0, 10, 0, 28, tint((206, 58, 74), shade)),
                       self.parcel(-16, 7, 8, 28, 48, tint((88, 164, 100), shade)))
        blue = lambda: self.parcel(3, 28, 9, 0, 21, tint((84, 132, 196), shade))
        cx, cz = screen.view[:2]
        for draw in sorted((red, blue), key=lambda d: -math.dist(self.at(-14 if d is red else 15, 0), (cx, cz))):
            draw()


class Crate(Piece):
    """The crate the off-duty doorman rests his mug on."""

    def __call__(self, s):
        screen = self.screen
        at = screen.project(self.x, self.z)
        if not at or at[2] < (46 if screen.mode != "third" else screen.clear_to()):
            return
        shade = min(1, max(.5, 1.22 - at[2] / 620))
        wood, slat = tint((158, 108, 62), shade), tint((112, 74, 44), shade)
        self.quad(((-11, -10, 0), (11, -10, 0), (11, 10, 0), (-11, 10, 0)), (26, 14, 20), False)
        for low, high, colour in ((0, 3, wood), (3, 4.5, slat), (4.5, 8, wood), (8, 9.5, slat), (9.5, 13, wood)):
            self.box(-9, 9, -8, 8, low, high, colour, False)
        self.box(-3, 3, -3, 3, 13, 20, tint((244, 240, 232), shade))
        self.box(-2, 2, -2, 2, 20, 20.5, tint((96, 60, 40), shade), False)


def ring(rx, rz, square=False):
    """A flat shape about the middle: an oval of sixteen sides, or a rectangle."""
    if square:
        return [(-rx, -rz), (rx, -rz), (rx, rz), (-rx, rz)]
    return [(rx * math.cos(n * math.pi / 8), rz * math.sin(n * math.pi / 8)) for n in range(16)]


class Round(Piece):
    """Shared by what is built from flat shapes stacked up: tables and pots."""

    def __init__(self, screen, x, z):
        super().__init__(screen, x, z, (0, 1))

    def near_enough(self):
        at = self.screen.project(self.x, self.z)
        if not at or at[2] < (46 if self.screen.mode != "third" else self.screen.clear_to()):
            return None
        return min(1, max(.5, 1.22 - at[2] / 620))

    def wall(self, low, high, bottom, top, colour):
        """The sides between two shapes of the same number of corners, those you can see."""
        for i in range(len(low)):
            j = (i + 1) % len(low)
            (au, av), (bu, bv) = top[i], top[j]
            mu, mv = (au + bu) / 2, (av + bv) / 2
            wide, deep = max(abs(u) for u, _ in top), max(abs(v) for _, v in top)
            out = (mu / (wide * wide), mv / (deep * deep))
            if not self.seen(mu, mv, out):
                continue
            facing_us = out[1] / (math.hypot(*out) or 1)
            self.quad(((low[i][0], low[i][1], bottom), (low[j][0], low[j][1], bottom), (bu, bv, high), (au, av, high)),
                      tint(colour, .72 + .22 * facing_us), False)

    def lid(self, shape_, up, colour, edge=True):
        if self.screen.view[2] > up:
            self.quad([(u, v, up) for u, v in shape_], colour, edge)


SQUARE_TOPS = ("square", "bench", "cloth", "picnic", "gold", "night")
TOP, THICK = 32, 5          # how high a table stands, and how thick its top is
# the set size of a table top, half across and half front to back: what is drawn is what you can stand on,
# a short step across as a real table would be
ROUND_TOP, SQUARE_TOP = (35, 25), (33, 22)
_looks = {}


class Table(Round):
    """A table with a real top, rim, stem and foot, wearing its own picture's surface."""

    def __init__(self, screen, x, z, image, kind, items=()):
        super().__init__(screen, x, z)
        self.image, self.kind, self.items = image, kind, items

    def look(self):
        if self.image not in _looks:
            if len(_looks) > 100:
                _looks.clear()
            box = self.image.get_bounding_rect()
            mid = self.image.get_width() // 2
            face = self.image.subsurface((box.x + 1, box.y + 1, box.w - 2, int(box.h * .54))).copy()
            _looks[self.image] = (face, *(self.image.get_at((mid, box.y + int(box.h * k)))[:3]
                                          for k in (.64, .78, .93)),
                                  pygame.transform.average_color(face, consider_alpha=True)[:3])
        return _looks[self.image]

    def __call__(self, s):
        screen = self.screen
        shade = self.near_enough()
        if shade is None:
            return
        face, rim, stem, foot, plain = self.look()
        rim, stem, foot, plain = (tint(c, shade) for c in (rim, stem, foot, plain))
        square = self.kind in SQUARE_TOPS
        top = ring(*SQUARE_TOP, True) if square else ring(*ROUND_TOP)
        self.lid(ring(26, 17), 0, (26, 14, 20), False)
        if self.kind == "barrel":
            body = ring(23, 17)
            self.wall(body, TOP - THICK, 0, body, stem)
            for up in (6, 18):
                self.wall(body, up + 3, up, body, (52, 44, 48))
        else:
            base = ring(14, 10)
            self.wall(base, 3, 0, base, foot)
            self.lid(base, 3, tint(foot, 1.15))
            post = ring(5, 4)
            self.wall(post, TOP - THICK, 3, post, stem)
        self.wall(top, TOP, TOP - THICK, top, rim)
        if screen.view[2] > TOP:
            points = [screen.project(*self.at(u, v), TOP) for u, v in top]
            if all(p and p[2] > 8 for p in points):
                self.surface(screen.picture, face, plain, [(p[0], p[1]) for p in points], shade)
        if self.items:
            screen.put_things(s, self.x, self.z, self.items)

    def surface(self, s, face, plain, points, shade):
        """The picture of the table top, laid over its shape."""
        pygame.draw.polygon(s, plain, points)
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        left, top = int(min(xs)), int(min(ys))
        wide, high = int(max(xs)) - left + 1, int(max(ys)) - top + 1
        if 2 <= wide <= 700 and 2 <= high <= 500:
            skin = pygame.transform.scale(face, (wide, high)).convert_alpha()
            lit = int(255 * shade)
            skin.fill((lit, int(lit * .95), int(lit * .9)), special_flags=pygame.BLEND_RGB_MULT)
            mask = pygame.Surface((wide, high), pygame.SRCALPHA)
            pygame.draw.polygon(mask, (255, 255, 255, 255), [(x - left, y - top) for x, y in points])
            skin.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            s.blit(skin, (left, top))
        pygame.draw.polygon(s, INK, points, 1)


POT_ROWS = {"succulent": 11, "bonsai": 13, "blossom": 12, "palm": 13}


class Potted(Round):
    """A plant: a real pot, with the leaves standing in it and turning to face you."""

    def __init__(self, screen, x, z, image, tall, kind):
        super().__init__(screen, x, z)
        self.image, self.tall, self.kind = image, tall, kind

    def __call__(self, s):
        screen = self.screen
        shade = self.near_enough()
        if shade is None:
            return
        box = self.image.get_bounding_rect()
        rows = min(POT_ROWS.get(self.kind, 15), box.h - 4)
        per = self.tall / self.image.get_height()
        rim_row = box.bottom - rows + 2
        wide = self.image.subsurface((0, rim_row, self.image.get_width(), 1)).get_bounding_rect().w
        radius, high = max(8, wide * per / 2), (rows - 1) * per * .9
        colour = tint(self.image.get_at((self.image.get_width() // 2, box.bottom - 5))[:3], shade)
        low, top = ring(radius * .72, radius * .6), ring(radius, radius * .84)
        lip = ring(radius + 2, radius * .84 + 2)
        self.lid(ring(radius + 1, radius * .7), 0, (26, 14, 20), False)
        self.wall(low, high - 4, 0, top, colour)
        self.wall(lip, high, high - 4, lip, tint(colour, 1.18))
        self.lid(lip, high, tint(colour, 1.28))
        self.lid(ring(radius - 3, radius * .84 - 3), high + .1, tint((74, 52, 40), shade), False)
        where = screen.project(self.x, self.z, high - 1)
        if where and where[2] > 20:
            leaves = self.image.subsurface((0, 0, self.image.get_width(), rim_row - 1))
            size = screen.lens / where[2]
            h = int((rim_row - 1) * per * size)
            if 2 <= h <= 1100:
                big = pygame.transform.scale(leaves, (max(1, leaves.get_width() * h // leaves.get_height()), h))
                lit = int(255 * shade)
                big.fill((lit, int(lit * .95), int(lit * .9)), special_flags=pygame.BLEND_RGB_MULT)
                s.blit(big, big.get_rect(midbottom=(int(where[0]), int(where[1]))))


def over_top(kind, x, z):
    """A test for ledges(): is (px, pz) above the top of a table of this kind standing at (x, z)?"""
    if kind in SQUARE_TOPS:
        wide, deep = SQUARE_TOP
        return lambda px, pz: abs(px - x) <= wide and abs(pz - z) <= deep
    wide, deep = ROUND_TOP
    return lambda px, pz: ((px - x) / wide) ** 2 + ((pz - z) / deep) ** 2 <= 1


def footing(kind, turn):
    """(half width, half depth) of floor a piece takes up, for walking round it. None for what you walk over."""
    name, _, half, *_, category = state.ITEMS[kind]
    if kind in state.RUGS or kind == "catbed" or category == "tables":
        return None
    if category == "plants":
        return 13, 10
    if kind in SOFAS:
        wide, deep = SOFAS[kind][0], 14
    else:
        wide, deep = min(half, 18), min(DEPTH.get(kind, 20) / 2, 16)
    return (deep, wide) if (turn or 0) % 2 else (wide, deep)


def obstacle(piece):
    """A ledge nothing can climb: (height, test), or None. Never in the way round the counter."""
    x, y = piece["x"], piece.get("plan_y", piece["y"])
    feet = footing(piece["kind"], piece.get("turn"))
    if not feet or state.keep_way("oak", x, y) != (x, y):
        return None
    rx, rz = feet
    return 999, lambda px, pz, x=x, z=piece["y"]: ((px - x) / (rx + 5)) ** 2 + ((pz - z) / (rz + 4)) ** 2 < 1


# ---- turning ----------------------------------------------------------------
def side_view(image, deep):
    """A boxy piece seen end on, its front towards the right."""
    left, top, right, colour, _ = shape(image)
    high = image.get_height() - top
    wide = max(6, round(deep))
    out = pygame.Surface((image.get_width(), image.get_height()), pygame.SRCALPHA)
    x = (image.get_width() - wide) // 2
    out.fill(INK, (x - 1, top - 1, wide + 2, high + 1))
    out.fill(tint(colour, .72), (x, top, wide, high - 1))
    out.fill(tint(colour, 1.2), (x, top, wide, 3))
    for y in (top + high // 3, top + high * 2 // 3):
        out.fill(tint(colour, .55), (x + 2, y, wide - 6, 1))
    out.blit(image, (x + wide - 3, top), (right - 3, top, 3, high - 1))         # an edge of its front
    return out


SOFAS = {"couch": (44, 1), "lounger": (22, 1)}      # half its width in the room, and arms


class Sofa(Piece):
    """A couch or lounge chair you can walk round: a base, a back and two arms."""

    def __init__(self, screen, x, z, colour, face, half):
        super().__init__(screen, x, z, face)
        self.colour, self.half = colour, half

    def __call__(self, s):
        screen = self.screen
        at = screen.project(self.x, self.z)
        if not at or at[2] < (46 if screen.mode != "third" else screen.clear_to()):
            return
        shade = min(1, max(.5, 1.22 - at[2] / 620))
        cloth, wood, w = tint(self.colour, shade), tint((96, 62, 40), shade), self.half
        self.quad(((-w - 3, -17, 0), (w + 3, -17, 0), (w + 3, 17, 0), (-w - 3, 17, 0)), (26, 14, 20), False)
        cx, cz = screen.view[:2]
        for u, v in sorted([(u, v) for u in (-w + 4, w - 4) for v in (-10, 10)],
                           key=lambda p: -math.dist(self.at(*p), (cx, cz))):
            self.box(u - 2, u + 2, v - 2, v + 2, 0, 6, wood, False)
        back = lambda: self.box(-w, w, -15, -7, 6, 40, tint(cloth, .86))
        seat = lambda: self.box(-w + 7, w - 7, -7, 14, 6, 19, cloth)
        arms = [lambda u=u: self.box(u - 4, u + 4, -7, 15, 6, 27, tint(cloth, 1.08)) for u in (-w + 4, w - 4)]
        arms.sort(key=lambda arm: -math.dist(self.at(arm.__defaults__[0], 0), (cx, cz)))
        middle = [arms[0], seat, arms[1]]
        behind = self.seen(0, -15, (-self.face[0], -self.face[1]))
        for part in middle + [back] if behind else [back] + middle:
            part()


def turned(sprite, kind, turn):
    """A (key, make) sprite as seen on the flat screens, turned. `turn` None: as it was drawn."""
    name, make = sprite
    if not turn:
        return sprite

    if kind in SOFAS:
        import furniture
        paint = name[2]
        return ("turned", name, turn), lambda: furniture.sofa(kind, paint, turn)

    def again():
        image = make()
        if kind in DEPTH:
            if turn == 2:
                return shape(image)[4]
            side = side_view(image, DEPTH[kind] * image.get_height() / 100 + 4)
            return side if turn == 1 else pygame.transform.flip(side, True, False)
        return pygame.transform.flip(image, True, False) if turn % 2 else image

    return ("turned", name, kind, turn), again
