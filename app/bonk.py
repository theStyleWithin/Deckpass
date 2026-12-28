"""Bouncing on people's heads: how the head squashes, and what they have to say about it.

Cartoon stuff only: nobody is hurt, they are just put out. Whether you can at all follows the same
switch as punching, so a child's account needs a parent's say-so.
"""
import math
import random

import pygame

LASTS = 75              # frames a reaction lasts
AGAIN = 8               # frames before the same head can be bounced on again
REACH = 24              # how near the middle of a head your feet must come

# (emote, words, face), mostly annoyed
LINES = {
    "barista": [(None, "MY HAIR. SERIOUSLY?", "fierce"), (None, "THAT'S A HEAD, NOT A STEP.", "fierce"),
                (None, "WOW. JUST WOW.", "closed"), (None, "I'M NOT PAID ENOUGH.", "closed")],
    "doorman": [(None, "OI! OFF THE HAT!", "fierce"), (None, "DO THAT AGAIN. I DARE YOU.", "fierce"),
                (None, "YOU SHALL NOT BOUNCE!", "fierce"), ("bang", None, "fierce")],
    "waitress": [(None, "EEP! MY EARS!", "wow"), (None, "HEY! I'M CARRYING HOPES!", "wow"),
                 (None, "HEE HEE... OKAY, STOP.", "sweet"), ("sweat", None, "closed")],
    "chef": [(None, "NOT THE HAT! IT'S STARCHED!", "fierce"), (None, "THERE ARE EGGS IN HERE!", "wow"),
             (None, "OUT OF MY KITCHEN... BOSS.", "closed"), (None, "MY SOUFFLE!", "wow")],
    "guest": [(None, "DO YOU MIND?!", "fierce"), (None, "MY HEAD IS NOT A TRAMPOLINE!", "fierce"),
              (None, "OW... RUDE.", "closed"), (None, "I JUST DID MY HAIR!", "fierce"),
              (None, "HEY! WATCH THE NOGGIN!", "wow"), (None, "AM I A BEANBAG TO YOU?", "closed"),
              (None, "...DID THAT JUST HAPPEN?", "wow"), ("ask", None, "wow"), (None, "AGAIN! DO IT AGAIN!", "happy")],
}
FED_UP = [(None, "THAT'S IT. I'M TELLING.", "fierce"), (None, "ARE YOU QUITE DONE?!", "fierce"),
          (None, "I HAVE HAD IT!", "fierce")]


def reaction(key, times, rng=random):
    """What this one says the times-th time in a row."""
    if times >= 3:
        return rng.choice(FED_UP)
    kind = key if key in LINES else "chef" if key == "staffchef" else "barista" if key.startswith("staff") else "guest"
    return rng.choice(LINES[kind])


def squish(image, t):
    """The sprite with its head flattened, t frames after the landing, springing back with a wobble."""
    flat = .55 * math.exp(-t / 9) * math.cos(t * .85)     # positive: squashed; negative: stretched
    wide, high = image.get_size()
    neck = high // 2
    head_w, head_h = round(wide * (1 + flat * .7)), max(2, round(neck * (1 - flat)))
    out = pygame.Surface((round(wide * 1.5), high + neck), pygame.SRCALPHA)
    out.blit(image, ((out.get_width() - wide) // 2, out.get_height() - (high - neck)), (0, neck, wide, high - neck))
    head = pygame.transform.scale(image.subsurface((0, 0, wide, neck)), (head_w, head_h))
    out.blit(head, ((out.get_width() - head_w) // 2, out.get_height() - (high - neck) - head_h))
    return out
