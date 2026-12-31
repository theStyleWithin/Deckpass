"""The telescope on the patio rail: a round look at the sky, to aim where you like.

All 88 real constellations are up there, each drawn from the real positions of its stars and set about
where it belongs on the star chart. The ones you find are kept. The moon shows tonight's real phase.
"""
import datetime as dt
import math
import random

import pygame

import art
import clock
import sky_data
from art import BTN, CREAM, GOLD, INK, WOOD, WOOD_L, center, rect
from ui import View

W, H = 640, 400
DEG, EDGE = 7, 190              # pixels to a degree, and the room beyond each pole
WIDE, HIGH = 360 * DEG, 180 * DEG + 2 * EDGE     # the whole sky: it goes right round
EYE, RADIUS = (320, 192), 172
SPEED = 5
SEE, FIND = 130, 60             # this near the middle its lines show, and this near you have found it


def vector(ra, dec):
    a, d = math.radians(ra), math.radians(dec)
    return math.cos(d) * math.cos(a), math.cos(d) * math.sin(a), math.sin(d)


def figure(paths):
    """(where on the chart, its stars from there, which are joined). Each keeps its true shape."""
    points = list(dict.fromkeys(p for path in paths for p in path))
    x, y, z = (sum(c) / len(points) for c in zip(*(vector(*p) for p in points)))
    ra0, dec0 = math.atan2(y, x), math.atan2(z, math.hypot(x, y))
    stars = []
    for ra, dec in points:                          # flattened as seen looking straight at its middle
        ra, dec = math.radians(ra), math.radians(dec)
        near = math.sin(dec0) * math.sin(dec) + math.cos(dec0) * math.cos(dec) * math.cos(ra - ra0)
        k = math.degrees(2 / (1 + near)) * DEG
        east = math.cos(dec) * math.sin(ra - ra0) * k
        north = (math.cos(dec0) * math.sin(dec) - math.sin(dec0) * math.cos(dec) * math.cos(ra - ra0)) * k
        stars.append((round(-east), round(-north)))     # looking up, east is to the left
    joins = [(points.index(a), points.index(b)) for path in paths for a, b in zip(path, path[1:])]
    where = -math.degrees(ra0) % 360 * DEG, EDGE + (90 - math.degrees(dec0)) * DEG
    return where, tuple(stars), tuple(joins)


# abbreviation, name, meaning, where, stars (from there), which are joined
FIGURES = tuple((key, name, meaning, *figure(paths)) for key, name, meaning, paths in sky_data.SKY)
PLANET, COMET, MOON = (1050, 560), (170, 900), (1900, 520)
_made = {}


def aside(x, from_x):
    """How far right x is of from_x, the short way round the sky."""
    return (x - from_x + WIDE / 2) % WIDE - WIDE / 2


def moon_phase(when=None):
    """0 new, .5 full, back towards 1: today's, near enough."""
    when = when or dt.datetime.now(dt.timezone.utc)
    new = dt.datetime(2000, 1, 6, 18, 14, tzinfo=dt.timezone.utc)
    return (when - new).total_seconds() / 86400 / 29.530588 % 1


def backdrop(phase):
    """The still part of the sky: its colour, the hazy river of stars and the faint ones."""
    if phase not in _made:
        rng = random.Random(11)
        top, foot = {"night": ((6, 8, 28), (20, 24, 62)), "sunset": ((40, 30, 84), (150, 84, 110)),
                     "sunrise": ((60, 70, 130), (220, 150, 140)), "day": ((96, 156, 230), (170, 214, 246))}[phase]
        s = pygame.Surface((WIDE, HIGH))
        for y in range(HIGH):
            k = y / HIGH
            s.fill(tuple(int(a + (b - a) * k) for a, b in zip(top, foot)), (0, y, WIDE, 1))
        if phase != "day":
            haze = pygame.Surface((90, 90), pygame.SRCALPHA)
            for i in range(12, 0, -1):
                pygame.draw.circle(haze, (150, 140, 220, 4), (45, 45), i * 3.7)

            def river(x):                   # it wanders up and down and meets itself coming round
                return HIGH / 2 + HIGH * .26 * math.sin(x / WIDE * math.tau)

            for _ in range(1000):
                x = rng.uniform(0, WIDE)
                y = river(x) + rng.gauss(0, 55)
                for x in (x - WIDE, x, x + WIDE):
                    s.blit(haze, (x - 45, y - 45))
            for _ in range(7000 if phase == "night" else 2400):
                x = rng.uniform(0, WIDE)
                y = river(x) + rng.gauss(0, 70) if rng.random() < .45 else rng.uniform(0, HIGH)
                g = rng.randrange(80, 200)
                s.fill((g, g, min(255, g + 40)), (x, y, 1, 1))
        _made[phase] = s
    return _made[phase]


