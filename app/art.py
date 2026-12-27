"""Pixel art and the tiny font, drawn in code on a 640x400 canvas."""
import random
import pygame

W, H = 640, 400
INK = (38, 24, 30); CREAM = (244, 226, 190); WOOD = (132, 82, 52); WOOD_D = (98, 58, 42)
WOOD_L = (170, 112, 68); WALL = (112, 70, 70); WALL_D = (92, 56, 62); GOLD = (240, 184, 80)
TEAL = (82, 140, 134); ROSE = (198, 100, 100); GREEN = (98, 134, 82); WHITE = (255, 248, 230)
SKY = (36, 48, 84); DARK = (30, 20, 28); BTN = (70, 48, 58); GUIDE = (150, 230, 170)

_F = ("A010101111101101 B110101110101110 C011100100100011 D110101101101110 E111100110100111 "
      "F111100110100100 G011100101101011 H101101111101101 I111010010010111 J001001001101010 "
      "K101101110101101 L100100100100111 M101111111101101 N110101101101101 O010101101101010 "
      "P110101110100100 Q010101101111011 R110101110101101 S011100010001110 T111010010010010 "
      "U101101101101111 V101101101101010 W101101111111101 X101101010101101 Y101101010010010 "
      "Z111001010100111 0111101101101111 1010110010010111 2110001010100111 3110001010001110 "
      "4101101111001001 5111100110001110 6011100111101111 7111001010010010 8111101111101111 "
      "9111101111001110")
FONT = {w[0]: w[1:] for w in _F.split()}
FONT.update({" ": "0" * 15, ".": "000000000000010", ",": "000000000010100",
             "!": "010010010000010", "?": "110001010000010", "'": "010010000000000",
             ":": "000010000010000", "-": "000000111000000", "+": "000010111010000",
             "/": "001001010100100", "_": "000000000000111"})


FONT.update({"a": "000011101101011", "b": "100110101101110", "c": "000011100100011", "d": "001011101101011", "e": "000010111100011", "f": "001010111010010", "g": "011101011001110", "h": "100110101101101", "i": "010000010010010", "j": "001000001101010", "k": "100101110110101", "l": "110010010010111", "m": "000101111111101", "n": "000110101101101", "o": "000010101101010", "p": "000110101110100", "q": "000011101011001", "r": "000101110100100", "s": "000011110011110", "t": "010111010010011", "u": "000101101101011", "v": "000101101101010", "w": "000101111111010", "x": "000101010010101", "y": "101101011001110", "z": "000111010100111",
             "*": "000101010101000", "(": "001010010010001", ")": "100010010010100",
             "&": "010101010101011", "[": "011010010010011", "]": "110010010010110"})


def rect(s, x, y, w, h, color, outline=None):
    s.fill(color, (x, y, w, h))
    if outline:
        pygame.draw.rect(s, outline, (x, y, w, h), 1)


def width(text, k=2):
    return len(text) * 4 * k - k


