"""The view from the patio: an original painted valley that suits the hour and the season.

The paintings are made by tools/paint_vista.py and go all the way round, so turning the camera
looks along them. Clouds and peaks, floating isles, a lake and meadows; here a little is added that
moves. Only for looking at: nobody can walk out into it.
"""
import math
import random

import pygame

import clock
import hd

WIDE, HIGH = 2700, 560          # one turn of the camera, and top to bottom
HORIZON = 368                   # the row of the painting that sits on the game's horizon
SMALL = 1.5                     # plan units to the 1280x800 picture, where it is drawn at full sharpness
FALLS = (800, 204, 348)         # the near falls in the painting: x, the lip, the foot
# its sheets of water, as the painter pours them: aside, how far down from and to, half widths
SHEETS = ((0, 0, .46, 17, 24), (-14, .45, .74, 20, 26), (24, .48, .80, 8, 13), (-20, .73, 1, 34, 46),
          (38, .79, 1, 11, 17), (-84, .36, 1, 2.5, 7), (92, .44, 1, 2, 5))
# what drifts past: petals, seeds, leaves or snow
DRIFT = {"spring": (255, 190, 216), "summer": (255, 250, 220), "autumn": (240, 150, 60),
         "winter": (246, 250, 255), "plain": (255, 250, 220)}
_cache = {}
_made = {}
_wet = {}
_under = {}


def picture(phase=None, season=None):
    phase, season = phase or clock.phase(), season or clock.season()
    season = "summer" if season not in ("spring", "summer", "autumn", "winter") else season
    key = phase, season
    if key not in _cache:
        _cache.clear()                  # one hour's view at a time is plenty
        _cache[key] = pygame.image.load(str(hd.FOLDERS[0] / f"vista_{phase}_{season}.jpg")).convert()
    return _cache[key]


