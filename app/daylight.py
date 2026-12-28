"""Night and day and the seasons at the windows, and the sun coming through them.

The painted walls are a rainy, moonlit night. For other hours and seasons their glass is
repainted pane by pane, something falls past it (rain, snow, petals or leaves), and by day
shafts of light cross the room: from one side in the morning, the other at sunset.
"""
import math
import random

import pygame

import clock

# phase: sky at the top and bottom of a window, the rooftops, sunlight colour, how far it leans
SKIES = {"sunrise": ((150, 150, 214), (255, 190, 140), (122, 92, 118), (88, 54, 32), 1.0),
         "day": ((104, 172, 240), (200, 232, 255), (118, 138, 176), (68, 58, 38), .35),
         "sunset": ((132, 84, 160), (255, 150, 84), (96, 56, 92), (98, 46, 20), -1.0)}
NIGHT = ((28, 44, 88), (22, 30, 60), (16, 20, 40))
RAINY = ("spring", "autumn", "plain")            # the seasons the painted night already suits
SNOW = (232, 240, 255)
# season: what drifts down (colours), how fast, how much it sways; rain is drawn as streaks
FALLING = {"winter": ((SNOW, (200, 214, 246)), .7, 5), "spring": (((255, 184, 208), (255, 224, 232)), .9, 7),
           "summer": (((214, 250, 120), (255, 232, 130)), .0, 9),       # fireflies, after dark
           "autumn": (((232, 134, 52), (196, 82, 44), (226, 176, 64)), 1.2, 8)}
WINDOWS = (-9.5, -6.0, 4.2, 7.7)            # their left edges in the room
PANES = [(c0, c1, r0, r1) for c0, c1 in ((3, 25), (27, 49)) for r0, r1 in ((3, 19), (21, 37))]
_cache = {}


def _pane(hd, x, c0, c1, r0, r1):
    a = hd.project(x + c0 / 52 * 2.1, 3.75 - r0 / 40 * 2.0, hd.ZB - .08)
    b = hd.project(x + c1 / 52 * 2.1, 3.75 - r1 / 40 * 2.0, hd.ZB - .08)
    return pygame.Rect(int(a[0]), int(a[1]), int(b[0]) - int(a[0]) + 1, int(b[1]) - int(a[1]) + 1)


