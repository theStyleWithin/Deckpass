"""Picking things up and throwing them: cups off the tables, and glass that breaks.

Cartoon mischief with no harm done: windows and the bakery case stay broken until you next come
in, a new cup turns up on the table, and everyone tells you what they think. It follows the same
switch as punching, so a child's account needs a parent's say-so.
"""
import array
import math
import random

import pygame

import pottery

GRAVITY, SPEED = .3, 11.0       # per frame
REACH = 62                      # how near a table or some glass must be to take from it
POT_AIM = .18                  # a pot of yours is only helped to when you are squarely facing it
AIM = .5                        # how far off (radians) a throw still finds a window or the case
RETURNS = 1800                  # frames before a table has a new cup
ALARM = 110                     # frames everyone stays shaken
MOST = 170                      # bits of glass and china kept

# what they shout: at a throw, and at each kind of breaking. The cat girl goes EEEK!
GASP = {"waitress": ["EEEK!", "EEEK! NOT THE CUP!"], "barista": ["HEY! PUT THAT DOWN!", "WHOA, WHOA, WHOA!"],
        "doorman": ["OI!"], "guest": ["LOOK OUT!", "UH OH..."]}
CRY = {"window": {"waitress": ["EEEK! THE WINDOW!", "EEEK!! GLASS!"],
                  "barista": ["MY WINDOW! MY BEAUTIFUL WINDOW!", "DO YOU KNOW WHAT GLASS COSTS?!"],
                  "doorman": ["THAT WAS A PERFECTLY GOOD WINDOW."],
                  "guest": ["IS EVERYONE OKAY?!", "DID YOU SEE THAT?!"]},
       "case": {"waitress": ["EEEK! THE CAKES!", "EEEK!! NOT THE PASTRIES!"],
                "barista": ["NOT THE DISPLAY CASE!", "I BAKED THOSE THIS MORNING!"],
                "doorman": ["OH, THAT'S COMING OUT OF SOMEONE'S PAY."],
                "guest": ["THE BROWNIES! NOOO!", "OH NO, IS ANYONE CUT?"]},
       "cup": {"waitress": ["EEEK!", "EEEK! ARE YOU OKAY?"], "barista": ["THAT WAS A GOOD CUP.", "CAREFUL!"],
               "doorman": ["WATCH IT."], "guest": ["YIKES!", "MIND THE COFFEE!"]},
       "pot": {"waitress": ["EEEK! YOUR BEAUTIFUL POT!", "EEEK!! NOT THE POTTERY!"],
               "barista": ["SOMEBODY MADE THAT BY HAND!", "THAT ONE WAS MY FAVOURITE."],
               "doorman": ["THAT TOOK SOMEONE ALL EVENING."],
               "guest": ["NOT THE POT!", "AWW, IT WAS SO PRETTY."]},
       "bonk": {"waitress": ["EEEK! OW, MY EARS!"], "barista": ["OW! WHAT WAS THAT FOR?!"],
                "doorman": ["YOU DID NOT JUST DO THAT."], "guest": ["OW! HEY!", "RUDE! SO RUDE!"]}}


def kind_of(key):
    return key if key in GASP else "barista" if key.startswith("staff") else "guest"