def draw(s, yaw, horizon, tick):
    """The valley behind everything, turned to face the way you look, with its small movements.

    Drawn straight onto the 1280x800 picture; horizon is in its rows.
    """
    view = picture()
    wide, high = s.get_size()
    round_, tall = view.get_size()
    left = int(yaw / math.tau * round_) + int(930 * SMALL) - wide // 2
    top = int(horizon) - int(HORIZON * SMALL)
    s.fill(view.get_at((0, 0)))
    under = top + tall < high               # looking down past a rail: the meadow carries on
    if under:
        s.fill(view.get_at((5, tall - 1)), (0, top + tall, wide, high - top - tall))
    for x in range(-(left % round_), wide, round_):
        s.blit(view, (x, top))
        if under:
            s.blit(meadow(view), (x, top + tall))
    night = clock.phase() == "night"
    if clock.season() != "winter":          # the lake is frozen then, and lies still
        glints(s, view, left, top, tick, night)
    fall(s, (FALLS[0] * SMALL - left) % round_, top, tick, night)
    if not night:
        for n in range(5):              # birds
            x = (n * 613 + tick * .9 - left) % round_
            y = top + 340 + n * 18 + math.sin(tick / 30 + n) * 8
            flap = 3 if tick // 8 % 2 else 1
            pygame.draw.lines(s, (78, 74, 108), False, [(x - 11, y - flap * 2), (x - 4, y - 1), (x, y + 1),
                                                         (x + 4, y - 1), (x + 11, y - flap * 2)], 2)
    for n in range(30):
        x = (n * 211 + math.sin(tick / 50 + n) * 40 + tick * .2 - left) % round_
        if x >= wide:
            continue
        y = top + HORIZON * SMALL - 120 + (n * 37) % 340 + math.sin(tick / 23 + n * 2) * 16
        if night:                       # fireflies
            if (tick // 6 + n) % 7 > 1:
                s.fill((214, 250, 130), (x, y, 4, 4))
        else:
            s.fill(DRIFT.get(clock.season(), DRIFT["plain"]), (x, top + (y - top + tick * 1.2) % 640, 5, 4))
    if raining(clock.season(), clock.phase()):
        rain(s, tick, 90 if clock.season() == "spring" else 170, night)


def meadow(view):
    """The foot of the painting turned over, to run on below it, deepening as it goes."""
    if view not in _under:
        _under.clear()
        round_, tall = view.get_size()
        strip = pygame.transform.flip(view.subsurface((0, tall - 240, round_, 240)), False, True)
        shade = pygame.Surface((1, 240))
        for y in range(240):
            shade.set_at((0, y), (int(255 - y / 3),) * 3)
        strip.blit(pygame.transform.scale(shade, (round_, 240)), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        _under[view] = strip
    return _under[view]


def water(view):
    """Places on the painting that are open lake, so the glints never sit on a tree or the grass."""
    if view not in _wet:
        _wet.clear()
        rng, found = random.Random(7), []
        round_ = view.get_width()
        for _ in range(9000):
            x, y = rng.randrange(8, round_ - 8), rng.randrange(int((HORIZON + 6) * SMALL), int((HORIZON + 50) * SMALL))
            if all(c.b > c.r + 18 and c.b > c.g - 6 for c in (view.get_at((x + d, y)) for d in (-7, 0, 7))):
                found.append((x, y, rng.randrange(240)))
        _wet[view] = found[:420]
    return _wet[view]


def glints(s, view, left, top, tick, night):
    """Light winking on the ripples."""
    wide, round_ = s.get_width(), view.get_width()
    colour = (168, 196, 255) if night else (255, 255, 250)
    for x, y, phase in water(view):
        k = math.sin((tick + phase) / 19)
        x = (x - left) % round_
        if k > .55 and x < wide:
            long = int(3 + 9 * (k - .55) / .45)
            s.fill(colour, (x - long // 2 + int(math.sin(tick / 40 + phase) * 3), top + y, long, 2))


def raining(season, phase):
    """The same days it rains past the cafe's windows."""
    return season in ("autumn", "plain") or season == "spring" and phase == "night"


def rain(s, tick, many, night):
    """Two depths of it: fine and slow far off, longer and quicker close by."""
    wide, high = s.get_size()
    for n in range(many):
        near = n % 3 == 0
        x = (n * 331.7 - tick * (7 if near else 4)) % wide
        y = (n * 197.3 + tick * (24 if near else 14)) % high
        long = 26 if near else 14
        colour = ((120, 142, 196) if near else (90, 108, 160)) if night else ((214, 230, 255) if near else (176, 196, 232))
        pygame.draw.line(s, colour, (x, y), (x - long * .3, y + long), 2 if near else 1)


def flowing(n, wide, high):
    """One sheet's moving water: soft bright strands that run on for ever when slid downwards."""
    key = "sheet", n
    if key not in _made:
        rng = random.Random(31 + n)
        strip = pygame.Surface((wide, high), pygame.SRCALPHA)
        for _ in range(wide * high // 90):
            x, y, long = rng.randrange(wide), rng.randrange(high), rng.randrange(8, 30)
            thick, alpha = rng.choice((1, 2, 2, 3)), rng.randrange(35, 130)
            for i in range(long):                   # fading in at the head and out at the tail
                a = int(alpha * math.sin(math.pi * (i + .5) / long))
                strip.fill((255, 255, 255, a), (x, (y + i) % high, thick, 1))
        _made[key] = strip
    return _made[key]


def shape(n, wide, high, half_top, half_foot):
    """The outline of a sheet, soft at its sides and at both ends."""
    key = "shape", n
    if key not in _made:
        mask = pygame.Surface((wide, high), pygame.SRCALPHA)
        for y in range(high):
            t = y / max(1, high - 1)
            half = half_top + (half_foot - half_top) * t ** 1.6
            ends = min(1.0, (y + 3) / 14, (high - y) / 10)
            for k, a in ((1.0, 70), (.82, 150), (.6, 255)):
                mask.fill((255, 255, 255, int(a * ends)), (wide / 2 - half * k, y, half * k * 2, 1))
        _made[key] = mask
    return _made[key]


def fall(s, x, top, tick, night):
    """Water sliding down the near falls, spray thrown up at its foot and mist drifting off."""
    _, lip, foot = FALLS
    drop = (foot - lip) * SMALL
    lip, foot = top + lip * SMALL, top + foot * SMALL
    if not -300 < x < s.get_width() + 300:
        return
    tint = (150, 176, 232) if night else (255, 255, 255)
    for n, (aside, t0, t1, a, b) in enumerate(SHEETS):
        wide, high = int(b * SMALL * 2) + 2, int(drop * (t1 - t0))
        strip = flowing(n, wide, high)
        run = int(tick * (5 + n % 3)) % high
        water = pygame.Surface((wide, high), pygame.SRCALPHA)
        water.blit(strip, (0, run))
        water.blit(strip, (0, run - high))
        water.blit(shape(n, wide, high, a * SMALL, b * SMALL), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        water.fill((*tint, 255), special_flags=pygame.BLEND_RGBA_MULT)
        s.blit(water, (x + aside * SMALL - wide / 2, lip + drop * t0))
    if "puff" not in _made:
        puff = pygame.Surface((64, 40), pygame.SRCALPHA)
        for i in range(10, 0, -1):
            pygame.draw.ellipse(puff, (255, 255, 255, 11), pygame.Rect(0, 0, i * 6.4, i * 4).move(32 - i * 3.2, 20 - i * 2))
        _made["puff"] = puff
    puff = _made["puff"].copy()
    puff.fill((*tint, 255), special_flags=pygame.BLEND_RGBA_MULT)
    for n in range(12):                 # mist rising off the pool and thinning away
        k = ((tick * .8 + n * 29) % 150) / 150
        size = .7 + k * 1.4
        cloud = pygame.transform.smoothscale(puff, (int(64 * size), int(40 * size)))
        cloud.set_alpha(int(255 * math.sin(k * math.pi)))
        px = x - 20 * SMALL + ((n * 43) % 23 - 11) * 8 + math.sin(tick / 90 + n) * 10
        s.blit(cloud, (px - cloud.get_width() / 2, foot - 8 - k * 46 - cloud.get_height() / 2))
    for n in range(26):                 # drops flung out where it lands
        k = ((tick * 1.4 + n * 13) % 40) / 40
        aside = ((n * 37) % 53 - 26) / 26
        s.fill(tint, (x - 20 * SMALL + aside * 60 * SMALL * (.6 + k * .5), foot - math.sin(k * math.pi) * (10 + n % 5 * 6), 2, 2))
