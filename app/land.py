"""The ground the cafe stands on, seen past the patio's rails: a shore with trees, running back inland.

It lies a little below the deck and is drawn before it, over the painted valley, so the cafe sits on
something instead of hanging in the air.
"""
import math
import random

import pygame

import state

DROP = 70                       # how far the ground lies below the boards
K = 6                           # room steps to one pixel of the ground's plan
SIDE, AHEAD, BEHIND = 1000, 1150, 1100  # how far it reaches past the deck's sides, rail and back
X0, Z0 = state.LEFT - SIDE, state.RAIL - AHEAD
WIDE, DEEP = int(state.RIGHT + SIDE - X0), int(state.END + BEHIND - Z0)
MIDDLE = (X0 + WIDE / 2, Z0 + DEEP / 2)
GRASS = {"spring": (116, 176, 78), "summer": (102, 164, 62), "autumn": (184, 140, 52), "winter": (214, 224, 236)}
LIGHT = {"night": (92, 100, 150), "sunset": (255, 204, 180), "sunrise": (250, 222, 214)}
_plans, _turned = {}, {}


def shade(colour, phase, k=1.0):
    light = LIGHT.get(phase, (255, 255, 255))
    return tuple(max(0, min(255, int(c * k * l / 255))) for c, l in zip(colour, light))


