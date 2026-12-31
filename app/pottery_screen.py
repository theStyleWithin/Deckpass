"""The pottery on screen: the wheel, the shelf and the weekly auction. Calm: big buttons, plain words, no clock."""
import datetime
import math
import textwrap
import random
import time

import pygame

import art
import auction
import clock
import hd
import pottery
import townsfolk
import vista
from art import BTN, CREAM, GOLD, GREEN, INK, ROSE, TEAL, WHITE, WOOD, WOOD_D, WOOD_L, center, rect, text
from ui import View

CX, BASE, TALL = 250, 310, 190      # the pot on the wheel: middle, foot and size
CLAY_AREA = pygame.Rect(100, 84, 300, 250)
SIDE = 486                          # the slim panel of buttons on the right
VIEW, HORIZON = .35, 180            # out on the patio, looking at the falls
SETTLE = .8                         # seconds after the last change before the pot is saved
NUDGE = .02                         # one press of WIDER or NARROWER
LIFT = .03                          # one press of TALLER or SHORTER
HOLD = .25                          # seconds held before the clay keeps moving by itself
SLOW, FAST = .12, .6                # widths a second: as a hold starts, and at full speed
SPEED_UP = 1.2                      # seconds from SLOW to FAST
EASE = 16.0                         # how quickly the drawn pot catches up with the clay
BRUSH_PACE = (.25, .07)             # a held direction moves the brush sooner and faster than a menu
MIDDLE, MOVED = 4, 6                # one hand: a press this near the middle waits for this much pull to pick a side
DEAD = 10                           # and the hovering hand keeps its side this near the middle
ARM = .4                            # seconds before FIRE IT takes a press, so a double one cannot fire
LIMITS = ("AS WIDE AS IT GOES THERE", "AS NARROW AS IT GOES THERE", "AS TALL AS IT GOES", "AS SHORT AS IT GOES")
KEYS = {"a": (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE), "l": (pygame.K_q,), "r": (pygame.K_e,)}
UNDOS = 200
PAGE = 8                            # pots to a page of the shelf
BRUSHES = (("small", "SMALL"), ("big", "BIG"), ("ring", "RING"), ("stripe", "STRIPE"),
           ("dots", "DOTS"), ("erase", "ERASER"))
STICK_SIZE, STICK_FOOT = 230, 298   # the pot being decorated: how big, and where it stands
CRATE = 4                           # pots to a page of the crate
FIRING = 4.0                        # seconds in the kiln
SKIN = (214, 164, 124)

WIDE, DEEP = .44, .8                # half the width and the height of the biggest pot, per unit of size
ROUND = .16                         # how far we look down on it: a circle's depth for its half width
WRAP = math.asin(.9)                # paint squares narrow toward the sides, as round a real pot
_pots = {}


def _light(x, y, z):
    n = math.sqrt(x * x + y * y + z * z)
    return x / n, y / n, z / n


LAMP = _light(-.55, .5, .67)                            # from above on the left
GLINT = _light(LAMP[0], LAMP[1], LAMP[2] + 1)
FACETS = [math.sin(math.pi * (i / 20 - .5)) for i in range(21)]       # shading changes here, across the pot
COLUMNS = [math.sin(WRAP * (2 * i / pottery.COLS - 1)) / .9 for i in range(pottery.COLS + 1)]


def column(u):
    """The paint column at u, -1 the left side to 1 the right."""
    turn = math.asin(max(-1.0, min(1.0, u)) * .9) / WRAP
    return min(pottery.COLS - 1, max(0, int((turn + 1) / 2 * pottery.COLS)))


class Form:
    """Where a pot's surface is when drawn: cx, base_y its foot, size the biggest it could be."""

    def __init__(self, pot, cx, base_y, size):
        rings = pottery.RINGS
        shape = pot["shape"]
        self.cx, self.size = cx, size
        self.tall = max(3, round(pot.get("height", 1.0) * size * DEEP))
        half = []
        for row in range(self.tall):                    # from the foot up, a smooth curve through the rings
            at = min(rings - 1, max(0, (row + .5) / self.tall * rings - .5))
            i = int(at)
            f = at - i
            p0, p1, p2, p3 = (shape[min(rings - 1, max(0, i + d))] for d in (-1, 0, 1, 2))
            v = p1 + .5 * f * (p2 - p0 + f * (2 * p0 - 5 * p1 + 4 * p2 - p3 + f * (3 * (p1 - p2) + p3 - p0)))
            # hand-thrown: swells a touch here and there
            swell = 1 + pot.get("wobble", 0.0) * .11 * math.sin(row / self.tall * 13 + pot.get("seed", 0) * 1.7)
            half.append(max(1.0, min(1.0, max(pottery.LOW, v)) * size * WIDE * swell))
        if pot.get("lip") == 2:                         # flared
            start = self.tall * .82
            for row in range(int(start), self.tall):
                half[row] += size * .07 * ((row - start) / max(1, self.tall - 1 - start)) ** 2
        self.half = [round(w) or 1 for w in half]
        self.stand = round(size * (0, .035, .11, .06)[pot.get("foot", 0)])
        self.floor = base_y - round(self.half[0] * ROUND)               # where the front of the foot rests
        self.base = self.floor - self.stand                             # the body's sides at the foot
        lean = pot.get("wobble", 0.0) * size * .06                      # and leans off true as it rises
        seed = pot.get("seed", 0)
        self.shift = [round(lean * math.sin(row / self.tall * 5.5 + seed) * min(1, row / self.tall * 3))
                      for row in range(self.tall)]

    def point(self, up, u):
        """The screen place `up` pixels up the pot, at u across it."""
        row = min(self.tall - 1, max(0, int(up)))
        w = self.half[row]
        return (self.cx + self.shift[row] + u * w, self.base - up + w * ROUND * math.sqrt(max(0, 1 - u * u)))

    def find(self, x, y):
        """(pixels up, u) for a place on the screen. Either may be off the pot."""
        up = self.base - y
        for _ in range(4):
            row = min(self.tall - 1, max(0, int(up)))
            w = self.half[row]
            u = (x - self.cx - self.shift[row]) / w
            up = self.base - y + w * ROUND * math.sqrt(max(0, 1 - u * u))
        return up, u


