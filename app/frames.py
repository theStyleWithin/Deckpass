"""Borders for profile pictures. Drawn just outside the picture, thicker on bigger ones."""
import pygame

PLAIN = {1: ((120, 76, 44), (170, 116, 70)), 2: ((140, 146, 164), (226, 230, 240)), 3: ((176, 124, 40), (255, 214, 104)),
         4: ((176, 60, 92), (244, 130, 158)), 5: ((40, 112, 108), (92, 190, 176))}
RAINBOW = ((236, 80, 80), (240, 150, 60), (240, 214, 80), (100, 190, 100), (80, 150, 220), (150, 100, 200))


def draw(s, box, frame):
    """box: where the picture is. frame: its number in looks, 0 for none."""
    if not frame:
        return
    box = pygame.Rect(box)
    t = max(2, box.width // 14)
    outer = box.inflate(t * 2, t * 2)

    def ring(colour, grow, width):
        pygame.draw.rect(s, colour, box.inflate(grow * 2, grow * 2), width)

    def spots(step):
        for x in range(outer.left, outer.right - step // 2, step):
            yield x, outer.top, len(range(outer.left, x, step))
            yield x + step // 2, outer.bottom - t, len(range(outer.left, x, step)) + 1
        for y in range(outer.top + step, outer.bottom - step, step):
            yield outer.left, y, len(range(outer.top, y, step))
            yield outer.right - t, y, len(range(outer.top, y, step)) + 1

    if frame in PLAIN:
        dark, light = PLAIN[frame]
        ring(dark, t, t); ring(light, max(1, t // 2), 1); ring((30, 16, 20), t + 1, 1)
    elif frame == 6:            # neon
        ring((60, 20, 80), t, t); ring((255, 90, 220), t, 1); ring((110, 240, 255), 1, 1)
    elif frame in (7, 8, 9, 14, 15):    # things strung around the edge
        base = {7: (250, 214, 224), 8: (40, 40, 90), 9: (60, 100, 60), 14: (90, 30, 24), 15: (90, 70, 100)}[frame]
        ring(base, t, t)
        size = max(3, t + 1)
        for x, y, n in spots(size + 1):
            cx, cy, r = x + t // 2, y + t // 2, size // 2
            if frame == 7:
                pygame.draw.polygon(s, (230, 70, 110), [(cx - r, cy - 1), (cx - 1, cy - r), (cx, cy - 1),
                                                        (cx + 1, cy - r), (cx + r, cy - 1), (cx, cy + r)])
            elif frame == 8:
                pygame.draw.line(s, (255, 220, 100), (cx - r, cy), (cx + r, cy))
                pygame.draw.line(s, (255, 220, 100), (cx, cy - r), (cx, cy + r))
            elif frame == 9:
                pygame.draw.ellipse(s, (130, 200, 100) if n % 2 else (170, 224, 120), (cx - r, cy - r // 2 - 1, size, r + 2))
            elif frame == 14:
                pygame.draw.polygon(s, (255, 130, 40) if n % 2 else (255, 208, 70),
                                    [(cx - r, cy + r), (cx, cy - r - 1), (cx + r, cy + r)])
            else:
                pygame.draw.circle(s, (250, 244, 236), (cx, cy), max(1, r))
    elif frame in (10, 11):     # blocks of colour
        step = max(3, t)
        for n, x in enumerate(range(outer.left, outer.right, step)):
            a, b = ((30, 20, 30), (240, 232, 220)) if frame == 10 else (RAINBOW[n % 6], RAINBOW[(n + 3) % 6])
            s.fill(a if n % 2 or frame == 11 else b, (x, outer.top, min(step, outer.right - x), t))
            s.fill(b if n % 2 or frame == 11 else a, (x, box.bottom, min(step, outer.right - x), t))
        for n, y in enumerate(range(box.top, box.bottom, step)):
            a, b = ((30, 20, 30), (240, 232, 220)) if frame == 10 else (RAINBOW[n % 6], RAINBOW[(n + 3) % 6])
            s.fill(a if n % 2 == 0 or frame == 11 else b, (outer.left, y, t, min(step, box.bottom - y)))
            s.fill(b if n % 2 == 0 or frame == 11 else a, (box.right, y, t, min(step, box.bottom - y)))
    elif frame == 12:           # film
        ring((24, 20, 26), t, t)
        for y in range(outer.top + 2, outer.bottom - 2, max(4, t + 2)):
            for x in (outer.left + 1, outer.right - t + 1):
                s.fill((236, 228, 210), (x, y, max(1, t - 2), 2))
    elif frame == 13:           # clouds
        ring((130, 196, 236), t, t)
        for x, y, n in spots(t * 2 + 1):
            pygame.draw.circle(s, (255, 255, 255), (x + t // 2, y + t // 2), max(2, t // 2 + n % 2))
