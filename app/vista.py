"""The view from the porch: an original painted valley that suits the hour and the season.

The paintings are made by tools/paint_vista.py and go all the way round, so turning the camera
looks along them. Clouds and peaks, floating isles, a lake and meadows; here a little is added that
moves. Only for looking at: nobody can walk out into it.
"""
import math

import pygame

import clock
import hd

WIDE, HIGH = 2700, 560          # one turn of the camera, and top to bottom
HORIZON = 368                   # the row of the painting that sits on the game's horizon
SMALL = 1.5                     # plan units to the 1280x800 picture, where it is drawn at full sharpness
FALLS = (800, 232, 348, 46)     # the near waterfall in the painting: x, lip, foot, width
# what drifts past: petals, seeds, leaves or snow
DRIFT = {"spring": (255, 190, 216), "summer": (255, 250, 220), "autumn": (240, 150, 60),
         "winter": (246, 250, 255), "plain": (255, 250, 220)}
_cache = {}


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
    if top + tall < high:
        s.fill(view.get_at((5, tall - 1)), (0, top + tall, wide, high - top - tall))
    for x in range(-(left % round_), wide, round_):
        s.blit(view, (x, top))
    night = clock.phase() == "night"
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


def fall(s, x, top, tick, night):
    """Streaks running down the near falls and spray at its foot, over the painted water."""
    _, lip, foot, width = FALLS
    lip, foot, half = top + lip * SMALL, top + foot * SMALL, width * SMALL / 2
    if not -half * 3 < x < s.get_width() + half * 3:
        return
    white = (150, 176, 232) if night else (255, 255, 255)
    for n in range(22):
        run = (tick * (4.4 + n % 3 * .8) + n * 106) % (foot - lip)
        spread = .65 + .35 * run / (foot - lip)
        s.fill(white, (x + ((n * 29) % 21 - 10) / 10 * half * spread, lip + run, 3, min(14, foot - lip - run)))
    for n in range(14):
        k = ((tick + n * 11) % 40) / 40
        s.fill(white, (x + ((n * 37) % 29 - 14) / 14 * half * (1.2 + k), foot - math.sin(k * math.pi) * (12 + n % 4 * 6), 5, 4))