def draw_pot(surface, pot, cx, base_y, height, keep=True):
    """A pot standing on (cx, base_y). `height` is the room a biggest pot takes, so any size keeps its shape."""
    key = (tuple(pot["shape"]), pot.get("height", 1.0), pot.get("lip", 0), pot.get("foot", 0),
           pot.get("handles", 0), tuple(pot["bands"]), pot.get("paint") or "", height,
           pot.get("wobble", 0.0), pot.get("seed", 0), str(pot.get("stickers", "")))
    image = _pots.get(key)
    if image is None:                                   # drawn once, then copied
        if len(_pots) > 150:
            _pots.clear()
        image = pygame.Surface((int(height * 1.3) + 8, int(height * 1.3) + 8), pygame.SRCALPHA)
        form = Form(pot, image.get_width() // 2, image.get_height() - 4, height)
        _render(image, pot, form)
        for which, up, across in pot.get("stickers", ()):
            draw_sticker(image, form, which, up, across)
        if keep:                                        # not the in-between shapes while it moves
            _pots[key] = image
    surface.blit(image, (cx - image.get_width() // 2, base_y - image.get_height() + 4))


def draw_sticker(surface, form, which, up, across):
    """A passport sticker on the pot, narrower the further round the side it is."""
    import passport
    if which not in passport.CATALOGUE:
        return
    turn = max(.35, math.sqrt(max(0.0, 1 - across * across)))
    full = min(form.size * .3, max(form.half) * 1.2, form.tall * .7 * passport.WIDE / passport.HIGH)
    wide, high = round(full * turn), round(full * passport.HIGH / passport.WIDE)
    if wide >= 4 and high >= 3:
        image = pygame.transform.smoothscale(passport.picture(which), (wide, high))
        x, y = form.point(up * form.tall, across)
        y = max(form.base - form.tall + high / 2, min(form.floor - high / 2, y))     # all of it on the pot
        surface.blit(image, image.get_rect(center=(round(x), round(y))))


def draw_stars(s, cx, cy, n):
    """A row of n little gold stars about (cx, cy)."""
    for i in range(n):
        x = cx + (i - (n - 1) / 2) * 17
        points = [(x + math.sin(k * math.pi / 5) * (8 if k % 2 == 0 else 3.6),
                   cy - math.cos(k * math.pi / 5) * (8 if k % 2 == 0 else 3.6)) for k in range(10)]
        pygame.draw.polygon(s, GOLD, points)
        pygame.draw.polygon(s, INK, points, 1)


def _tone(colour, nx, ny, nz):
    """A colour under the lamp, in a few clear steps, with the glaze's shine."""
    k = .56 + .66 * max(0, nx * LAMP[0] + ny * LAMP[1] + nz * LAMP[2])
    if nx > .85:
        k += .1                                         # light thrown back on the far edge
    shade = art._shade(colour, round(k * 14) / 14)
    shine = max(0, nx * GLINT[0] + ny * GLINT[1] + nz * GLINT[2]) ** 28
    mix = .7 if shine > .75 else .32 if shine > .3 else 0
    if colour == pottery.COLOURS[0][1]:
        mix *= .25                                      # bare clay is not glazed
    return tuple(int(c + (255 - c) * mix) for c in shade)


def _render(s, pot, form):
    cx, size, tall, half = form.cx, form.size, form.tall, form.half
    bands, paint, cols = pot["bands"], pot.get("paint") or "", pottery.COLS
    foot, lip = pot.get("foot", 0), pot.get("lip", 0)
    clay = pottery.COLOURS[0][1]

    def colour_at(row, u):
        if paint:
            mark = paint[row * pottery.ROWS // tall * cols + column(u)]
            if mark != ".":
                return pottery.COLOURS[pottery.MARKS.index(mark)][1]
        return pottery.COLOURS[bands[min(pottery.BANDS - 1, row * pottery.BANDS // tall)]][1]

    # a soft shadow to stand on
    wide = max(half[0], half[tall // 2] * 2 // 3)
    pygame.draw.ellipse(s, (60, 36, 30, 70), (cx - wide - 2, form.floor - wide // 6, wide * 2 + size // 8, wide // 3 + 3))
    thick = max(2, size // 17)
    for side in ((), (1,), (1, -1))[pot.get("handles", 0)]:            # behind the body, so the roots hide
        high, low = int(tall * .78), int(tall * .3)
        out = max(half[low:high + 1]) + size * .13
        a, d = form.point(high, side * .93), form.point(low, side * .93)
        hx = cx + form.shift[min(tall - 1, high)]
        b, c = (hx + side * out, a[1] - size * .05), (hx + side * out, d[1])
        curve = [tuple((1 - t) ** 3 * a[i] + 3 * t * (1 - t) ** 2 * b[i] + 3 * t * t * (1 - t) * c[i] + t ** 3 * d[i]
                       for i in (0, 1)) for t in (n / 14 for n in range(15))]
        coat = colour_at(min(tall - 1, int(tall * .6)), side * .9)
        for colour, r in ((INK, thick / 2 + 1), (art._shade(coat, .72 if side > 0 else .95), thick / 2),
                          (art._shade(coat, 1.15), thick / 5)):
            for p, q in zip(curve, curve[1:]):
                pygame.draw.line(s, colour, p, q, max(1, round(r * 2)))
                pygame.draw.circle(s, colour, q, r)
    w0, floor = half[0], form.floor
    if foot == 1:                                       # a ring to sit on
        box = pygame.Rect(cx - w0 * 4 // 5, floor - form.stand - 1, w0 * 8 // 5, form.stand + 1)
        s.fill(art._shade(clay, .7), box)
        pygame.draw.ellipse(s, art._shade(clay, .7), (box.x, floor - box.w // 12, box.w, box.w // 6 + 1))
        pygame.draw.arc(s, INK, (box.x, floor - box.w // 12, box.w, box.w // 6 + 1), math.pi, math.tau, 1)
    elif foot == 2:                                     # a stem and a round base
        stem, disc = max(1, w0 // 3), max(3, w0 * 4 // 5)
        s.fill(art._shade(clay, .85), (cx - stem, floor - form.stand, stem * 2, form.stand + w0 // 8))
        s.fill(art._shade(clay, 1.1), (cx - stem, floor - form.stand, max(1, stem // 2), form.stand))
        for dy, k in ((0, .7), (-max(1, size // 40), 1.0)):
            box = (cx - disc, floor - disc // 6 + dy, disc * 2, disc // 3 + 2)
            pygame.draw.ellipse(s, art._shade(clay, k), box)
            pygame.draw.ellipse(s, INK, box, 1)
        s.fill(art._shade(clay, .85), (cx - stem, floor - form.stand, stem * 2, form.stand - disc // 10))
    elif foot == 3:                                     # little paws
        r = max(2, size // 22)
        for n in (-1, 1, 0):
            at = (cx + n * w0 * 2 // 3, floor - r + (r // 2 if not n else -r // 3))
            pygame.draw.circle(s, art._shade(clay, .8), at, r)
            pygame.draw.circle(s, INK, at, r, 1)
    edge = max(1, size // 100)
    grooves = max(4, size // 18)                        # rings left by the potter's fingers
    specks = random.Random(pot.get("seed", 0))          # and flecks in the clay, the same every time
    for row, w in enumerate(half):
        mid = cx + form.shift[row]
        below, above = max(0, row - 5), min(tall - 1, row + 5)
        slope = (half[above] - half[below]) / max(1, above - below)
        norm = math.sqrt(1 + slope * slope)
        cuts = FACETS
        if paint and paint[row * pottery.ROWS // tall * cols:][:cols].strip("."):
            cuts = sorted(set(FACETS + COLUMNS[1:-1]))
        sag, y = w * ROUND, form.base - 1 - row
        for a, b in zip(cuts, cuts[1:]):
            u = (a + b) / 2
            x0, x1 = round(a * w), round(b * w)
            if x1 <= x0:
                continue
            front = math.sqrt(1 - u * u)
            tone = _tone(colour_at(row, u), u / norm, -slope / norm, front / norm)
            if size >= 60 and row % grooves == 0:
                tone = art._shade(tone, .82)
            elif size >= 60 and row % grooves == 1:
                tone = art._shade(tone, 1.12)
            s.fill(tone, (mid + x0, y + round(sag * front), x1 - x0, 2 if row else 1))
        under = half[row - 1] if row else 0
        over = half[row + 1] if row + 1 < tall else w
        step = min(w, max(edge, w - min(under, over))) if row else edge
        if size >= 60 and specks.random() < .45:
            u = specks.uniform(-.85, .85)
            at = (mid + round(u * w), y + round(sag * math.sqrt(1 - u * u)))
            if 0 <= at[0] < s.get_width() and 0 <= at[1] < s.get_height():
                s.fill(art._shade(s.get_at(at)[:3], .72), (at, (1 + size // 170,) * 2))
        s.fill(INK, (mid - w - 1, y, step + 1, 2))
        s.fill(INK, (mid + w - step, y, step + 1, 2))
    for x in range(-w0, w0 + 1):                        # the curve of the foot
        s.fill(INK, (cx + form.shift[0] + x, form.base - 1 + round(w0 * ROUND * math.sqrt(1 - (x / w0) ** 2)), 1, edge + 1))
    _mouth(s, form, lip, colour_at(tall - 1, 0))


def _mouth(s, form, lip, coat):
    cx, size, rim = form.cx + form.shift[-1], form.size, form.half[-1]
    y, sag = form.base - form.tall, max(2, rim * ROUND)
    thick = max(1, size // 60) * (3 if lip == 1 else 1)
    wave = max(1, size // 45) if lip == 3 else 0

    def ring(r, deep, dy=0):
        return [(cx + r * math.cos(a), y + dy + deep * math.sin(a) + wave * math.sin(a * 8))
                for a in (math.tau * n / 48 for n in range(48))]

    outer = rim + (thick // 2 + 1 if lip == 1 else 0)
    if lip == 4:                                        # a spout to pour from, on the left
        beak = [(cx - outer + 2, y - sag * .6), (cx - outer - size * .1, y - sag * .5 - size * .035),
                (cx - outer + 3, y + sag * .8 + size * .03)]
        pygame.draw.polygon(s, art._shade(coat, 1.1), beak)
        pygame.draw.lines(s, INK, False, beak, 1)
    pygame.draw.polygon(s, _tone(coat, -.2, .8, .56), ring(outer, sag + thick / 2))
    pygame.draw.polygon(s, INK, ring(outer, sag + thick / 2), 1)
    inner, deep = rim - thick - 1, sag - thick / 2
    if inner > 1 and deep >= 1:                         # inside: lit on the far wall, dark at the front
        pygame.draw.polygon(s, art._shade(coat, .72), ring(inner, deep))
        pygame.draw.polygon(s, art._shade(coat, .42), ring(inner * .9, deep * .72, deep * .28))
        pygame.draw.polygon(s, INK, ring(inner, deep), 1)
    if size >= 40 and rim > 4:
        pygame.draw.arc(s, (255, 250, 236), (cx - outer + 2, y - sag, outer * 2 - 4, sag * 2 + thick // 2),
                        math.pi * 1.1, math.pi * 1.35, 1)


def padlock(s, x, y):
    pygame.draw.arc(s, GOLD, (x + 1, y, 7, 10), 0, math.pi, 2)
    s.fill(GOLD, (x, y + 5, 9, 7))
    s.fill(INK, (x + 4, y + 7, 1, 3))


class PotteryScreen(View):
    def __init__(self, app, back):
        super().__init__()
        self.app, self.back = app, back
        self.ring, self.colour, self.brush = pottery.RINGS // 2, 4, "big"
        self.row, self.col = pottery.ROWS // 2, pottery.COLS // 2      # the brush, on the pot
        self.on_buttons = False                         # painting: are the arrows on the buttons?
        self.more = False                               # shaping: the panel of ready shapes and trimmings
        self.undos, self.drag, self.page, self.shown = [], None, 0, None
        self.side = 1                                   # which side of the pot a single hand works on
        self.aim = None                                 # where it was pressed, while the side is still open
        self.flow = None                                # a button held down, still shaping
        self.held_box = None                            # the on-screen button the mouse holds
        self.stroke = None                              # A held down, still painting: the pot before it
        self.rolled = (0.0, None, None)                 # the last notch of the scroll wheel
        self.soft, self.beat = None, 0.0                # the pot as drawn, easing toward the clay
        self.entered = 0.0                              # when this step of the pot began
        self.sold, self.turn, self.since = [], 0, 0.0
        self.want = None                                # the button to outline next draw
        self.yaw, self.z = VIEW, 200.0                  # where you sit, for the sound of the falls
        self.view = "shape"
        self.draft()
        self.seen, self.changed = repr(self.data["draft"]), 0.0

    # ---- the saved pots -----------------------------------------------------
    @property
    def data(self):
        return self.app.cafe.data["pottery"]

    def draft(self):
        if self.data["draft"] is None:
            self.data["draft"] = pottery.new_pot()
        return self.data["draft"]

    def today(self):
        return datetime.date(*clock.now()[:3])

    def find(self, key):
        return next((p for p in self.data["pots"] if p["id"] == key), None)

    def go(self, view, want=None):
        self.view, self.want, self.drag, self.note = view, want, None, ""
        self.flow = self.stroke = None
        self.more, self.entered = False, time.monotonic()
        self.focus = 0

    def leave(self):
        self.release()
        self.app.save()                                 # an unfinished pot stays on the wheel
        self.app.screen = self.back

    # ---- shaping and painting -------------------------------------------------
    def snapshot(self):
        return pottery.snapshot(self.draft())

    def remember(self, before):
        if before != self.snapshot():
            self.undos = self.undos[1 - UNDOS:] + [before]

    def undo(self):
        if not self.undos:
            self.note = "NOTHING TO UNDO"
            return
        self.draft().update(self.undos.pop())

    def change(self, how, *args):
        """Do something to the pot, so that UNDO can take it back."""
        before = self.snapshot()
        how(self.draft(), *args)
        if before != self.snapshot():
            self.note = ""
        self.remember(before)

    def limit(self, kind, sign):
        """True, and says so, if the clay will not go any further that way."""
        pot = self.draft()
        if kind == "wider":
            value, low, high, first = pot["shape"][self.ring], pottery.LOW, pottery.HIGH, 0
        else:
            value, low, high, first = pot["height"], pottery.SHORT, pottery.TALLEST, 2
        stuck = value >= high if sign > 0 else value <= low
        if stuck:
            self.note = LIMITS[first + (sign < 0)]
        elif self.note in LIMITS:
            self.note = ""
        return stuck

    def widen(self, amount):
        pot = self.draft()
        trial = dict(pot, shape=list(pot["shape"]))
        pottery.push(trial, self.ring, amount)
        if trial["shape"] != pot["shape"]:              # nothing moves: no rougher, and no UNDO step
            self.change(pottery.push, self.ring, amount)
        self.limit("wider", amount)

    def raise_up(self, sign):
        height = self.draft()["height"]
        if height < pottery.TALLEST if sign > 0 else height > pottery.SHORT:
            self.change(pottery.stretch, LIFT * sign)
        self.limit("taller", sign)

    # ---- holding a button ---------------------------------------------------
    def down(self, action):
        """Is a button or key that does this still held?"""
        keys = pygame.key.get_pressed()
        return self.app.held(action) or any(keys[k] for k in KEYS[action])

    def hold(self, kind, sign, source):
        """The press has been made; keep going while `source` stays down. One UNDO takes it all back."""
        self.flow = [kind, sign, source, 0.0]

    def still(self, source):
        if source == "mouse":
            return True                                 # until release, or the pointer leaves the button
        if source in KEYS:
            return self.down(source)
        return self.app.held_way == source              # a stick, D-pad or arrow key

    def tilt(self):
        """How far the stick is pushed, 1 for a D-pad or key: a light touch shapes slowly."""
        if not self.app.stick_way:                      # a resting stick must not slow the D-pad or keys
            return 1.0
        far = max((abs(pad.get_axis(pygame.CONTROLLER_AXIS_LEFTX)) / 32767 for pad in self.app.pads.values()),
                  default=0)
        return .4 + .6 * min(1.0, max(0.0, (far - .5) / .45)) if far > .4 else 1.0

    def flow_on(self, dt):
        if not self.flow:
            return
        kind, sign, source, held = self.flow
        if self.view != "shape" or self.more or not self.still(source):
            self.flow = None
            return
        self.flow[3] = held = held + dt
        if held < HOLD or self.limit(kind, sign):
            return
        speed = SLOW + (FAST - SLOW) * min(1.0, (held - HOLD) / SPEED_UP) ** 2
        if isinstance(source, tuple):
            speed *= self.tilt()
        if kind == "wider":
            pottery.push(self.draft(), self.ring, sign * speed * dt)
        else:
            pottery.stretch(self.draft(), sign * speed * dt)

    @property
    def repeat_pace(self):
        """(wait, every) for a held direction, or None for the usual."""
        return BRUSH_PACE if self.view == "paint" and not self.on_buttons else None

    @property
    def handling(self):
        """Something is being held: worth drawing at full speed."""
        return self.drag is not None or self.flow is not None

    # ---- the pot as drawn ---------------------------------------------------
    def ease(self, dt):
        """Let the drawn pot and hands glide after the clay instead of jumping to it."""
        pot = self.draft()
        goal = list(pot["shape"]) + [pot["height"], pot.get("wobble", 0.0), float(self.ring)]
        if self.soft is None or self.soft[0] != pot["id"] or dt > .5:       # another pot, or back after a while
            self.soft = (pot["id"], goal)
            return
        k = 1 - math.exp(-EASE * min(dt, .05))
        self.soft = (pot["id"], [g if abs(g - v) < .004 else v + (g - v) * k for v, g in zip(self.soft[1], goal)])

    def pose(self):
        """(the pot as drawn, whether it has arrived)."""
        pot = self.draft()
        if self.soft is None or self.soft[0] != pot["id"]:
            return pot, True
        now = self.soft[1]
        shape, height, wobble = now[:pottery.RINGS], now[pottery.RINGS], now[pottery.RINGS + 1]
        if shape == pot["shape"] and height == pot["height"] and wobble == pot.get("wobble", 0.0):
            return pot, True
        return dict(pot, shape=shape, height=height, wobble=wobble), False

    def hands(self, up):
        self.ring = min(pottery.RINGS - 1, max(0, self.ring + up))

    def made(self):
        """Pots fired so far. The free and infinite cheats open the whole cupboard."""
        cafe = self.app.cafe
        if cafe.cheat("free") or cafe.cheat("infinite"):
            return 10 ** 6
        return cafe.data["deeds"].get("pots_made", 0)

    def locked(self, kind, key):
        """True, and says how to earn it, if this is still in the cupboard."""
        more = pottery.needed(self.made(), kind, key)
        if more:
            self.note = f"MAKE {more} MORE POT{'S' * (more > 1)} TO UNLOCK THAT"
        return bool(more)

    def next_colour(self, step):
        colour = self.colour
        for _ in pottery.COLOURS:
            colour = (colour + step) % len(pottery.COLOURS)
            if not pottery.needed(self.made(), "colour", colour):
                break
        self.pick(colour)

    def next_brush(self):
        names = [key for key, _ in BRUSHES]
        at = names.index(self.brush)
        self.brush = next(n for n in names[at + 1:] + names if not pottery.needed(self.made(), "brush", n))

    def pick(self, colour):
        if self.locked("colour", colour % len(pottery.COLOURS)):
            return
        self.colour = colour % len(pottery.COLOURS)
        if self.brush == "erase":                       # a colour was asked for: put the eraser down
            self.brush = "big"

    def dab(self):
        pottery.dab(self.draft(), self.brush, self.row, self.col, self.colour)

    def fire(self):
        if len(self.data["pots"]) >= pottery.MOST:
            self.note = "YOUR SHELF IS FULL. SELL SOME AT AUCTION."
            return
        pot = pottery.finish(self.data)                 # kept at once, so leaving now loses nothing
        if pot:
            self.shown, self.undos, self.since = pot["id"], [], time.monotonic()
            self.go("firing")
            self.app.cafe.count("pots_made")
            self.app.save()

    # ---- the pointer --------------------------------------------------------
    def form(self):
        return Form(self.draft(), CX, BASE, TALL)

    def ring_at(self, y):
        form = self.form()
        return min(pottery.RINGS - 1, max(0, int((form.base - y) * pottery.RINGS / form.tall)))

    def cell_at(self, pos):
        """The painted square under the pointer, or None off the pot."""
        form = self.form()
        up, u = form.find(*pos)
        slack = 1 + 7 / form.half[min(form.tall - 1, max(0, int(up)))]
        if not -7 <= up < form.tall + 9 or abs(u) > slack:
            return None
        return min(pottery.ROWS - 1, max(0, int(up * pottery.ROWS / form.tall))), column(u)

    def brush_to(self, pos):
        cell = self.cell_at(pos)
        if cell:
            self.row, self.col = cell
            self.on_buttons = False
        return cell

    def touch_clay(self, pos):
        if self.view == "shape" and CLAY_AREA.collidepoint(pos):
            self.ring = self.ring_at(pos[1])
            self.aim = None
            if not self.data["two_hands"] and abs(pos[0] - CX) < MIDDLE:
                self.aim = pos[0]                       # too near to say: the pull will
            else:
                self.side = 1 if pos[0] >= CX else -1
            self.drag = (abs(pos[0] - CX), self.snapshot())
        elif self.view == "paint" and self.brush_to(pos):
            self.drag = (tuple(pos), self.snapshot())
            self.dab()

    def tap(self, pos):
        i = self.at(pos)
        if i is not None and self.buttons[i][1] == "fire" and time.monotonic() - self.entered < ARM:
            return
        if i is not None:
            box, name, arg = self.buttons[i]
            View.tap(self, pos)
            if name in ("wider", "taller") and self.view == "shape" and not self.more:
                self.hold(name, arg, "mouse")
                self.held_box = box
        elif self.view == "stick":
            self.stick_at(pos)
        else:
            self.touch_clay(pos)

    def alt_tap(self, pos):
        """The right button: hold it on the clay and move."""
        if self.view in ("shape", "paint"):
            self.touch_clay(pos)

    def hover(self, pos):
        if self.flow and self.flow[2] == "mouse" and not self.held_box.collidepoint(pos):
            self.flow = None                            # slid off the button
        if self.drag is None:
            if self.view == "shape" and not self.more and CLAY_AREA.collidepoint(pos):
                self.ring = self.ring_at(pos[1])        # the hands show where a click or the wheel will push
                if abs(pos[0] - CX) > DEAD:
                    self.side = 1 if pos[0] > CX else -1
            if self.view == "paint":
                if self.at(pos) is not None:
                    self.on_buttons = True
                else:
                    self.brush_to(pos)
            View.hover(self, pos)
            return
        last, before = self.drag
        if self.view == "shape":
            self.ring = self.ring_at(pos[1])
            if self.aim is not None:
                if abs(pos[0] - self.aim) < MOVED:
                    return
                self.side = 1 if pos[0] > self.aim else -1
                last, self.aim = max(0, self.side * (self.aim - CX)), None
            # one hand keeps its side: carried past the middle it stops there, rather than widening again
            now = abs(pos[0] - CX) if self.data["two_hands"] else max(0, self.side * (pos[0] - CX))
            if now != last:                             # pull outwards to widen, push in to narrow
                pottery.push(self.draft(), self.ring, (now - last) / (TALL * WIDE))
                self.limit("wider", now - last)
        else:                                           # a quick drag still leaves an unbroken line
            steps = max(1, int(max(abs(pos[0] - last[0]), abs(pos[1] - last[1])) // 4))
            for n in range(1, steps + 1):
                if self.brush_to((last[0] + (pos[0] - last[0]) * n / steps,
                                  last[1] + (pos[1] - last[1]) * n / steps)):
                    self.dab()
            now = tuple(pos)
        self.drag = (now, before)

    def end_stroke(self):
        if self.stroke is not None:
            self.remember(self.stroke)
            self.stroke = None

    def release(self):
        self.flow = None
        self.end_stroke()
        if self.drag is not None:
            self.remember(self.drag[1])
            self.drag = None
            self.app.save()

    def wheel(self, dy):
        if not dy:
            return
        step = 1 if dy > 0 else -1
        if self.view == "shape":
            self.roll(step)
        elif self.view == "paint":
            self.next_colour(step)
        elif self.view in ("shelf", "auction"):
            self.page -= step

    def roll(self, step):
        """The scroll wheel: fine a notch at a time, further when spun, and one UNDO for the whole spin."""
        now, (then, last, entry) = time.monotonic(), self.rolled
        this = (self.ring, step, self.draft()["id"])
        if last == this and self.undos and self.undos[-1] is entry and now - then < .5:
            if not self.limit("wider", step):
                pottery.push(self.draft(), self.ring, NUDGE * step * (2 if now - then < .06 else 1))
                self.limit("wider", step)
        else:
            self.widen(NUDGE * step)
        self.rolled = (now, this, self.undos[-1] if self.undos else None)

    # ---- buttons --------------------------------------------------------------
    def move(self, dx, dy):
        if self.view == "name":
            self.walked = True
            View.move(self, dx, dy)
        elif self.view == "stick":
            self.want = "stick"
            self.cursor = [min(.95, max(.05, self.cursor[0] - dy * .07)), min(.9, max(-.9, self.cursor[1] + dx * .12))]
        elif self.view == "shape" and not self.more:
            self.side = 1                               # arrows: right is out, so the hand is on the right
            if dy:
                self.flow = None
                self.hands(-dy)
            elif not (self.flow and (self.flow[:3] == ["wider", dx, (dx, 0)]
                                     or self.flow[0] == "taller" and self.app.held_way == (dx, 0))):
                self.widen(NUDGE * dx)                  # a repeat is ignored: flow_on is already at it
                self.hold("wider", dx, (dx, 0))
        elif self.view == "paint":
            self.move_brush(dx, dy)
        else:
            View.move(self, dx, dy)

    def move_brush(self, dx, dy):
        """Arrows move the brush over the pot. Off its right side or foot they reach the buttons."""
        if not self.on_buttons:
            if self.stroke is not None and self.down("a"):             # painting a line: stay on the pot
                self.col = min(pottery.COLS - 1, max(0, self.col + dx))
                self.row = min(pottery.ROWS - 1, max(0, self.row - dy))
                self.dab()
                return
            self.end_stroke()
            if dx > 0 and self.col == pottery.COLS - 1:
                self.on_buttons, self.want = True, ("brush", self.brush)
            elif dy > 0 and self.row == 0:
                self.on_buttons, self.want = True, "next"
            else:
                self.col = min(pottery.COLS - 1, max(0, self.col + dx))
                self.row = min(pottery.ROWS - 1, max(0, self.row - dy))
            return
        if not self.buttons:
            return
        was, here = self.focus, self.focused()
        View.move(self, dx, dy)
        now = self.focused()[0]
        if dx < 0 and SIDE <= here[0].x <= SIDE + 2:    # off the panel's left column is the pot
            self.focus, self.on_buttons = was, False
        elif (dx < 0 and now.centerx >= here[0].centerx) or (dy < 0 and here[1] in ("back", "next")
                                                          and now.centery >= here[0].centery):
            self.focus, self.on_buttons = was, False

    def press(self, button):
        view = self.view
        if button == "a" and view == "fire" and time.monotonic() - self.entered < ARM:
            return
        if button == "ls" and view in ("shape", "paint"):
            button = "x"                                # the stick click undoes too
        if view == "look" and button in ("l", "r"):
            self.neighbour(1 if button == "r" else -1)
        elif button == "rt":
            if view == "shape" or view == "paint":
                self.act("next")                        # never fires the kiln
        elif button == "lt":
            if view == "shape":
                self.act("smooth")
        elif view == "stick":
            if button == "a":
                View.press(self, button)                # whatever is outlined, STICK IT unless you point elsewhere
            elif button in ("l", "r"):
                self.act("which", 1 if button == "r" else -1)
                self.want = "stick"             # A still sticks
            elif button in ("x", "y"):
                self.act("peel")
                self.want = "stick"
            elif button in ("b", "start"):
                self.act("back")
        elif view == "name" and button in ("x", "y", "start"):
            if button == "x":
                self.act("rub")
            elif button == "y":
                self.act("letter", " ")
            else:
                self.act("named")
        elif button == "start":
            self.leave()
        elif button == "b":
            self.act("back")
        elif view == "shape":
            if button == "x":
                self.act("undo")
            elif button == "y":
                self.act("more")
            elif button in ("l", "r"):
                sign = 1 if button == "r" else -1
                self.act("taller", sign)
                if not self.more:
                    self.hold("taller", sign, button)
            elif button == "a":
                if self.more:
                    View.press(self, button)
                else:
                    self.act("next")
        elif view == "paint":
            if button == "a":
                if self.on_buttons:
                    View.press(self, button)
                else:
                    self.release()
                    self.stroke = self.snapshot()      # held A paints on as the brush moves
                    self.dab()
                    if not self.down("a"):
                        self.end_stroke()
            elif button == "x":
                self.act("undo")
            elif button == "y":
                self.next_brush()
            elif button in ("l", "r"):
                self.next_colour(1 if button == "r" else -1)
        elif button in ("l", "r"):
            self.act("page", 1 if button == "r" else -1)
        else:
            View.press(self, button)

    # -- stickers: whatever your passport has earned, anywhere on a pot ----------
    def earned(self):
        import passport
        return passport.Passport(self).earned()

    def chosen(self):
        have = self.earned()
        return have[getattr(self, "which", 0) % len(have)] if have else None

    def stick_form(self):
        pot = self.find(self.shown)
        side = int(STICK_SIZE * 1.3) + 8            # just as draw_pot lays it out, at (320, STICK_FOOT)
        return Form(pot, 320 - side // 2 + side // 2, STICK_FOOT, STICK_SIZE)

    def stick(self):
        which = self.chosen()
        if not which:
            self.note = "EARN A STICKER FOR YOUR PASSPORT FIRST"
        elif pottery.add_sticker(self.data, self.shown, which, *self.cursor):
            self.app.save()
        else:
            self.note = "THAT POT IS COVERED. PEEL ONE OFF"

    def stick_at(self, pos):
        """A click on the pot puts the sticker just there."""
        form = self.stick_form()
        up, across = form.find(*pos)
        if -6 <= up <= form.tall + 6 and abs(across) <= 1.1:
            self.cursor = [min(1.0, max(0.0, up / form.tall)), min(.95, max(-.95, across))]
            self.stick()

    def draw_stick(self, s):
        import passport
        self.sheet(s, "STICKERS")
        pot = self.find(self.shown)
        if not pot:
            return self.go("shelf")
        rect(s, 190, STICK_FOOT, 260, 8, WOOD_L, INK)
        draw_pot(s, pot, 320, STICK_FOOT, STICK_SIZE)
        which = self.chosen()
        if which:
            form = self.stick_form()
            x, y = (round(v) for v in form.point(self.cursor[0] * form.tall, self.cursor[1]))
            pygame.draw.circle(s, INK, (x, y), 9, 3)
            pygame.draw.circle(s, GOLD, (x, y), 8, 2)
            s.blit(passport.picture(which), (482, 120))
            for n, line in enumerate(textwrap.wrap(passport.CATALOGUE[which][1], 11)[:3]):
                center(s, 510, 174 + n * 16, line, INK)
            self.big(466, 122, 14, "<", BTN, "which", -1, h=40)
            self.big(540, 122, 14, ">", BTN, "which", 1, h=40)
            center(s, 510, 102, "STICKER", WOOD)
        else:
            center(s, 320, 330, "THE PASSPORT GIVES STICKERS FOR THINGS YOU DO.", WOOD)
        self.big(62, 346, 150, "STICK IT", TEAL, "stick", h=36)
        self.big(245, 346, 150, "PEEL LAST", WOOD, "peel", h=36)
        self.big(428, 346, 150, "DONE", GREEN, "stuck", h=36)
        if which:
            key = self.app.button_name
            center(s, 320, 316, f"CLICK THE POT, OR MOVE AND PRESS {key('a')}", WOOD)
            center(s, 320, 332, f"{key('l')} {key('r')}: STICKER   {key('x')}: PEEL   {key('b')}: DONE", WOOD)

    # -- naming: a keyboard for pads and mouse, and a real one types straight in ----
    @property
    def typing(self):
        return self.view == "name"

    def outside_text(self, words):
        self.entry = (self.entry + pottery.clean_name(f".{words}.")[1:-1])[:pottery.NAME_MOST]
        self.walked = False

    def type_key(self, edit):
        if edit == "typed":
            if self.walked:
                View.press(self, "a")       # the letter you walked to with the arrows
            else:
                self.act("named")
        elif edit == "delete":
            self.act("rub")
            self.walked = False
        else:
            self.act("back")

    def draw_name(self, s):
        from setup_screens import LETTERS
        self.sheet(s, "NAME YOUR POT")
        pot = self.find(self.shown)
        if pot:
            draw_pot(s, pot, 320, 150, 90)
        rect(s, 170, 158, 300, 30, WHITE, INK)
        cursor = "_" if int(time.monotonic() * 2) % 2 else " "
        center(s, 320, 166, self.entry + cursor, INK, 3 if len(self.entry) < 16 else 2)
        for row, keys in enumerate(LETTERS):
            for n, key in enumerate(keys):
                self.big(113 + n * 42, 196 + row * 32, 36, key.upper(), BTN, "letter", key, h=28)
        self.big(113, 328, 120, "SPACE", BTN, "letter", " ", h=30)
        self.big(239, 328, 120, "RUB OUT", WOOD, "rub", h=30)
        self.big(405, 328, 122, "DONE", GREEN, "named", h=30)
        key = self.app.button_name
        center(s, 320, 364, "LEAVE IT EMPTY FOR NO NAME.", WOOD)
        center(s, 320, 378, "JUST TYPE. ENTER: DONE   ESC: BACK" if self.app.pad_kind() == "keyboard" else
               f"{key('x')}: RUB OUT   {key('y')}: SPACE   {key('start')}: DONE   {key('b')}: BACK", WOOD)

    def neighbour(self, step):
        """The pot before or after the one you are looking at."""
        keys = [p["id"] for p in self.data["pots"]]
        if self.shown in keys:
            at = (keys.index(self.shown) + step) % len(keys)
            self.shown, self.page, self.note = keys[at], at // PAGE, ""

    def act(self, name, arg=None):
        app, view = self.app, self.view
        self.release()                                  # a drag cut short can still be undone
        self.note = ""
        if name == "back":
            if view == "stick":
                self.go(self.came_from, "stickers")
            elif view == "name":
                self.go(self.came_from, "name")         # left as it was
            elif view == "shape" and self.more:
                self.more = False
            elif view == "paint":
                self.go("shape")
            elif view == "fire":
                self.go("paint")
            elif view == "done":
                self.act("new")                     # to the wheel, not out of the pottery
                return
            elif view == "firing":
                self.go("done", "keep")
            elif view == "look":
                self.go("shelf")
            elif view in ("shelf", "auction"):
                self.go("shape")
                self.draft()
            elif view == "reveal":
                self.go("auction")
            else:
                self.leave()
        elif name == "leave":
            self.leave()
        elif name == "next":
            self.more = self.on_buttons = False
            self.go({"shape": "paint", "paint": "fire"}[view], "fire" if view == "paint" else None)
        elif name == "undo":
            self.undo()
        elif name == "wider":
            self.widen(NUDGE * arg)
        elif name == "grip":
            self.data["two_hands"] = not self.data["two_hands"]
            app.save()
        elif name == "hands":
            self.hands(arg)
        elif name == "colour":
            self.pick(arg)
        elif name == "brush":
            if not self.locked("brush", arg):
                self.brush = arg
        elif name == "all":
            self.change(pottery.fill, 0 if self.brush == "erase" else self.colour)
        elif name == "more":
            self.more = not self.more
            self.want = ("preset", "BOWL") if self.more else None
        elif name == "taller":
            self.raise_up(arg)
        elif name == "smooth":
            self.change(pottery.smooth)
        elif name == "preset":
            self.change(pottery.preset, arg, self.made())
        elif name == "style":
            key, names = next(s for s in pottery.STYLES if s[0] == arg)
            now = self.draft()[key]
            following = next(n % len(names) for n in range(now + 1, now + 1 + len(names))
                             if not pottery.needed(self.made(), key, n % len(names)))
            self.change(lambda pot: pot.update({key: following}))
        elif name == "fire":
            self.fire()
        elif name == "shelf":
            self.page = 0
            self.go("shelf")
            app.save()
        elif name == "auction":
            self.page = 0
            self.go("auction", "start" if pottery.auction_ready(self.data, self.today()) else None)
        elif name == "new":
            self.draft()
            self.undos, self.more, self.on_buttons = [], False, False
            self.go("shape")
        elif name == "keep":
            self.go("shelf")
            self.page = max(0, (len(self.data["pots"]) - 1) // PAGE)
        elif name == "sell":
            pottery.set_where(self.data, self.shown, "crate")
            app.save()
            self.page = 0
            self.go("auction")
        elif name == "look":
            self.shown = arg
            self.go("look", "move")
        elif name == "move":
            pot = self.find(self.shown)
            if pot:
                pottery.set_where(self.data, pot["id"], "shelf" if pot["where"] == "crate" else "crate")
                app.save()
            self.want = "move"
        elif name == "take":
            pottery.set_where(self.data, arg, "shelf")
            app.save()
        elif name == "page":
            self.page += arg
        elif name == "day":
            pottery.set_day(self.data, arg, self.today())
            self.want = ("day", arg)
            app.save()
        elif name == "start":
            self.auction()
        elif name == "stickers":
            if self.find(self.shown):
                self.came_from, self.cursor = self.view, [.5, 0.0]
                self.go("stick", "stick")
        elif name == "stick":
            self.stick()
        elif name == "peel":
            if pottery.peel_sticker(self.data, self.shown):
                app.save()
            self.want = "peel"
        elif name == "which":
            self.which = getattr(self, "which", 0) + arg
            self.want = ("which", arg)
        elif name == "stuck":
            self.go(self.came_from, "stickers")
        elif name == "star":
            pottery.toggle_star(self.data, self.shown)
            app.save()
            self.want = "star"
        elif name == "name":
            pot = self.find(self.shown)
            if pot:
                came = self.view
                self.entry, self.came_from, self.walked = pot.get("name", ""), came, False
                self.go("name", ("letter", "q"))
                pygame.key.start_text_input()
        elif name == "letter":
            self.entry = (self.entry + arg.upper())[:pottery.NAME_MOST]
            self.want = ("letter", arg)
        elif name == "rub":
            self.entry = self.entry[:-1]
            self.want = "rub"
        elif name == "named":
            pottery.set_name(self.data, self.shown, self.entry)
            app.save()
            self.go(self.came_from, "name")
        elif name == "photo":
            if pottery.keep_photo(self.data, arg):
                app.save()
                app.say("SAVED IN YOUR POTTERY ALBUM")
        elif name == "photos":
            self.photos += arg
        elif name == "sold":
            self.turn += 1
            self.since, self.rung = time.monotonic(), False
            self.want = "skip" if self.turn < len(self.sold) else "back"
        elif name == "skip":
            self.since = -1e9
            self.want = "sold"

    def auction(self):
        sold = pottery.run_auction(self.data, self.today())
        if not sold:
            return
        coins = sum(price for _, price in sold)
        self.app.cafe.data["wallet"] += coins           # paid at once: nothing to lose by leaving
        self.app.cafe.count("pots_sold", len(sold))
        self.app.cafe.count("pot_coins", coins)
        year, week, _ = self.today().isocalendar()
        self.data["last_sold"] = []
        for pot, price in sold:                         # whoever wins it remembers you for it
            winner = auction.bidding(pot, f"{year:04d}-W{week:02d}", price)[1][-1][0]
            stars = auction.rating(pot, f"{year:04d}-W{week:02d}", winner)
            pottery.took_home(self.data, winner, auction.nickname(pot), self.today(), stars)
            self.data["last_sold"].append(dict(pot, price=price, winner=winner, stars=stars,
                                               day=self.today().isoformat()))
        self.photos = 0
        self.app.save()
        self.sold, self.turn = sold, 0
        self.since, self.rung = time.monotonic(), False
        self.go("reveal", "skip")

    def keep_draft(self):
        """Save soon after a change, so a flat battery costs nothing."""
        now = repr(self.data["draft"])
        if now != self.seen:
            self.seen, self.changed = now, time.monotonic()
        elif self.changed and time.monotonic() - self.changed >= SETTLE:
            self.changed = 0.0
            self.app.save()

    def step(self):
        now = time.monotonic()
        gap, self.beat = now - self.beat, now
        if self.stroke is not None and not self.down("a"):
            self.end_stroke()
        self.flow_on(min(gap, .05))
        if self.view in ("shape", "paint", "fire"):
            self.ease(gap)
        self.keep_draft()
        if self.view == "firing" and time.monotonic() - self.since >= FIRING:
            self.go("done", "keep")

    # ---- drawing --------------------------------------------------------------
    def outside(self, s):
        """The valley, live, at this hour and season, seen over your own patio rail."""
        import porch                                    # it opens this screen, so not at the top
        self.s, self.buttons = s, []
        styles = self.app.cafe.data["porch"]["styles"]
        tint = {"night": (112, 118, 170), "sunset": (255, 212, 190), "sunrise": (255, 226, 214)}.get(clock.phase())

        def lit(colour):
            return colour if not tint else tuple(c * k // 255 for c, k in zip(colour, tint))

        if hd.available():
            scene = self.app.scene_surface()
            vista.draw(scene, VIEW, HORIZON * scene.get_height() / 400, self.app.tick)
            if art.HD:                                  # sharp, with the patio laid over it
                s.fill((0, 0, 0, 0))
                art.behind = scene
            else:
                pygame.transform.smoothscale(scene, (640, 400), s)
        else:
            s.fill(lit((150, 200, 236)))
            pygame.draw.ellipse(s, lit((110, 150, 110)), (-80, 170, 520, 220))
            pygame.draw.ellipse(s, lit((84, 128, 92)), (260, 190, 520, 220))
        tones = porch.DECKS[styles["deck"]]
        for n in range(-9, 10):                         # boards running away from you
            points = [(320 + n * 46, 318), (320 + (n + 1) * 46, 318), (320 + (n + 1) * 86, 400), (320 + n * 86, 400)]
            pygame.draw.polygon(s, lit(tones[n % 3]), points)
            pygame.draw.line(s, lit(tuple(int(c * .62) for c in tones[1])), points[0], points[3], 2)
        s.fill(lit(tuple(int(c * .55) for c in tones[1])), (0, 316, 640, 4))
        baluster, post, top = porch.RAILS[styles["rail"]]
        for x in range(8, 640, 26):
            wide, colour, up = (10, post, 278) if x % 156 == 8 else (5, baluster, 284)
            s.fill(INK, (x - 1, up, wide + 2, 318 - up))
            s.fill(lit(colour), (x, up, wide, 317 - up))
        s.fill(INK, (0, 278, 640, 11))
        s.fill(lit(top), (0, 279, 640, 8))
        s.fill(lit(tuple(min(255, c + 24) for c in top)), (0, 279, 640, 2))

    def plate(self, cx, y, words, color=CREAM):
        """Words on a small dark board, easy to read against any sky."""
        lines = textwrap.wrap(words, 62) if art.width(words) > 620 else [words]     # one board, two lines
        w = max(art.width(line) for line in lines) + 16
        x = max(2, min(638 - w, cx - w // 2))
        rect(self.s, x, y, w, 5 + 12 * len(lines), INK, GOLD)
        for n, line in enumerate(lines):
            text(self.s, x + (w - art.width(line)) // 2, y + 4 + n * 12, line, color)

    def sheet(self, s, title):
        self.outside(s)
        rect(s, 44, 8, 552, 384, CREAM, INK)
        text(s, 62, 20, title, INK, 4 if len(title) < 15 else 3)
        rect(s, 62, 44, 516, 2, GOLD)

    def big(self, x, y, w, label, color, name, arg=None, h=34):
        self.button(x, y, w, label, color, name, arg, h=h)

    def arrows(self, pages, y):
        if pages > 1:
            self.big(236, y, 48, "<", WOOD, "page", -1, h=30)
            center(self.s, 320, y + 10, f"{self.page + 1}/{pages}")
            self.big(356, y, 48, ">", WOOD, "page", 1, h=30)

    def draw(self, s):
        self.step()
        getattr(self, "draw_" + self.view)(s)
        if self.note:
            self.plate(CX if self.view in ("shape", "paint", "fire") else 320, 62, self.note, GOLD)
        if self.want is not None:                       # start on the sensible button
            for i, (_, name, arg) in enumerate(self.buttons):
                if self.want in (name, (name, arg)):
                    self.focus = i
                    break
            self.want = None
        arrows_on_clay = self.view == "shape" and not self.more or self.view == "paint" and not self.on_buttons
        if self.view == "shape" and not self.more:
            self.focus = next((i for i, (_, name, _) in enumerate(self.buttons) if name == "next"), self.focus)
        if (not arrows_on_clay or self.view == "shape" and not self.more) and self.view != "firing":
            self.outline(GOLD if self.view == "paint" else GOLD if self.view == "shape" else TEAL)

    def stage(self, s, now, words):
        """Out on the patio, with the step you are on along the top."""
        self.outside(s)
        self.plate(52, 6, "POTTERY", GOLD)
        x = 318
        for n, word in enumerate(("1 SHAPE", "2 PAINT", "3 FIRE")):
            wide = art.width(word) + 14
            rect(s, x, 6, wide, 17, TEAL if n == now else INK, GOLD)
            center(s, x + wide // 2, 10, word, WHITE if n == now else CREAM)
            x += wide + 6
        self.plate(CX, 30, words)

    def coffee(self, s):
        """Your cup, on its own little table beside the wheel."""
        import porch
        table = porch.coffee_table(self.app.tick)
        s.blit(pygame.transform.scale(table, (table.get_width() * 2, table.get_height() * 2)), (34, 214))

    def wheel_and_pot(self, s, turning):
        self.coffee(s)
        rect(s, CX - 62, BASE + 10, 124, 22, WOOD_D, INK)
        pygame.draw.ellipse(s, (120, 110, 112), (CX - 112, BASE - 10, 224, 30))
        pygame.draw.ellipse(s, (158, 148, 146), (CX - 112, BASE - 14, 224, 30))
        pygame.draw.ellipse(s, INK, (CX - 112, BASE - 14, 224, 30), 1)
        if turning:                                     # a slow mark goes round with the wheel, with a soft tail
            a = time.monotonic() * 2.0
            for back, colour in ((3, (176, 166, 160)), (2, (196, 186, 174)), (1, (218, 208, 190)), (0, CREAM)):
                b = a - back * .055
                x, y = round(CX + 104 * math.cos(b)), round(BASE + 1 + 12 * math.sin(b))
                s.fill(colour, (x - 3, y - 1, 7, 3))
        pot, arrived = self.pose()
        draw_pot(s, pot, CX, BASE, TALL, keep=arrived)

    def hint(self, s, words):
        if art.width(words) + 16 > 636:                 # long button names: the plate above says how to move
            words = words.split("  ", 1)[1]
        self.plate(320, 382, words)

    def draw_shape(self, s):
        key = self.app.button_name
        pad = self.app.pad_kind() != "keyboard"
        way = "D-PAD" if pad else "ARROWS"
        self.stage(s, 0, "PUSH THE D-PAD TO SHAPE THE CLAY" if pad else "HOLD THE MOUSE BUTTON ON THE CLAY AND MOVE")
        self.wheel_and_pot(s, True)
        form = Form(self.pose()[0], CX, BASE, TALL)
        up = ((self.soft[1][-1] if self.soft else self.ring) + .5) * form.tall / pottery.RINGS
        y = int(form.base - up)
        w = form.half[min(form.tall - 1, int(up))]
        two = self.data["two_hands"]
        self.big(8, 56, 92, "HANDS: TWO" if two else "HANDS: ONE", BTN, "grip", h=22)
        for side in ((-1, 1) if two else (self.side,)):
            x = CX + form.shift[min(form.tall - 1, int(up))] + side * (w + 2)      # on the pot, lean and all
            left = x if side > 0 else x - 20
            rect(s, left, y - 7, 20, 14, SKIN, INK)
            rect(s, left + (2 if side > 0 else 8), y - 11, 10, 5, SKIN, INK)
            s.fill(TEAL, (left + (15 if side > 0 else 0), y - 6, 5, 12))
        if self.more:
            self.draw_more(s)
        else:
            for n, (label, color, name, arg) in enumerate((("HANDS UP", WOOD, "hands", 1),
                    ("WIDER  < >", TEAL, "wider", 1), ("NARROWER > <", TEAL, "wider", -1),
                    ("HANDS DOWN", WOOD, "hands", -1))):
                self.big(SIDE, 84 + n * 36, 148, label, color, name, arg, h=31)
            self.big(SIDE, 232, 72, "TALLER", TEAL, "taller", 1, h=31)
            self.big(SIDE + 76, 232, 72, "SHORTER", TEAL, "taller", -1, h=31)
            self.big(SIDE, 268, 72, "SMOOTH", WOOD, "smooth", h=31)
            self.big(SIDE + 76, 268, 72, "UNDO", BTN, "undo", h=31)
            self.big(SIDE, 306, 148, "SHAPES + MORE", ROSE, "more", h=36)
        self.big(8, 350, 80, "LEAVE", BTN, "back" if not self.more else "leave", h=28)
        self.big(96, 350, 112, "MY SHELF", WOOD, "shelf", h=28)
        self.big(216, 350, 112, "AUCTION", WOOD, "auction", h=28)
        self.big(SIDE, 350, 148, "NEXT >", GREEN, "next", h=28)
        nxt = f"{key('a')}/{key('rt')}: NEXT" if pad else f"{key('a')}: NEXT"
        if self.more:
            self.hint(s, f"{way}: CHOOSE  {key('a')}: PRESS  {key('x')}: UNDO  {key('b')}: MOULD")
        else:
            self.hint(s, f"{way}: MOULD  {key('l')}/{key('r')}: HEIGHT  {key('y')}: MORE  "
                         f"{key('x')}: UNDO  {nxt}" + (f"  {key('lt')}: SMOOTH" if pad else ""))

    def draw_more(self, s):
        pot = self.draft()
        self.plate(SIDE + 74, 40, "START FROM")
        for i, name in enumerate(pottery.PRESETS):
            self.big(SIDE + (i % 2) * 76, 61 + (i // 2) * 33, 72, name, TEAL, "preset", name, h=29)
        for i, (style, names) in enumerate(pottery.STYLES):
            label = {"lip": "RIM", "foot": "FOOT", "handles": "HANDLES"}[style]
            self.big(SIDE, 164 + i * 33, 148, f"{label}: {names[pot[style]]}", WOOD, "style", style, h=29)
        self.big(SIDE, 267, 72, "UNDO", BTN, "undo", h=29)
        self.big(SIDE + 76, 267, 72, "SMOOTH", WOOD, "smooth", h=29)
        self.big(SIDE, 306, 148, "< MOULDING", ROSE, "more", h=36)

    def draw_brush(self, s):
        """Where the brush will paint, outlined on the pot."""
        form = self.form()
        marked = set(pottery.footprint("big" if self.brush == "dots" else self.brush, self.row, self.col))
        each = form.tall / pottery.ROWS
        for r, c in marked:
            u0, u1 = COLUMNS[c], COLUMNS[c + 1]
            u0, u1 = max(-1, u0), min(1, u1)
            corners = [form.point(r * each, u0), form.point(r * each, u1),
                       form.point((r + 1) * each, u1), form.point((r + 1) * each, u0)]
            for n, near in enumerate(((r - 1, c), (r, c + 1), (r + 1, c), (r, c - 1))):
                if near not in marked:                  # only round the outside
                    pygame.draw.line(s, INK, corners[n], corners[(n + 1) % 4], 3)
                    pygame.draw.line(s, WHITE, corners[n], corners[(n + 1) % 4], 1)

    def draw_paint(self, s):
        key = self.app.button_name
        pad = self.app.pad_kind() != "keyboard"
        self.stage(s, 1, f"PRESS OR HOLD {key('a')} AND MOVE THE BRUSH" if pad else "HOLD THE MOUSE BUTTON AND PAINT")
        self.wheel_and_pot(s, False)
        if not self.on_buttons:
            self.draw_brush(s)
        self.plate(SIDE + 74, 30, "BARE CLAY" if self.brush == "erase" else pottery.COLOURS[self.colour][0])
        for i, (_, rgb) in enumerate(pottery.COLOURS):
            x, y = SIDE + 1 + (i % 4) * 37, 51 + (i // 4) * 26
            rect(s, x, y, 35, 24, INK)
            s.fill(rgb, (x + 2, y + 2, 31, 20))
            if pottery.needed(self.made(), "colour", i):
                s.fill((74, 62, 70), (x + 2, y + 2, 31, 20))
                padlock(s, x + 13, y + 6)
            if i == self.colour and self.brush != "erase":
                pygame.draw.rect(s, INK, (x - 2, y - 2, 39, 28), 4)
                pygame.draw.rect(s, WHITE, (x - 1, y - 1, 37, 26), 2)
            self.spot((x, y, 35, 24), "colour", i)
        for i, (name, label) in enumerate(BRUSHES):
            self.big(SIDE + (i % 2) * 76, 211 + (i // 2) * 33, 72, label,
                     TEAL if name == self.brush else WOOD, "brush", name, h=29)
            if pottery.needed(self.made(), "brush", name):
                padlock(s, SIDE + (i % 2) * 76 + 60, 217 + (i // 2) * 33)
        self.big(SIDE, 312, 72, "FILL ALL", ROSE, "all", h=29)
        self.big(SIDE + 76, 312, 72, "UNDO", BTN, "undo", h=29)
        self.big(8, 350, 112, "< BACK", BTN, "back", h=28)
        self.big(SIDE, 350, 148, "NEXT >", GREEN, "next", h=28)
        self.hint(s, f"{'D-PAD' if pad else 'ARROWS'}: MOVE  {key('a')}: PAINT  {key('l')}/{key('r')}: COLOUR  "
                     f"{key('y')}: BRUSH  {key('x')}: UNDO" + (f"  {key('rt')}: NEXT" if pad else ""))

    def kiln(self, s, glow):
        rect(s, 372, 150, 178, 170, (166, 94, 68), INK)
        rect(s, 392, 122, 30, 28, (146, 80, 58), INK)
        for row in range(162, 318, 16):
            s.fill((140, 76, 56), (374, row, 174, 1))
        rect(s, 390, 182, 142, 124, INK)
        s.fill(glow, (394, 186, 134, 116))

    def draw_fire(self, s):
        self.stage(s, 2, "HAPPY WITH IT? POP IT IN THE OVEN")
        draw_pot(s, self.draft(), 200, 320, 190)
        self.kiln(s, (70, 44, 48))
        self.big(40, 340, 150, "< BACK", BTN, "back", h=44)
        self.big(352, 340, 248, "FIRE IT", ROSE, "fire", h=44)

    def draw_firing(self, s):
        self.stage(s, 2, "YOUR POT IS BAKING. ENJOY THE VIEW.")
        done = min(1.0, (time.monotonic() - self.since) / FIRING)
        t = time.monotonic()
        self.kiln(s, (214, 110, 60))
        pot = self.find(self.shown)
        if pot:
            draw_pot(s, pot, 461, 298, 108)
        for n in range(6):                              # small gentle flames
            x = 406 + n * 22
            h = 12 + int(5 * math.sin(t * 5 + n * 1.7))
            pygame.draw.polygon(s, GOLD, [(x - 8, 302), (x, 302 - h), (x + 8, 302)])
        rect(s, 90, 318, 220, 20, WHITE, INK)
        s.fill(GOLD, (92, 320, int(216 * done), 16))
        self.plate(200, 296, "PLEASE WAIT")

    def draw_done(self, s):
        self.outside(s)
        self.plate(320, 6, "ALL FINISHED!", GOLD)
        opened = pottery.unlocked_at(self.app.cafe.data["deeds"].get("pots_made", 0))
        self.plate(320, 28, f"NEW! YOU UNLOCKED {opened}" if opened else "WHAT A LOVELY POT. WHERE SHALL IT GO?",
                   GOLD if opened else CREAM)
        pot = self.find(self.shown)
        if pot:
            draw_pot(s, pot, 320, 300, 200)
            if pot.get("name"):
                self.plate(320, 50, pot["name"], CREAM)
            self.big(40, 262, 150, "RENAME" if pot.get("name") else "NAME IT", WOOD, "name", h=30)
            self.big(450, 262, 150, "STARRED" if pot.get("star") else "STAR IT", GOLD if pot.get("star") else BTN,
                     "star", h=30)
            if pot.get("star"):
                draw_stars(s, 525, 248, 1)
            self.big(40, 226, 150, "STICKERS", TEAL, "stickers", h=30)
        self.big(40, 310, 250, "KEEP IT", GREEN, "keep", h=38)
        self.big(350, 310, 250, "SELL AT AUCTION", WOOD, "sell", h=38)
        self.big(186, 356, 268, "MAKE ANOTHER POT", TEAL, "new", h=34)

    def draw_shelf(self, s):
        pots = self.data["pots"]
        self.sheet(s, "MY SHELF")
        pages = max(1, (len(pots) + PAGE - 1) // PAGE)
        self.page %= pages
        if not pots:
            center(s, 320, 150, "YOUR SHELF IS EMPTY.")
            center(s, 320, 176, "MAKE A POT AND IT WILL SIT HERE.")
        else:
            center(s, 320, 54, "PICK A POT TO LOOK AT IT.")
        for n, pot in enumerate(pots[self.page * PAGE:][:PAGE]):
            x, y = 62 + (n % 4) * 131, 72 + (n // 4) * 116
            crated = pot["where"] == "crate"
            rect(s, x, y, 123, 108, WHITE, INK)
            rect(s, x + 4, y + 84, 115, 5, WOOD_L, INK)
            draw_pot(s, pot, x + 61, y + 84, 70)
            label = pot.get("name", "")[:14] or ("TO SELL" if crated else "KEEPING")
            center(s, x + 61, y + 94, label, ROSE if crated else TEAL)
            if pot.get("star"):
                draw_stars(s, x + 110, y + 14, 1)
            self.spot((x, y, 123, 108), "look", pot["id"])
        self.arrows(pages, 308)
        self.big(62, 346, 166, "< THE WHEEL", BTN, "back")
        self.big(412, 346, 166, "AUCTION >", WOOD, "auction")

    def draw_look(self, s):
        pot = self.find(self.shown)
        if not pot:
            self.go("shelf")
            return self.draw_shelf(s)
        crated = pot["where"] == "crate"
        self.sheet(s, "YOUR POT")
        where = ("IT IS IN THE CRATE, TO BE SOLD." if crated else
                 "IT IS OUT ON THE PATIO. SELLING IT BRINGS IT IN." if pot["where"] in pottery.OUT else
                 "IT IS ON DISPLAY INDOORS. YOU ARE KEEPING IT." if "wall" in pot or "floor" in pot else
                 "IT IS ON YOUR SHELF. YOU ARE KEEPING IT.")
        center(s, 320, 58, where)
        if pot.get("name"):
            center(s, 320, 76, pot["name"], TEAL, 3)
        rect(s, 190, 278, 260, 10, WOOD_L, INK)
        draw_pot(s, pot, 320, 278, 170)
        self.big(62, 100, 110, "RENAME" if pot.get("name") else "NAME IT", WOOD, "name", h=30)
        self.big(468, 100, 110, "STARRED" if pot.get("star") else "STAR IT", GOLD if pot.get("star") else BTN,
                 "star", h=30)
        if pot.get("star"):
            draw_stars(s, 523, 148, 1)
        self.big(62, 140, 110, "STICKERS", TEAL, "stickers", h=30)
        self.big(62, 334, 150, "< BACK", BTN, "back", h=44)
        self.big(250, 334, 328, "KEEP IT INSTEAD" if crated else "PUT IT UP FOR AUCTION",
                 GREEN if crated else WOOD, "move", h=44)

    def draw_auction(self, s):
        data, today = self.data, self.today()
        crate = [p for p in data["pots"] if p["where"] == "crate"]
        self.sheet(s, "AUCTION")
        center(s, 248, 60, "AUCTION DAY IS EVERY")
        self.big(350, 50, 40, "<", WOOD, "day", -1, h=28)
        center(s, 462, 60, pottery.DAYS[data["day"]])
        self.big(534, 50, 40, ">", WOOD, "day", 1, h=28)
        ready = pottery.auction_ready(data, today)
        year, week, _ = today.isocalendar()
        held = data["last_auction"] == f"{year:04d}-W{week:02d}"
        if ready:
            words = "IT IS AUCTION DAY! PRESS THE GREEN BUTTON!"
        elif held:
            words = "THIS WEEK'S AUCTION IS DONE. SEE YOU NEXT WEEK."
        elif today.weekday() == data["day"] and data["day_set"] == today.isoformat():
            words = "JUST PICKED! THE FIRST ONE IS NEXT WEEK."
        elif not crate:
            words = "THE CRATE IS EMPTY. ADD A POT FROM MY SHELF."
        else:
            words = f"YOUR POTS WILL WAIT FOR {pottery.DAYS[data['day']]}. NO HURRY."
        center(s, 320, 90, words)
        rect(s, 62, 108, 516, 150, WOOD, INK)
        for y in (132, 232):
            s.fill(WOOD_D, (64, y, 512, 3))
        pages = max(1, (len(crate) + CRATE - 1) // CRATE)
        self.page %= pages
        for n, pot in enumerate(crate[self.page * CRATE:][:CRATE]):
            x = 70 + n * 127
            rect(s, x, 116, 119, 134, WHITE, INK)
            draw_pot(s, pot, x + 59, 212, 80)
            rect(s, x + 6, 222, 107, 22, BTN, INK)
            center(s, x + 59, 228, "TAKE BACK", WHITE)
            self.spot((x, 116, 119, 134), "take", pot["id"])
        if not crate:
            center(s, 320, 176, "NOTHING IN THE CRATE", CREAM)
        self.arrows(pages, 268)
        if ready:
            self.big(196, 302, 248, "START AUCTION", GREEN, "start", h=36)
        self.big(62, 346, 166, "< THE WHEEL", BTN, "back")
        self.big(412, 346, 166, "MY SHELF", WOOD, "shelf")

    def draw_reveal(self, s):
        self.sheet(s, "AUCTION")
        total = sum(price for _, price in self.sold)
        if self.turn >= len(self.sold):
            center(s, 320, 62, "ALL SOLD. WELL DONE!", INK, 3)
            center(s, 320, 96, f"YOU EARNED {total} COINS. YOUR WALLET HOLDS {self.app.cafe.data['wallet']}.", INK)
            center(s, 320, 116, "SAVE A PICTURE OF ANY YOU WANT TO REMEMBER:", WOOD)
            shots = self.data["last_sold"]
            pages = max(1, (len(shots) + CRATE - 1) // CRATE)
            self.photos = getattr(self, "photos", 0) % pages
            for n, pot in enumerate(shots[self.photos * CRATE:][:CRATE]):
                x = 70 + n * 127
                rect(s, x, 134, 119, 150, WHITE, INK)
                draw_pot(s, pot, x + 59, 228, 76)
                draw_stars(s, x + 59, 234, pot["stars"])
                center(s, x + 59, 244, f"{pot['price']} COINS", WOOD)
                if pottery.in_album(self.data, pot["id"]):
                    center(s, x + 59, 265, "IN ALBUM", TEAL)
                else:
                    self.big(x + 6, 256, 107, "SAVE", TEAL, "photo", pot["id"], h=22)
            if pages > 1:
                self.big(130, 322, 48, "<", WOOD, "photos", -1, h=30)
                self.big(462, 322, 48, ">", WOOD, "photos", 1, h=30)
            self.big(196, 320, 248, "FINISHED", GREEN, "back", h=40)
            return
        self.draw_bidding(s)

    def draw_bidding(self, s):
        """The cat girl calls it on the patio while the cast outbid each other."""
        pot, price = self.sold[self.turn]
        year, week, _ = self.today().isocalendar()
        room, bids = auction.bidding(pot, f"{year:04d}-W{week:02d}", price)
        gone = time.monotonic() - self.since
        stage, who, coins = auction.moment(bids, gone)
        if stage == "sold" and not self.rung:
            self.rung = True
            self.app.play_chime()
            self.want = "sold"
        self.outside(s)
        self.buttons = []
        self.plate(320, 6, f"AUCTION: POT {self.turn + 1} OF {len(self.sold)}", GOLD)
        self.plate(320, 28, auction.words(stage, who, coins, pot, self.turn == 0))
        image = auction.host(stage == "sold")
        image = pygame.transform.scale(image, (image.get_width() * 120 // image.get_height(), 120))
        s.blit(image, (96 - image.get_width() // 2, 70))
        rect(s, 62, 176, 68, 40, WOOD, INK)             # her stand
        rect(s, 56, 170, 80, 8, WOOD_L, INK)
        rect(s, 262, 204, 116, 10, WOOD_L, INK)         # the table the pot stands on
        rect(s, 312, 214, 16, 26, WOOD_D, INK)
        draw_pot(s, pot, 320, 206, 130)
        for n, person in enumerate(room):
            x, leading = 110 + n * 140, person == who
            image = auction.bidder(person, leading)
            image = pygame.transform.scale(image, (image.get_width() * 92 // image.get_height(), 92))
            y = 244 - (8 if leading else 0)
            s.blit(image, (x - image.get_width() // 2, y))
            self.plate(x, 336, townsfolk.PEOPLE[person]["name"], GOLD if leading else CREAM)
            if leading:                                 # their paddle, up
                s.fill(WOOD_D, (x + 30, y + 14, 3, 26))
                rect(s, x + 17, y - 2, 30, 18, CREAM, INK)
                center(s, x + 32, y + 3, str(coins), INK)
        if stage == "sold":
            shot = next((p for p in self.data["last_sold"] if p["id"] == pot["id"]), None)
            if shot and shot["stars"]:
                self.plate(320, 50, f"{townsfolk.PEOPLE[who]['name']}: {auction.REVIEWS[shot['stars']]}", CREAM)
                draw_stars(s, 320, 80, shot["stars"])
            last = self.turn + 1 == len(self.sold)
            self.big(196, 360, 248, "SEE THE TOTAL" if last else "NEXT POT", GREEN, "sold", h=32)
        else:
            self.big(520, 360, 108, "SKIP", BTN, "skip", h=32)