def eyepiece():
    """Black all round, with a brass ring and a little shade at the lens's edge."""
    if "eye" not in _made:
        s = pygame.Surface((W, H), pygame.SRCALPHA)
        s.fill((8, 5, 12, 255))
        pygame.draw.circle(s, (0, 0, 0, 0), EYE, RADIUS)
        for i in range(14):
            pygame.draw.circle(s, (0, 0, 0, 180 - i * 13), EYE, RADIUS - i, 1)
        for r, colour in ((RADIUS + 9, INK), (RADIUS + 7, (196, 150, 72)), (RADIUS + 4, (250, 214, 130)), (RADIUS + 2, (130, 92, 48))):
            pygame.draw.circle(s, colour, EYE, r, 3)
        _made["eye"] = s
    return _made["eye"]


class StarScreen(View):
    def __init__(self, app, back):
        super().__init__()
        self.app, self.back = app, back
        orion = next(f for f in FIGURES if f[0] == "Ori")
        self.x, self.y = orion[3][0] + 120, orion[3][1] + 60      # Orion just off centre, to get you going
        if clock.phase() == "day":                  # only the moon shows: start on it
            self.x, self.y = MOON[0], min(HIGH - RADIUS, max(RADIUS, MOON[1]))
        self.drag = None
        self.tick = 0

    def look(self, dx, dy):
        self.x = (self.x + dx) % WIDE
        self.y = min(HIGH - RADIUS, max(RADIUS, self.y + dy))

    def step(self):
        self.tick += 1
        forward, side, turn, tilt, _ = self.back.controls()
        self.look((side + turn) * SPEED, (tilt - forward) * SPEED)
        if clock.phase() != "day":
            found = self.app.cafe.data["sky"]
            for key, _, _, (x, y), _, _ in FIGURES:
                if key not in found and math.hypot(aside(x, self.x), y - self.y) < FIND:
                    found.append(key)
                    self.app.cafe.count("constellations")       # which saves it too
                    self.app.check_awards()

    # ---- input -------------------------------------------------------------
    def act(self, name, arg=None):
        if name == "done":
            self.app.screen = self.back

    def press(self, button):
        if button in ("a", "b", "start"):
            self.act("done")

    def move(self, dx, dy):
        if not any(self.back.controls()[:2]):       # a stick or arrow is already aiming, in step()
            self.look(dx * 24, dy * 24)

    def tap(self, pos):
        if self.at(pos) is None:
            self.drag = pos
        else:
            View.tap(self, pos)

    def hover(self, pos):
        if self.drag:
            self.look(self.drag[0] - pos[0], self.drag[1] - pos[1])
            self.drag = pos

    def release(self):
        self.drag = None

    # ---- drawing -----------------------------------------------------------
    def draw(self, s):
        self.s, self.buttons = s, []
        phase, tick = clock.phase(), self.tick
        left, top = int(self.x) - EYE[0], int(self.y) - EYE[1]
        s.fill(INK)
        s.blit(backdrop(phase), (-(left % WIDE), -top))
        s.blit(backdrop(phase), (WIDE - left % WIDE, -top))
        day = phase == "day"

        def at(x, y):
            return round(EYE[0] + aside(x, self.x)), y - top

        def star(x, y, size, colour):
            pygame.draw.circle(s, colour, (x, y), size)
            if size > 1:
                s.fill(colour, (x - size * 3, y, size * 6 + 1, 1))
                s.fill(colour, (x, y - size * 3, 1, size * 6 + 1))

        rng = random.Random(23)
        for n in range(30 if day else 320):             # the bright ones, winking
            x, y = at(rng.randrange(WIDE), rng.randrange(HIGH))
            if not -9 < x < W + 9:
                continue
            colour = rng.choice(((255, 255, 255), (190, 214, 255), (255, 232, 190), (255, 190, 170)))
            wink = math.sin(tick / (9 + n % 7) + n)
            size = 2 if n % 23 == 0 and wink > -.3 else 1
            star(x, y, size, colour if wink > -.6 else tuple(c * 2 // 3 for c in colour))
        found, aimed = self.app.cafe.data["sky"], None
        if not day:
            for key, name, meaning, (fx, fy), stars, joins in FIGURES:
                if abs(aside(fx, self.x)) > 640 or abs(fy - self.y) > 640:
                    continue
                near = math.hypot(aside(fx, self.x), fy - self.y)
                mx, my = at(fx, fy)
                points = [(mx + round(a), my + round(b)) for a, b in stars]
                if near < SEE or key in found:
                    for a, b in joins:
                        pygame.draw.line(s, (130, 150, 226) if near < SEE else (70, 82, 140), points[a], points[b], 1)
                    if near < SEE and (not aimed or near < aimed[0]):
                        aimed = near, name, meaning, key in found
                for n, (x, y) in enumerate(points):
                    star(x, y, 3 if (tick // 14 + n) % 6 == 0 else 2, (255, 244, 206))
        self.moon(s, at(*MOON), day)
        if not day:
            x, y = at(*PLANET)                          # a ringed planet
            pygame.draw.ellipse(s, (206, 178, 140), (x - 30, y - 9, 60, 18), 2)
            pygame.draw.circle(s, (226, 188, 128), (x, y), 15)
            pygame.draw.circle(s, (196, 150, 104), (x - 3, y + 4), 10)
            pygame.draw.arc(s, (240, 214, 170), (x - 30, y - 9, 60, 18), math.pi, math.tau, 2)
            x, y = at(*COMET)                           # and a slow comet
            for i in range(30):
                s.fill((200 - i * 5, 226 - i * 5, 255 - i * 4), (x + i * 3, y - i * 1.4, 3, max(1, 4 - i // 8)))
            pygame.draw.circle(s, (236, 248, 255), (x, y), 4)
            if tick % 260 < 34:                         # a shooting star
                k = tick % 260
                seed = random.Random(tick // 260)
                x, y = EYE[0] - 140 + seed.randrange(220) + k * 6, EYE[1] - 140 + seed.randrange(140) + k * 3
                pygame.draw.line(s, (255, 255, 255), (x, y), (x - 34, y - 17), 2)
        s.blit(eyepiece(), (0, 0))
        self.button(8, 8, 118, "STOP LOOKING", WOOD, "done")
        if day:
            center(s, 320, 372, "THE STARS COME OUT AT NIGHT; ONLY THE PALE MOON NOW", WOOD_L)
        else:
            center(s, 582, 14, "FOUND", WOOD_L)
            center(s, 582, 28, f"{len(found)} OF {len(FIGURES)}", GOLD)
            if aimed:
                _, name, meaning, got = aimed
                meant = "" if meaning == name else meaning
                wide = max(art.width(name), art.width(meant)) + 16
                rect(s, 320 - wide // 2, 322, wide, 30 if meant else 18, INK, BTN)
                center(s, 320, 327, name, GOLD if got else CREAM)
                if meant:
                    center(s, 320, 339, meant, WOOD_L)
            self.pointer(s, found)
        hint = f"AIM: STICK, ARROWS OR DRAG   {self.app.button_name('b')}: BACK"
        rect(s, 320 - art.width(hint) // 2 - 8, H - 18, art.width(hint) + 16, 16, INK, BTN)
        center(s, 320, H - 14, hint, CREAM)

    def pointer(self, s, found):
        """A little arrow round the rim towards the nearest one you have not found yet."""
        left = [(math.hypot(aside(f[3][0], self.x), f[3][1] - self.y), f) for f in FIGURES if f[0] not in found]
        if not left:
            center(s, 58, 46, "ALL FOUND!", GOLD)
            return
        far, (*_, (x, y), _, _) = min(left, key=lambda pair: pair[0])
        if far < SEE:
            return
        angle = math.atan2(y - self.y, aside(x, self.x))

        def out(r, turn=0.0):
            return EYE[0] + math.cos(angle + turn) * r, EYE[1] + math.sin(angle + turn) * r

        pygame.draw.polygon(s, GOLD, (out(RADIUS - 2), out(RADIUS - 18, .05), out(RADIUS - 18, -.05)))

    def moon(self, s, at, day):
        x, y = at
        r, phase = 44, moon_phase()
        light, dark = ((226, 234, 246), (150, 190, 232)) if day else ((244, 240, 214), (34, 38, 70))
        pygame.draw.circle(s, dark, (x, y), r)
        k = math.cos(phase * math.tau)                  # where the shadow's edge falls
        for row in range(-r, r + 1):
            half = math.sqrt(r * r - row * row)
            a, b = (k * half, half) if phase < .5 else (-half, -k * half)
            if b - a >= 1:
                s.fill(light, (x + a, y + row, b - a, 1))
        if not day:
            for cx, cy, size in ((-14, -12, 9), (12, 8, 12), (-6, 20, 5), (18, -18, 4), (-24, 6, 4)):
                pit = s.get_at((int(x + cx), int(y + cy))) if 0 <= x + cx < W and 0 <= y + cy < H else dark
                pygame.draw.circle(s, tuple(int(c * .86) for c in pit[:3]), (x + cx, y + cy), size)
