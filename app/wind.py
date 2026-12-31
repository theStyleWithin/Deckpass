"""A breeze through the window curtains: now and then a gust stirs them, and then they hang still.

The curtains are one painted picture. A gust slides it sideways a little more the further down it is,
so the rails stay put and the cloth ripples below them. Both the cafe's screen and the walked room
ask the same clock, so they stir together.
"""
import math

import pygame

EVERY, LASTS = 21.0, 4.0        # seconds: one gust in each stretch of this long, lasting this long
STEPS = 28                      # pictures in a gust
SWING = 26                      # how far the hem goes, in the painting's own dots


def now():
    return pygame.time.get_ticks() / 1000


def step(seconds=None):
    """Which picture of a gust this moment is, or None while the air is still."""
    seconds = now() if seconds is None else seconds
    n = int(seconds // EVERY)
    start = 4 + (n * 7919 % 97) / 97 * (EVERY - LASTS - 4)        # never on a steady beat
    into = seconds - n * EVERY - start
    if 0 <= into < LASTS:
        return int(into / LASTS * STEPS)
    return None


_last = [None, None]


def latest(cloth, at_step):
    """blown(), keeping only the last picture made: the whole painting is too big to keep them all."""
    if _last[0] != (cloth, at_step):
        _last[:] = (cloth, at_step), blown(cloth, at_step)
    return _last[1]


def blown(cloth, at_step):
    """(the curtains as they are at that step, how much wider on each side than the painting)."""
    through = (at_step + .5) / STEPS
    push = math.sin(math.pi * through) * (.75 + .25 * math.sin(through * math.tau * 3))
    wide, high = cloth.get_size()
    out = pygame.Surface((wide + SWING * 4, high), pygame.SRCALPHA)
    for y in range(0, high, 3):
        down = max(0.0, y / high - .08) / .92                     # the rail holds the top still
        ripple = .72 + .28 * math.sin(y * .045 - through * math.tau * 4)
        out.blit(cloth, (SWING * 2 + round(SWING * 2 * push * down ** 1.5 * ripple), y), (0, y, wide, 3))
    return out, SWING * 2
