"""The extra things a figure can wear, drawn on its 32x48 sprite."""
import pygame

INK = (30, 16, 20)
GOLD, WHITE, RED = (244, 196, 80), (246, 242, 234), (216, 56, 60)


def _shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def hair_behind(s, style, hair, dark):
    E, G = pygame.draw.ellipse, pygame.draw.rect
    if style == "PONYTAIL":
        E(s, dark, (21, 6, 10, 20)); E(s, hair, (22, 5, 8, 17))
    elif style == "TWIN TAILS":
        for x in (0, 23):
            E(s, dark, (x, 9, 9, 20)); E(s, hair, (x + 1, 8, 7, 17))
    elif style == "AFRO":
        E(s, dark, (1, -2, 30, 27)); E(s, hair, (2, -2, 28, 23))
    elif style == "BRAIDS":
        for x in (3, 24):
            for y in (13, 18, 23, 28):
                E(s, dark, (x, y, 6, 7)); E(s, hair, (x + 1, y, 4, 4))
    elif style == "SPACE BUNS":
        for x in (2, 21):
            E(s, dark, (x, 0, 10, 10)); E(s, hair, (x + 1, 0, 8, 8))
    elif style in ("FLOWING", "PRINCESS"):
        G(s, hair, (3, 6, 26, 30), border_radius=8); G(s, dark, (3, 29, 26, 7), border_radius=4)
        if style == "FLOWING":
            for x in (2, 8, 20, 25):
                E(s, hair, (x, 31, 6, 7))


def fringe(s, style, hair, lite, dark):
    E, P, G = pygame.draw.ellipse, pygame.draw.polygon, pygame.draw.rect
    if style == "BALD":
        s.fill((255, 250, 236), (11, 4, 4, 2))
        return
    if style == "BUZZ":
        for x in range(8, 24, 2):
            for y in range(3 + (x % 4 == 0), 8, 2):
                s.fill(hair, (x, y, 1, 1))
        return
    if style == "MOHAWK":
        s.fill(_shade(hair, .5), (9, 6, 14, 2))
        P(s, hair, [(12, 8), (12, 1), (15, 4), (16, -1), (18, 3), (21, 0), (20, 8)])
        return
    if style == "BOWL CUT":
        G(s, hair, (6, 1, 20, 12), border_top_left_radius=10, border_top_right_radius=10); s.fill(dark, (6, 12, 20, 1))
    elif style == "PRINCESS":
        P(s, hair, [(7, 6), (25, 6), (25, 11), (7, 11)]); s.fill(hair, (6, 10, 3, 14)); s.fill(hair, (23, 10, 3, 14))
    elif style == "SIDE SWEEP":
        P(s, hair, [(7, 6), (25, 6), (26, 11), (20, 9), (8, 18), (6, 12)])
    elif style == "UNDERCUT":
        s.fill(_shade(hair, .55), (6, 8, 4, 7)); P(s, hair, [(8, 4), (24, 2), (27, 12), (18, 8), (9, 9)])
    elif style == "POMPADOUR":
        E(s, hair, (6, -2, 22, 11)); P(s, hair, [(7, 6), (25, 6), (24, 10), (8, 10)])
    elif style == "AFRO":
        P(s, hair, [(7, 6), (25, 6), (25, 11), (20, 9), (12, 9), (7, 11)])
    else:
        P(s, hair, [(7, 7), (25, 7), (26, 14), (21, 9), (18, 12), (13, 9), (8, 14), (6, 13)])
    P(s, lite, [(10, 4), (19, 3), (22, 6), (12, 7)])