class Mayhem:
    def __init__(self, rng=random):
        self.rng = rng
        self.held = None                # "cup" or "glass"
        self.flying = None              # [x, z, up, vx, vz, vy, what, age]
        self.taken = {}                 # table number: frames until its new cup
        self.windows = {}               # (wall, window number): (along, up) where it was hit
        self.case = False               # the bakery case is smashed
        self.bits = []                  # [x, z, up, vx, vz, vy, size, angle, spin, colour, glass]
        self.alarm, self.cries = 0, {}  # frames shaken, and who says what
        self.flash = 0
        self.displayed = []             # (x, z, height of its board, pot) of what stands on the shelves
        self.broken_pot = None          # the one a throw has just taken off them

    # ---- what people do about it ------------------------------------------------
    def react(self, lines, who, hit=None):
        """Everyone about starts; the staff and one guest say something."""
        self.alarm = ALARM
        guests = [k for k in who if kind_of(k) == "guest"]
        speakers = [k for k in ("waitress", "barista", "doorman") if k in who]
        speakers += [hit] if hit else self.rng.sample(guests, min(1, len(guests)))
        self.cries = {k: self.rng.choice(lines[kind_of(k)]) for k in speakers}

    # ---- hands ----------------------------------------------------------------------
    def take_cup(self, table):
        self.held, self.taken[table] = "cup", RETURNS

    def take_glass(self, x, z, reach):
        near = [b for b in self.bits if b[10] and not b[2] and math.hypot(b[0] - x, b[1] - z) <= reach]
        for b in near[:4]:
            self.bits.remove(b)
        if near:
            self.held = "glass"

    def glass_near(self, x, z, reach):
        return any(b[10] and not b[2] and math.hypot(b[0] - x, b[1] - z) <= reach for b in self.bits)

    def throw(self, start, yaw, targets):
        """Let go. It finds the nearest window or the case in front of you, or just sails."""
        x, z, up = start
        best = None
        for tx, tz, tup, *cone in targets:
            off = abs((math.atan2(tx - x, z - tz) - yaw + math.pi) % math.tau - math.pi)
            if off <= (cone[0] if cone else AIM) and (best is None or off < best[0]):
                best = off, tx, tz, tup
        if best:
            _, tx, tz, tup = best
            frames = max(8.0, math.hypot(tx - x, tz - z) / SPEED)
            v = ((tx - x) / frames, (tz - z) / frames, (tup - up) / frames + GRAVITY * frames / 2)
        else:
            v = (math.sin(yaw) * SPEED, -math.cos(yaw) * SPEED, 2.5)
        self.flying = [x, z, up, *v, self.held, 0]
        self.held = None

    def punched(self, what, at, away, wide, which=None, hit=None):
        """A fist through glass: a window (which one, and where on it) or the bakery case."""
        x, z, up = at
        if what == "window":
            self.windows[which] = hit
        else:
            self.case = True
        self.flash = 6
        self.shatter(x, z, up, away, 40, wide)
        return "glass", what, None

    # ---- a frame ----------------------------------------------------------------------
    def step(self, room, folk, tables):
        """Move everything. Gives what broke this frame, as (sound, "window"/"case"/"cup"/"bonk"), or None.

        room: (x0, x1, z0, z1, tall, windows, counter_z, counter_x, counter_high, case_wide, table_top)
        """
        self.alarm = max(0, self.alarm - 1)
        self.flash = max(0, self.flash - 1)
        for n in list(self.taken):
            self.taken[n] -= 1
            if self.taken[n] <= 0:
                del self.taken[n]
        for b in self.bits:
            if b[2] or b[5]:
                b[0] += b[3]; b[1] += b[4]; b[2] += b[5] - GRAVITY / 2; b[5] -= GRAVITY; b[7] += b[8]
                b[0] = min(room[1] - 3, max(room[0] + 3, b[0])); b[1] = min(room[3] - 3, max(room[2] + 3, b[1]))
                if b[2] <= 0:
                    b[2] = 0
                    if b[5] < -2.5:                     # a little skip off the boards
                        b[5], b[3], b[4] = -b[5] * .3, b[3] * .5, b[4] * .5
                    else:
                        b[3] = b[4] = b[5] = 0
        if not self.flying:
            return None
        x0, x1, z0, z1, tall, windows, counter_z, counter_x, counter_high, case_wide, table_top = room
        f = self.flying
        x, z, up = f[0], f[1], f[2]
        nx, nz, nup = x + f[3], z + f[4], up + f[5] - GRAVITY / 2
        f[5] -= GRAVITY
        f[7] += 1
        what = f[6]
        for px, pz, board, pot in self.displayed:       # a shelf stands out from its wall, so before that
            if math.hypot(px - nx, pz - nz) <= 16 and board - 6 <= nup <= board + 34:
                self.broken_pot = pot
                clay = pottery.shards(pot)
                for n in range(22):
                    a = self.rng.uniform(0, math.tau)
                    fast = self.rng.uniform(.4, 2.4)
                    self.bits.append([px, pz, board + 12, math.cos(a) * fast - f[3] / SPEED,
                                      math.sin(a) * fast - f[4] / SPEED, self.rng.uniform(-1, 3),
                                      self.rng.uniform(1.8, 4.5), self.rng.uniform(0, math.tau),
                                      self.rng.uniform(-.5, .5), clay[n % len(clay)], False])
                return self.landed(what, px, pz, board + 8, (-f[3] / SPEED, -f[4] / SPEED), "glass", "pot")
        wall = "back" if nz <= z0 else "front" if nz >= z1 else "left" if nx <= x0 else "right" if nx >= x1 else None
        if wall:
            along = (nx - x0 if wall in ("back", "front") else nz - z0) % (x1 - x0)
            for n, (left, right, top, bottom) in enumerate(windows.get(wall, ()) if isinstance(windows, dict) else windows):
                if left - x0 - 4 <= along <= right - x0 + 4 and bottom - 6 <= nup <= top + 6 \
                        and (wall, n) not in self.windows:
                    self.windows[wall, n] = along, nup
                    at = (min(x1 - 6, max(x0 + 6, nx)), min(z1 - 6, max(z0 + 6, nz)))
                    away = {"back": (0, 1), "front": (0, -1), "left": (1, 0), "right": (-1, 0)}[wall]
                    self.shatter(at[0], at[1], nup, away, 46, right - left)
                    return self.landed(what, at[0], at[1], nup, away, "glass", "window")
            at = (min(x1 - 6, max(x0 + 6, nx)), min(z1 - 6, max(z0 + 6, nz)))
            return self.landed(what, at[0], at[1], max(0, nup), (-f[3] / SPEED, -f[4] / SPEED), "cup", "cup")
        if (z - counter_z) * (nz - counter_z) <= 0 and counter_x[0] <= nx <= counter_x[1] and nup <= counter_high:
            front = z > counter_z
            side = 1 if front else -1
            if front and nx >= counter_x[1] - case_wide and not self.case:
                self.case = True
                self.shatter(nx, counter_z + 3, nup, (0, 1), 40, case_wide)
                return self.landed(what, nx, counter_z + 3, nup, (0, side), "glass", "case")
            return self.landed(what, nx, counter_z + side * 3, nup, (0, side), "cup", "cup")
        for key, who in folk.items():
            if f[7] > 3 and who.get("top") and math.hypot(who["x"] - nx, who["z"] - nz) <= 18 and 6 < nup <= who["top"] + 5:
                return self.landed(what, nx, nz, nup, (-f[3] / SPEED, -f[4] / SPEED), "cup", "bonk", key)
        if f[5] < 0 and f[7] > 6 and nup <= table_top < up and \
                any(math.hypot((nx - tx) / 34, (nz - tz) / 20) < 1 for tx, tz in tables):
            return self.landed(what, nx, nz, table_top, (0, 0), "cup", "cup")
        if nup <= 0:
            return self.landed(what, nx, nz, 1, (0, 0), "cup", "cup")
        f[0], f[1], f[2] = nx, nz, nup
        return None

    def landed(self, what, x, z, up, away, sound, broke, hit=None):
        """What you threw goes to pieces."""
        rng = self.rng
        self.flying = None
        self.flash = 6 if broke in ("window", "case", "pot") else 0
        glass = what == "glass"
        clay = pottery.shards(what) if isinstance(what, dict) else None
        for n in range(8 if glass else 24 if clay else 16):
            colour = (196, 232, 244) if glass else (240, 232, 220)
            if clay:
                colour = clay[n % len(clay)]            # a pot breaks in its own colours
            elif not glass and n > 9:
                colour = (110, 66, 46)                  # and the coffee
            a = rng.uniform(0, math.tau)
            fast = rng.uniform(.4, 2.6)
            self.bits.append([x, z, max(1, up), math.cos(a) * fast + away[0], math.sin(a) * fast + away[1],
                              rng.uniform(-1, 3), rng.uniform(1.5, 3.5), rng.uniform(0, math.tau),
                              rng.uniform(-.5, .5), colour, glass])
        del self.bits[:-MOST]
        return sound, broke, hit

    def shatter(self, x, z, up, away, how_many, wide):
        rng = self.rng
        along = (away[1] and 1, away[0] and 1)          # spread along the pane
        for _ in range(how_many):
            over = rng.gauss(0, wide / 4)
            fast = rng.uniform(.3, 3.4)
            self.bits.append([x + along[0] * over, z + along[1] * over, max(1, up + rng.uniform(-24, 24)),
                              away[0] * fast + rng.uniform(-.8, .8), away[1] * fast + rng.uniform(-.8, .8),
                              rng.uniform(-1, 3.5), rng.uniform(2, 6), rng.uniform(0, math.tau),
                              rng.uniform(-.6, .6),
                              rng.choice(((196, 232, 244), (150, 200, 224), (236, 250, 255))), True])