def plan(phase, season):
    if (phase, season) not in _plans:
        _plans.clear()
        _turned.clear()
        rng = random.Random("shore")
        w, h = WIDE // K, DEEP // K
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        grass = GRASS.get(season, GRASS["summer"])

        def coast(inset):               # a ragged shore on three sides; inland at the back runs on
            pts = [(inset + rng.randrange(7), h)]
            pts += [(inset + rng.randrange(9), y) for y in range(h - 20, inset + 8, -14)]
            pts += [(x, inset + rng.randrange(9)) for x in range(inset + 8, w - inset - 8, 14)]
            pts += [(w - inset - rng.randrange(9), y) for y in range(inset + 8, h - 20, 14)]
            return pts + [(w - inset - rng.randrange(7), h)]
        pygame.draw.polygon(s, shade((196, 176, 138), phase), coast(0))
        pygame.draw.polygon(s, shade(grass, phase), coast(5))
        for _ in range(3200):
            x, y = rng.randrange(14, w - 14), rng.randrange(14, h)
            pygame.draw.circle(s, shade(grass, phase, rng.choice((.82, .9, 1.1))), (x, y), rng.randrange(1, 4))
        for _ in range(200):            # stones
            x, y = rng.randrange(14, w - 14), rng.randrange(14, h)
            pygame.draw.circle(s, shade((148, 144, 148), phase), (x, y), rng.randrange(1, 3))
        under = pygame.Rect((state.LEFT - X0) // K - 3, (state.RAIL - Z0) // K - 3,
                            (state.RIGHT - state.LEFT) // K + 6, (state.END - state.RAIL) // K + 6)
        pygame.draw.rect(s, shade((112, 104, 108), phase), under, border_radius=3)     # the stone footing
        _plans[phase, season] = s
    return _plans[phase, season]


def trees():
    rng = random.Random("pines")
    out = []
    while len(out) < 260:
        x, z = rng.uniform(X0 + 70, X0 + WIDE - 70), rng.uniform(Z0 + 60, Z0 + DEEP - 40)
        if state.LEFT - 70 < x < state.RIGHT + 70 and state.RAIL - 90 < z < state.END + 90:
            continue
        out.append((x, z, rng.uniform(46, 96)))
    return out


# a little herd out past the far rail, in a clearing: (x, z, facing, its own timing)
HERD = ((40, -560, 1, 0), (190, -650, -1, 47), (470, -590, -1, 91), (650, -470, 1, 133), (300, -340, 1, 20))
TREES = [t for t in trees() if not (-160 < t[0] < 840 and -760 < t[1] < state.RAIL)]
DEER_TALL = 68                  # room steps from hoof to antler tip
_deer = {}


def inked(sprite, colour):
    """The sprite with a one-pixel line drawn round it, as in a cartoon."""
    out = pygame.Surface((sprite.get_width() + 2, sprite.get_height() + 2), pygame.SRCALPHA)
    edge = pygame.mask.from_surface(sprite).to_surface(setcolor=colour, unsetcolor=(0, 0, 0, 0))
    for dx, dy in ((0, 1), (2, 1), (1, 0), (1, 2)):
        out.blit(edge, (dx, dy))
    out.blit(sprite, (1, 1))
    return out


def tufts():
    """Where the clumps of grass stand: thick by the deck, none under it."""
    rng = random.Random("tufts")
    out = []
    while len(out) < 1500:
        x, z = rng.uniform(state.LEFT - 620, state.RIGHT + 620), rng.uniform(state.RAIL - 640, state.END + 500)
        if state.LEFT - 16 < x < state.RIGHT + 16 and state.RAIL - 16 < z < state.END + 16:
            continue
        out.append((x, z, rng.uniform(16, 30), rng.randrange(4)))
    return out


TUFTS = tufts()
_blades = {}


def tuft(kind, phase, season, high):
    """A clump of pointed blades in flat tones, each inked, `high` pixels tall."""
    key = kind, phase, season, high
    if key not in _blades:
        if len(_blades) > 600:
            _blades.clear()
        rng = random.Random(kind)
        grass = GRASS[season]
        s = pygame.Surface((48, 32), pygame.SRCALPHA)
        ink = shade(grass, phase, .42)
        for n, k in enumerate((.72, .72, .95, .95, 1.18, 1.3, 1.18)):    # dark at the back, lit in front
            x, tall = 12 + rng.uniform(0, 24), rng.uniform(17, 30) * (1 - .03 * n)
            lean = rng.uniform(-9, 9)
            blade = [(x - 3, 31), (x + lean * .35 - 2, 31 - tall * .55), (x + lean, 31 - tall),
                     (x + lean * .35 + 2, 31 - tall * .55), (x + 3, 31)]
            pygame.draw.polygon(s, shade(grass, phase, k), blade)
            pygame.draw.lines(s, ink, False, blade, 1)
        _blades[key] = pygame.transform.scale(s, (max(1, high * 3 // 2), high))
    return _blades[key]


def deer(grazing, antlers, facing, phase):
    """One deer, 26 by 22 pixels, standing with its head up or down in the grass."""
    key = grazing, antlers, facing, phase
    if key not in _deer:
        s = pygame.Surface((26, 22), pygame.SRCALPHA)
        coat, dark, pale, ink = (shade(c, phase) for c in ((168, 112, 68), (112, 72, 48), (236, 220, 190), (40, 26, 22)))
        for x in (6, 9, 15, 18):                                    # legs
            s.fill(dark, (x, 14, 2, 8)); s.fill(ink, (x, 21, 2, 1))
        pygame.draw.ellipse(s, coat, (4, 8, 17, 9))
        s.fill(pale, (4, 10, 2, 4)); s.fill(pale, (8, 15, 9, 1))    # tail and belly
        if grazing:
            pygame.draw.polygon(s, coat, [(18, 9), (21, 10), (24, 18), (21, 19)])
            s.fill(coat, (21, 17, 5, 4)); s.fill(ink, (25, 19, 1, 2)); s.set_at((22, 18), ink)
            s.fill(dark, (21, 15, 2, 2))                            # ear
            if antlers:
                pygame.draw.lines(s, pale, False, [(23, 17), (25, 13), (23, 11)])
        else:
            pygame.draw.polygon(s, coat, [(17, 10), (21, 11), (23, 4), (20, 4)])
            s.fill(coat, (20, 3, 5, 4)); s.fill(ink, (24, 4, 1, 2)); s.set_at((22, 4), ink)
            s.fill(dark, (19, 2, 2, 2))
            if antlers:
                pygame.draw.lines(s, pale, False, [(21, 3), (19, 0), (17, 1)])
                pygame.draw.lines(s, pale, False, [(22, 3), (24, 0)])
        s = inked(s, shade((40, 26, 22), phase))
        _deer[key] = s if facing > 0 else pygame.transform.flip(s, True, False)
    return _deer[key]


def draw(s, view, horizon, lens, turn, phase, season, tick=0):
    """view: (x, z, height, yaw) of the camera; turn: the angle one cached step of yaw stands for."""
    cx, cz, height, yaw = view
    season = season if season in GRASS else "summer"
    W, H = s.get_size()
    step = round(yaw / turn) % round(math.tau / turn)
    base = plan(phase, season)
    if step not in _turned:
        if len(_turned) > 40:
            _turned.clear()
        _turned[step] = pygame.transform.rotate(base, math.degrees(step * turn))
    ground, angle = _turned[step], step * turn
    ox, oz = cx - MIDDLE[0], cz - MIDDLE[1]
    px = ground.get_width() / 2 + (ox * math.cos(angle) + oz * math.sin(angle)) / K
    pz = ground.get_height() / 2 + (-ox * math.sin(angle) + oz * math.cos(angle)) / K
    eye = height + DROP
    for y in range(max(0, int(horizon) + 2), H, 2):
        far = eye * lens / (y + 1 - horizon)
        if far > 1900:
            continue
        wide = max(2, round(W * far / lens / K))
        strip = pygame.Surface((wide, 1), pygame.SRCALPHA)
        strip.blit(ground, (-round(px - wide / 2), -round(pz - far / K)))
        row = pygame.transform.scale(strip, (W, 2))
        if far > 1100:                  # the far shore melts into the painted one
            row.set_alpha(int(255 * (1900 - far) / 800))
        s.blit(row, (0, y))
    fx, fz = math.sin(yaw), -math.cos(yaw)
    clumps = []
    for x, z, tall, kind in TUFTS:
        far = (x - cx) * fx + (z - cz) * fz
        side = (x - cx) * -fz + (z - cz) * fx
        if 60 < far < 620 and abs(side) < far * W / 2 / lens + 30:
            clumps.append((far, side, tall, kind))
    for far, side, tall, kind in sorted(clumps, key=lambda t: -t[0]):
        k = lens / far
        high, foot = max(2, round(tall * k)), horizon + eye * k
        if foot - high < H:
            image = tuft(kind, phase, season, min(120, high))
            s.blit(image, (round(W / 2 + side * k - image.get_width() / 2), round(foot - image.get_height())))
    seen = []
    for x, z, tall in TREES:
        far = (x - cx) * fx + (z - cz) * fz
        side = (x - cx) * -fz + (z - cz) * fx
        if 90 < far < 1700 and abs(side) < far * W / 2 / lens + 40:
            seen.append((far, side, tall, None))
    for n, (x, z, facing, late) in enumerate(HERD):
        beat = (tick + late * 7) % 420                  # mostly grazing; up to look about now and then
        x += math.sin((tick + late * 31) / 400) * 14    # ambling
        far = (x - cx) * fx + (z - cz) * fz
        side = (x - cx) * -fz + (z - cz) * fx
        if 90 < far < 1700 and abs(side) < far * W / 2 / lens + 40:
            grazing = beat < 300 and not (beat % 50 < 6)      # a lift of the head between mouthfuls
            seen.append((far, side, DEER_TALL * (1 if n % 2 == 0 else .85), deer(grazing, n % 2 == 0, facing, phase)))
    leaf = {"spring": (78, 140, 92), "summer": (52, 112, 76), "autumn": (176, 96, 48), "winter": (70, 112, 112)}[season]
    for far, side, tall, beast in sorted(seen, key=lambda t: -t[0]):
        k = lens / far
        x, foot, high = W / 2 + side * k, horizon + eye * k, tall * k
        if beast:
            big = max(1, round(high * 26 / 22)), max(1, round(high))
            s.blit(pygame.transform.scale(beast, big), (round(x - big[0] / 2), round(foot - big[1])))
            continue
        s.fill(shade((96, 68, 48), phase), (round(x - high * .05), round(foot - high * .2), max(1, round(high * .1)),
                                            max(1, round(high * .2))))
        near = high > 34                                    # close enough for separate leaves
        rng = random.Random(int(tall * 1000))
        for n, (low, top, half) in enumerate(((.14, .62, .30), (.38, .82, .24), (.60, 1.0, .17))):
            tip, bottom, wide = (x, foot - high * top), foot - high * low, high * half
            edge = [tip, (x + wide, bottom)]
            if near:                                        # a ragged hem of leaf points
                teeth = 6 - n
                for i in range(1, teeth * 2):
                    edge.append((x + wide - wide * i / teeth, bottom - (high * .045 if i % 2 else 0)))
            edge.append((x - wide, bottom))
            pygame.draw.polygon(s, shade(leaf, phase, 1 + n * .14), edge)
            pygame.draw.polygon(s, shade(leaf, phase, .74 + n * .1),                 # the side away from the sun
                                [tip, (x + wide, bottom), (x + wide * .12, bottom)])
            ink = shade(leaf, phase, .38)
            if near:
                leafy = max(2, high * .035)
                for _ in range(16 - n * 3):
                    down, across = rng.uniform(.3, .93), rng.uniform(-.8, .8)
                    px, py = x + across * wide * down, tip[1] + (bottom - tip[1]) * down
                    blade = [(px, py - leafy), (px + leafy * .6, py), (px, py + leafy * .5), (px - leafy * .6, py)]
                    pygame.draw.polygon(s, shade(leaf, phase, (1.4 if across < 0 else 1.05) + n * .1), blade)
                    pygame.draw.lines(s, ink, False, blade[1:], 1)
            if high > 14:
                pygame.draw.polygon(s, ink, edge, 1)
            if season == "winter":
                pygame.draw.polygon(s, shade((238, 244, 252), phase),
                                    [tip, (x + wide * .4, foot - high * (top - (top - low) * .4)),
                                     (x - wide * .4, foot - high * (top - (top - low) * .4))])
