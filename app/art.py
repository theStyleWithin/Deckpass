"""Pixel art and the tiny font, drawn in code on a 640x400 canvas."""
import random
import unicodedata

import pygame

import clock

W, H = 640, 400
INK = (38, 24, 30); CREAM = (244, 226, 190); WOOD = (132, 82, 52); WOOD_D = (98, 58, 42)
WOOD_L = (170, 112, 68); WALL = (112, 70, 70); WALL_D = (92, 56, 62); GOLD = (240, 184, 80)
TEAL = (82, 140, 134); ROSE = (198, 100, 100); GREEN = (98, 134, 82); WHITE = (255, 248, 230)
SKY = (36, 48, 84); DARK = (30, 20, 28); BTN = (70, 48, 58); GUIDE = (150, 230, 170)

# 8x8 pixel letters for printable ASCII, from font8x8_basic by Daniel Hepper (public domain,
# after IBM's VGA fonts). Each letter is 8 rows of hex; the lowest bit is the left dot.
_GLYPHS = (
          "0000000000000000183C3C1818001800363600000000000036367F367F3636000C3E031E301F0C00006333180C666300"
          "1C361C6E3B336E000606030000000000180C0606060C1800060C1818180C060000663CFF3C660000000C0C3F0C0C0000"
          "00000000000C0C060000003F0000000000000000000C0C006030180C060301003E63737B6F673E000C0E0C0C0C0C3F00"
          "1E33301C06333F001E33301C30331E00383C36337F3078003F031F3030331E001C06031F33331E003F3330180C0C0C00"
          "1E33331E33331E001E33333E30180E00000C0C00000C0C00000C0C00000C0C06180C0603060C180000003F00003F0000"
          "060C1830180C06001E3330180C000C003E637B7B7B031E000C1E33333F3333003F66663E66663F003C66030303663C00"
          "1F36666666361F007F46161E16467F007F46161E16060F003C66030373667C003333333F333333001E0C0C0C0C0C1E00"
          "7830303033331E006766361E366667000F06060646667F0063777F7F6B63630063676F7B736363001C36636363361C00"
          "3F66663E06060F001E3333333B1E38003F66663E366667001E33070E38331E003F2D0C0C0C0C1E003333333333333F00"
          "33333333331E0C006363636B7F7763006363361C1C3663003333331E0C0C1E007F6331184C667F001E06060606061E00"
          "03060C18306040001E18181818181E00081C36630000000000000000000000FF0C0C18000000000000001E303E336E00"
          "0706063E66663B0000001E3303331E003830303e33336E0000001E333f031E001C36060f06060F0000006E33333E301F"
          "0706366E666667000C000E0C0C0C1E00300030303033331E070666361E3667000E0C0C0C0C0C1E000000337F7F6B6300"
          "00001F333333330000001E3333331E0000003B66663E060F00006E33333E307800003B6E66060F0000003E031E301F00"
          "080C3E0C0C2C18000000333333336E0000003333331E0C000000636B7F7F3600000063361C36630000003333333E301F"
          "00003F190C263F00380C0C070C0C38001818180018181800070C0C380C0C07006E3B000000000000")
FONT = {chr(32 + n): [int(_GLYPHS[n * 16 + r * 2:n * 16 + r * 2 + 2], 16) for r in range(8)] for n in range(95)}
# two rows are doubled, so letters stand 10 tall in the 8 wide cell at normal size
_ROWS = (0, 1, 2, 2, 3, 4, 4, 5, 6, 7)
_drawn = {}


def _letter(ch, color, k):
    key = (ch, color, k)
    if key not in _drawn:
        image = pygame.Surface((8, 10), pygame.SRCALPHA)
        for y, row in enumerate(_ROWS):
            for x in range(8):
                if FONT.get(ch, FONT["?"])[row] >> x & 1:
                    image.set_at((x, y), color)
        _drawn[key] = image if k == 2 else pygame.transform.scale(image, (4 * k, 5 * k))
    return _drawn[key]


