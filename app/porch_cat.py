"""The porch cat off its rail: once it likes you, it may hop down, trot over, say hello and go back to sleep."""
import math
import random

import pygame

import art
import state
from art import INK

LIKES_AT = (1, 5, 12, 25, 50)       # kindnesses for each heart
CHANCE = .15                        # per heart, each time it considers it
FIRST_LOOK = (150, 420)             # frames after you step out
NEXT_LOOK = (2700, 5400)            # and between later thoughts
PACE = 2.4
JUMP = 14                           # frames off the rail, and back on
HELLO = 130
ENOUGH = 3                          # pets before it has had its fill
LEFT_IT = 45                        # step this far from where you were and it heads home
PERCH = 24                          # how high the rail is
_made = {}


def hearts(deeds):
    """0 to 5: how much the cat likes you, from pets and catnip."""
    kind = deeds.get("cat_pets", 0) + deeds.get("catnip", 0)
    return sum(kind >= n for n in LIKES_AT)


def _art(key, draw):
    if key not in _made:
        s = pygame.Surface((46, 36), pygame.SRCALPHA)
        draw(s)
        _made[key] = s
    return _made[key]


def _head(s, coat, fur, shade, patch, x, y, meowing):
    for side in (-1, 1):
        ear = [(x + side * 9, y - 2), (x + side * 8, y - 11), (x + side * 2, y - 6)]
        pygame.draw.polygon(s, fur, ear); pygame.draw.polygon(s, INK, ear, 1)
        s.fill((236, 150, 160), (x + side * 7 - 1, y - 8, 2, 3))
    pygame.draw.circle(s, INK, (x, y), 9); pygame.draw.circle(s, fur, (x, y), 8)
    if patch:
        pygame.draw.circle(s, shade, (x + 4, y - 3), 3)
    for side in (-1, 1):
        s.fill((250, 214, 90), (x + side * 4 - 2, y - 3, 4, 4)); s.fill(INK, (x + side * 4 - 1, y - 3, 1, 4))
    s.fill((226, 120, 134), (x - 1, y + 2, 3, 2))
    if meowing:
        pygame.draw.ellipse(s, INK, (x - 3, y + 3, 7, 6)); s.fill((244, 130, 150), (x - 1, y + 6, 3, 2))


