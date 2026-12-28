"""Draws the program's icon from the game's own art, as a Windows .ico and a .png."""
import os
import struct
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

sys.path.insert(0, sys.argv[1])
import art

small = pygame.Surface((32, 32), pygame.SRCALPHA)
small.fill(art.WALL)
art.handheld(small, 6, 18, art.TEAL)
small.fill(art.WHITE, (11, 7, 9, 9))
small.fill(art.INK, (20, 9, 3, 4))

images = []
for side in (16, 24, 32, 48, 64, 128, 256):
    scale = pygame.transform.scale if side % 32 == 0 else pygame.transform.smoothscale
    pygame.image.save(scale(small, (side, side)), f"{sys.argv[2]}.{side}.png")
    with open(f"{sys.argv[2]}.{side}.png", "rb") as f:
        images.append((side, f.read()))
    os.remove(f"{sys.argv[2]}.{side}.png")
head, body = struct.pack("<HHH", 0, 1, len(images)), b""
at = 6 + 16 * len(images)
for side, data in images:
    head += struct.pack("<BBBBHHII", side % 256, side % 256, 0, 0, 1, 32, len(data), at + len(body))
    body += data
with open(sys.argv[2] + ".ico", "wb") as f:
    f.write(head + body)
pygame.image.save(pygame.transform.scale(small, (256, 256)), sys.argv[2] + ".png")
