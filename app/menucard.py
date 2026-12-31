"""The menu card you are handed as a customer: a picture, a name and a line about each thing.

Prices are play coins from your own wallet; nothing in Deckpass costs real money. The special of
the day changes with the date, and is a coin off.
"""
import datetime
import random

import pygame

import art
import floor
import payroll
from art import CREAM, GOLD, INK, ROSE, TEAL, WHITE, WOOD, center, rect, text

ITEMS = {
    "COCOA": "TWO MARSHMALLOWS. NO ARGUING.",
    "COFFEE": "STRONG ENOUGH FOR ONE MORE LEVEL.",
    "LATTE": "THE BARISTA'S FOAM ART. MOSTLY.",
    "MINT TEA": "COOL HEADS WIN BOSS FIGHTS.",
    "CAKE": "STRAWBERRY ON TOP, FIRST DIBS.",
    "SCONE": "WARM, CRUMBLY, JAM ON THE SIDE.",
    "BROWNIE": "GOOEY IN THE MIDDLE.",
    "COOKIE": "BIG AS YOUR HAND. HAND NOT INCLUDED.",
    "SANDWICH": "BREAKFAST ALL DAY: EGG, CHEESE, BACON.",
}
BROWN, FOAM, CHINA = (110, 66, 46), (246, 232, 208), (240, 232, 220)
_icons = {}


def special(day=None):
    day = day or datetime.date.today()
    return random.Random(f"special {day.isoformat()}").choice(floor.DRINKS + floor.PASTRIES)


def _box(s, colour, box, edge=True):
    if edge:
        s.fill(INK, pygame.Rect(box).inflate(2, 2))
    s.fill(colour, box)


def _round(s, colour, box):
    pygame.draw.ellipse(s, INK, pygame.Rect(box).inflate(2, 2))
    pygame.draw.ellipse(s, colour, box)


def icon(item):
    """A 16x16 picture of the thing."""
    if item in _icons:
        return _icons[item]
    s = pygame.Surface((16, 16), pygame.SRCALPHA)
    if item in ("COCOA", "COFFEE"):
        mug = (196, 74, 84) if item == "COCOA" else CHINA
        _box(s, mug, (3, 6, 8, 8)); _box(s, mug, (12, 8, 2, 4)); s.fill((74, 44, 32), (4, 6, 6, 2))
        if item == "COCOA":
            _box(s, WHITE, (4, 5, 2, 2)); _box(s, WHITE, (8, 5, 2, 2))
        else:
            for x in (5, 8):
                s.fill(CHINA, (x, 1, 1, 2)); s.fill(CHINA, (x + 1, 3, 1, 1))
    elif item == "LATTE":
        _box(s, (184, 128, 84), (4, 3, 8, 11)); s.fill(FOAM, (4, 3, 8, 4)); s.fill(BROWN, (4, 11, 8, 3))
        s.fill((184, 128, 84), (7, 4, 2, 2)); s.fill((255, 255, 255), (5, 8, 1, 3))
    elif item == "MINT TEA":
        _box(s, (176, 222, 208), (3, 6, 9, 8)); s.fill((140, 196, 130), (3, 8, 9, 6))
        _box(s, (176, 222, 208), (13, 8, 2, 4)); _round(s, (70, 150, 82), (5, 2, 5, 4)); s.fill((150, 206, 140), (7, 3, 1, 3))
    elif item == "CAKE":
        _box(s, (214, 150, 96), (2, 8, 12, 6)); _box(s, (250, 226, 230), (2, 6, 12, 3)); s.fill((250, 226, 230), (2, 11, 12, 1))
        _round(s, (220, 60, 76), (6, 2, 4, 4))
    elif item == "SCONE":
        _round(s, (226, 176, 106), (2, 5, 12, 9)); s.fill((150, 96, 56), (3, 9, 10, 1))
        for x, y in ((5, 7), (9, 6), (11, 11), (6, 12)):
            s.fill((110, 62, 58), (x, y, 1, 1))
    elif item == "BROWNIE":
        _box(s, (110, 62, 40), (3, 6, 10, 8)); s.fill((160, 100, 62), (3, 6, 10, 2))
        for x, y in ((5, 9), (9, 11), (10, 8)):
            s.fill((222, 182, 122), (x, y, 2, 1))
    elif item == "SANDWICH":
        _round(s, (222, 164, 90), (2, 2, 12, 6)); _box(s, (255, 200, 60), (2, 8, 12, 2), False)
        s.fill((250, 248, 236), (1, 7, 14, 1)); s.fill((184, 74, 62), (2, 10, 12, 2))
        _box(s, (206, 148, 80), (3, 12, 10, 2))
    else:
        _round(s, (226, 168, 92), (2, 3, 12, 11))
        for x, y in ((5, 6), (9, 5), (7, 10), (11, 9), (4, 9)):
            s.fill((86, 48, 34), (x, y, 2, 2))
    _icons[item] = s
    return s


def draw(view, s, name, wallet):
    """The card itself. view.button and view.spot make its parts pressable."""
    today = special()
    rect(s, 100, 66, 440, 308, (252, 240, 214), INK)
    pygame.draw.rect(s, GOLD, (105, 71, 430, 298), 2)
    title = art.fit(name.upper(), 24)
    center(s, 320, 80, title, INK)
    center(s, 320, 94, "- MENU -", WOOD)
    text(s, 118, 114, "DRINKS", ROSE)
    text(s, 332, 114, "BAKERY", ROSE)
    first = len(view.buttons)
    for column, things in enumerate((floor.DRINKS, floor.PASTRIES)):
        for row, item in enumerate(things):
            x, y = 110 + column * 214, 126 + row * 34
            rect(s, x, y, 206, 31, (255, 250, 232) if item != today else (255, 232, 160), WOOD)
            s.blit(pygame.transform.scale(icon(item), (24, 24)), (x + 6, y + 4))
            text(s, x + 44, y + (5 if item == today else 12), item, INK)
            if item == today:
                text(s, x + 44, y + 19, "TODAY'S SPECIAL", ROSE)
            cost = str(payroll.price(item, today))
            text(s, x + 198 - art.width(cost), y + (5 if item == today else 12), cost, INK if payroll.price(item, today) <= wallet else WOOD)
            view.spot((x, y, 206, 31), "order", item)
    pointed = view.buttons[view.focus] if first <= view.focus < len(view.buttons) else None
    center(s, 320, 300, ITEMS[pointed[2]] if pointed else "TAKE YOUR TIME.", WOOD)
    broke = pointed and payroll.price(pointed[2], today) > wallet
    center(s, 320, 318, "SHORT? THIS ONE IS ON THE HOUSE." if broke else f"YOUR WALLET: {wallet} COINS", ROSE if broke else INK)