# ---- the look of it -----------------------------------------------------------------
def draw_bit(s, at, size, angle, colour, resting):
    """One shard: a spinning sliver with a bright edge, flatter once it is on the floor."""
    squat = .45 if resting else 1.0
    points = [(at[0] + math.cos(angle + a) * size * r, at[1] + math.sin(angle + a) * size * r * squat)
              for a, r in ((0, 1.6), (2.3, .9), (4.0, .7))]
    pygame.draw.polygon(s, colour, points)
    pygame.draw.line(s, (255, 255, 255), points[0], points[1])


def break_window(image, box, at, seed, dark=(6, 8, 20)):
    """Knock a window out of a painted wall: jagged teeth round the frame, a ragged hole, cracks."""
    rng = random.Random(seed)
    box = pygame.Rect(box).clip(image.get_rect())
    pane = image.subsurface(box)
    wide, high = box.size
    cx, cy = min(wide - 6, max(6, at[0] - box.x)), min(high - 6, max(6, at[1] - box.y))
    hole = []
    for i in range(18):
        a = i * math.tau / 18
        r = (rng.uniform(.34, .72) if i % 2 else rng.uniform(.2, .4))
        hole.append((min(wide - 1, max(0, cx + math.cos(a) * wide * r)), min(high - 1, max(0, cy + math.sin(a) * high * r))))
    if dark:
        pygame.draw.polygon(pane, dark, hole)                   # the dark outside
    pygame.draw.polygon(pane, (210, 240, 250), hole, 1)         # the broken edge catching light
    for i in range(0, 18, 2):                                   # cracks running off to the frame
        x, y = hole[i + 1]
        a = math.atan2(y - cy, x - cx)
        for _ in range(3):
            a += rng.uniform(-.5, .5)
            nx, ny = x + math.cos(a) * rng.uniform(4, 10), y + math.sin(a) * rng.uniform(4, 10)
            pygame.draw.line(pane, (222, 244, 252), (x, y), (nx, ny))
            x, y = nx, ny
    for _ in range(9):                                          # slivers still in the frame
        x = rng.uniform(0, wide)
        foot = rng.random() < .5
        y, d = (high - 1, -1) if foot else (0, 1)
        pygame.draw.polygon(pane, (180, 220, 236), [(x - 3, y), (x + 3, y), (x + rng.uniform(-2, 2), y + d * rng.uniform(4, 11))])


