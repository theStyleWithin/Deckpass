"""The glass case of baked goods in the right-hand end of the counter.

One small picture, used by the walk-about view, the classic cafe and the painted HD counter.
It is 64 across and 40 high: the counter's top ledge, two lit shelves and the plinth.
It can be drawn part full, for the chef to stack up.
"""
import pygame

WIDE, HIGH = 64, 40
INK = (58, 34, 30)
_made = {}
FULL = 6


def _oval(s, colour, box):
    pygame.draw.ellipse(s, INK, pygame.Rect(box).inflate(2, 2))
    pygame.draw.ellipse(s, colour, box)


def _block(s, colour, box):
    s.fill(INK, pygame.Rect(box).inflate(2, 2))
    s.fill(colour, box)


def picture(stock=FULL):
    """stock: how many of the six lots of baking are on the shelves."""
    stock = max(0, min(FULL, stock))
    if stock in _made:
        return _made[stock]
    s = pygame.Surface((WIDE, HIGH))
    s.fill((222, 170, 104), (0, 0, WIDE, 3))            # the ledge carries on over the case
    s.fill((176, 122, 72), (0, 3, WIDE, 5))
    s.fill((208, 156, 72), (0, 8, WIDE, 27))            # brass frame
    for y in range(10, 33):                             # warm light from the top
        k = (y - 10) / 23
        s.fill((int(188 - 100 * k), int(128 - 76 * k), int(92 - 50 * k)), (2, y, WIDE - 4, 1))
    s.fill((255, 236, 180), (2, 10, WIDE - 4, 1))

    if stock > 1:                                       # a frosted cake
        _block(s, (214, 150, 96), (5, 16, 12, 4)); _block(s, (250, 226, 230), (5, 14, 12, 2))
        s.fill((220, 60, 76), (10, 12, 2, 2))
    if stock > 2:                                       # cupcakes
        for x, top in ((21, (240, 128, 148)), (29, (168, 220, 196)), (37, (255, 236, 200))):
            _block(s, (196, 116, 60), (x + 1, 17, 4, 3)); _oval(s, top, (x, 13, 6, 5))
            s.fill((220, 60, 76), (x + 2, 12, 2, 1))
    if stock > 4:                                       # donuts
        for x, icing in ((46, (236, 120, 168)), (54, (112, 66, 48))):
            _oval(s, (224, 164, 92), (x, 15, 7, 5)); s.fill(icing, (x + 1, 15, 5, 2))
            s.fill((150, 96, 60), (x + 3, 17, 1, 1))
    if stock > 0:                                       # a loaf
        _oval(s, (208, 138, 68), (5, 25, 14, 8))
        for x in (8, 11, 14):
            s.fill((244, 200, 130), (x, 26, 1, 3))
    if stock > 3:                                       # brownies
        for x, y in ((23, 28), (30, 28), (26, 25)):
            _block(s, (110, 62, 40), (x, y, 5, 3)); s.fill((150, 92, 58), (x, y, 5, 1))
    if stock > 5:                                       # cookies and a pie
        for x in (39, 43):
            _oval(s, (226, 168, 92), (x, 27 if x == 39 else 26, 6, 5))
            s.fill((86, 48, 34), (x + 2, 28, 1, 1)); s.fill((86, 48, 34), (x + 4, 30, 1, 1))
        _block(s, (168, 108, 60), (51, 29, 10, 3)); _oval(s, (232, 176, 98), (51, 26, 10, 5))
        for x in (54, 57):
            s.fill((184, 52, 66), (x, 28, 1, 1))

    for y in (20, 32):                                  # the shelves
        s.fill((244, 224, 196), (2, y, WIDE - 4, 1)); s.fill((120, 80, 56), (2, y + 1, WIDE - 4, 1))
    glass = pygame.Surface((WIDE, HIGH), pygame.SRCALPHA)
    for x, wide in ((12, 5), (19, 2), (44, 3)):
        pygame.draw.line(glass, (235, 250, 255, 46), (x + 12, 10), (x, 32), wide)
    s.blit(glass, (0, 0))
    s.fill((150, 108, 50), (31, 10, 2, 23))             # where the two panes meet
    s.fill((50, 30, 24), (0, 35, WIDE, 5))
    _made[stock] = s
    return s