def text(s, x, y, string, color=INK, k=2):
    for ch in string:
        for i, bit in enumerate(FONT.get(ch, FONT["?"])):
            if bit == "1":
                s.fill(color, (x + i % 3 * k, y + i // 3 * k, k, k))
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
        p = pygame.transform.smoothscale(pygame.transform.smoothscale(p, (3, 3)), (18, 18))
    return p


def room(s, tick):
    """Floor, back wall, windows with rain, sign, counter and aisle."""
    s.fill(DARK)
    for j, y in enumerate(range(0, H, 16)):
        for i, x in enumerate(range(80, 560, 16)):
            s.fill((138, 88, 58) if (i + j) % 2 else (128, 80, 53), (x, y, 16, 16))
    rect(s, 80, 0, 480, 70, WALL)
    for x in range(96, 560, 32):
        s.fill(WALL_D, (x, 0, 1, 66))
    rect(s, 80, 66, 480, 5, WOOD_D)
    rng = random.Random(3)
    for x in (104, 454):
        rect(s, x, 10, 82, 46, INK); rect(s, x + 2, 12, 78, 42, SKY)
        for _ in range(40):
            a = rng.randint(x + 4, x + 77)
            b = 12 + (rng.randint(0, 36) + tick // 2) % 36
            pygame.draw.line(s, (130, 160, 205), (a, b), (a - 1, b + 4))
        rect(s, x + 40, 12, 2, 42, INK); rect(s, x - 2, 56, 86, 3, WOOD_L)
    rect(s, 240, 4, 160, 21, INK); center(s, 320, 9, "CAFE DECKADIA", GOLD)
    for x in (262, 362):
        rect(s, x, 37, 16, 15, (170, 170, 176), INK)
    rect(s, 294, 39, 52, 13, (176, 208, 212), INK)
    for x in (300, 316, 332):
        ellipse(s, (196, 132, 66), (x, 43, 10, 8), INK)
    rect(s, 206, 52, 228, 6, WOOD_L, INK); rect(s, 210, 58, 220, 22, WOOD_D, INK)
    for x in range(218, 420, 26):
        rect(s, x, 62, 18, 14, WOOD, INK)
    for x in (99, 196, 444, 541):
        rect(s, x, 0, 1, 8, INK)
        pygame.draw.polygon(s, GOLD, [(x - 3, 8), (x + 3, 8), (x + 7, 14), (x - 7, 14)])
    rect(s, 292, 86, 56, H - 86, (120, 66, 78), INK)
    pygame.draw.rect(s, GOLD, (296, 90, 48, H - 92), 1)
    rect(s, 78, 0, 2, H, WOOD_L); rect(s, 560, 0, 2, H, WOOD_L)


def chair(s, x, y):
    rect(s, x, y, 16, 18, WOOD_D, INK); rect(s, x + 2, y + 2, 12, 8, ROSE, INK)
    rect(s, x + 1, y + 18, 2, 5, INK); rect(s, x + 13, y + 18, 2, 5, INK)


def table(s, kind, cx, y):
    for side in (-1, 1):
        chair(s, cx + side * 38 - 8, y + 6)
    if kind == "square":
        rect(s, cx - 25, y + 13, 50, 14, WOOD_L, INK)
    elif kind == "bench":
        rect(s, cx - 29, y + 15, 58, 12, WOOD, INK)
    elif kind == "marble":
        ellipse(s, (222, 222, 226), (cx - 27, y + 12, 54, 17), INK)
        pygame.draw.line(s, (160, 160, 170), (cx - 12, y + 17), (cx + 8, y + 24))
    else:
        ellipse(s, WOOD_L, (cx - 27, y + 12, 54, 17), INK)
    rect(s, cx - 2, y + 28, 5, 12, WOOD_D, INK); rect(s, cx - 9, y + 39, 19, 3, INK)
    rect(s, cx - 3, y + 8, 6, 6, WHITE, INK)


def plant(s, x, y):
    rect(s, x - 6, y + 18, 14, 12, ROSE, INK)
    for px, py in ((2, 6), (9, 3), (0, 12), (11, 11), (6, 0), (6, 10)):
        ellipse(s, GREEN, (x - 9 + px, y + py, 9, 10), INK)


def handheld(s, x, y, glow=TEAL):
    rect(s, x + 1, y, 18, 9, INK); rect(s, x, y + 1, 20, 7, INK)
    rect(s, x + 5, y + 1, 10, 6, glow); rect(s, x + 2, y + 3, 2, 2, CREAM)
    rect(s, x + 16, y + 3, 2, 2, ROSE)


def icon(s, kind, cx, y):
    """A small catalogue picture of an item."""
    if kind == "plant":
        rect(s, cx - 6, y + 18, 13, 11, ROSE, INK)
        for px, py in ((-8, 8), (0, 8), (-4, 2), (-4, 10)):
            ellipse(s, GREEN, (cx + px, y + py, 9, 10), INK)
        return
    if kind == "square":
        rect(s, cx - 18, y + 8, 36, 13, WOOD_L, INK)
    elif kind == "bench":
        rect(s, cx - 28, y + 10, 56, 11, WOOD, INK)
    elif kind == "marble":
        ellipse(s, (222, 222, 226), (cx - 21, y + 7, 42, 16), INK)
    else:
        ellipse(s, WOOD_L, (cx - 21, y + 7, 42, 16), INK)
    rect(s, cx - 2, y + 22, 5, 8, WOOD_D, INK)