def broken_case(picture):
    """The bakery case with its glass gone to teeth and cracks. The cakes are still in there."""
    s = picture.copy()
    rng = random.Random(5)
    wide = s.get_width()
    for x, y in ((18, 20), (45, 24)):
        for i in range(9):
            a = i * math.tau / 9 + rng.uniform(-.2, .2)
            end = x + math.cos(a) * rng.uniform(9, 20), min(33, max(10, y + math.sin(a) * rng.uniform(8, 14)))
            pygame.draw.line(s, (30, 20, 24), (x, y), (end[0] + 1, end[1] + 1))
            pygame.draw.line(s, (232, 248, 255), (x, y), end)
        pygame.draw.polygon(s, (40, 26, 28), [(x + math.cos(i * math.tau / 7) * (4 if i % 2 else 8),
                                               y + math.sin(i * math.tau / 7) * (3 if i % 2 else 6)) for i in range(7)], 2)
    for x in range(3, wide - 3, 7):
        pygame.draw.polygon(s, (196, 232, 244), [(x, 34), (x + 5, 34), (x + rng.randint(0, 5), 34 - rng.randint(2, 6))])
    return s


# ---- the noise ------------------------------------------------------------------------
def crash(glass=True, rate=44100, channels=2):
    """Breaking glass, made in code: a sharp burst, then bright pieces tinkling down. Or a cup's clink."""
    rng = random.Random(3 if glass else 4)
    long = int(rate * (1.1 if glass else .35))
    mix = [0.0] * long
    last = 0.0
    for n in range(int(rate * (.22 if glass else .07))):        # the smash: noise with the rumble taken out
        white = rng.uniform(-1, 1)
        mix[n] += (white - last) * .5 * math.exp(-n / (rate * (.05 if glass else .015)))
        last = white
    for i in range(46 if glass else 7):                         # the pieces
        start = int(rate * (rng.random() ** 2 * (.75 if glass else .12)))
        pitch = rng.uniform(2600, 7600) if glass else rng.uniform(1100, 3200)
        loud = rng.uniform(.08, .3) * (1 - start / long)
        fade = rate * rng.uniform(.012, .06)
        for n in range(start, min(long, start + int(fade * 5))):
            k = n - start
            mix[n] += loud * math.exp(-k / fade) * math.sin(math.tau * pitch * k / rate)
    out = array.array("h")
    for v in mix:
        out.extend([int(max(-1.0, min(1.0, v)) * 9000)] * channels)
    return out
