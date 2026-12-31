"""The front door, set into the front wall by the doorman. In your own cafe it opens onto the patio.

One small picture, 40 across and 72 high, with a peek of sky through its window; its sign is painted apart.
"""
import pygame

AT = (266.0, 454.0)             # in the front wall (roam.FLOOR_DEEP), between its two windows, by the doorman
TALL = 112                      # its height on the wall, sign's room and all
REACH, FAR_REACH = 62, 100      # how near to open it: on your feet, or with the camera
SKY = {"night": (34, 36, 78), "sunrise": (240, 170, 140), "day": (140, 200, 246), "sunset": (226, 112, 100)}
INK = (44, 26, 24)
LETTERS = {"P": ("1110", "1001", "1110", "1000", "1000"), "A": ("0110", "1001", "1111", "1001", "1001"),
           "T": ("11111", "00100", "00100", "00100", "00100"), "I": ("1", "1", "1", "1", "1"),
           "O": ("0110", "1001", "1001", "1001", "0110"), "E": ("111", "100", "110", "100", "111"),
           "X": ("1001", "1001", "0110", "1001", "1001")}
_made = {}


def sign(label):
    """The plate over the door. Painted at the wall's own size, never stretched with the door, in plain
    letters with no serifs or shadow: from across the room those turned PATIO into PATII."""
    wide = sum(len(LETTERS[c][0]) * 2 for c in label) + 4 * (len(label) - 1)
    plate = pygame.Surface((wide + 8, 16))
    plate.fill(INK)
    plate.fill((60, 140, 104), plate.get_rect().inflate(-2, -2))
    x = 4
    for letter in label:
        for y, row in enumerate(LETTERS[letter]):
            for n, bit in enumerate(row):
                if bit == "1":
                    plate.fill((255, 250, 225), (x + n * 2, 3 + y * 2, 2, 2))
        x += len(LETTERS[letter][0]) * 2 + 4
    return plate


def picture(phase):
    if phase in _made:
        return _made[phase]
    s = pygame.Surface((40, 72), pygame.SRCALPHA)
    s.fill(INK, (0, 8, 40, 64))                                     # the frame
    s.fill((150, 102, 62), (2, 10, 36, 62))
    s.fill(INK, (5, 13, 30, 59))
    s.fill((112, 68, 44), (6, 14, 28, 58))                          # the door itself
    s.fill(INK, (10, 18, 20, 18))
    s.fill(SKY.get(phase, SKY["day"]), (11, 19, 18, 16))
    if phase == "night":
        for x, y in ((14, 22), (24, 25), (18, 30)):
            s.fill((250, 244, 200), (x, y, 1, 1))
    s.fill(INK, (19, 19, 2, 16)); s.fill(INK, (11, 26, 18, 1))      # glazing bars
    for y in (41, 56):
        s.fill((88, 52, 34), (10, y, 20, 12)); s.fill((140, 90, 56), (10, y, 20, 1))
    s.fill((244, 206, 110), (28, 43, 3, 3))                         # brass knob
    _made[phase] = s
    return s
