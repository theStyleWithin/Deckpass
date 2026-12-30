"""Display shelves on the walls indoors, for the pots you have kept.

The cafe has them between its windows and the kitchen on its side walls. Pots you have set out on
the patio, or put in the auction crate, are not repeated here.
"""
import pygame

from art import INK

# (wall, along it, of its 640): every plain stretch between windows, doors and the calendar
CAFE = (("right", 270), ("front", 270), ("left", 560), ("right", 560),
        ("front", 574), ("left", 56), ("right", 56), ("front", 56))
KITCHEN = (("left", 220), ("right", 220), ("left", 430), ("right", 430))
PER_SHELF, WIDE = 6, 108        # pots on one shelf unit (two boards of three)


def kept(data):
    """(for the cafe, for the kitchen): newest first, and every third one goes to the kitchen."""
    pots = [p for p in reversed(data.get("pottery", {}).get("pots", ())) if p.get("where", "shelf") == "shelf"]
    return [p for n, p in enumerate(pots) if n % 3 != 2], [p for n, p in enumerate(pots) if n % 3 == 2]


def key(pots):
    """Changes when what is on show does, so the walls are painted afresh."""
    return tuple(p["id"] for p in pots[:PER_SHELF * len(CAFE)])


def hang(walls, places, pots, boards=(78, 122)):
    """Paint the shelves, and the pots on them, onto the room's wall pictures."""
    from pottery_screen import draw_pot
    for n, (name, at) in enumerate(places):
        wall = walls[name]
        unit = pygame.Surface(wall.get_size(), pygame.SRCALPHA)
        here = pots[n * PER_SHELF:(n + 1) * PER_SHELF]
        for row, y in enumerate(boards):
            for x in (at - WIDE // 2 + 8, at + WIDE // 2 - 12):       # brackets
                pygame.draw.polygon(unit, (84, 52, 34), [(x, y + 5), (x + 4, y + 5), (x + 4, y + 17)])
            unit.fill(INK, (at - WIDE // 2 - 1, y - 1, WIDE + 2, 8))
            unit.fill((150, 98, 60), (at - WIDE // 2, y, WIDE, 6))
            unit.fill((206, 160, 108), (at - WIDE // 2, y, WIDE, 2))
            for slot, pot in enumerate(here[row * 3:row * 3 + 3]):
                draw_pot(unit, pot, at - WIDE // 3 + slot * (WIDE // 3), y, 36)
        unit.fill((225, 215, 205), special_flags=pygame.BLEND_RGB_MULT)        # in the room's light
        wall.blit(unit, (0, 0))
