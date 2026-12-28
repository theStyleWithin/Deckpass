"""The little people: each one drawn in code from a handful of choices."""
import random

import pygame

import wear
from looks import BASIC, PARTS, clean

INK = (30, 16, 20)
# the first ones of each are the original free choices; the order matches the names in looks
SKINS = [(250, 214, 184), (240, 192, 154), (214, 158, 114), (170, 112, 78), (122, 78, 56), (90, 58, 44),
         (255, 232, 212), (228, 178, 132), (150, 96, 66), (70, 44, 36)]
HAIR_COLOURS = [(44, 38, 56), (96, 58, 40), (158, 70, 48), (222, 168, 76), (206, 202, 210), (70, 110, 170),
                (190, 90, 140), (70, 140, 110), (240, 240, 246), (24, 22, 30), (236, 190, 110), (196, 40, 70),
                (240, 120, 40), (140, 200, 60), (60, 190, 196), (60, 70, 190), (164, 140, 216), (250, 140, 190),
                (150, 30, 40), (170, 206, 236)]
CLOTHES = [(58, 138, 128), (176, 76, 84), (92, 98, 162), (212, 160, 72), (90, 142, 88), (152, 88, 130),
           (70, 70, 84), (226, 214, 196), (40, 36, 46), (244, 242, 240), (214, 48, 50), (240, 128, 44),
           (248, 208, 56), (150, 200, 64), (40, 100, 62), (140, 216, 180), (110, 180, 232), (40, 52, 104),
           (84, 66, 160), (188, 160, 224), (208, 52, 146), (244, 160, 180), (112, 76, 52), (222, 176, 60)]
EYES = [(86, 130, 160), (110, 80, 50), (80, 130, 90), (120, 100, 160), (150, 116, 60), (120, 126, 136),
        (210, 140, 30), (200, 40, 60), (40, 180, 190), (230, 100, 170), (232, 190, 50), (50, 56, 120)]
SHOES = [(62, 36, 32), (30, 28, 36), (232, 228, 224), (190, 48, 52), (60, 90, 170), (236, 130, 170),
         (226, 178, 56), (60, 130, 76), (120, 76, 160), (232, 124, 44), (176, 184, 200), (130, 210, 176)]
HAIR = list(PARTS["hair"][3])
HATS = list(PARTS["hat"][3])
for _key, _list in (("skin", SKINS), ("hair", HAIR), ("colour", HAIR_COLOURS), ("eyes", EYES), ("top", CLOTHES),
                    ("legs", CLOTHES), ("hat", HATS), ("shoes", SHOES)):
    assert len(PARTS[_key][3]) == len(_list), _key


def from_id(card_id):
    """A steady look for someone who has not made one: the same person, the same figure."""
    rng = random.Random(str(card_id))
    look = {key: rng.randrange(count) for key, count in zip(BASIC, (6, 6, 8, 4, 8, 8, 5))}
    if rng.random() < .5:
        look["hat"] = 0
    return clean(look)


def of(guest):
    """A guest's own figure if their card carried one, else a steady one of our choosing."""
    return clean(guest.get("look")) or from_id(guest["id"])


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


