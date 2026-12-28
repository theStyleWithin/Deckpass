"""The door out, stood by the doorman. There is no outside world: it goes back to the main screen.

One small picture, 40 across and 72 high, with a peek of sky through its window.
"""
import pygame

AT = (452.0, 404.0)             # in the gate line, at the doorman's side
REACH, FAR_REACH = 62, 100      # how near to open it: on your feet, or with the camera
SKY = {"night": (34, 36, 78), "sunrise": (240, 170, 140), "day": (140, 200, 246), "sunset": (226, 112, 100)}
INK = (44, 26, 24)
LETTERS = {"E": ("111", "100", "110", "100", "111"), "X": ("101", "101", "010", "101", "101"),
           "I": ("111", "010", "010", "010", "111"), "T": ("111", "010", "010", "010", "010")}
_made = {}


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
    s.fill(INK, (9, 0, 22, 9)); s.fill((60, 140, 104), (10, 1, 20, 7))
    for n, letter in enumerate("EXIT"):
        for y, row in enumerate(LETTERS[letter]):
            for x, bit in enumerate(row):
                if bit == "1":
                    s.fill((255, 250, 225), (12 + n * 4 + x, 2 + y, 1, 1))
    _made[phase] = s
    return s
