"""The little people: each one drawn in code from a handful of choices."""
import random

import pygame

INK = (30, 16, 20)
SKINS = [(250, 214, 184), (240, 192, 154), (214, 158, 114), (170, 112, 78), (122, 78, 56), (90, 58, 44)]
HAIR_COLOURS = [(44, 38, 56), (96, 58, 40), (158, 70, 48), (222, 168, 76), (206, 202, 210), (70, 110, 170),
                (190, 90, 140), (70, 140, 110)]
CLOTHES = [(58, 138, 128), (176, 76, 84), (92, 98, 162), (212, 160, 72), (90, 142, 88), (152, 88, 130),
           (70, 70, 84), (226, 214, 196)]
HAIR = ["SHORT", "LONG", "BUN", "SPIKY", "CURLY", "BOB"]
HATS = ["NONE", "BEANIE", "CAP", "PHONES", "BOW"]
EYES = [(86, 130, 160), (110, 80, 50), (80, 130, 90), (120, 100, 160)]
# the choices, in the order they are offered: (key, title, how many)
CHOICES = [("skin", "SKIN", len(SKINS)), ("hair", "HAIR", len(HAIR)), ("colour", "HAIR COLOUR", len(HAIR_COLOURS)),
           ("eyes", "EYES", len(EYES)), ("top", "TOP", len(CLOTHES)), ("legs", "LEGS", len(CLOTHES)),
           ("hat", "EXTRA", len(HATS))]


def from_id(card_id):
    """A steady look for someone who has not made one: the same person, the same figure."""
    rng = random.Random(str(card_id))
    look = {key: rng.randrange(count) for key, _, count in CHOICES}
    if rng.random() < .5:
        look["hat"] = 0
    return look


def clean(value):
    """A look from someone else's card, or None. Only small whole numbers get through."""
    if not isinstance(value, dict):
        return None
    look = {}
    for key, _, count in CHOICES:
        v = value.get(key)
        if type(v) is not int or not 0 <= v < count:
            return None
        look[key] = v
    return look


def outlined(s):
    """One dark pixel around a sprite, the way 16-bit sprites are drawn."""
    w, h = s.get_size()
    out = pygame.Surface((w + 2, h + 2), pygame.SRCALPHA)
    mask = pygame.mask.from_surface(s).to_surface(setcolor=INK, unsetcolor=(0, 0, 0, 0))
    for at in ((0, 1), (2, 1), (1, 0), (1, 2)):
        out.blit(mask, at)
    out.blit(s, (1, 1))
    return out


