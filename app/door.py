"""The front door, set into the front wall by the doorman. In your own cafe it opens onto the patio.

One small picture, 40 across and 72 high, with a peek of sky through its window.
"""
import pygame

AT = (266.0, 454.0)             # in the front wall (roam.FLOOR_DEEP), between its two windows, by the doorman
TALL = 112                      # its height on the wall, sign and all
REACH, FAR_REACH = 62, 100      # how near to open it: on your feet, or with the camera
SKY = {"night": (34, 36, 78), "sunrise": (240, 170, 140), "day": (140, 200, 246), "sunset": (226, 112, 100)}
INK = (44, 26, 24)
LETTERS = {"E": ("111", "100", "110", "100", "111"), "X": ("101", "101", "010", "101", "101"),
           "I": ("111", "010", "010", "010", "111"), "T": ("111", "010", "010", "010", "010"), "P": ("111", "101", "111", "100", "100"),
           "O": ("111", "101", "101", "101", "111"), "R": ("110", "101", "110", "101", "101"),
           "C": ("111", "100", "100", "100", "111"), "A": ("010", "101", "111", "101", "101"), "F": ("111", "100", "110", "100", "100"), "H": ("101", "101", "111", "101", "101")}
_made = {}


def picture(phase, label="EXIT"):
    if (phase, label) in _made:
        return _made[phase, label]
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
    wide = len(label) * 4 + 6
    s.fill(INK, (20 - wide // 2, 0, wide, 9)); s.fill((60, 140, 104), (21 - wide // 2, 1, wide - 2, 7))
    for n, letter in enumerate(label):
        for y, row in enumerate(LETTERS[letter]):
            for x, bit in enumerate(row):
                if bit == "1":
                    s.fill((255, 250, 225), (23 - wide // 2 + n * 4 + x, 2 + y, 1, 1))
    _made[phase, label] = s
    return s
