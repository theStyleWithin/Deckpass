"""The newer furniture, plants, decorations and counter things, as small pixel sprites.

Both looks use these: HD stands them in the painted room, classic blits them as they are.
"""
import math
import random

import pygame

import art
import avatar

WHITE, GOLD, GOLD_L = (236, 232, 222), (222, 176, 80), (255, 214, 120)
LEAF = [(50, 108, 68), (76, 142, 78), (112, 170, 88), (150, 196, 104)]
# kind: (shape, colour, what is on it)
TABLES = {"oak": ("round", (190, 126, 70), "grain"), "square": ("square", (172, 110, 62), "grain"),
          "bench": ("wide", (148, 94, 56), "grain"), "marble": ("round", (218, 214, 226), "veins"),
          "cherry": ("round", (156, 66, 58), "grain"), "glass": ("round", (164, 208, 222), "shine"),
          "cloth": ("square", (232, 228, 220), "hem"), "picnic": ("wide", (206, 80, 82), "checks"),
          "mushroom": ("round", (204, 62, 62), "spots"), "barrel": ("barrel", (150, 96, 56), "bands"),
          "sakura": ("round", (236, 164, 184), "petals"), "gold": ("square", (222, 176, 80), "shine"),
          "night": ("square", (58, 52, 92), "neon")}


def surf(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)