HD = False      # set by the game each frame: framed panels, shadowed words, the painted room
behind = None   # the 1280x800 picture to show behind the menus this frame, if any
menu_backdrop = None  # makes the picture for menus that fill the screen
_frames = {}


def _shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def _frame(w, h, color, outline):
    """A panel or button: parchment or dark wood, with a gold line and corner studs."""
    key = (w, h, color, outline)
    if key not in _frames:
        if len(_frames) > 600:
            _frames.clear()
        f = pygame.Surface((w, h), 0, 32)
        for y in range(h):              # a little lighter at the top, darker at the foot
            f.fill(_shade(color, 1.09 - .2 * y / h), (0, y, w, 1))
        rng = random.Random(w * 1000 + h)
        if sum(color) > 560:            # parchment speckle
            for _ in range(w * h // 26):
                f.fill(_shade(color, rng.choice((.94, .96, 1.03))), (rng.randrange(w), rng.randrange(h), 2, 1))
        pygame.draw.rect(f, (24, 12, 18), (0, 0, w, h), 1)
        inner = (206, 156, 80) if outline == INK else outline
        pygame.draw.rect(f, inner, (1, 1, w - 2, h - 2), 1)
        if w >= 40 and h >= 18:
            for x in (1, w - 3):
                for y in (1, h - 3):
                    f.fill((255, 214, 120), (x, y, 2, 2))
        _frames[key] = f
    return _frames[key]


def rect(s, x, y, w, h, color, outline=None):
    if HD and outline and w >= 18 and h >= 14:
        s.blit(_frame(w, h, tuple(color[:3]), tuple(outline[:3])), (x, y))
        return
    s.fill(color, (x, y, w, h))
    if outline:
        pygame.draw.rect(s, outline, (x, y, w, h), 1)


def width(text, k=2):
    return len(text) * 4 * k - k


def fit(value, limit):
    """Printable in this font, and shortened with .. rather than cut mid-word unmarked."""
    value = "".join(c for c in unicodedata.normalize("NFKD", value) if not unicodedata.combining(c))     # é reads as e
    value = "".join(c if c in FONT else "-" if c in "\u2013\u2014" else "?" for c in value)
    return value if len(value) <= limit else value[:limit - 2].rstrip() + ".."


def text(s, x, y, string, color=INK, k=2):
    """k=2 is normal size and k=4 double; smaller than 2 can't be read, so don't use it."""
    light = sum(color[:3]) > 560 or sum(color[:3]) > 480 and max(color[:3]) - min(color[:3]) >= 75
    if HD and light:          # a shadow keeps light words readable over the room
        at = x + k // 2
        for ch in string:
            if ch != " ":
                s.blit(_letter(ch, (20, 8, 14), k), (at, y + k // 2))
            at += 4 * k
    for ch in string:
        if ch != " ":
            s.blit(_letter(ch, tuple(color), k), (x, y))
        x += 4 * k


def center(s, cx, y, string, color=INK, k=2):
    text(s, cx - width(string, k) // 2, y, string, color, k)


def ellipse(s, color, box, outline=None):
    pygame.draw.ellipse(s, color, box)
    if outline:
        pygame.draw.ellipse(s, outline, box, 1)


def picture(kind, blur=False):
    p = pygame.Surface((18, 18))
    if kind == "hills":
        p.fill((120, 180, 210)); ellipse(p, GOLD, (11, 2, 5, 5))
        pygame.draw.polygon(p, GREEN, [(0, 17), (6, 8), (12, 17)])
        pygame.draw.polygon(p, (70, 104, 64), [(6, 17), (12, 10), (18, 17)])
    elif kind == "pet":
        fur = (230, 150, 70); p.fill((150, 110, 150))
        pygame.draw.polygon(p, fur, [(3, 9), (4, 2), (8, 6)])
        pygame.draw.polygon(p, fur, [(14, 9), (13, 2), (9, 6)])
        ellipse(p, fur, (3, 5, 12, 12))
        for dot in ((6, 9), (11, 9), (8, 11), (9, 11)):
            p.set_at(dot, INK)
    elif kind == "sunset":
        p.fill((232, 130, 96)); ellipse(p, GOLD, (5, 6, 9, 9))
        p.fill((72, 60, 110), (0, 11, 18, 7)); p.fill(GOLD, (4, 13, 10, 1))
    else:
        p.fill((96, 140, 120)); p.fill((50, 90, 60), (8, 9, 2, 9))
        for a, b in ((5, 6), (11, 6), (8, 3), (8, 9)):
            ellipse(p, WHITE, (a - 1, b - 1, 5, 5))
        p.fill(GOLD, (8, 6, 3, 3))
    if blur:
        p = soften(p, 18)
    return p


def soften(image, side):
    """Blurred past recognizing, at the size asked for."""
    flat = pygame.Surface(image.get_size(), 0, 32)
    flat.blit(image, (0, 0))
    tiny = pygame.transform.smoothscale(flat, (3, 3))
    return pygame.transform.smoothscale(tiny, (side, side))


WALLS = {"brick": (WALL, WALL_D), "navy": ((58, 64, 100), (46, 52, 84)), "sage": ((98, 116, 92), (82, 100, 78)),
         "plum": ((100, 66, 120), (84, 54, 102)), "teal": ((62, 108, 118), (50, 92, 102)),
         "blush": ((190, 134, 142), (170, 116, 126)), "cream": ((204, 184, 148), (186, 166, 130)),
         "clay": ((166, 94, 68), (146, 80, 58)), "forest": ((60, 94, 70), (48, 80, 58)), "coal": ((72, 68, 84), (58, 54, 70))}
FLOORS = {"oak": ((138, 88, 58), (128, 80, 53)), "walnut": ((100, 66, 50), (90, 58, 45)),
          "checker": ((196, 172, 140), (94, 74, 72)), "cherry": ((136, 62, 50), (124, 54, 44)),
          "ebony": ((66, 50, 48), (56, 42, 40)), "pale": ((188, 152, 110), (176, 140, 100)),
          "bluetile": ((158, 184, 204), (80, 108, 146)), "mono": ((206, 202, 198), (58, 54, 62)),
          "pinktile": ((216, 172, 176), (146, 90, 110)), "mint": ((162, 192, 168), (84, 124, 108))}
CHAIRS = {"rose": ROSE, "teal": TEAL, "gold": GOLD, "plum": (136, 84, 156), "navy": (72, 92, 164),
          "sage": (122, 162, 112), "cream": (226, 212, 180), "coral": (240, 122, 102), "coal": (84, 78, 96),
          "sky": (116, 180, 230)}
CURTAINS = {"red": (150, 40, 60), "none": None, "navy": (52, 62, 134), "emerald": (36, 112, 82),
            "plum": (104, 52, 128), "gold": (188, 138, 54), "cream": (208, 192, 160), "pink": (202, 100, 142)}
LIGHTS = {"amber": GOLD, "blue": (130, 180, 236), "pink": (240, 150, 180), "green": (140, 220, 140),
          "violet": (184, 140, 240), "white": (240, 240, 250), "red": (240, 110, 100), "aqua": (120, 224, 220)}
PAINT = [None, (86, 120, 150), (110, 140, 96), (168, 92, 100), (130, 88, 158), (214, 164, 72), (64, 60, 74),
         (232, 224, 208), (60, 146, 142), (222, 132, 160)]   # table and furniture tints


GEAR_SPOTS = {"vase": (210, 52), "register": (232, 52), "tipjar": (252, 52), "teapot": (270, 37),
              "luckycat": (296, 39), "cakestand": (334, 39), "blender": (370, 37), "bell": (390, 52),
              "cookies": (410, 52), "candles": (430, 52)}


def counter_gear(s, things):
    """What the owner has put out on the counter (classic look)."""
    if things:
        import furniture
        for key in things:
            x, foot = GEAR_SPOTS[key]
            sprite(s, furniture.gear(key), x, foot + 2)


def room(s, tick, styles, counter=0, name="Cafe Deckadia"):
    """Floor, back wall, windows with rain, sign, counter and aisle."""
    wall, wall_d = WALLS[styles["walls"]]
    tiles = FLOORS[styles["floors"]]
    s.fill(DARK)
    for j, y in enumerate(range(0, H, 16)):
        for i, x in enumerate(range(80, 560, 16)):
            s.fill(tiles[(i + j) % 2], (x, y, 16, 16))
    rect(s, 80, 0, 480, 70, wall)
    for x in range(96, 560, 32):
        s.fill(wall_d, (x, 0, 1, 66))
    rect(s, 80, 66, 480, 5, WOOD_D)
    rng = random.Random(3)
    for x in (104, 454):
        rect(s, x, 10, 82, 46, INK)
        rect(s, x + 2, 12, 78, 42, {"night": SKY, "sunrise": (232, 164, 140), "day": (132, 196, 244),
                                   "sunset": (214, 110, 108)}[clock.phase()])
        season = clock.season()
        for n in range(40 if season in ("autumn", "spring", "plain") else 24):
            a = rng.randint(x + 4, x + 77)
            b = 12 + (rng.randint(0, 36) + tick // (2 if season in ("autumn", "spring", "plain") else 5)) % 36
            if season == "winter":
                s.fill((236, 244, 255), (a, b, 2, 2))
            elif season == "summer":
                if clock.phase() in ("night", "sunset") and (tick // 12 + n) % 4 == 0:
                    s.fill((214, 250, 120), (a, b, 1, 1))
            else:
                pygame.draw.line(s, (130, 160, 205), (a, b), (a - 1, b + 4))
        if season == "winter":
            s.fill((226, 236, 255), (x + 2, 50, 78, 4))
        rect(s, x + 40, 12, 2, 42, INK); rect(s, x - 2, 56, 86, 3, WOOD_L)
        cloth = CURTAINS.get(styles.get("curtains", "red"))
        if cloth:
            for edge, lean in ((x - 4, 1), (x + 86, -1)):
                pygame.draw.polygon(s, cloth, [(edge, 8), (edge + 16 * lean, 8), (edge + 5 * lean, 40),
                                               (edge + 10 * lean, 56), (edge, 56)])
                s.fill(GOLD, (edge + (0 if lean > 0 else -7), 39, 7, 2))
            rect(s, x - 6, 6, 94, 3, GOLD, INK)
    if clock.decorations():
        import daylight
        daylight.garland(s, [(x, 2) for x in range(80, 561, 96)], tick, clock.decorations(), size=2)
    # the sign shows capitals and grows for a longer name
    name = "".join(c if c in FONT else "?" for c in name.upper())
    sign = max(160, width(name) + 16)
    rect(s, 320 - sign // 2, 4, sign, 21, INK); center(s, 320, 9, name, GOLD)
    for x in (262, 362):
        rect(s, x, 37, 16, 15, (222, 196, 120) if counter > 1 else (170, 170, 176), INK)
    case = 52 if counter == 0 else 76
    rect(s, 320 - case // 2, 39, case, 13, (176, 208, 212), INK)
    for x in range(326 - case // 2, 320 + case // 2 - 10, 16):
        ellipse(s, (196, 132, 66), (x, 43, 10, 8), INK)
    rect(s, 206, 52, 228, 6, WOOD_L, INK); rect(s, 210, 58, 220, 22, WOOD_D, INK)
    for x in range(218, 420, 26):
        rect(s, x, 62, 18, 14, GOLD if counter > 1 else WOOD, INK)
    import bakecase                                     # baked goods under glass, right-hand end
    s.blit(pygame.transform.scale(bakecase.picture().subsurface((0, 8, bakecase.WIDE, bakecase.HIGH - 8)), (70, 22)),
           (359, 58))
    for x in (99, 196, 444, 541):
        rect(s, x, 0, 1, 8, INK)
        pygame.draw.polygon(s, LIGHTS[styles["lights"]], [(x - 3, 8), (x + 3, 8), (x + 7, 14), (x - 7, 14)])
    rect(s, 292, 86, 56, H - 86, (120, 66, 78), INK)
    pygame.draw.rect(s, GOLD, (296, 90, 48, H - 92), 1)
    rect(s, 78, 0, 2, H, WOOD_L); rect(s, 560, 0, 2, H, WOOD_L)


def barista(s, dx=0, dy=0):
    """A plain computer-run member of staff behind the counter."""
    rect(s, 232 + dx, 36 + dy, 14, 16, TEAL, INK); rect(s, 235 + dx, 40 + dy, 8, 12, CREAM)
    ellipse(s, (206, 156, 118), (233 + dx, 25 + dy, 12, 12), INK); rect(s, 233 + dx, 25 + dy, 12, 4, INK)


def chair(s, x, y, color=ROSE):
    rect(s, x, y, 16, 18, WOOD_D, INK); rect(s, x + 2, y + 2, 12, 8, color, INK)
    rect(s, x + 1, y + 18, 2, 5, INK); rect(s, x + 13, y + 18, 2, 5, INK)


def table(s, kind, cx, y, chairs="rose", paint=0):
    for side in (-1, 1):
        chair(s, cx + side * 38 - 8, y + 6, CHAIRS[chairs])
    if kind not in ("oak", "square", "bench", "marble"):
        import furniture
        sprite(s, furniture.table(kind, paint), cx, y + 42)
        return rect(s, cx - 3, y + 8, 6, 6, WHITE, INK)
    tint = PAINT[paint]
    if kind == "square":
        rect(s, cx - 25, y + 13, 50, 14, tint or WOOD_L, INK)
    elif kind == "bench":
        rect(s, cx - 29, y + 15, 58, 12, tint or WOOD, INK)
    elif kind == "marble":
        ellipse(s, tint or (222, 222, 226), (cx - 27, y + 12, 54, 17), INK)
        pygame.draw.line(s, (160, 160, 170), (cx - 12, y + 17), (cx + 8, y + 24))
    else:
        ellipse(s, tint or WOOD_L, (cx - 27, y + 12, 54, 17), INK)
    rect(s, cx - 2, y + 28, 5, 12, WOOD_D, INK); rect(s, cx - 9, y + 39, 19, 3, INK)
    rect(s, cx - 3, y + 8, 6, 6, WHITE, INK)


def sprite(s, image, x, foot):
    s.blit(image, (x - image.get_width() // 2, foot - image.get_height()))


def decor(s, kind, x, y, paint=0, light="amber"):
    """Everything that is not a table. (x, y) is the middle of its top edge."""
    if kind not in ("plant", "flowers", "palm", "jukebox", "shelf", "lamp", "rug"):
        import furniture
        image = furniture.decor(kind, paint, LIGHTS[light])
        deep = 48 if kind in ("roundrug", "heartrug") else {"succulent": 24, "catbed": 24, "blossom": 46, "clock": 46,
                                                             "arcade": 44, "bamboo": 44, "sunflower": 44}.get(kind, 34)
        return sprite(s, image, x, y + deep)
    tint = PAINT[paint]
    if kind in ("plant", "flowers"):
        rect(s, x - 6, y + 18, 14, 12, tint or ROSE, INK)
        for px, py in ((2, 6), (9, 3), (0, 12), (11, 11), (6, 0), (6, 10)):
            ellipse(s, GREEN, (x - 9 + px, y + py, 9, 10), INK)
        if kind == "flowers":
            for px, py in ((-5, 6), (3, 3), (-1, 13), (5, 14)):
                rect(s, x + px, y + py, 3, 3, GOLD if px > 0 else WHITE)
    elif kind == "palm":
        rect(s, x - 7, y + 30, 14, 10, tint or WOOD_L, INK); rect(s, x - 1, y + 14, 3, 16, WOOD_D)
        for dx, dy in ((-11, 8), (11, 8), (-8, 2), (8, 2), (0, 0)):
            pygame.draw.line(s, GREEN, (x, y + 15), (x + dx, y + dy), 4)
    elif kind == "jukebox":
        rect(s, x - 13, y, 26, 40, tint or ROSE, INK); rect(s, x - 9, y + 4, 18, 12, LIGHTS[light], INK)
        for n in range(3):
            rect(s, x - 9, y + 20 + n * 6, 18, 3, INK)
    elif kind == "shelf":
        rect(s, x - 24, y, 48, 36, tint or WOOD_D, INK)
        rng = random.Random(x * 7 + y)
        for row in (3, 20):
            for bx in range(x - 21, x + 20, 5):
                h = rng.randint(8, 13)
                rect(s, bx, y + row + 13 - h, 4, h, rng.choice([ROSE, TEAL, GOLD, GREEN, CREAM]))
    elif kind == "lamp":
        rect(s, x - 1, y + 10, 2, 28, INK); rect(s, x - 6, y + 37, 12, 3, INK)
        pygame.draw.polygon(s, tint or LIGHTS[light], [(x - 4, y), (x + 4, y), (x + 8, y + 11), (x - 8, y + 11)])
    elif kind == "rug":
        rect(s, x - 40, y, 80, 48, tint or (86, 100, 104), INK)
        pygame.draw.rect(s, CREAM, (x - 36, y + 4, 72, 40), 1)


def person(s, x, y, face, body=TEAL, sad=False):
    """A visitor standing: their picture (18x18) for a head, a small body under it."""
    rect(s, x + 2, y + 21, 16, 13, body, INK)
    rect(s, x + 4, y + 34, 4, 5, INK); rect(s, x + 12, y + 34, 4, 5, INK)
    top = y + (4 if sad else 0)
    rect(s, x - 1, top - 1, 22, 22, CREAM, INK)
    s.blit(face, (x + 1, top + 1))


def doorman(s, x, y, arm=False):
    """The cafe's own doorman: cap, waistcoat, apron."""
    skin = (206, 156, 118)
    rect(s, x + 2, y + 18, 20, 22, (70, 52, 70), INK); rect(s, x + 8, y + 19, 8, 12, CREAM)
    rect(s, x + 10, y + 21, 4, 3, ROSE); rect(s, x + 4, y + 30, 16, 10, TEAL, INK)
    rect(s, x + 5, y + 40, 5, 7, INK); rect(s, x + 14, y + 40, 5, 7, INK)
    ellipse(s, skin, (x + 4, y + 2, 16, 17), INK)
    rect(s, x + 3, y, 18, 6, TEAL, INK); rect(s, x + 16, y + 5, 9, 2, INK)
    for a in (8, 14):
        rect(s, x + a, y + 9, 2, 2, INK)
    rect(s, x + 8, y + 14, 8, 2, (90, 60, 50))
    if arm:                                     # palm out: stop
        rect(s, x + 21, y + 22, 10, 5, (70, 52, 70), INK); rect(s, x + 30, y + 16, 7, 11, skin, INK)


def bubble(s, x, y, words, tail_x, color=INK):
    w = width(words) + 16
    rect(s, x, y, w, 22, WHITE, INK)
    pygame.draw.polygon(s, WHITE, [(tail_x - 4, y + 21), (tail_x + 4, y + 21), (tail_x, y + 29)])
    for side in (-4, 4):
        pygame.draw.line(s, INK, (tail_x + side, y + 21), (tail_x, y + 29))
    text(s, x + 8, y + 6, words, color)


def tear(s, x, y):
    blue = (120, 180, 240)
    pygame.draw.polygon(s, blue, [(x + 2, y), (x + 4, y + 4), (x, y + 4)]); ellipse(s, blue, (x, y + 3, 5, 4))


def gate(s):
    """A low fence across the front of the cafe, the gate at the aisle, the pavement outside."""
    for x0, x1 in ((80, 288), (352, 560)):
        rect(s, x0, 366, x1 - x0, 4, WOOD_L, INK)
        for x in range(x0 + 4, x1 - 4, 14):
            rect(s, x, 361, 4, 14, WOOD, INK)
    for x in (286, 348):
        rect(s, x, 346, 7, 32, WOOD_D, INK); ellipse(s, GOLD, (x - 1, 340, 9, 9), INK)
    rect(s, 293, 354, 55, 22, WOOD, INK)
    for x in range(298, 345, 9):
        rect(s, x, 357, 3, 16, WOOD_D)
    rect(s, 80, 378, 480, 22, (38, 30, 40))


JARS = {"CINNAMON": (176, 100, 60), "COCOA": (100, 66, 56), "VANILLA": (236, 214, 160),
        "HONEY": (240, 178, 60), "BERRY": (190, 80, 130), "MINT": (110, 180, 130)}


def jar(s, x, y, name, have=True):
    """An ingredient jar, greyed until you have it."""
    c = JARS[name] if have else (205, 190, 165)
    rect(s, x + 4, y, 10, 4, WOOD_D if have else (180, 164, 140), INK)
    rect(s, x, y + 4, 18, 18, c, INK)
    rect(s, x + 3, y + 7, 3, 8, WHITE if have else c)


def handheld(s, x, y, glow=TEAL):
    rect(s, x + 1, y, 18, 9, INK); rect(s, x, y + 1, 20, 7, INK)
    rect(s, x + 5, y + 1, 10, 6, glow); rect(s, x + 2, y + 3, 2, 2, CREAM)
    rect(s, x + 16, y + 3, 2, 2, ROSE)


def icon(s, kind, cx, y):
    """A small catalogue picture of an item."""
    if kind not in ("plant", "flowers", "palm", "jukebox", "lamp", "shelf", "rug", "oak", "square", "bench", "marble"):
        import furniture
        from state import ITEMS
        if kind not in ITEMS:
            image = furniture.gear(kind)
        elif ITEMS[kind][6] == "tables":
            image = furniture.table(kind, 0)
        else:
            image = furniture.decor(kind, 0, LIGHTS["amber"])
        k = min(1, 62 / image.get_width(), 34 / image.get_height())
        if k < 1:
            image = pygame.transform.scale(image, (int(image.get_width() * k), int(image.get_height() * k)))
        return sprite(s, image, cx, y + 35)
    if kind in ("plant", "flowers"):
        decor(s, kind, cx, y)
    elif kind in ("palm", "jukebox", "lamp", "shelf", "rug"):
        big = pygame.Surface((90, 52), pygame.SRCALPHA)
        decor(big, kind, 45, 2)
        s.blit(pygame.transform.scale(big, (60, 35)), (cx - 30, y))
    else:
        if kind == "square":
            rect(s, cx - 18, y + 8, 36, 13, WOOD_L, INK)
        elif kind == "bench":
            rect(s, cx - 28, y + 10, 56, 11, WOOD, INK)
        elif kind == "marble":
            ellipse(s, (222, 222, 226), (cx - 21, y + 7, 42, 16), INK)
        else:
            ellipse(s, WOOD_L, (cx - 21, y + 7, 42, 16), INK)
        rect(s, cx - 2, y + 22, 5, 8, WOOD_D, INK)