def walking(coat, colours, frame, flip):
    """Side on, tail up, four little legs."""
    def draw(s):
        fur, shade, patch = colours
        tail = [(34, 20), (40, 15), (40 + (frame % 4 == 1) * 2, 6)]
        for colour, wide in ((INK, 7), (shade, 5)):
            pygame.draw.lines(s, colour, False, tail, wide)
            pygame.draw.circle(s, colour, tail[-1], wide // 2)
        for n, px in enumerate((15, 20, 29, 34)):
            lift = 2 if (frame + n) % 4 == 0 else 0
            s.fill(INK, (px - 3, 22, 6, 13 - lift)); s.fill(fur if n % 2 else shade, (px - 2, 23, 4, 11 - lift))
        body = pygame.Rect(11, 15, 27, 13)
        pygame.draw.ellipse(s, INK, body.inflate(2, 2)); pygame.draw.ellipse(s, fur, body)
        for x in (24, 29, 33):
            pygame.draw.line(s, shade, (x, 16), (x + 1, 21), 2)
        if patch:
            pygame.draw.ellipse(s, patch, (19, 16, 9, 7))
        _head(s, coat, fur, shade, patch, 11, 14, False)
    image = _art(f"walk {coat} {frame % 4}", draw)
    if flip:
        key = f"walk {coat} {frame % 4} flip"
        if key not in _made:
            _made[key] = pygame.transform.flip(image, True, False)
        return _made[key]
    return image


def sitting(coat, colours, meowing):
    """Sat up, looking at you."""
    def draw(s):
        fur, shade, patch = colours
        tail = [(29, 31), (38, 32), (40, 25)]
        for colour, wide in ((INK, 7), (shade, 5)):
            pygame.draw.lines(s, colour, False, tail, wide)
            pygame.draw.circle(s, colour, tail[-1], wide // 2)
        body = pygame.Rect(13, 17, 20, 18)
        pygame.draw.ellipse(s, INK, body.inflate(2, 2)); pygame.draw.ellipse(s, fur, body)
        pygame.draw.ellipse(s, shade if coat == "black" else (250, 232, 214), (18, 21, 10, 11))
        if patch:
            pygame.draw.ellipse(s, patch, (26, 22, 7, 9))
        for px in (15, 25):
            pygame.draw.ellipse(s, INK, (px - 1, 30, 9, 6)); pygame.draw.ellipse(s, fur, (px, 31, 7, 4))
        _head(s, coat, fur, shade, patch, 23, 13, meowing)
    return _art(f"sit {coat} {meowing}", draw)


class Greeting:
    """One visit down from the rail: coming, hello, going."""

    def __init__(self, home, corner_z):
        self.x, self.z = home
        self.home, self.corner_z = home, corner_z
        self.what, self.t, self.total, self.flip = "down", 0, 0, False
        self.pets, self.met = 0, None   # and where you stood when it said hello
        self.tipped = None              # (your view before, where we tipped it)

    @property
    def up(self):
        if self.what == "down":
            return PERCH * (1 - self.t / JUMP) + math.sin(math.pi * self.t / JUMP) * 10
        if self.what == "up":
            return PERCH * self.t / JUMP + math.sin(math.pi * self.t / JUMP) * 10
        return 0

    def through_cafe(self, goal):
        """Would a straight line there go in at the walls?"""
        for i in range(1, 40):
            x, z = self.x + (goal[0] - self.x) * i / 40, self.z + (goal[1] - self.z) * i / 40
            if state.WALL_L - 8 < x < state.WALL_R + 8 and z > self.corner_z + 8:
                return True
        return False

    def walk(self, goal):
        """A step toward it, round the cafe's corner if it is down a side. True on arrival."""
        gx, gz = goal
        if self.through_cafe(goal):                     # round the corner on that side
            far = gx if gz > self.corner_z else self.x
            gx, gz = (-60.0 if far < 320 else 700.0, self.corner_z)
        away = math.hypot(gx - self.x, gz - self.z)
        if away > .5:
            self.flip = gx > self.x
            step = min(PACE, away)
            self.x += (gx - self.x) / away * step
            self.z += (gz - self.z) / away * step
        return math.dist((self.x, self.z), goal) <= PACE

    def step(self, goal, you):
        """False once it is back asleep. `goal` is where it wants to sit, `you` where you stand."""
        self.t += 1
        self.total += 1
        if self.what == "down" and self.t >= JUMP:
            self.what, self.t = "coming", 0
        elif self.what == "coming":
            if self.walk(goal):
                self.what, self.t, self.met = "hello", 0, you
            elif self.total > 600:          # you wandered off; it gives up
                self.what, self.t = "going", 0
        elif self.what == "hello" and (self.t >= HELLO or math.dist(you, self.met) > LEFT_IT):
            self.what, self.t = "going", 0
        elif self.what == "going" and self.walk(self.home):
            self.what, self.t = "up", 0
        elif self.what == "up" and self.t >= JUMP:
            return False
        return True

    def stay(self):
        """A pet while it is by you: it lingers, until it has had enough."""
        if self.what == "hello":
            self.pets += 1
            self.t = 0 if self.pets < ENOUGH else HELLO - 45

    def image(self, coat, colours, tick):
        if self.what == "hello":
            return sitting(coat, colours, self.t < 24 or 60 < self.t < 80)
        return walking(coat, colours, tick // 3 if self.what in ("coming", "going") else 0, self.flip)


def wait(span):
    return random.randint(*span)


def fancies_it(deeds):
    return random.random() < CHANCE * hearts(deeds)
