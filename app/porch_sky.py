"""The telescope on the patio rail: a round look at the sky, to aim where you like.

Original constellations hide up there. The moon shows tonight's real phase. All drawn in code.
"""
import datetime as dt
import math
import random

import pygame

import art
import clock
from art import BTN, CREAM, GOLD, INK, WOOD, WOOD_L, center, rect
from ui import View

W, H = 640, 400
WIDE, HIGH = 1500, 900          # the patch of sky it can swing across
EYE, RADIUS = (320, 192), 172
SPEED = 5
# name, where, stars (from there), which are joined
FIGURES = (
    ("THE TEACUP", (300, 260), ((-50, -20), (40, -22), (28, 30), (-38, 30), (68, -8), (60, 18)),
     ((0, 1), (1, 2), (2, 3), (3, 0), (1, 4), (4, 5), (5, 2))),
    ("THE SLEEPY CAT", (760, 190), ((-60, 24), (-30, -6), (-44, -38), (-20, -18), (0, -40), (4, -4), (58, 6), (74, -28), (44, 34), (-26, 34)),
     ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (6, 8), (8, 9), (9, 0))),
    ("THE GAMEPAD", (1190, 300), ((-66, -10), (-30, -28), (30, -28), (66, -10), (52, 34), (20, 8), (-20, 8), (-52, 34)),
     ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 0))),
    ("THE LANTERN", (430, 650), ((0, -56), (-28, -24), (28, -24), (-28, 26), (28, 26), (0, 50)),
     ((0, 1), (0, 2), (1, 3), (2, 4), (3, 5), (4, 5), (1, 2), (3, 4))),
    ("THE LITTLE BELL", (900, 560), ((0, -46), (-22, -20), (22, -20), (-40, 30), (40, 30), (0, 46)),
     ((0, 1), (0, 2), (1, 3), (2, 4), (3, 4), (5, 3), (5, 4))),
    ("THE OLD SWORD", (1220, 690), ((56, -58), (20, -20), (-18, 18), (-42, -2), (4, 40), (-44, 46)),
     ((0, 1), (1, 2), (3, 2), (2, 4), (2, 5))),
)
PLANET, COMET, MOON = (1050, 130), (170, 520), (650, 420)
_made = {}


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
            for _ in range(420):                                    # the river, corner to corner
                x = rng.uniform(0, WIDE)
                y = HIGH * .85 - x * .48 + rng.gauss(0, 55)
                s.blit(haze, (x - 45, y - 45))
            for _ in range(2600 if phase == "night" else 900):
                x = rng.uniform(0, WIDE)
                y = HIGH * .85 - x * .48 + rng.gauss(0, 70) if rng.random() < .45 else rng.uniform(0, HIGH)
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
        self.x, self.y = 520.0, 330.0       # the middle of what you see
        self.drag = None
        self.found = set()
        self.tick = 0

    def look(self, dx, dy):
        self.x = min(WIDE - RADIUS, max(RADIUS, self.x + dx))
        self.y = min(HIGH - RADIUS, max(RADIUS, self.y + dy))

    def step(self):
        self.tick += 1
        forward, side, turn, tilt, _ = self.back.controls()
        self.look((side + turn) * SPEED, (tilt - forward) * SPEED)
        if clock.phase() != "day":
            for name, (x, y), _, _ in FIGURES:
                if name not in self.found and math.hypot(x - self.x, y - self.y) < 70:
                    self.found.add(name)
                    self.app.cafe.count("constellations")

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
        s.blit(backdrop(phase), (-left, -top))
        day = phase == "day"

        def at(x, y):
            return x - left, y - top

        def star(x, y, size, colour):
            pygame.draw.circle(s, colour, (x, y), size)
            if size > 1:
                s.fill(colour, (x - size * 3, y, size * 6 + 1, 1))
                s.fill(colour, (x, y - size * 3, 1, size * 6 + 1))

        rng = random.Random(23)
        for n in range(14 if day else 150):             # the bright ones, winking
            x, y = at(rng.randrange(WIDE), rng.randrange(HIGH))
            colour = rng.choice(((255, 255, 255), (190, 214, 255), (255, 232, 190), (255, 190, 170)))
            wink = math.sin(tick / (9 + n % 7) + n)
            size = 2 if n % 9 == 0 and wink > -.3 else 1
            star(x, y, size, colour if wink > -.6 else tuple(c * 2 // 3 for c in colour))
        for name, (fx, fy), stars, joins in FIGURES:
            near = math.hypot(fx - self.x, fy - self.y)
            points = [at(fx + a, fy + b) for a, b in stars]
            if not day:
                if near < 110:
                    for a, b in joins:
                        pygame.draw.line(s, (120, 140, 214), points[a], points[b], 1)
                    center(s, *at(fx, fy + 66), name, CREAM)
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
            center(s, 582, 28, f"{len(self.found)} OF {len(FIGURES)}", GOLD)
        hint = f"AIM: STICK, ARROWS OR DRAG   {self.app.button_name('b')}: BACK"
        rect(s, 320 - art.width(hint) // 2 - 8, H - 18, art.width(hint) + 16, 16, INK, BTN)
        center(s, 320, H - 14, hint, CREAM)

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