def wall(hd, name, phase=None, season=None):
    """(painted wall, where it goes), with the sky the hour and the season call for."""
    phase, season = phase or clock.phase(), season or clock.season()
    painted, offset = hd.layer(f"wall_{name}")
    if phase == "night" and season in RAINY:
        return painted, offset
    key = "wall", name, phase, season
    if key not in _cache:
        image = painted.copy()
        top, low, roofs = NIGHT if phase == "night" else SKIES[phase][:3]
        if season == "winter":
            top, low = ([(c * 3 + g) // 4 for c, g in zip(sky, (150, 160, 184) if phase != "night" else (44, 52, 80))]
                        for sky in (top, low))
        rng = random.Random(8)
        for x in WINDOWS:
            first, last = _pane(hd, x, *PANES[0]), _pane(hd, x, *PANES[-1])
            clouds = [] if phase == "night" or season == "summer" and phase == "day" else \
                [(rng.uniform(first.x, last.right), rng.uniform(first.y, first.y + 36), rng.uniform(9, 17))
                 for _ in range(3)]
            for pane in PANES:
                box = _pane(hd, x, *pane).move(-offset[0], -offset[1]).clip(image.get_rect())
                roof_top = {}                   # for each column, where the rooftops begin
                for py in range(box.top, box.bottom):
                    down = (py + offset[1] - first.y) / max(1, last.bottom - first.y)
                    sky = [a + (b - a) * min(1, max(0, down)) for a, b in zip(top, low)]
                    for px in range(box.left, box.right):
                        r, g, b, a = image.get_at((px, py))
                        bright = (r + g + b) / 3
                        lamp = r > 150 and g > 100 and b < 150 and down > .4        # a lit window over the road
                        if not (b > r + 8 and b >= g - 6) and not lamp:
                            continue                    # a leaf, the frame, the chalkboard
                        if lamp or (down > .5 and bright < 58):
                            colour = (r, g, b) if lamp and phase == "night" else roofs
                            if season == "winter" and not lamp and py - roof_top.setdefault(px, py) < 4:
                                colour = (214, 224, 246) if phase != "night" else (120, 134, 176)
                        else:
                            soft = sum(max(0.0, 1 - math.hypot((px + offset[0] - cx) / (size * 1.8),
                                                               (py + offset[1] - cy) / size)) for cx, cy, size in clouds)
                            streak = .45 if bright > 120 and season in RAINY else 0.0   # rain catching the light
                            k = min(.9, soft * 1.5 + streak)
                            colour = [c + (250 - c) * k for c in sky]
                        if season == "winter" and pane[3] == PANES[-1][3]:      # drifted up against the glass
                            drift = 5 + 3 * math.sin((px + offset[0]) * .17) + 2 * math.sin((px + offset[0]) * .43)
                            if box.bottom - py <= drift:
                                colour = (226, 236, 255) if phase != "night" else (150, 166, 208)
                        image.set_at((px, py), (int(colour[0]), int(colour[1]), int(colour[2]), a))
        _cache[key] = image
    return _cache[key], offset


def falls(rng, tick, left, top, width, height, many, season):
    """Where each flake, petal, leaf or firefly is now, inside a box: (x, y, colour)."""
    colours, speed, sway = FALLING[season]
    for n in range(many):
        x, y, pace = rng.random(), rng.random(), rng.uniform(.7, 1.3)
        drift = math.sin(tick / 24 + n * 1.7) * sway
        if speed:
            y = (y + tick * speed * pace / height) % 1
        else:
            y = .25 + y * .7 + math.sin(tick / 31 + n * 2.3) * .05
        px = left + (x * width + drift) % width
        yield px, top + y * (height - 4), colours[n % len(colours)]


def flake(s, x, y, colour, season, tick, big=1):
    if season == "summer":
        if (tick // 8 + int(x)) % 5:            # they blink
            s.fill(colour, (int(x), int(y), 2 * big, 2 * big))
    elif season == "winter":
        pygame.draw.circle(s, colour, (int(x), int(y)), 1 + big * (int(x) % 2))
    else:
        turn = (tick // 6 + int(y / 9)) % 2
        pygame.draw.ellipse(s, colour, (int(x), int(y), (3 + 2 * turn) * big, (4 - turn) * big))


def outside(hd, s, tick, season=None, phase=None):
    """What falls past the four windows."""
    season, phase = season or clock.season(), phase or clock.phase()
    rng = random.Random(3)
    for x in WINDOWS:
        first, last = _pane(hd, x, *PANES[0]), _pane(hd, x, *PANES[-1])
        width, height = last.right - first.x, last.bottom - first.y
        if season in ("autumn", "plain") or season == "spring" and phase == "night":
            for _ in range(9 if season == "spring" else 16):        # rain
                px = rng.uniform(first.x, last.right)
                py = first.y + (rng.uniform(0, height) + tick * 3) % (height - 9)
                pygame.draw.line(s, (130, 170, 224), (px, py), (px - 3, py + 8), 1)
        if season in FALLING and (season != "summer" or phase in ("night", "sunset")):
            for px, py, colour in falls(rng, tick, first.x, first.y, width - 5, height, 22 if season == "winter" else 7, season):
                flake(s, px, py, colour, season, tick)


# holiday: the colours of the lights strung along the wall
BULBS = {"holidays": ((240, 76, 84), (110, 220, 120), (250, 210, 90), (110, 180, 250)),
         "new year": ((255, 222, 120), (250, 250, 255), (210, 170, 255)),
         "halloween": ((250, 140, 40), (176, 100, 220)),
         "valentine": ((255, 120, 170), (255, 200, 215), (240, 70, 100))}


def garland(s, points, tick, holiday, size=4):
    """A string of lights sagging from point to point."""
    colours = BULBS[holiday]
    n = 0
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        steps = max(2, int(abs(bx - ax) / (size * 7)))
        was = (ax, ay)
        for i in range(1, steps + 1):
            t = i / steps
            here = (ax + (bx - ax) * t, ay + (by - ay) * t + math.sin(math.pi * t) * size * 3)
            pygame.draw.line(s, (50, 40, 44), was, here, 2)
            colour = colours[n % len(colours)]
            lit = (tick // 12 + n) % 3
            pygame.draw.circle(s, colour if lit else [c * 2 // 3 for c in colour], (int(here[0]), int(here[1]) + size),
                               size)
            if lit:
                s.fill((255, 255, 255), (int(here[0]) - 1, int(here[1]) + size - 2, 2, 2))
            was, n = here, n + 1


def occasion(s, box, tick, holiday, phase, n):
    """What the holiday puts past one window: fireworks, bats or hearts."""
    left, top, width, height = box
    if holiday == "new year" and phase in ("night", "sunset"):
        age = (tick + n * 17) % 60
        rng = random.Random((tick + n * 17) // 60 * 7 + n)
        x, y = left + rng.uniform(.25, .75) * width, top + rng.uniform(.2, .55) * height
        colour = BULBS["new year"][rng.randrange(3)] if rng.random() < .5 else rng.choice(BULBS["holidays"])
        reach = min(width, height) * .4 * min(1, age / 24)
        if age < 40:
            for i in range(12):
                a = i * math.tau / 12
                s.fill(colour, (int(x + math.cos(a) * reach), int(y + math.sin(a) * reach + age * age / 260), 2, 2))
    elif holiday == "halloween":
        x = left + (tick * 1.4 + n * 53) % max(1, width - 12)
        y = top + height * .3 + math.sin(tick / 9 + n) * height * .18
        flap = 3 if tick // 4 % 2 else -2
        pygame.draw.polygon(s, (22, 14, 30), [(x, y), (x + 4, y - flap), (x + 6, y + 2), (x + 8, y - flap), (x + 12, y),
                                              (x + 6, y + 5)])
    elif holiday == "valentine":
        x = left + 4 + (n * 29 + math.sin(tick / 20 + n) * 8) % max(1, width - 14)
        y = top + height - 8 - (tick * .6 + n * 31) % max(1, height - 14)
        for dx in (0, 4):
            pygame.draw.circle(s, (255, 128, 172), (int(x + dx), int(y)), 3)
        pygame.draw.polygon(s, (255, 128, 172), [(x - 3, y + 1), (x + 7, y + 1), (x + 2, y + 7)])


def decorate(hd, s, tick):
    """The holiday, at the windows and along the wall."""
    holiday = clock.decorations()
    if not holiday:
        return
    phase = clock.phase()
    for n, x in enumerate(WINDOWS):
        first, last = _pane(hd, x, *PANES[0]), _pane(hd, x, *PANES[-1])
        occasion(s, (first.x, first.y, last.right - first.x, last.bottom - first.y), tick, holiday, phase, n)
    garland(s, [hd.project(x, 4.0, hd.ZB - .4) for x in (-10, -6.9, -3.3, 0, 3.3, 6.9, 10)], tick, holiday, size=6)


def street(s, tick, season=None):
    """The same weather on the pavement at the front."""
    season = season or clock.season()
    rng = random.Random(11 + 1)
    if season in ("autumn", "plain"):
        for _ in range(46):
            x = rng.uniform(0, 1280)
            y = 690 + (rng.uniform(0, 100) + tick * 9) % 100
            pygame.draw.line(s, (86, 104, 150), (x, y), (x - 4, y + 13), 1)
    if season in FALLING and season != "summer":
        for x, y, colour in falls(rng, tick, 0, 680, 1275, 118, 70 if season == "winter" else 18, season):
            flake(s, x, y, colour, season, tick, big=2 if season != "winter" else 1)


def _beams(hd, phase):
    """The shafts of light and where they land, soft-edged, ready to be added to the picture."""
    colour, lean = SKIES[phase][3], SKIES[phase][4]
    small = pygame.Surface((160, 100))
    for x in WINDOWS:
        sill = [hd.project(x + .15, 3.6, hd.ZB - .2), hd.project(x + 1.95, 3.6, hd.ZB - .2),
                hd.project(x + 1.95, 1.9, hd.ZB - .2), hd.project(x + .15, 1.9, hd.ZB - .2)]
        floor = [hd.project(x + lean * 2.2 + .1, 0, 6.6), hd.project(x + lean * 2.2 + 2.1, 0, 6.6),
                 hd.project(x + lean * 3.6 + 2.3, 0, 2.2), hd.project(x + lean * 3.6 - .1, 0, 2.2)]
        for shape, share in (((sill[0], sill[1], floor[2], floor[3]), .42), (floor, .75), ((sill[0], sill[1], sill[2], sill[3]), .25)):
            layer = pygame.Surface((160, 100))
            pygame.draw.polygon(layer, [int(c * share) for c in colour], [(px / 8, py / 8) for px, py in shape])
            small.blit(layer, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    soft = pygame.transform.smoothscale(pygame.transform.smoothscale(small, (80, 50)), (160, 100))
    return pygame.transform.smoothscale(soft, hd.SIZE)


def sun(hd, s, tick, phase=None):
    """Sunlight over everything in the cafe, with dust turning in it."""
    phase = phase or clock.phase()
    if phase == "night" or "sun" in clock.off:
        return
    key = "beams", phase
    if key not in _cache:
        _cache[key] = _beams(hd, phase)
    s.blit(_cache[key], (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    colour, lean = SKIES[phase][3], SKIES[phase][4]
    rng = random.Random(21)
    for n in range(48):
        x, along = WINDOWS[n % 4] + rng.uniform(.3, 1.8), (rng.random() + tick * rng.uniform(.0006, .0016)) % 1
        px, py = hd.project(x + lean * 3.0 * along, 2.8 * (1 - along), hd.ZB - .2 - 8 * along)
        hd.glow(s, px + math.sin(tick / 40 + n) * 6, py, rng.choice((3, 4, 5)), tuple(min(255, c * 2) for c in colour), .8)
