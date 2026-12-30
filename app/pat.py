"""Patting the waitress on the head: she purrs, then says how she feels about it.

Mostly she loves it. Never the same answer twice running.
"""
import array
import math
import random

LASTS = 100             # frames a pat lasts
PURR_FOR = 34           # frames of purring before she finds words
AGAIN = 30              # frames before she can be patted again
REACH = 58              # how near you have to stand

# (words, face, emote while purring)
LINES = [
    ("MMM... RIGHT BETWEEN THE EARS.", "closed", "heart"),
    ("HEHE, THAT'S MY FAVORITE SPOT!", "happy", "heart"),
    ("NYAA~ DON'T STOP...", "closed", "heart"),
    ("YOU'RE REALLY GOOD AT THAT!", "sweet", "spark"),
    ("BEST PART OF MY SHIFT.", "happy", "heart"),
    ("MY TAIL'S DOING THE THING!", "happy", "spark"),
    ("PURRRFECT. JUST PURRRFECT.", "closed", "note"),
    ("OKAY, ONE MORE. OR TEN.", "sweet", "heart"),
    ("I FORGOT WHAT I WAS DOING~", "closed", "note"),
    ("AW... NOW I'M ALL WARM AND FUZZY.", "happy", "heart"),
    ("FREE REFILLS FOR HEAD PATS!", "happy", "spark"),
    ("EEP! ...OH. THAT'S NICE.", "wow", "bang"),
    ("I'M WORKING! ...FIVE MORE SECONDS.", "closed", "sweat"),
    ("MIND THE BOW! ...OKAY, CARRY ON.", "sweet", "sweat"),
]


def pick(last=None, rng=random):
    return rng.choice([line for line in LINES if line != last])


def nuzzle(image, t):
    """Her sprite with the head pressing up and down under your hand, t frames into the pat."""
    import pygame
    press = .09 * max(0.0, math.sin(t * .28)) * max(0.0, 1 - t / LASTS)
    wide, high = image.get_size()
    neck = high // 2
    head_w, head_h = round(wide * (1 + press * .6)), round(neck * (1 - press))
    out = pygame.Surface((round(wide * 1.2), high), pygame.SRCALPHA)
    out.blit(image, ((out.get_width() - wide) // 2, neck), (0, neck, wide, high - neck))
    head = pygame.transform.scale(image.subsurface((0, 0, wide, neck)), (head_w, head_h))
    out.blit(head, ((out.get_width() - head_w) // 2, neck - head_h))
    return out


def purr(rate=44100, channels=2):
    """A second of purring, made in code: a low hum fluttering about 26 times a second."""
    rng, out, low, long = random.Random(9), array.array("h"), 0.0, int(rate * 1.1)
    for n in range(long):
        t = n / rate
        low += (rng.uniform(-1, 1) - low) * .06
        flutter = max(0.0, math.sin(math.tau * 26 * t)) ** 2
        breath = .65 + .35 * math.sin(math.tau * 1.7 * t - 1.2)
        fade = min(1.0, t / .08, (long - n) / (rate * .25))
        wave = (math.sin(math.tau * 92 * t) * .5 + math.sin(math.tau * 184 * t) * .25 + low * 2.2) * flutter
        out.extend([int(max(-1.0, min(1.0, wave * breath * fade)) * 8000)] * channels)
    return out


def hand(s, x, y, k, skin, t, edge):
    """Your hand, stroking the top of her head at (x, y); k is screen pixels to one step of the room."""
    import pygame
    x, y = x + math.sin(t * .14) * 9 * k, y - max(0.0, math.cos(t * .28)) * 4 * k
    box = pygame.Rect(0, 0, max(8, int(17 * k)), max(5, int(9 * k)))
    box.midbottom = int(x), int(y)
    pygame.draw.ellipse(s, edge, box.inflate(4, 4))
    pygame.draw.ellipse(s, skin, box)
    shade = [c * 7 // 10 for c in skin[:3]]
    for n in (1, 2, 3):
        fx = box.x + box.w * n // 4
        pygame.draw.line(s, shade, (fx, box.centery), (fx, box.bottom - 2), max(1, int(k)))


def face(line, t):
    """The face she makes t frames into being patted."""
    if line[1] == "wow" and t < 12:
        return "wow"
    return "closed" if t < PURR_FOR else line[1]


def bow(image, k):
    """The same picture bent forward from the waist, k from 0 (upright) to 1 (deepest)."""
    import pygame
    wide, high = image.get_size()
    waist = int(high * .68)
    top = int(waist * (1 - .3 * k))
    out = pygame.Surface((wide, high), pygame.SRCALPHA)
    out.blit(pygame.transform.scale(image.subsurface((0, 0, wide, waist)), (wide, top)), (0, waist - top))
    out.blit(image.subsurface((0, waist, wide, high - waist)), (0, waist))
    return out
