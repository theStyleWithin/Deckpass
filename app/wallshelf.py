"""Display shelves on the walls indoors, for the pots you have kept.

They are real boards on brackets, standing out from the wall, and empty until there is a pot to stand
on them. The cafe has them on its side and front walls, the kitchen on its sides. Pots you have set
out on the patio, or put in the auction crate, are not repeated here.
"""
import pygame

import roam
import solid

# (wall, along it, of its 640): in the cafe one shelf a wall, in the space between its two windows. The calendar
# has that space on the cafe's left wall, so its shelf is past the second window.
CAFE = (("right", 265), ("front", 265), ("left", 540))
# the kitchen has no windows, so two side by side on each wall
KITCHEN = (("left", 220), ("left", 420), ("right", 220), ("right", 420), ("front", 220), ("front", 420))
CAFE_BOARD, KITCHEN_BOARD = 90, 76      # how high each stands
PER_SHELF = 4                   # pots on one board
HALF, OUT = 62, 13              # half a board's length, and how far it stands out from the wall
POT, DRAWN = 30, 72             # a pot's room on the shelf, and the size its picture is made at


def kept(data):
    """(for the cafe, for the kitchen): newest first, and every third one goes to the kitchen."""
    pots = [p for p in reversed(data.get("pottery", {}).get("pots", ())) if p.get("where", "shelf") == "shelf"]
    return [p for n, p in enumerate(pots) if n % 3 != 2], [p for n, p in enumerate(pots) if n % 3 == 2]


def stands(name, along, end):
    """(x, z, which way it faces) of a shelf that far along a wall of a room ending at `end`."""
    at = roam.X0 + along / 640 * (roam.X1 - roam.X0)
    if name == "front":
        return at, float(end), (0, -1)
    z = min(end - HALF - 8, roam.Z0 + along / 640 * (roam.X1 - roam.X0))       # never past the end of the wall
    return (float(roam.X0), z, (1, 0)) if name == "left" else (float(roam.X1), z, (-1, 0))


class Shelf(solid.Piece):
    def __init__(self, screen, x, z, face, pots, up):
        super().__init__(screen, x, z, face)
        self.pots, self.up = pots, up

    def picture(self, pot):
        """The very drawing the pottery makes, to be stood on a board."""
        from pottery_screen import draw_pot
        side = int(DRAWN * 1.3) + 8
        image = pygame.Surface((side, side), pygame.SRCALPHA)
        draw_pot(image, pot, side // 2, side - 4, DRAWN)
        return image

    def __call__(self, s):
        screen = self.screen
        cx, cz = screen.view[:2]
        if (cx - self.x) * self.face[0] + (cz - self.z) * self.face[1] <= 0:     # behind its own wall
            return
        up = self.up
        for u in (-HALF + 10, HALF - 14):                                   # brackets
            self.box(u, u + 4, 0, OUT - 4, up - 14, up - 4, (96, 60, 38))
        self.box(-HALF, HALF, 0, OUT, up - 4, up, (168, 112, 70))
        middle = (PER_SHELF - 1) / 2
        for slot, pot in sorted(enumerate(self.pots), key=lambda p: -abs(p[0] - middle)):
            at = screen.project(*self.at((slot - middle) * HALF * .48, OUT * .55), up)
            if not at or at[2] < 24:
                continue
            k = POT * roam.LENS / at[2] / DRAWN
            image = self.picture(pot)
            wide = int(image.get_width() * k)
            if 2 <= wide <= 500:
                big = pygame.transform.scale(image, (wide, wide))
                s.blit(big, (int(at[0] - wide / 2), int(at[1] - wide + 4 * k)))


def draw(screen, s, places, pots, up):
    """Every shelf of the room, the further ones first."""
    cx, cz = screen.view[:2]
    units = []
    for n, (name, along) in enumerate(places):
        x, z, face = stands(name, along, screen.end)
        units.append(Shelf(screen, x, z, face, pots[n * PER_SHELF:(n + 1) * PER_SHELF], up))
    for unit in sorted(units, key=lambda u: -((u.x - cx) ** 2 + (u.z - cz) ** 2)):
        unit(s)