def outfit(s, kind, top, sit):
    P, G, L = pygame.draw.polygon, pygame.draw.rect, pygame.draw.line
    light, deep = _shade(top, 1.35), _shade(top, .6)
    if kind == "STRIPES":
        for y in (27, 31, 35):
            s.fill(WHITE, (8, y, 16, 1))
    elif kind == "HOODIE":
        pygame.draw.arc(s, deep, (9, 18, 14, 11), 3.14, 6.28, 3)
        L(s, WHITE, (13, 27), (13, 31)); L(s, WHITE, (18, 27), (18, 31)); G(s, deep, (11, 32, 10, 4), border_radius=2)
    elif kind == "SUIT":
        P(s, WHITE, [(12, 23), (20, 23), (16, 33)]); P(s, RED, [(15, 25), (17, 25), (18, 31), (16, 34), (14, 31)])
        L(s, deep, (12, 23), (15, 33), 2); L(s, deep, (20, 23), (17, 33), 2)
    elif kind == "DRESS":
        P(s, top, [(8, 33), (24, 33), (27, 41 if not sit else 39), (5, 41 if not sit else 39)])
        s.fill(light, (7, 38, 18, 1)); s.fill(deep, (8, 32, 16, 1))
    elif kind == "OVERALLS":
        blue = (70, 100, 160)
        G(s, blue, (11, 29, 10, 10)); L(s, blue, (11, 23), (13, 29), 2); L(s, blue, (20, 23), (18, 29), 2)
        s.fill(GOLD, (12, 30, 2, 2)); s.fill(GOLD, (18, 30, 2, 2))
    elif kind == "SWEATER":
        G(s, light, (11, 22, 10, 3), border_radius=1)
        for x in range(9, 23, 2):
            s.fill(light, (x, 29 + x // 2 % 2, 1, 2))
        s.fill(deep, (8, 34, 16, 2))
    elif kind == "SCARF":
        G(s, RED, (9, 21, 14, 5), border_radius=2); G(s, _shade(RED, .75), (18, 24, 5, 10), border_radius=1)
        s.fill(GOLD, (18, 31, 5, 1))
    elif kind == "VEST":
        P(s, deep, [(8, 24), (13, 23), (15, 36), (8, 36)]); P(s, deep, [(24, 24), (19, 23), (17, 36), (24, 36)])
        s.fill(GOLD, (13, 29, 2, 2)); s.fill(GOLD, (13, 33, 2, 2))
    elif kind == "JERSEY":
        s.fill(WHITE, (8, 25, 16, 2))
        for r in ((13, 29, 6, 1), (18, 30, 1, 2), (13, 32, 6, 1), (18, 33, 1, 2), (13, 35, 6, 1)):
            s.fill(WHITE, r)
    elif kind == "SNOWFLAKE":
        s.fill(WHITE, (15, 27, 2, 9)); s.fill(WHITE, (11, 31, 10, 2))
        for x, y in ((12, 28), (19, 28), (12, 34), (19, 34)):
            s.fill(WHITE, (x, y, 2, 2))
        s.fill(WHITE, (8, 25, 16, 1))
    elif kind == "BLOSSOM":
        for x, y in ((11, 27), (20, 30), (13, 34), (21, 24)):
            for dx, dy in ((0, -2), (2, 0), (0, 2), (-2, 0)):
                s.fill((255, 186, 210), (x + dx, y + dy, 2, 2))
            s.fill(GOLD, (x, y, 2, 2))
    elif kind == "HAWAIIAN":
        for x, y, c in ((10, 26, (255, 120, 90)), (19, 28, (255, 210, 80)), (13, 32, (90, 200, 150)), (20, 34, (255, 120, 90))):
            P(s, c, [(x, y - 2), (x + 3, y + 1), (x, y + 3), (x - 2, y)])
        L(s, WHITE, (12, 23), (16, 28), 2); L(s, WHITE, (20, 23), (16, 28), 2)
    elif kind == "FLANNEL":
        for x in (10, 16, 22):
            s.fill(deep, (x, 24, 2, 12))
        for y in (26, 31):
            s.fill(deep, (8, y, 16, 2))
        s.fill(WHITE, (15, 23, 1, 13))
    elif kind == "DOTS":
        for x, y in ((10, 27), (15, 30), (20, 27), (12, 34), (19, 34), (22, 31)):
            s.fill(WHITE, (x, y, 2, 2))
    elif kind == "KIMONO":
        L(s, WHITE, (11, 23), (19, 32), 2); L(s, WHITE, (21, 23), (17, 28), 2); G(s, RED, (8, 31, 16, 5))
        s.fill(GOLD, (8, 33, 16, 1))


def glasses(s, kind):
    E, P, G, L = pygame.draw.ellipse, pygame.draw.polygon, pygame.draw.rect, pygame.draw.line
    if kind in ("ROUND", "SQUARE"):
        for x in (9, 17):
            G(s, (60, 40, 40), (x, 12, 7, 6), 1, border_radius=3 if kind == "ROUND" else 0)
        L(s, (60, 40, 40), (15, 14), (17, 14))
    elif kind == "SHADES":
        for x in (9, 17):
            G(s, INK, (x, 12, 7, 5), border_bottom_left_radius=3, border_bottom_right_radius=3)
            s.fill((150, 160, 200), (x + 1, 13, 2, 1))
        L(s, INK, (15, 13), (17, 13))
    elif kind in ("HEARTS", "STARS"):
        for x in (12, 20):
            if kind == "HEARTS":
                P(s, (236, 70, 120), [(x - 4, 13), (x - 2, 11), (x, 13), (x + 2, 11), (x + 4, 13), (x, 18)])
            else:
                P(s, GOLD, [(x, 10), (x + 1, 13), (x + 4, 14), (x + 2, 16), (x + 3, 19), (x, 17), (x - 3, 19),
                            (x - 2, 16), (x - 4, 14), (x - 1, 13)])
            s.fill(INK, (x - 1, 14, 2, 2))
        L(s, INK, (15, 14), (17, 14))
    elif kind == "MONOCLE":
        E(s, GOLD, (17, 11, 8, 8), 1); L(s, GOLD, (24, 16), (23, 24))
    elif kind == "EYEPATCH":
        L(s, INK, (7, 9), (25, 16)); G(s, INK, (17, 12, 6, 6), border_radius=2)
    elif kind == "VISOR":
        G(s, (60, 220, 230), (8, 12, 16, 5), border_radius=2); s.fill(WHITE, (10, 13, 5, 1))
        G(s, INK, (8, 12, 16, 5), 1, border_radius=2)
    elif kind == "GOGGLES":
        s.fill((100, 70, 50), (7, 9, 18, 3))
        for x in (9, 17):
            E(s, GOLD, (x, 7, 7, 7)); E(s, (130, 200, 230), (x + 1, 8, 5, 5))


def ears(s, kind, hair, skin):
    E, P, L = pygame.draw.ellipse, pygame.draw.polygon, pygame.draw.line
    pink = (250, 176, 190)
    if kind == "BUNNY":
        for x in (8, 18):
            E(s, INK, (x - 1, -5, 8, 14)); E(s, WHITE, (x, -4, 6, 12)); E(s, pink, (x + 2, -1, 2, 7))
    elif kind == "FOX":
        for left in (5, 19):
            P(s, (226, 116, 40), [(left, 8), (left + 4, -1), (left + 9, 6)]); P(s, WHITE, [(left + 3, 5), (left + 4, 2), (left + 6, 5)])
    elif kind == "BEAR":
        for x in (4, 20):
            E(s, (130, 86, 56), (x, 0, 9, 9)); E(s, pink, (x + 3, 3, 3, 3))
    elif kind == "PUPPY":
        for x in (2, 23):
            E(s, INK, (x, 4, 8, 15)); E(s, (176, 124, 78), (x + 1, 5, 6, 13))
    elif kind == "ELF":
        P(s, skin, [(9, 12), (1, 8), (8, 17)]); P(s, skin, [(23, 12), (31, 8), (24, 17)])
    elif kind == "ANTENNAE":
        for x, tip in ((11, 6), (20, 25)):
            L(s, INK, (x, 5), (tip, 0)); E(s, (130, 220, 90), (tip - 2, -2, 5, 5))


def hat(s, kind, accent, hair, skin):
    E, P, G, L, C = pygame.draw.ellipse, pygame.draw.polygon, pygame.draw.rect, pygame.draw.line, pygame.draw.circle
    deep = _shade(accent, .65)
    if kind == "TOP HAT":
        G(s, INK, (5, 6, 22, 3)); G(s, (44, 36, 52), (9, 0, 14, 7)); s.fill(accent, (9, 4, 14, 2))
    elif kind == "CROWN":
        P(s, GOLD, [(9, 7), (9, 0), (13, 4), (16, -1), (19, 4), (23, 0), (23, 7)]); s.fill(RED, (15, 4, 3, 2))
    elif kind == "WIZARD":
        P(s, (84, 66, 170), [(8, 6), (15, -2), (20, -1), (24, 6)]); G(s, (64, 48, 130), (3, 5, 26, 4), border_radius=2)
        s.fill(GOLD, (13, 2, 2, 2)); s.fill(GOLD, (19, 3, 1, 1))
    elif kind == "HEADBAND":
        G(s, accent, (6, 6, 20, 4), border_radius=2)
    elif kind == "FLOWER":
        for dx, dy in ((0, -3), (3, 0), (0, 3), (-3, 0)):
            C(s, (250, 150, 180), (23 + dx, 6 + dy), 3)
        C(s, GOLD, (23, 6), 2)
    elif kind == "HALO":
        E(s, (255, 236, 140), (8, -1, 16, 6), 2)
    elif kind == "HORNS":
        P(s, RED, [(7, 8), (6, 0), (12, 5)]); P(s, RED, [(25, 8), (26, 0), (20, 5)])
    elif kind == "CHEF":
        for x in (7, 13, 18):
            E(s, WHITE, (x, -2, 9, 8))
        G(s, WHITE, (9, 3, 14, 6)); s.fill((200, 196, 190), (9, 7, 14, 1))
    elif kind == "PIRATE":
        P(s, (36, 30, 40), [(3, 8), (9, 1), (16, -1), (23, 1), (29, 8)]); s.fill(GOLD, (3, 7, 26, 1))
        s.fill(WHITE, (14, 2, 4, 3)); s.fill(INK, (15, 3, 1, 1)); s.fill(INK, (17, 3, 1, 1))
    elif kind == "SANTA":
        P(s, RED, [(7, 7), (13, 0), (21, 0), (29, 9), (24, 8)]); G(s, WHITE, (6, 5, 20, 4), border_radius=2); C(s, WHITE, (28, 10), 3)
    elif kind == "BERET":
        E(s, deep, (5, -1, 24, 11)); E(s, accent, (6, -1, 22, 8)); s.fill(deep, (16, -1, 2, 2))
    elif kind == "COWBOY":
        G(s, (150, 100, 60), (9, 0, 14, 8), border_radius=3); E(s, (176, 122, 72), (1, 5, 30, 5)); s.fill((100, 62, 40), (9, 5, 14, 2))
    elif kind == "PARTY":
        P(s, accent, [(10, 7), (16, -2), (22, 7)]); L(s, WHITE, (13, 3), (19, 3)); C(s, GOLD, (16, 0), 2)
    elif kind == "HARD HAT":
        G(s, (248, 204, 40), (7, 0, 18, 9), border_top_left_radius=8, border_top_right_radius=8)
        s.fill((200, 156, 20), (4, 7, 24, 2)); s.fill((255, 232, 130), (14, 0, 4, 7))
    elif kind == "SPROUT":
        L(s, (90, 160, 70), (16, 5), (16, 1), 2); E(s, (130, 200, 90), (9, -2, 7, 5)); E(s, (130, 200, 90), (17, -2, 7, 5))
    elif kind == "FROG HOOD":
        G(s, (110, 190, 90), (4, 0, 24, 10), border_top_left_radius=10, border_top_right_radius=10)
        s.fill((110, 190, 90), (4, 8, 4, 14)); s.fill((110, 190, 90), (24, 8, 4, 14))
        for x in (10, 22):
            C(s, WHITE, (x, 2), 3); s.fill(INK, (x - 1, 1, 2, 2))
    elif kind == "NINJA BAND":
        s.fill((40, 40, 56), (6, 6, 20, 4)); G(s, (190, 196, 210), (12, 6, 8, 4)); P(s, (40, 40, 56), [(25, 7), (31, 5), (28, 9), (31, 14)])
    elif kind == "TIARA":
        L(s, (220, 226, 244), (9, 7), (23, 7), 2); P(s, (220, 226, 244), [(12, 7), (16, 1), (20, 7)]); s.fill((236, 90, 160), (15, 4, 3, 3))
    elif kind == "BOBBLE HAT":
        G(s, accent, (6, 0, 20, 10), border_top_left_radius=9, border_top_right_radius=9); G(s, WHITE, (5, 7, 22, 4), border_radius=2)
        C(s, WHITE, (16, 0), 4)
    elif kind == "EARMUFFS":
        pygame.draw.arc(s, (60, 50, 70), (6, 0, 20, 18), 0, 3.14, 2)
        for x in (2, 23):
            E(s, accent, (x, 9, 8, 11)); E(s, _shade(accent, 1.35), (x + 2, 11, 3, 4))
    elif kind == "REINDEER":
        for x, way in ((9, -1), (23, 1)):
            L(s, (146, 98, 60), (x, 7), (x + way * 4, 0), 2); L(s, (146, 98, 60), (x + way * 2, 3), (x - way * 1, 0), 2)
            L(s, (146, 98, 60), (x + way * 3, 2), (x + way * 7, 2), 2)
        C(s, RED, (16, 17), 2)
    elif kind == "FLOWER CROWN":
        L(s, (90, 160, 70), (7, 6), (25, 6), 3)
        for x, c in ((8, (255, 170, 200)), (13, (255, 240, 240)), (19, (255, 204, 90)), (24, (200, 150, 236))):
            C(s, c, (x, 5), 3); s.fill(GOLD, (x, 4, 2, 2))
    elif kind == "RAIN HAT":
        G(s, (250, 206, 60), (8, 0, 16, 9), border_top_left_radius=8, border_top_right_radius=8)
        P(s, (250, 206, 60), [(3, 11), (8, 6), (24, 6), (29, 11)]); s.fill((206, 160, 40), (8, 6, 16, 1))
    elif kind == "SNORKEL":
        s.fill((40, 40, 56), (6, 5, 20, 2))
        for x in (9, 17):
            G(s, (40, 40, 56), (x, 2, 7, 7), border_radius=3); G(s, (150, 220, 240), (x + 1, 3, 5, 5), border_radius=2)
        L(s, (255, 140, 60), (27, 14), (27, 0), 3)
    elif kind == "SUN HAT":
        E(s, _shade(accent, 1.3), (0, 3, 32, 9)); E(s, accent, (8, -1, 16, 11)); s.fill(WHITE, (9, 6, 14, 2))
    elif kind == "PUMPKIN":
        for x in (6, 11, 17):
            E(s, (236, 128, 40), (x, 0, 9, 11))
        s.fill((90, 130, 60), (15, -1, 3, 4))
        for x in (11, 19):
            P(s, INK, [(x, 6), (x + 1, 3), (x + 3, 6)])
    elif kind == "WITCH":
        P(s, (52, 40, 68), [(8, 6), (16, -2), (21, -1), (19, 2), (24, 6)]); G(s, (40, 30, 54), (2, 5, 28, 4), border_radius=2)
        s.fill((236, 128, 40), (9, 3, 14, 2))
    elif kind == "LEAF CLIP":
        for dx, c in ((0, (232, 134, 52)), (4, (196, 82, 44))):
            P(s, c, [(19 + dx, 8), (21 + dx, 2), (25 + dx, 4), (23 + dx, 9)])
        L(s, (120, 80, 40), (19, 10), (26, 4))
    elif kind == "STRAW HAT":
        E(s, (220, 184, 100), (2, 4, 28, 7)); G(s, (236, 204, 120), (8, 0, 16, 8), border_radius=4); s.fill(RED, (8, 5, 16, 2))
    elif kind == "VIKING":
        G(s, (150, 156, 170), (7, 1, 18, 8), border_top_left_radius=8, border_top_right_radius=8)
        s.fill((110, 116, 130), (7, 7, 18, 2)); P(s, WHITE, [(7, 7), (1, 0), (9, 3)]); P(s, WHITE, [(25, 7), (31, 0), (23, 3)])


def back(s, kind, top):
    """Drawn before the body, so only what sticks out past it shows."""
    E, P, G, L, C = pygame.draw.ellipse, pygame.draw.polygon, pygame.draw.rect, pygame.draw.line, pygame.draw.circle
    if kind == "BACKPACK":
        G(s, (190, 80, 60), (1, 23, 30, 14), border_radius=5); s.fill((150, 56, 44), (1, 31, 30, 2))
    elif kind == "CAPE":
        P(s, (176, 36, 50), [(8, 22), (24, 22), (31, 44), (1, 44)]); L(s, (230, 90, 90), (8, 24), (3, 42))
    elif kind == "ANGEL WINGS":
        for sign, x in ((1, 0), (-1, 31)):
            P(s, WHITE, [(x, 16), (x + sign * 10, 24), (x + sign * 9, 33), (x + sign * 3, 36), (x, 28)])
            L(s, (196, 200, 220), (x, 22), (x + sign * 7, 30))
    elif kind == "BAT WINGS":
        for sign, x in ((1, 0), (-1, 31)):
            P(s, (90, 56, 120), [(x, 15), (x + sign * 10, 23), (x + sign * 8, 34), (x + sign * 5, 29), (x + sign * 2, 35), (x, 28)])
    elif kind == "FAIRY WINGS":
        for x in (0, 21):
            E(s, (170, 232, 240), (x, 15, 11, 15)); E(s, (222, 190, 246), (x + 1, 27, 9, 11))
    elif kind == "BALLOON":
        L(s, WHITE, (28, 14), (25, 34)); E(s, RED, (22, 0, 10, 13)); s.fill((255, 170, 170), (24, 3, 2, 3))
    elif kind == "GUITAR":
        L(s, (110, 70, 40), (31, 12), (20, 32), 3); E(s, (206, 130, 60), (0, 28, 13, 14)); E(s, (110, 70, 40), (3, 32, 5, 5))
    elif kind == "SWORD":
        L(s, (210, 216, 232), (30, 8), (6, 38), 3); L(s, GOLD, (25, 9), (31, 15), 3)
    elif kind == "JETPACK":
        for x in (1, 24):
            G(s, (160, 166, 184), (x, 21, 7, 17), border_radius=3); P(s, (255, 150, 40), [(x + 1, 38), (x + 6, 38), (x + 3, 46)])
    elif kind == "BUTTERFLY":
        for x in (0, 20):
            E(s, (240, 140, 50), (x, 15, 12, 14)); E(s, (250, 196, 70), (x + 2, 27, 9, 10)); C(s, INK, (x + 6, 21), 2)
