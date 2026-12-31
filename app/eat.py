"""Eating and drinking what you ordered, a sip or a bite at a time.

The close-up on your table empties as you go: drinks sink in the cup, bakes lose a bite.
"""
import array
import math
import random

import pygame

import floor
import menucard
from art import INK

MOUTHFULS = 4
CHEW = 36                       # frames a reaction stays up
SIPS = ("*SIP*", "AHH, NICE AND WARM.", "THAT HITS THE SPOT.", "LAST DROP...")
BITES = ("*NOM*", "OH, THAT'S GOOD.", "SAVOURING THIS ONE.", "LAST BITE...")
LIQUID = {"COCOA": (128, 78, 52), "COFFEE": (74, 44, 32), "LATTE": (196, 146, 100), "MINT TEA": (132, 190, 124)}


def drink(item):
    return item in floor.DRINKS


def words(item, left):
    """What you think after a mouthful, with `left` still to go."""
    return (SIPS if drink(item) else BITES)[MOUTHFULS - 1 - left]


def dish(item, left):
    """The close-up, 80 by 72, with `left` of MOUTHFULS remaining."""
    s = pygame.Surface((80, 72), pygame.SRCALPHA)
    part = max(0, left) / MOUTHFULS
    pygame.draw.ellipse(s, INK, (2, 52, 76, 20))
    pygame.draw.ellipse(s, (240, 232, 220), (4, 53, 72, 17))        # saucer or plate
    if item in ("COCOA", "COFFEE"):
        mug = (196, 74, 84) if item == "COCOA" else (232, 222, 208)
        pygame.draw.ellipse(s, INK, (54, 28, 20, 22), 6); pygame.draw.ellipse(s, mug, (55, 29, 18, 20), 4)
        s.fill(INK, (16, 22, 44, 36)); s.fill(mug, (18, 22, 40, 34))
        pygame.draw.ellipse(s, INK, (16, 12, 44, 20)); pygame.draw.ellipse(s, mug, (18, 13, 40, 18))
        pygame.draw.ellipse(s, (60, 40, 40), (21, 15, 34, 14))      # looking down into it
        if left > 0:
            wide, deep = int(20 + 14 * part), int(6 + 8 * part)
            top = int(16 + (1 - part) * 8)
            pygame.draw.ellipse(s, LIQUID[item], (38 - wide // 2, top, wide, deep))
            if item == "COCOA" and part > .4:
                s.fill((255, 250, 244), (31, top + 2, 5, 4)); s.fill((255, 250, 244), (41, top + 4, 5, 4))
    elif drink(item):                                               # a glass: you see the level
        s.fill(INK, (22, 6, 36, 56)); s.fill((206, 232, 232), (24, 8, 32, 52))
        high = int(48 * part)
        s.fill(LIQUID[item], (24, 60 - high, 32, high))
        if left > 0:
            s.fill((246, 232, 208) if item == "LATTE" else (170, 220, 160), (24, 60 - high, 32, 5))
        s.fill((255, 255, 255), (28, 14, 3, 40))
    else:
        food = pygame.transform.scale(menucard.icon(item), (64, 64))
        for n in range(MOUTHFULS - max(0, left)):                  # bites out of the right-hand side
            x = 60 - n * 15
            for dx, dy, r in ((0, 14, 11), (5, 30, 12), (0, 46, 11), (-2, 60, 10)):
                pygame.draw.circle(food, (0, 0, 0, 0), (x + dx, dy), r)
            food.fill((0, 0, 0, 0), (x + 4, 0, 64 - x - 4, 64))
        if left > 0:
            s.blit(food, (8, 2))
        else:
            rng = random.Random(item)
            for _ in range(9):                                      # crumbs
                s.fill((196, 140, 84), (rng.randint(18, 58), rng.randint(57, 65), 3, 2))
    return s


def sound(sip, rate=44100, channels=2):
    """A slurp, or a crunch, made in code."""
    rng, out, low = random.Random(4), array.array("h"), 0.0
    long = int(rate * (.28 if sip else .22))
    for n in range(long):
        t = n / long
        low += (rng.uniform(-1, 1) - low) * (.12 + .25 * t if sip else .5)
        if sip:
            v = low * math.sin(math.pi * t) * 1.6
        else:                                                       # three quick crunches
            v = low * max(0.0, math.sin(t * math.pi * 6)) ** 4 * (1 - t * .5) * 1.4
        out.extend([int(max(-1.0, min(1.0, v)) * 7000)] * channels)
    return out