def figure(look, sit=False, device=False, apron=None, cap=None, arm=0, sad=False, mood="", step=0, cat=None, crossed=False, nod=0, back=False):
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

    name = {key: PARTS[key][3][look.get(key, 0)] for key in ("ears", "outfit", "glasses", "back")}
    wear.back(s, name["back"], top)
    if cat:             # a tail, curling out behind
        for x, y in ((24, 36), (26, 34), (27, 31), (27, 28), (26, 26)):
            E(s, cat, (x, y, 5, 5))
        E(s, (250, 240, 230), (26, 24, 4, 4))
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
    wear.hair_behind(s, style, hair, dark)
    if style not in ("BALD", "BUZZ"):
        E(s, dark, (5, 1, 22, 22))
        E(s, hair, (6, 1, 20, 19))
    else:
        E(s, mul(skin, .84), (6, 2, 20, 20)); E(s, skin, (7, 2, 18, 18))
    if style == "SPIKY":
        for x in (5, 10, 15, 20):
            P(s, hair, [(x, 7), (x + 3, -1), (x + 8, 6)])
    # face
    G(s, skin, (8, 8, 16, 14), border_radius=6)
    G(s, mul(skin, .84), (20, 11, 4, 9), border_radius=2)
    G(s, mul(skin, .84), (13, 21, 6, 3))
    wear.fringe(s, style, hair, lite, dark)
    for x in (11, 19):
        if mood == "sweet":             # big round eyes with a sparkle in each
            R(INK, x - 1, 13, 5, 4); R(INK, x, 12, 3, 6); R((96, 196, 150), x, 15, 3, 2)
            R((255, 255, 255), x, 13, 2, 2); R((255, 255, 255), x + 2, 16, 1, 1)
        elif sad:
            R(INK, x, 15, 3, 2)
        elif mood == "closed":
            R(INK, x, 15, 3, 1)
        elif mood == "happy":
            R(INK, x + 1, 13, 1, 1); R(INK, x, 14, 1, 2); R(INK, x + 2, 14, 1, 2)
        elif mood == "fierce":          # narrowed, under brows that slant in
            R(INK, x, 14, 3, 2); R((255, 255, 255), x if x > 15 else x + 2, 14, 1, 1)
            inner, outer = (x, x + 2) if x > 15 else (x + 2, x)
            R(INK, outer, 10, 1, 2); R(INK, x + 1, 11, 1, 2); R(INK, inner, 12, 1, 2)
        else:
            R(INK, x, 13, 3, 4); R(EYES[look["eyes"]], x, 15, 3, 2); R((255, 255, 255), x, 13, 1, 2)
        if mood not in ("fierce", "sweet"):
            R(dark, x - 1, 12, 4, 1)
    R((236, 134, 118), 9, 17, 3, 2); R((236, 134, 118), 21, 17, 3, 2)
    if mood == "sweet":             # a little cat smile
        for x, y in ((13, 18), (14, 19), (15, 19), (16, 18), (17, 19), (18, 19), (19, 18)):
            R((150, 60, 66), x, y, 1, 1)
        R((240, 128, 128), 8, 17, 4, 2); R((240, 128, 128), 20, 17, 4, 2)
    elif mood in ("talk", "wow"):
        R((110, 40, 46), 15, 18, 3, 3)
    elif mood == "happy":
        R((150, 70, 70), 13, 18, 1, 1); R((150, 70, 70), 14, 19, 5, 2); R((150, 70, 70), 19, 18, 1, 1)
    elif mood == "fierce":          # a smirk, up on one side
        R((110, 40, 46), 13, 19, 5, 1); R((110, 40, 46), 18, 18, 2, 1)
    else:
        R((150, 70, 70), 15, 19, 3, 1)
    # body
    G(s, top, (8, 23, 16, 14), border_radius=4)
    R(mul(top, .7), 19, 25, 5, 12); R(mul(top, 1.25), 9, 25, 3, 9)
    P(s, (244, 232, 214), [(12, 23), (20, 23), (16, 28)])
    R((232, 184, 80), 15, 29, 2, 2); R((232, 184, 80), 15, 33, 2, 2)
    G(s, mul(top, 1.1), (4, 24, 5, 11), border_radius=2)
    G(s, mul(top, .74), (23, 24 - arm * 6, 5, 11), border_radius=2)
    R(skin, 4, 34, 4, 3); R(skin, 24, 34 - arm * 14, 4, 4 + arm * 2)
    if cat:             # a bow by one ear and a little bell at the collar
        P(s, (240, 80, 110), [(20, 4), (20, 10), (24, 7)]); P(s, (240, 80, 110), [(29, 4), (29, 10), (25, 7)])
        R((255, 200, 210), 24, 6, 2, 3)
        E(s, (255, 214, 120), (14, 22, 5, 5)); R((150, 106, 60), 16, 25, 1, 2)
    if nod:             # the head, hat and all, dips toward the chest
        head = s.subsurface((0, 0, s.get_width(), 23)).copy()
        s.fill((0, 0, 0, 0), (0, 0, s.get_width(), 23))
        s.blit(head, (0, nod))
    if crossed:         # arms folded across the chest
        G(s, mul(top, .6), (7, 27, 18, 6), border_radius=2); R(mul(top, 1.15), 8, 28, 16, 2)
        R(skin, 6, 28, 3, 4); R(skin, 23, 30, 3, 3)
    if apron:
        P(s, apron, [(10, 27), (22, 27), (24, 41), (8, 41)])
        R(mul(apron, .72), 9, 33, 14, 2); R(apron, 11, 23, 2, 5); R(apron, 19, 23, 2, 5)
    if sit:
        G(s, legs, (7, 36, 18, 6), border_radius=2)
    else:
        left, right = 2 if step == 1 else 0, 2 if step == 2 else 0         # walking: one foot lifts
        R(legs, 9, 36, 14, 3); R(legs, 9, 38, 6, 7 - left); R(mul(legs, .72), 17, 38, 6, 7 - right)
        shoe = SHOES[look.get("shoes", 0)]
        G(s, shoe, (7, 44 - left, 9, 4), border_radius=2); G(s, shoe, (17, 44 - right, 9, 4), border_radius=2)
    if device:          # their handheld, screen lit
        G(s, (40, 36, 52), (7, 31, 18, 9), border_radius=3)
        R((150, 235, 255), 11, 32, 10, 6); R((255, 255, 255), 12, 33, 3, 1)
        R((232, 90, 90), 22, 34, 2, 2); R((240, 200, 90), 8, 34, 2, 2)
        R(skin, 5, 35, 4, 4); R(skin, 23, 35, 4, 4)
    wear.outfit(s, name["outfit"], top, sit)
    if back:            # seen from behind: the back of the head, and what is worn on the back in front
        G(s, top, (8, 23, 16, 13), border_radius=4); R(mul(top, .7), 19, 25, 5, 11); R(mul(top, .82), 15, 24, 2, 12)
        if style in ("BALD", "BUZZ"):
            E(s, mul(skin, .9), (6, 2, 20, 21))
        else:
            E(s, dark, (5, 1, 22, 22)); E(s, hair, (6, 1, 20, 20)); R(lite, 11, 5, 7, 2)
            if style in ("LONG", "FLOWING", "PRINCESS", "BOB"):
                G(s, hair, (6, 12, 20, 14 if style == "BOB" else 22), border_radius=6); R(dark, 15, 14, 1, 9)
        wear.hair_behind(s, style, hair, dark) if style in ("PONYTAIL", "TWIN TAILS", "SPACE BUNS", "BRAIDS") else None
        wear.back(s, name["back"], top)
    else:
        wear.glasses(s, name["glasses"])
    # worn on the head
    accent = CLOTHES[(look["top"] + 3) % len(CLOTHES)]
    wear.ears(s, name["ears"], hair, skin)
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
    elif extra and extra != "NONE":
        wear.hat(s, extra, accent, hair, skin)
    if cat:             # ears
        for left in (7, 18):
            P(s, cat, [(left - 1, 8), (left + 3, -1), (left + 8, 6)])
            pygame.draw.lines(s, INK, False, [(left - 1, 8), (left + 3, -1), (left + 8, 6)])
            P(s, (255, 196, 206), [(left + 1, 6), (left + 3, 2), (left + 5, 5)])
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