def mul(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def figure(look, sit=False, device=False, apron=None, cap=None, arm=0, sad=False):
    """A 34x50 sprite. cap: the doorman's peaked cap. arm: 1 raises one hand."""
    s = pygame.Surface((32, 48), pygame.SRCALPHA)
    E, P, G = pygame.draw.ellipse, pygame.draw.polygon, pygame.draw.rect

    def R(c, *r):
        s.fill(c, r)

    skin = SKINS[look["skin"]]
    hair = HAIR_COLOURS[look["colour"]]
    top, legs = CLOTHES[look["top"]], mul(CLOTHES[look["legs"]], .6)
    style = HAIR[look["hair"]]
    extra = None if cap else HATS[look["hat"]]
    dark, lite = mul(hair, .66), mul(hair, 1.32) if max(hair) < 190 else (255, 244, 214)

    # hair behind the head
    if style == "LONG":
        G(s, hair, (4, 8, 24, 20), border_radius=7); G(s, dark, (4, 23, 24, 5), border_radius=3)
    elif style == "BOB":
        G(s, hair, (3, 6, 26, 17), border_radius=6); G(s, dark, (3, 19, 26, 4), border_radius=2)
    elif style == "BUN":
        E(s, dark, (10, -1, 12, 10)); E(s, hair, (11, 0, 10, 8))
    elif style == "CURLY":
        for x, y in ((3, 7), (2, 13), (6, 2), (12, 0), (19, 1), (23, 5), (24, 12), (4, 17), (22, 17)):
            E(s, dark, (x, y, 8, 8)); E(s, hair, (x + 1, y, 6, 6))
    E(s, dark, (5, 1, 22, 22))
    E(s, hair, (6, 1, 20, 19))
    if style == "SPIKY":
        for x in (5, 10, 15, 20):
            P(s, hair, [(x, 7), (x + 3, -1), (x + 8, 6)])
    # face
    G(s, skin, (8, 8, 16, 14), border_radius=6)
    G(s, mul(skin, .84), (20, 11, 4, 9), border_radius=2)
    G(s, mul(skin, .84), (13, 21, 6, 3))
    P(s, hair, [(7, 7), (25, 7), (26, 14), (21, 9), (18, 12), (13, 9), (8, 14), (6, 13)])
    P(s, lite, [(10, 4), (19, 3), (22, 6), (12, 7)])
    for x in (11, 19):
        if sad:
            R(INK, x, 15, 3, 2)
        else:
            R(INK, x, 13, 3, 4); R(EYES[look["eyes"]], x, 15, 3, 2); R((255, 255, 255), x, 13, 1, 2)
        R(dark, x - 1, 12, 4, 1)
    R((236, 134, 118), 9, 17, 3, 2); R((236, 134, 118), 21, 17, 3, 2)
    R((150, 70, 70), 15, 19, 3, 1)
    # body
    G(s, top, (8, 23, 16, 14), border_radius=4)
    R(mul(top, .7), 19, 25, 5, 12); R(mul(top, 1.25), 9, 25, 3, 9)
    P(s, (244, 232, 214), [(12, 23), (20, 23), (16, 28)])
    R((232, 184, 80), 15, 29, 2, 2); R((232, 184, 80), 15, 33, 2, 2)
    G(s, mul(top, 1.1), (4, 24, 5, 11), border_radius=2)
    G(s, mul(top, .74), (23, 24 - arm * 6, 5, 11), border_radius=2)
    R(skin, 4, 34, 4, 3); R(skin, 24, 34 - arm * 14, 4, 4 + arm * 2)
    if apron:
        P(s, apron, [(10, 27), (22, 27), (24, 41), (8, 41)])
        R(mul(apron, .72), 9, 33, 14, 2); R(apron, 11, 23, 2, 5); R(apron, 19, 23, 2, 5)
    if sit:
        G(s, legs, (7, 36, 18, 6), border_radius=2)
    else:
        R(legs, 9, 36, 14, 3); R(legs, 9, 38, 6, 7); R(mul(legs, .72), 17, 38, 6, 7)
        G(s, (62, 36, 32), (7, 44, 9, 4), border_radius=2); G(s, (62, 36, 32), (17, 44, 9, 4), border_radius=2)
    if device:          # their handheld, screen lit
        G(s, (40, 36, 52), (7, 31, 18, 9), border_radius=3)
        R((150, 235, 255), 11, 32, 10, 6); R((255, 255, 255), 12, 33, 3, 1)
        R((232, 90, 90), 22, 34, 2, 2); R((240, 200, 90), 8, 34, 2, 2)
        R(skin, 5, 35, 4, 4); R(skin, 23, 35, 4, 4)
    # worn on the head
    accent = CLOTHES[(look["top"] + 3) % len(CLOTHES)]
    if cap:
        G(s, mul(cap, .7), (4, 6, 24, 4), border_radius=2); G(s, cap, (7, 0, 18, 8), border_radius=3)
        R((240, 196, 92), 7, 5, 18, 2); G(s, (255, 224, 130), (14, 1, 4, 4), border_radius=1)
    elif extra == "BEANIE":
        G(s, accent, (6, 0, 20, 9), border_radius=6); R(mul(accent, .7), 6, 7, 20, 3)
    elif extra == "CAP":
        G(s, accent, (7, 0, 18, 8), border_radius=5); G(s, mul(accent, .7), (4, 6, 16, 4), border_radius=2)
    elif extra == "PHONES":
        pygame.draw.arc(s, (60, 56, 76), (5, 0, 22, 22), 0.2, 2.95, 3)
        for x in (4, 23):
            G(s, (60, 56, 76), (x, 10, 5, 9), border_radius=2); R(accent, x + 1, 12, 3, 5)
    elif extra == "BOW":
        P(s, accent, [(20, 1), (25, 4), (20, 8)]); P(s, accent, [(30, 1), (25, 4), (30, 8)]); R(mul(accent, .7), 24, 3, 3, 3)
    out = outlined(s)
    # a warm rim where the lamplight catches the upper left edge
    w, h = out.get_size()
    for y in range(h):
        for x in range(w):
            r, g, b, a = out.get_at((x, y))
            if a > 127 and r + g + b > 110 and (x < 3 or y < 3 or out.get_at((x - 3, y))[3] < 128
                                                or out.get_at((x, y - 3))[3] < 128):
                out.set_at((x, y), (min(255, int(r * 1.2) + 34), min(255, int(g * 1.2) + 20), min(255, int(b * 1.15)), a))
    return out