def table(kind, paint):
    shape, colour, top = TABLES[kind]
    s = surf(60, 50)
    wood = art.PAINT[paint] or colour
    edge, light, post = avatar.mul(wood, .6), avatar.mul(wood, 1.2), avatar.mul(wood, .48)
    pygame.draw.ellipse(s, post, (16, 39, 28, 10))
    pygame.draw.ellipse(s, avatar.mul(wood, .66), (18, 39, 24, 7))
    if shape == "barrel":
        s.fill(edge, (10, 18, 40, 27))
        for x in range(12, 50, 6):
            s.fill(wood, (x, 18, 4, 27))
        for y in (24, 38):
            s.fill((74, 70, 82), (9, y, 42, 3))
    else:
        s.fill(post, (26, 22, 9, 21)); s.fill(edge, (27, 22, 3, 20))
    if shape in ("round", "barrel"):
        pygame.draw.ellipse(s, edge, (0, 5, 60, 30)); s.fill(edge, (0, 15, 60, 5))
        pygame.draw.ellipse(s, wood, (0, 0, 60, 30))
        pygame.draw.ellipse(s, post, (0, 0, 60, 30), 2)
        pygame.draw.ellipse(s, light, (3, 2, 54, 25), 1)
    else:
        x, w = (4, 52) if shape == "square" else (0, 60)
        s.fill(edge, (x, 26, w, 7)); s.fill(wood, (x, 2, w, 25)); s.fill(light, (x + 1, 3, w - 2, 1))
        s.fill(post, (x, 2, w, 1))
    rng = random.Random(len(kind))
    if top in ("grain", "bands"):
        for _ in range(26):
            x, y = rng.randint(9, 42), rng.randint(5, 23)
            s.fill(avatar.mul(wood, rng.choice((.82, .9, 1.12))), (x, y, rng.randint(4, 11), 1))
    elif top == "veins":
        for line in (((10, 8), (22, 15), (32, 14)), ((36, 5), (42, 13), (52, 16)), ((14, 20), (28, 23))):
            pygame.draw.lines(s, (164, 160, 180), False, line)
    elif top == "shine":
        for x in (12, 18):
            pygame.draw.line(s, WHITE, (x, 20), (x + 12, 6), 2)
        pygame.draw.line(s, WHITE, (40, 22), (48, 13))
    elif top == "hem":
        s.fill((196, 80, 92), (4, 30, 52, 2))
        for x in range(4, 56, 6):
            s.fill(wood, (x, 33, 4, 2))
    elif top == "checks":
        for x in range(0, 60, 8):
            for y in range(2, 27, 6):
                if (x // 8 + y // 6) % 2:
                    s.fill(WHITE, (x, y, 8, 6))
    elif top == "spots":
        for x, y, r in ((8, 7, 8), (24, 3, 6), (38, 10, 10), (18, 17, 7), (48, 7, 5), (34, 21, 6)):
            pygame.draw.ellipse(s, (248, 240, 228), (x, y, r, r * 2 // 3))
    elif top == "petals":
        for _ in range(24):
            x, y = rng.randint(8, 48), rng.randint(4, 23)
            s.fill((255, 236, 242), (x, y, 3, 2)); s.fill((214, 96, 138), (x + 1, y, 1, 1))
    elif top == "neon":
        pygame.draw.rect(s, (90, 240, 220), (7, 5, 46, 19), 1)
        pygame.draw.rect(s, (250, 90, 200), (11, 8, 38, 13), 1)
    return avatar.outlined(s)


def _pot(s, colour, y):
    w = s.get_width()
    pygame.draw.polygon(s, colour, [(w // 2 - 6, y + 2), (w // 2 + 5, y + 2), (w // 2 + 3, y + 11), (w // 2 - 4, y + 11)])
    s.fill(avatar.mul(colour, 1.25), (w // 2 - 7, y, 14, 3))


def _leaves(s, rng, count, x0, x1, y0, y1, colours=LEAF):
    for _ in range(count):
        pygame.draw.ellipse(s, rng.choice(colours), (rng.randint(x0, x1), rng.randint(y0, y1), 6, 4))


SOFAS = {"couch": (48, (150, 74, 92)), "lounger": (28, (74, 112, 128))}      # width, colour unpainted


def sofa(kind, paint, view=0):
    """A couch or lounge chair from the front (0), its right end (1), behind (2) or left end (3)."""
    wide, plain = SOFAS[kind]
    cloth = art.PAINT[paint] or plain
    dark, light, wood = avatar.mul(cloth, .7), avatar.mul(cloth, 1.25), (96, 62, 40)
    s = surf(wide, 30)
    if view in (1, 3):
        x = wide // 2 - 10
        s.fill(dark, (x, 3, 6, 22)); s.fill(light, (x, 3, 6, 2))                  # the back, end on
        s.fill(cloth, (x + 4, 13, 16, 12)); s.fill(light, (x + 4, 13, 16, 3))     # the arm
        s.fill(wood, (x + 1, 25, 3, 4)); s.fill(wood, (x + 16, 25, 3, 4))
        s = avatar.outlined(s)
        return pygame.transform.flip(s, True, False) if view == 3 else s
    s.fill(dark, (4, 4, wide - 8, 18)); s.fill(light, (4, 4, wide - 8, 2))       # the back
    if view == 0:
        for x in range(8, wide - 10, 18):                                       # cushions
            s.fill(cloth, (x, 7, min(16, wide - 8 - x), 9))
        s.fill(cloth, (6, 17, wide - 12, 8)); s.fill(light, (6, 17, wide - 12, 2))
    else:
        s.fill(cloth, (4, 15, wide - 8, 10))
    for x in (1, wide - 8):                                                     # arms
        s.fill(cloth, (x, 13, 7, 12)); s.fill(light, (x, 13, 7, 3))
    for x in (3, wide - 6):
        s.fill(wood, (x, 25, 3, 4))
    return avatar.outlined(s)


ARCADE = {"pinball": (176, 62, 96), "claw": (214, 92, 120), "hockey": (62, 108, 164), "racer": (108, 72, 160)}


def machine(kind, paint, lamp):
    """The arcade corner: pinball, a claw machine, air hockey and a racing cabinet."""
    body = art.PAINT[paint] or ARCADE[kind]
    dark, light = avatar.mul(body, .65), avatar.mul(body, 1.3)
    ink, white, screen = (30, 20, 34), (244, 240, 232), (36, 44, 74)
    if kind == "hockey":
        s = surf(36, 22)
        s.fill(body, (1, 3, 34, 9)); s.fill((226, 238, 244), (3, 4, 30, 6))             # the ice
        s.fill((210, 80, 90), (17, 4, 2, 6))
        s.fill(ink, (9, 6, 3, 2)); s.fill((230, 170, 60), (26, 6, 4, 3))                # puck and paddle
        s.fill(dark, (1, 12, 34, 4)); s.fill(light, (1, 12, 34, 1))
        for x in (4, 28):
            s.fill(dark, (x, 16, 4, 5))
    elif kind == "claw":
        s = surf(24, 42)
        s.fill(body, (2, 1, 20, 7)); s.fill((255, 224, 120), (5, 3, 14, 3))             # the sign
        s.fill((170, 214, 226), (3, 8, 18, 18))                                         # the glass
        s.fill(ink, (11, 8, 2, 6)); s.fill(ink, (8, 14, 8, 2)); s.fill(ink, (8, 16, 2, 3)); s.fill(ink, (14, 16, 2, 3))
        for x, y, c in ((4, 21, (240, 150, 170)), (9, 20, (250, 204, 90)), (14, 21, (130, 200, 140)), (17, 19, (150, 160, 240))):
            pygame.draw.circle(s, c, (x + 1, y + 2), 3)
        s.fill(body, (2, 26, 20, 14)); s.fill(light, (2, 26, 20, 2))
        s.fill(ink, (5, 30, 6, 6)); s.fill((230, 70, 80), (15, 29, 3, 3)); s.fill(ink, (16, 32, 1, 3))
    elif kind == "pinball":
        s = surf(22, 36)
        s.fill(dark, (3, 1, 16, 13)); s.fill(screen, (5, 3, 12, 9))                     # the backbox
        for x, y in ((7, 5), (13, 6), (10, 9)):
            pygame.draw.circle(s, lamp, (x, y), 2)
        pygame.draw.polygon(s, body, [(2, 15), (19, 15), (21, 27), (0, 27)])
        pygame.draw.polygon(s, (250, 226, 170), [(5, 17), (16, 17), (17, 24), (4, 24)])
        for x, y, c in ((8, 19, (230, 80, 90)), (13, 20, (80, 150, 220)), (10, 22, ink)):
            s.fill(c, (x, y, 2, 2))
        s.fill(light, (0, 27, 22, 2)); s.fill(ink, (2, 29, 3, 6)); s.fill(ink, (17, 29, 3, 6))
    else:       # racer
        s = surf(24, 38)
        s.fill(body, (2, 1, 20, 36)); s.fill(dark, (2, 1, 3, 36)); s.fill(dark, (19, 1, 3, 36))
        s.fill((255, 224, 120), (5, 3, 14, 4))
        s.fill((110, 180, 240), (5, 9, 14, 6)); s.fill((80, 150, 90), (5, 15, 14, 5))   # sky and road
        pygame.draw.polygon(s, (70, 66, 82), [(11, 15), (13, 15), (18, 19), (6, 19)])
        s.fill((230, 70, 80), (10, 17, 4, 2))
        pygame.draw.circle(s, ink, (12, 25), 5, 2); s.fill(ink, (8, 24, 8, 2))         # the wheel
        s.fill(white, (8, 32, 3, 4)); s.fill(white, (13, 32, 3, 4))                    # pedals
    return avatar.outlined(s)


def decor(kind, paint, lamp):
    """A sprite for any of the newer plants and decorations."""
    if kind in ARCADE:
        return machine(kind, paint, lamp)
    if kind in SOFAS:
        return sofa(kind, paint)
    rng = random.Random(len(kind) * 31)
    tint = art.PAINT[paint]
    if kind == "cactus":
        s = surf(20, 33); g = (80, 150, 90)
        for box in ((7, 4, 6, 19), (2, 10, 4, 8), (2, 15, 7, 4), (14, 7, 4, 9), (11, 13, 7, 4)):
            pygame.draw.rect(s, g, box, border_radius=2)
        for x, y in ((9, 7), (11, 12), (9, 17), (3, 12), (15, 9)):
            s.fill((220, 240, 180), (x, y, 1, 1))
        s.fill((240, 120, 160), (8, 2, 4, 3))
        _pot(s, tint or (190, 100, 64), 21)
    elif kind == "bonsai":
        s = surf(24, 30)
        pygame.draw.lines(s, (108, 72, 46), False, [(12, 22), (10, 16), (15, 11), (12, 8)], 3)
        _leaves(s, rng, 22, 1, 17, 3, 11)
        _pot(s, tint or (60, 96, 130), 19)
    elif kind == "fern":
        s = surf(28, 30)
        for x, y in ((1, 12), (26, 12), (4, 4), (23, 4), (14, 1), (2, 20), (25, 20)):
            pygame.draw.line(s, LEAF[1], (14, 20), (x, y), 3)
            pygame.draw.line(s, LEAF[3], (14, 19), ((14 + x) // 2, (19 + y) // 2), 1)
        _pot(s, tint or (170, 88, 58), 18)
    elif kind == "sunflower":
        s = surf(20, 44)
        s.fill((70, 130, 70), (9, 10, 2, 24)); _leaves(s, rng, 6, 3, 11, 20, 28)
        for n in range(10):
            a = n * math.pi / 5
            pygame.draw.circle(s, (250, 200, 60), (10 + round(6 * math.cos(a)), 9 + round(6 * math.sin(a))), 3)
        pygame.draw.circle(s, (122, 78, 42), (10, 9), 4)
        _pot(s, tint or (184, 120, 70), 32)
    elif kind == "tulips":
        s = surf(20, 33)
        for x, y, c in ((3, 8, (232, 84, 96)), (9, 4, (250, 196, 80)), (14, 9, (210, 120, 220))):
            s.fill((76, 142, 78), (x + 1, y, 2, 22 - y))
            pygame.draw.ellipse(s, c, (x - 1, y - 3, 6, 7)); s.fill(c, (x - 1, y - 3, 1, 3))
        _leaves(s, rng, 8, 2, 12, 15, 19)
        _pot(s, tint or (86, 120, 150), 21)
    elif kind == "bamboo":
        s = surf(20, 44)
        for x, top in ((4, 8), (9, 2), (14, 12)):
            s.fill((130, 170, 80), (x, top, 3, 34 - top))
            for y in range(top + 6, 34, 7):
                s.fill((86, 120, 56), (x, y, 3, 1))
            s.fill(LEAF[2], (x - 3, top + 3, 4, 2)); s.fill(LEAF[2], (x + 2, top + 9, 4, 2))
        _pot(s, tint or (70, 66, 92), 32)
    elif kind == "succulent":
        s = surf(18, 22)
        for dx, dy in ((-6, 2), (6, 2), (-4, -3), (4, -3), (0, -5), (0, 1)):
            pygame.draw.ellipse(s, (132, 180, 150) if dx else (170, 208, 170), (6 + dx, 7 + dy, 6, 7))
        _pot(s, tint or (222, 210, 190), 10)
    elif kind == "blossom":
        s = surf(36, 46)
        pygame.draw.lines(s, (108, 72, 46), False, [(18, 36), (17, 24), (23, 14)], 3)
        pygame.draw.line(s, (108, 72, 46), (17, 24), (9, 15), 3)
        _leaves(s, rng, 60, 2, 28, 2, 18, [(248, 176, 198), (255, 210, 224), (222, 130, 164)])
        _pot(s, tint or (150, 96, 70), 34)
    elif kind == "arcade":
        s = surf(28, 44); body = tint or (72, 66, 140)
        pygame.draw.polygon(s, body, [(3, 0), (24, 0), (27, 43), (0, 43)])
        s.fill((250, 210, 90), (5, 2, 18, 5)); s.fill((30, 26, 44), (4, 9, 20, 15))
        for x, y, c in ((8, 13, (120, 240, 140)), (16, 17, (240, 110, 130)), (12, 20, (250, 240, 200))):
            s.fill(c, (x, y, 3, 3))
        s.fill(avatar.mul(body, 1.35), (2, 26, 24, 5)); s.fill((30, 20, 30), (7, 24, 2, 5))
        s.fill((240, 90, 90), (6, 23, 4, 3)); s.fill((250, 214, 110), (16, 27, 3, 2)); s.fill((110, 200, 240), (20, 27, 3, 2))
    elif kind == "aquarium":
        s = surf(40, 36); wood = tint or (110, 72, 46)
        s.fill(wood, (2, 24, 36, 12)); s.fill(avatar.mul(wood, 1.3), (2, 24, 36, 2))
        s.fill((70, 140, 190), (3, 3, 34, 21)); s.fill((150, 210, 230), (3, 3, 34, 3))
        s.fill((214, 190, 130), (3, 20, 34, 4))
        for x in (7, 31):
            pygame.draw.line(s, LEAF[2], (x, 21), (x - 2, 10), 2)
        for x, y, c in ((12, 9, (250, 140, 60)), (23, 14, (240, 90, 120))):
            pygame.draw.ellipse(s, c, (x, y, 8, 5)); pygame.draw.polygon(s, c, [(x, y + 2), (x - 3, y), (x - 3, y + 4)])
            s.fill((20, 16, 30), (x + 5, y + 1, 1, 1))
        pygame.draw.rect(s, (60, 60, 76), (2, 2, 36, 23), 1)
    elif kind == "fireplace":
        s = surf(46, 40); brick = tint or (150, 80, 64)
        s.fill(brick, (2, 6, 42, 34))
        for y in range(10, 40, 6):
            s.fill(avatar.mul(brick, .7), (2, y, 42, 1))
        s.fill((150, 110, 76), (0, 2, 46, 5)); s.fill((36, 20, 22), (10, 18, 26, 22))
        for x, h, c in ((13, 10, (240, 110, 50)), (19, 16, (250, 160, 60)), (26, 12, (240, 110, 50)), (21, 9, (255, 226, 130))):
            pygame.draw.polygon(s, c, [(x, 37), (x + 4, 37 - h), (x + 8, 37)])
        s.fill((96, 60, 40), (11, 36, 24, 3))
    elif kind == "clock":
        s = surf(18, 46); wood = tint or (122, 74, 46)
        s.fill(wood, (3, 4, 12, 40)); s.fill(avatar.mul(wood, 1.3), (1, 2, 16, 4)); s.fill(avatar.mul(wood, .7), (1, 42, 16, 4))
        pygame.draw.circle(s, WHITE, (9, 13), 5); pygame.draw.line(s, (40, 24, 30), (9, 13), (9, 10))
        pygame.draw.line(s, (40, 24, 30), (9, 13), (11, 14))
        s.fill((36, 22, 26), (5, 22, 8, 17)); s.fill(GOLD, (8, 22, 2, 11)); pygame.draw.circle(s, GOLD_L, (9, 34), 3)
    elif kind == "catbed":
        s = surf(30, 22); bed = tint or (90, 120, 160)
        pygame.draw.ellipse(s, avatar.mul(bed, .7), (0, 8, 30, 14)); pygame.draw.ellipse(s, bed, (0, 6, 30, 13))
        pygame.draw.ellipse(s, avatar.mul(bed, 1.3), (4, 8, 22, 8))
        fur = (232, 156, 84)
        pygame.draw.ellipse(s, fur, (8, 4, 17, 11)); pygame.draw.circle(s, fur, (10, 9), 5)
        pygame.draw.polygon(s, fur, [(5, 7), (6, 1), (9, 5)]); pygame.draw.polygon(s, fur, [(10, 5), (13, 1), (14, 7)])
        for x in (7, 11):
            s.fill((80, 40, 30), (x, 9, 2, 1))
        pygame.draw.line(s, avatar.mul(fur, .75), (16, 5), (16, 9)); pygame.draw.line(s, avatar.mul(fur, .75), (20, 6), (20, 10))
    elif kind == "globe":
        s = surf(22, 32)
        pygame.draw.circle(s, (90, 150, 210), (11, 11), 9)
        for box in ((5, 5, 7, 5), (12, 11, 6, 6), (6, 14, 4, 3)):
            pygame.draw.ellipse(s, (110, 170, 90), box)
        pygame.draw.arc(s, GOLD, (0, 0, 22, 22), 3.6, 6.9, 2)
        s.fill(tint or (130, 84, 50), (10, 21, 3, 7)); pygame.draw.ellipse(s, tint or (130, 84, 50), (4, 26, 15, 6))
    elif kind == "records":
        s = surf(32, 30); wood = tint or (134, 88, 56)
        s.fill(wood, (1, 14, 30, 12)); s.fill(avatar.mul(wood, 1.25), (1, 14, 30, 2))
        s.fill(avatar.mul(wood, .6), (3, 26, 3, 4)); s.fill(avatar.mul(wood, .6), (26, 26, 3, 4))
        pygame.draw.ellipse(s, (30, 26, 36), (4, 6, 20, 10)); pygame.draw.ellipse(s, (240, 110, 110), (11, 9, 6, 3))
        pygame.draw.line(s, (200, 200, 210), (27, 6), (21, 11), 2); s.fill((200, 200, 210), (26, 4, 3, 4))
        for x in range(5, 27, 3):
            s.fill([(220, 90, 90), (90, 150, 200), (230, 190, 90)][x % 3], (x, 18, 2, 7))
    elif kind == "easel":
        s = surf(24, 42); wood = tint or (160, 110, 66)
        for a, b in (((11, 0), (2, 41)), ((12, 0), (21, 41)), ((12, 2), (12, 38))):
            pygame.draw.line(s, wood, a, b, 2)
        s.fill(WHITE, (2, 6, 20, 18)); s.fill((120, 170, 220), (4, 8, 16, 14))
        pygame.draw.circle(s, (250, 214, 110), (16, 11), 2)
        pygame.draw.polygon(s, (90, 150, 90), [(4, 22), (10, 13), (16, 22)])
        pygame.draw.polygon(s, (70, 120, 80), [(10, 22), (15, 16), (20, 22)])
        s.fill(wood, (1, 24, 22, 3))
    elif kind == "bear":
        s = surf(24, 30); fur = tint or (184, 130, 84)
        for box in ((3, 0, 7, 7), (14, 0, 7, 7), (4, 2, 16, 14), (5, 13, 14, 14), (0, 15, 7, 9), (17, 15, 7, 9),
                    (2, 22, 9, 8), (13, 22, 9, 8)):
            pygame.draw.ellipse(s, fur, box)
        pygame.draw.ellipse(s, avatar.mul(fur, 1.35), (8, 8, 8, 6))
        for x in (8, 14):
            s.fill((40, 24, 30), (x, 6, 2, 2))
        s.fill((40, 24, 30), (11, 9, 2, 2)); s.fill((220, 80, 100), (8, 15, 8, 3))
    elif kind == "telescope":
        s = surf(28, 38); metal = tint or (196, 156, 80)
        pygame.draw.line(s, metal, (3, 16), (24, 3), 6); pygame.draw.line(s, avatar.mul(metal, 1.35), (4, 14), (23, 2), 1)
        pygame.draw.line(s, (60, 50, 70), (21, 2), (26, 8), 4)
        for foot in (3, 14, 24):
            pygame.draw.line(s, (112, 76, 48), (13, 13), (foot, 37), 2)
    elif kind == "snowman":
        s = surf(24, 38); snow = (240, 246, 255); wool = tint or (196, 56, 64)
        pygame.draw.ellipse(s, snow, (2, 20, 20, 17)); pygame.draw.ellipse(s, snow, (5, 8, 14, 15))
        s.fill(wool, (5, 19, 14, 4)); s.fill(wool, (15, 22, 4, 7))
        s.fill((50, 40, 50), (7, 2, 10, 7)); s.fill((50, 40, 50), (4, 8, 16, 2))
        for x, y in ((9, 12), (14, 12), (11, 26), (11, 31)):
            s.fill((40, 30, 40), (x, y, 2, 2))
        pygame.draw.polygon(s, (240, 140, 50), [(11, 15), (20, 17), (11, 18)])
    elif kind == "pine":
        s = surf(32, 46); green = tint or (50, 116, 74)
        s.fill((120, 80, 50), (14, 38, 4, 7))
        for top, half in ((4, 8), (13, 11), (23, 14)):
            pygame.draw.polygon(s, green, [(16, top), (16 + half, top + 17), (16 - half, top + 17)])
        for n, (x, y) in enumerate(((12, 17), (20, 23), (9, 33), (17, 34), (23, 37), (16, 12))):
            pygame.draw.circle(s, ((240, 80, 90), (250, 210, 90), (110, 180, 250))[n % 3], (x, y), 2)
        pygame.draw.polygon(s, (255, 224, 110), [(16, 0), (18, 4), (16, 7), (14, 4)])
    elif kind == "gifts":
        s = surf(28, 26)
        for x, y, w, h, c in ((1, 11, 15, 14, tint or (196, 56, 74)), (15, 15, 12, 10, (80, 130, 190)), (8, 3, 11, 9, (90, 160, 100))):
            s.fill(c, (x, y, w, h)); s.fill((250, 222, 130), (x + w // 2 - 1, y, 2, h)); s.fill((250, 222, 130), (x, y + 2, w, 2))
    elif kind == "eggs":
        s = surf(24, 24)
        pygame.draw.arc(s, (150, 104, 60), (4, 1, 16, 20), 0, math.pi, 2)
        for x, y, c in ((4, 9, (255, 170, 200)), (10, 7, (170, 220, 250)), (15, 10, (250, 224, 120))):
            pygame.draw.ellipse(s, c, (x, y, 6, 8)); s.fill((255, 255, 255), (x + 1, y + 3, 4, 1))
        pygame.draw.polygon(s, tint or (176, 124, 72), [(2, 14), (21, 14), (18, 23), (5, 23)])
    elif kind == "birdhouse":
        s = surf(22, 44)
        s.fill((120, 84, 54), (10, 20, 3, 23)); s.fill(tint or (236, 200, 160), (4, 9, 14, 13))
        pygame.draw.polygon(s, (170, 74, 80), [(1, 11), (11, 1), (21, 11)]); pygame.draw.circle(s, (60, 36, 36), (11, 15), 3)
        pygame.draw.ellipse(s, (110, 180, 240), (13, 4, 8, 6)); s.fill((250, 180, 60), (20, 6, 2, 1))
    elif kind == "parasol":
        s = surf(38, 44); cloth = tint or (236, 90, 90)
        s.fill((220, 220, 226), (18, 12, 2, 31)); pygame.draw.ellipse(s, (90, 80, 90), (12, 40, 14, 4))
        for n in range(6):
            pygame.draw.polygon(s, cloth if n % 2 else (250, 244, 232), [(19, 2), (n * 6 + 1, 17), (n * 6 + 7, 17)])
    elif kind == "surfboard":
        s = surf(18, 46); board = tint or (80, 190, 200)
        pygame.draw.ellipse(s, board, (2, 0, 14, 45)); s.fill((250, 244, 232), (8, 3, 2, 38))
        pygame.draw.polygon(s, (250, 140, 80), [(3, 22), (15, 15), (15, 20), (3, 27)])
    elif kind == "gelato":
        s = surf(34, 38); body = tint or (236, 150, 170)
        s.fill(body, (2, 18, 30, 13)); s.fill((250, 244, 232), (2, 18, 30, 3))
        for x, c in ((5, (255, 200, 210)), (13, (190, 240, 200)), (21, (250, 224, 150))):
            pygame.draw.circle(s, c, (x + 4, 16), 4)
        s.fill((200, 200, 210), (16, 4, 2, 10)); pygame.draw.polygon(s, (110, 190, 220), [(5, 8), (17, 1), (29, 8)])
        for x in (8, 26):
            pygame.draw.circle(s, (60, 50, 60), (x, 32), 5); pygame.draw.circle(s, (200, 200, 210), (x, 32), 2)
    elif kind == "pumpkins":
        s = surf(30, 28); skin = tint or (236, 128, 40)
        for x, y, w, h in ((1, 9, 20, 17), (17, 15, 12, 11)):
            for k in (0, w // 4):
                pygame.draw.ellipse(s, skin, (x + k, y, w - 2 * k, h))
                pygame.draw.ellipse(s, avatar.mul(skin, .7), (x + k, y, w - 2 * k, h), 1)
            s.fill((90, 130, 60), (x + w // 2 - 1, y - 3, 3, 4))
        for x in (6, 13):
            pygame.draw.polygon(s, (255, 230, 120), [(x, 17), (x + 2, 13), (x + 4, 17)])
        s.fill((255, 230, 120), (7, 21, 9, 2))
    elif kind == "scarecrow":
        s = surf(32, 46); shirt = tint or (70, 100, 150)
        s.fill((130, 90, 56), (15, 28, 3, 17)); s.fill(shirt, (3, 19, 26, 5)); s.fill(shirt, (10, 19, 13, 17))
        for x in (0, 28):
            s.fill((230, 196, 100), (x, 18, 4, 7))
        pygame.draw.ellipse(s, (226, 186, 130), (10, 6, 13, 14))
        pygame.draw.polygon(s, (150, 100, 56), [(6, 9), (12, 7), (13, 1), (20, 1), (21, 7), (27, 9)])
        for x in (13, 18):
            s.fill((50, 34, 30), (x, 12, 2, 2))
        s.fill((150, 60, 50), (13, 17, 7, 1))
    elif kind == "haybale":
        s = surf(30, 24); hay = tint or (224, 186, 90)
        s.fill(hay, (1, 6, 28, 17)); s.fill(avatar.mul(hay, 1.2), (1, 6, 28, 3))
        for x in range(3, 28, 4):
            s.fill(avatar.mul(hay, .75), (x, 10 + x % 3, 1, 9))
        for x in (8, 20):
            s.fill((150, 90, 50), (x, 6, 2, 17))
    elif kind in ("roundrug", "heartrug"):
        s = surf(80, 48)
        base = tint or ((128, 74, 130) if kind == "roundrug" else (200, 80, 110))
        if kind == "roundrug":
            for shrink, colour in ((0, base), (5, (226, 204, 160)), (8, avatar.mul(base, .65)), (18, base),
                                   (22, (226, 204, 160))):
                pygame.draw.ellipse(s, colour, (shrink * 1.4, shrink * .8, 80 - shrink * 2.8, 48 - shrink * 1.6))
        else:
            for shrink, colour in ((1.0, base), (.82, (255, 220, 226)), (.7, avatar.mul(base, 1.15))):
                points = []
                for n in range(40):
                    t = n / 40 * 2 * math.pi
                    x = 16 * math.sin(t) ** 3
                    y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
                    points.append((40 + x * 2.45 * shrink, 21 - y * 1.55 * shrink))
                pygame.draw.polygon(s, colour, points)
        return s
    return avatar.outlined(s)


def gear(key):
    """A thing for the counter."""
    s = surf(22, 22)
    if key == "register":
        s.fill((180, 80, 90), (2, 10, 18, 12)); s.fill((216, 120, 120), (2, 10, 18, 2))
        s.fill((60, 40, 50), (5, 3, 12, 8)); s.fill((140, 240, 170), (6, 4, 10, 4))
        for x in range(5, 17, 4):
            s.fill(WHITE, (x, 14, 2, 2))
        s.fill(GOLD, (7, 18, 8, 2))
    elif key == "tipjar":
        s.fill((184, 218, 230), (6, 7, 11, 15)); s.fill((140, 100, 60), (5, 5, 13, 3))
        for x, y in ((7, 17), (11, 18), (9, 14), (13, 15)):
            pygame.draw.ellipse(s, GOLD_L, (x, y, 4, 3))
        s.fill(WHITE, (8, 9, 2, 7))
    elif key == "cakestand":
        s.fill((226, 224, 232), (9, 14, 4, 7)); s.fill((226, 224, 232), (5, 20, 12, 2))
        pygame.draw.ellipse(s, (226, 224, 232), (0, 11, 22, 5))
        s.fill((250, 190, 204), (4, 6, 14, 6)); s.fill(WHITE, (4, 6, 14, 2)); s.fill((220, 60, 80), (10, 2, 3, 4))
    elif key == "vase":
        pygame.draw.ellipse(s, (90, 140, 200), (6, 11, 10, 11)); s.fill((90, 140, 200), (9, 9, 4, 4))
        for x, y, c in ((3, 3, (240, 110, 130)), (13, 2, (255, 214, 110)), (8, 0, WHITE)):
            pygame.draw.line(s, LEAF[1], (11, 10), (x + 2, y + 2))
            pygame.draw.ellipse(s, c, (x, y, 6, 6))
    elif key == "bell":
        pygame.draw.ellipse(s, GOLD, (4, 10, 14, 16)); s.fill((0, 0, 0, 0), (0, 19, 22, 3))
        s.fill((150, 110, 60), (2, 18, 18, 3)); s.fill(GOLD_L, (9, 7, 4, 4)); s.fill(WHITE, (7, 13, 2, 3))
    elif key == "luckycat":
        pygame.draw.ellipse(s, WHITE, (5, 10, 13, 12)); pygame.draw.circle(s, WHITE, (11, 8), 6)
        for points in ([(5, 6), (6, 0), (9, 3)], [(13, 3), (16, 0), (17, 6)]):
            pygame.draw.polygon(s, WHITE, points)
        s.fill(WHITE, (2, 6, 4, 9)); s.fill((232, 120, 140), (2, 5, 4, 2))
        for x in (8, 13):
            s.fill((40, 24, 30), (x, 7, 2, 2))
        s.fill((220, 60, 70), (7, 13, 9, 2)); s.fill(GOLD_L, (10, 15, 3, 3))
    elif key == "teapot":
        pygame.draw.ellipse(s, (100, 160, 140), (4, 9, 14, 12)); s.fill((100, 160, 140), (8, 6, 6, 4))
        s.fill(GOLD_L, (10, 4, 2, 2)); pygame.draw.line(s, (100, 160, 140), (4, 14), (1, 9), 3)
        pygame.draw.circle(s, (100, 160, 140), (18, 14), 4, 2); s.fill(WHITE, (7, 12, 2, 4))
    elif key == "cookies":
        s.fill((190, 222, 232), (4, 8, 14, 14)); s.fill((190, 90, 90), (3, 5, 16, 4))
        for x, y in ((5, 16), (11, 17), (8, 11), (12, 11)):
            pygame.draw.circle(s, (198, 138, 74), (x + 2, y + 1), 3); s.fill((100, 60, 40), (x + 1, y + 1, 2, 1))
    elif key == "candles":
        for x, top in ((3, 11), (9, 6), (15, 13)):
            s.fill(WHITE, (x, top, 4, 20 - top)); s.fill((255, 168, 60), (x + 1, top - 4, 2, 4))
            s.fill((255, 240, 180), (x + 1, top - 2, 1, 2))
        s.fill((150, 110, 70), (1, 20, 20, 2))
    else:       # blender
        s.fill((200, 196, 210), (5, 15, 12, 7)); s.fill((240, 110, 110), (9, 17, 4, 3))
        pygame.draw.polygon(s, (190, 224, 236), [(5, 3), (17, 3), (15, 15), (7, 15)])
        pygame.draw.polygon(s, (240, 140, 180), [(6, 8), (16, 8), (14, 14), (8, 14)])
        s.fill((70, 60, 80), (5, 1, 12, 3))
    return avatar.outlined(s)
