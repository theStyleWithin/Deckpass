"""The patio, out of the front door: an outdoor lounge over a painted valley.

The deck is a U round the cafe: wide across the front and down both sides, never behind the
kitchen. Sit down anywhere and ring the little bell on the table: the cat girl comes out to ask what you
would like, and brings it. Past the rails there is nowhere
to walk; the view is for looking at. The signpost is the way home to the main screen.
"""
import math
import time

import pygame

import art
import awards
import chesstable
import clock
import floor
import hd
import hop
import journal_screen
import porch_cat
import pottery
import porch_sky
import looks
import smash
import roam
import solid
import land
import state
import townsfolk
import vista
from art import CREAM, GOLD, INK, ROSE, TEAL, WHITE, WOOD, center, rect
from ui import View

W, H = roam.W, roam.H
RAIL, END = state.RAIL, state.END           # the patio's far edge, and where the side walks stop
LEFT, RIGHT = state.LEFT, state.RIGHT       # its two sides
TABLES = tuple((float(p["x"]), float(p["y"])) for p in state.porch_default()["pieces"]
               if p["kind"] == "oak")        # where they start
CHAIR = 41
FACADE = state.FRONT                              # the cafe's front, at your back as you look out
CAFE_DOOR = (320.0, 420.0)
RESTING = (800.0, 606.0)        # a lone wolf: off duty he is by the furthest table down the right arm of the U
# off duty he wants to be left alone: what he says, shorter each time you come back or hang about
GRUMBLES = ("CAN'T YOU SEE I AM ON MY BREAK?", "I CAME OUT HERE TO BE ALONE.", "NOT. MY. SHIFT.",
            "DON'T YOU HAVE A CAFE TO RUN?", "THEY DON'T PAY ME ENOUGH FOR THIS.", "...SERIOUSLY? STILL HERE?")
NEAR_HIM, NAG = 130, 150        # how close sets him off, and frames before he says the next thing
STEPS = (552.0, 300.0)
CAT = (332.0, RAIL + 3)                     # on the front rail, straight out from the door
PURRS = 150                                 # frames it stays awake after a pet
NIP = 330                                   # and frames it is silly on catnip
NIP_SAYS = ("MRRRP!", "WHEEEE...", "PRRRT!", "SO GOOD...")
START = (320.0, 372.0)
CHESS = 1                                   # the second table has the board
JOURNAL = 0                                 # and the first your journal, by the right hand chair
PANES = ((52, 44, 190, 118), (398, 44, 190, 118))       # the two windows, on the front's 640x200
WALLS = ("front", "left", "right")
SIDE_WIDE, SIDE_PANE = 288, (64, 48, 160, 100)          # a side wall's picture, and its window
PEER_FROM = (200.0, 440.0)                  # where each window looks in from, across the cafe
COMING, NOTICING = 120, 45                  # frames: her shortest walk out, and hearing you first
LOOK_IN = 600                  # frames seated before she comes out unasked
MAKING = 60                                 # and inside, getting it ready
REACH, FAR_REACH = 66, 130
STEEP = {"third": 165.0, "first": 235.0, "free": 222.0}       # a level look, out over the valley
SEATED = {"third": 150.0, "first": 225.0, "free": 225.0}
# what each look paints
DECKS = {"honey": ((190, 134, 84), (176, 122, 76), (198, 144, 92)), "walnut": ((128, 86, 62), (116, 76, 54), (138, 94, 68)),
         "cherry": ((172, 90, 74), (158, 80, 66), (184, 100, 82)), "ebony": ((84, 66, 68), (74, 58, 60), (94, 74, 74)),
         "birch": ((216, 184, 138), (204, 172, 128), (226, 196, 150)), "slate": ((124, 132, 148), (112, 120, 136), (136, 144, 158))}
BOARDS = {"wood": (150, 96, 66), "navy": (70, 84, 128), "sage": (112, 140, 108), "cream": (206, 184, 146),
          "blush": (190, 122, 126), "forest": (66, 104, 80)}
AWNINGS = {"red": (168, 72, 74), "teal": (56, 132, 128), "plum": (124, 78, 140), "navy": (66, 82, 140),
           "gold": (206, 152, 62), "sage": (116, 148, 104)}
RAILS = {"oak": ((214, 170, 112), (188, 138, 86), (232, 190, 128)), "white": ((226, 222, 214), (204, 200, 196), (248, 244, 236)),
         "walnut": ((140, 96, 68), (116, 78, 56), (160, 112, 80)), "coal": ((86, 82, 96), (68, 64, 78), (110, 104, 120))}
MATS = {"teal": (84, 126, 128), "rose": (176, 72, 78), "plum": (112, 76, 132), "navy": (70, 88, 140), "none": None}
BULBS = {"party": ((255, 214, 120), (255, 160, 170), (170, 230, 220)), "amber": ((255, 196, 100),) * 3,
         "blue": ((140, 190, 255),) * 3, "pink": ((255, 150, 200),) * 3, "violet": ((200, 160, 255),) * 3,
         "aqua": ((140, 240, 224),) * 3}
_made = {}


def _art(key, wide, high, draw):
    if key not in _made:
        s = pygame.Surface((wide, high), pygame.SRCALPHA)
        draw(s)
        _made[key] = s
    return _made[key]


WHEEL, SHELF = (-32, 92), (-108, 96)       # the pottery corner, the wheel right by the rail; state.porch_clamp keeps it clear


COFFEE = (10, 118)                          # a little table for your cup, beside the wheel


def coffee_table(tick):
    """A small round table with a full cup, the steam curling off it."""
    frame = tick // 6 % 8

    def draw(s):
        s.fill(INK, (17, 36, 6, 24)); s.fill((120, 82, 56), (18, 36, 4, 23))
        s.fill(INK, (11, 58, 18, 4))
        pygame.draw.ellipse(s, INK, (2, 28, 36, 13)); pygame.draw.ellipse(s, (176, 124, 80), (3, 29, 34, 10))
        pygame.draw.ellipse(s, (240, 232, 220), (11, 30, 18, 6))                    # saucer
        s.fill(INK, (14, 23, 12, 11)); s.fill((244, 240, 232), (15, 24, 10, 9))
        pygame.draw.rect(s, (244, 240, 232), (25, 26, 4, 5), 1)
        s.fill((96, 58, 40), (16, 24, 8, 2))
        for wisp, x in enumerate((17, 22)):
            for up in range(18):
                sway = round(math.sin((up + (frame + wisp * 3) % 8 * math.tau) / 3.2 - frame * math.tau / 8) * 2.2)
                s.fill((255, 255, 255, max(30, 190 - up * 10)), (x + sway, 21 - up, 2, 1))
    return _art(("coffeetable", frame), 40, 62, draw)


def potter_wheel():
    def draw(s):
        for x in (8, 40):
            s.fill(INK, (x - 1, 22, 6, 18)); s.fill((120, 82, 56), (x, 23, 4, 16))
        s.fill(INK, (3, 17, 46, 9)); s.fill((160, 112, 72), (4, 18, 44, 7))
        pygame.draw.ellipse(s, INK, (9, 9, 34, 13)); pygame.draw.ellipse(s, (170, 168, 176), (10, 10, 32, 10))
        pygame.draw.ellipse(s, INK, (18, 1, 16, 16)); pygame.draw.ellipse(s, (196, 122, 92), (19, 2, 14, 14))
        s.fill(INK, (21, 0, 10, 4)); s.fill((150, 88, 66), (22, 1, 8, 2))
    return _art("potwheel", 52, 40, draw)


def pot_sprite(pot):
    def draw(s):
        from pottery_screen import draw_pot
        draw_pot(s, pot, 24, 39, 30)
    return _art(("potout", str({k: v for k, v in pot.items() if k not in ("x", "z", "where")})), 48, 40, draw)


def rail_spot(x, z):
    """(distance, x, z, inward) of the nearest point on the railing."""
    lines = (((LEFT, RAIL), (RIGHT, RAIL), (0, 1)), ((LEFT, RAIL), (LEFT, END), (1, 0)),
             ((RIGHT, RAIL), (RIGHT, END), (-1, 0)), ((LEFT, END), (roam.X0 - 2, END), (0, -1)),
             ((roam.X1 + 2, END), (RIGHT, END), (0, -1)))
    best = None
    for a, b, inward in lines:
        px, pz = roam.clamp(x, a[0], b[0]), roam.clamp(z, a[1], b[1])
        far = math.hypot(px - x, pz - z)
        if best is None or far < best[0]:
            best = far, px, pz, inward
    return best


def pot_shelf(pots):
    """Up to six of the pots you kept, on two boards."""
    def draw(s):
        from pottery_screen import draw_pot
        for x in (2, 66):
            s.fill(INK, (x, 2, 5, 56)); s.fill((120, 82, 56), (x + 1, 3, 3, 54))
        for n, y in enumerate((28, 54)):
            s.fill(INK, (0, y, 73, 6)); s.fill((160, 112, 72), (1, y + 1, 71, 4))
            for i, pot in enumerate(pots[n * 3:n * 3 + 3]):
                draw_pot(s, pot, 17 + i * 20, y, 24)
    return _art(("potshelf", str(pots)), 73, 60, draw)


def signpost():
    def draw(s):
        s.fill(INK, (18, 14, 8, 36)); s.fill((140, 96, 62), (19, 15, 6, 34))
        s.fill(INK, (0, 0, 45, 25)); s.fill((232, 190, 128), (1, 1, 43, 23))
        art.center(s, 23, 2, "WAY", INK); art.center(s, 23, 13, "HOME", INK)
    return _art("sign", 45, 50, draw)


def chessboard():
    def draw(s):
        for r in range(4):
            top, lean = 4 + r * 4, (3 - r) * 2
            for c in range(8):
                x = 4 + lean + c * (40 - lean * 2) / 8
                s.fill((238, 208, 164) if (r + c) % 2 == 0 else (120, 74, 56), (int(x), top, 6, 4))
        for x, y, colour in ((12, 6, (106, 62, 100)), (22, 5, (106, 62, 100)), (32, 6, (106, 62, 100)),
                             (10, 15, (250, 240, 222)), (21, 16, (250, 240, 222)), (33, 14, (250, 240, 222))):
            s.fill(INK, (x - 1, y - 5, 5, 8)); s.fill(colour, (x, y - 4, 3, 6))
    return _art("chessboard", 48, 22, draw)


def diary():
    """A fat red journal with a ribbon and a pencil: hard to miss."""
    def draw(s):
        s.fill(INK, (4, 6, 32, 18)); s.fill((188, 52, 62), (6, 8, 28, 12)); s.fill((244, 236, 214), (6, 20, 28, 3))
        s.fill((140, 30, 46), (10, 8, 3, 12)); s.fill(GOLD, (17, 11, 13, 6)); s.fill((188, 52, 62), (19, 13, 9, 2))
        s.fill(GOLD, (28, 20, 3, 8))
        pygame.draw.line(s, INK, (37, 24), (45, 6), 5); pygame.draw.line(s, (255, 206, 90), (37, 23), (44, 7), 3)
        pygame.draw.line(s, (240, 180, 160), (43, 9), (45, 5), 3)
    return _art("diary", 48, 30, draw)


# coat: fur, its shade, patches
CATS = {"ginger": ((236, 156, 70), (196, 110, 46), None), "tabby": ((150, 142, 136), (96, 88, 90), None),
        "black": ((58, 50, 68), (38, 32, 48), None), "white": ((244, 240, 232), (206, 198, 196), None),
        "calico": ((244, 236, 222), (214, 140, 62), (74, 58, 66)), "none": None}


def cat(coat, awake, frame):
    """The patio cat, loafed on the rail with its tail hanging over. Asleep it breathes; awake it looks up."""
    def draw(s):
        fur, shade, patch = CATS[coat]
        rise, swing = 0 if awake else frame % 2, (-3, 0, 3, 0)[frame % 4]
        tail = [(33, 21), (37, 25), (36 + swing // 2, 31), (35 + swing, 36)]
        for colour, wide in ((INK, 7), (shade, 5)):
            pygame.draw.lines(s, colour, False, tail, wide)
            pygame.draw.circle(s, colour, tail[-1], wide // 2)
        body = pygame.Rect(8, 10 - rise, 32, 16 + rise)
        pygame.draw.ellipse(s, INK, body.inflate(2, 2)); pygame.draw.ellipse(s, fur, body)
        for x in (24, 29, 34):                              # stripes along its back
            pygame.draw.line(s, shade, (x, 12 - rise), (x + 2, 17), 2)
        if patch:
            pygame.draw.ellipse(s, shade, (26, 13 - rise, 11, 8)); pygame.draw.ellipse(s, patch, (17, 11 - rise, 9, 7))
        x, y = 12, 13 if awake else 18
        for side in (-1, 1):                                # ears
            ear = [(x + side * 9, y - 2), (x + side * 8, y - 11), (x + side * 2, y - 6)]
            pygame.draw.polygon(s, fur, ear); pygame.draw.polygon(s, INK, ear, 1)
            s.fill((236, 150, 160), (x + side * 7 - 1, y - 8, 2, 3))
        pygame.draw.circle(s, INK, (x, y), 9); pygame.draw.circle(s, fur, (x, y), 8)
        if patch:
            pygame.draw.circle(s, shade, (x + 4, y - 3), 3)
        line = (222, 214, 220) if coat == "black" else INK
        for side in (-1, 1):
            if awake:
                s.fill((250, 214, 90), (x + side * 4 - 2, y - 3, 4, 4)); s.fill(INK, (x + side * 4 - 1, y - 3, 1, 4))
            else:
                pygame.draw.lines(s, line, False, [(x + side * 6, y - 1), (x + side * 4, y + 1), (x + side * 2, y - 1)])
        s.fill((226, 120, 134), (x - 1, y + 2, 3, 2))
        for px in (14, 22):                                 # paws tucked over the edge
            pygame.draw.ellipse(s, INK, (px - 1, 21, 9, 6)); pygame.draw.ellipse(s, fur, (px, 22, 7, 4))
    return _art(f"cat {coat} {awake} {frame % 4}", 46, 40, draw)


def cat_nip(coat, frame):
    """Full of catnip: over on its back, paws batting at nothing, leaves everywhere."""
    def draw(s):
        fur, shade, patch = CATS[coat]
        swing = (-4, 0, 4, 0)[frame % 4]
        tail = [(34, 22), (40, 22 - swing // 2), (43, 16 + swing)]
        for colour, wide in ((INK, 7), (shade, 5)):
            pygame.draw.lines(s, colour, False, tail, wide)
            pygame.draw.circle(s, colour, tail[-1], wide // 2)
        for n, px in enumerate((18, 24, 29, 34)):           # four paws in the air
            top = 6 + ((frame + n) % 2) * 4
            pygame.draw.line(s, INK, (px, 18), (px + swing // 2, top), 6)
            pygame.draw.line(s, fur, (px, 18), (px + swing // 2, top), 4)
            pygame.draw.circle(s, (240, 190, 190), (px + swing // 2, top), 2)
        body = pygame.Rect(10, 15, 30, 12)
        pygame.draw.ellipse(s, INK, body.inflate(2, 2)); pygame.draw.ellipse(s, fur, body)
        pygame.draw.ellipse(s, shade if patch else (250, 232, 214) if coat != "black" else shade, (17, 17, 16, 6))
        if patch:
            pygame.draw.ellipse(s, patch, (31, 18, 8, 7))
        x, y = 11, 20
        for side in (-1, 1):                                # ears, now underneath
            ear = [(x + side * 8, y + 2), (x + side * 9, y + 10), (x + side * 2, y + 7)]
            pygame.draw.polygon(s, fur, ear); pygame.draw.polygon(s, INK, ear, 1)
        pygame.draw.circle(s, INK, (x, y), 9); pygame.draw.circle(s, fur, (x, y), 8)
        line = (222, 214, 220) if coat == "black" else INK
        for side in (-1, 1):                                # blissful eyes
            pygame.draw.lines(s, line, False, [(x + side * 6, y), (x + side * 4, y - 2), (x + side * 2, y)])
        s.fill((226, 120, 134), (x - 1, y + 2, 3, 2)); s.fill((244, 130, 150), (x - 1, y + 4, 3, 3))
        for n, (lx, ly) in enumerate(((4, 31), (19, 33), (31, 30), (40, 34), (25, 3))):
            ly += (frame + n) % 2 * 2
            pygame.draw.ellipse(s, (58, 120, 66), (lx - 1, ly - 1, 8, 6))
            pygame.draw.ellipse(s, (132, 204, 104), (lx, ly, 6, 4))
    return _art(f"cat nip {coat} {frame % 4}", 46, 40, draw)


def cladding(s, wide, boards, awning):
    """Weatherboards, the doorposts' trim and a scalloped awning."""
    for n, y in enumerate(range(0, 200, 14)):
        k = (1.0, .92, 1.07)[n % 3]
        s.fill(tuple(min(255, int(c * k)) for c in BOARDS[boards]), (0, y, wide, 14))
        s.fill(tuple(int(c * .64) for c in BOARDS[boards]), (0, y, wide, 2))


def scallops(s, wide, awning):
    s.fill(INK, (0, 0, wide, 20)); s.fill(AWNINGS[awning], (0, 2, wide, 14))
    for x in range(0, wide, 22):
        pygame.draw.circle(s, AWNINGS[awning], (x + 11, 18), 11)


def front(phase, boards="wood", awning="red", name="CAFE"):
    """The cafe seen from the patio: boards, trim, the door, and two holes to look in through."""
    def draw(s):
        night = phase in ("night", "sunset")
        cladding(s, 640, boards, awning)
        for x in (0, 262, 366, 628):                        # corner and door posts
            s.fill(INK, (x, 0, 12, 200)); s.fill((188, 134, 86), (x + 2, 0, 8, 200))
        scallops(s, 640, awning)
        s.fill(INK, (282, 46, 76, 154)); s.fill((112, 66, 46), (286, 50, 68, 150))
        s.fill(INK, (296, 62, 48, 56)); s.fill((255, 204, 120) if night else (176, 214, 236), (299, 65, 42, 50))
        s.fill(INK, (318, 65, 4, 50)); s.fill(INK, (299, 88, 42, 4))
        pygame.draw.circle(s, GOLD, (343, 136), 4)
        label = art.fit(name, 24)                           # the cafe's own name, over its door
        wide = max(76, art.width(label) + 20)
        s.fill(INK, (320 - wide // 2 - 2, 14, wide + 4, 25)); s.fill(GOLD, (320 - wide // 2, 16, wide, 21))
        s.fill((60, 140, 104), (320 - wide // 2 + 2, 18, wide - 4, 17))
        art.center(s, 320, 22, label, CREAM, 2)
        for pane in PANES:
            frame(s, pane)
    key = "front", phase, boards, awning, name
    if key not in _made:
        _made[key] = pygame.Surface((640, 200))
        draw(_made[key])
    return _made[key]


def side(boards="wood", awning="red"):
    """One side of the cafe: the same boards and awning, and a window."""
    key = "side", boards, awning
    if key not in _made:
        s = _made[key] = pygame.Surface((SIDE_WIDE, 200))
        cladding(s, SIDE_WIDE, boards, awning)
        for x in (0, SIDE_WIDE - 12):
            s.fill(INK, (x, 0, 12, 200)); s.fill((188, 134, 86), (x + 2, 0, 8, 200))
        scallops(s, SIDE_WIDE, awning)
        frame(s, SIDE_PANE)
    return _made[key]


def frame(s, pane):
    """A window's surround and its box of flowers."""
    x, y, w, h = pane
    s.fill(INK, (x - 8, y - 8, w + 16, h + 16)); s.fill((214, 168, 112), (x - 5, y - 5, w + 10, h + 10))
    s.fill((36, 22, 30), (x, y, w, h))
    s.fill(INK, (x - 14, y + h + 8, w + 28, 16)); s.fill((140, 90, 62), (x - 12, y + h + 10, w + 24, 12))
    for i in range(x - 4, x + w, 11):
        pygame.draw.circle(s, (86, 140, 84), (i + 4, y + h + 9), 6)
        pygame.draw.circle(s, ((255, 150, 170), (255, 220, 110), (250, 250, 250))[i % 3], (i + 4, y + h + 6), 3)


def planter():
    def draw(s):
        for i in range(9):
            x = 5 + i * 5
            pygame.draw.circle(s, (86, 140, 84), (x, 12 - i % 2 * 3), 6)
            pygame.draw.circle(s, ((255, 150, 170), (255, 220, 110), (250, 250, 250))[i % 3], (x, 8 - i % 3 * 2), 3)
        s.fill(INK, (0, 14, 50, 16)); s.fill((160, 100, 66), (2, 16, 46, 12)); s.fill((196, 136, 88), (2, 16, 46, 3))
    return _art("planter", 50, 30, draw)


def picture_of(kind, paint, lights):
    """A piece's sprite and how tall it stands, for the patio and for its plan."""
    if kind == "lantern":
        return lantern(), 82
    if kind == "planter":
        return planter(), 26
    image = hd.made(*(hd.table(kind, paint) if state.ITEMS[kind][6] == "tables" else hd.decor(kind, paint, lights)))
    size = {"jukebox": 15, "shelf": 19, "palm": 18, "arcade": 15, "aquarium": 16, "fireplace": 15, "telescope": 16,
            "pine": 15, "parasol": 16, "scarecrow": 15, "surfboard": 17, "gelato": 16}.get(kind, 17)
    size = 31 if state.ITEMS[kind][6] == "tables" else size
    return image, image.get_height() / size * roam.UNIT


def lantern():
    def draw(s):
        s.fill(INK, (6, 16, 4, 44)); s.fill((90, 70, 60), (7, 16, 2, 44))
        s.fill(INK, (1, 2, 14, 16)); s.fill((255, 214, 120), (3, 4, 10, 12)); s.fill(INK, (7, 4, 2, 12))
        s.fill((120, 70, 60), (0, 0, 16, 4))
    return _art("lantern", 16, 60, draw)


VIEW_AFTER = 20                 # seconds sat still that count as taking in the view


class PorchRoom(roam.Room):
    """A deck of warm boards. Everything past its edge is left clear, for the view."""

    kept = 16                       # a big floor, so fewer turned copies of it

    def __init__(self, plan, lights):
        self.windows, self.turned, self.walls = [], {}, {}
        wide, deep = int(RIGHT - LEFT), int(END)
        self.middle = (LEFT + wide / 2, deep / 2)
        s = pygame.Surface((wide, deep), pygame.SRCALPHA)
        tones = DECKS[plan["styles"]["deck"]]
        gap = tuple(int(c * .65) for c in tones[1])
        for n, x in enumerate(range(0, wide, 29)):
            s.fill(tones[n % 3], (x, RAIL, 29, deep - RAIL))
            s.fill(gap, (x, RAIL, 2, deep - RAIL))
            for z in range(RAIL + 30 + n % 4 * 23, deep, 96):
                s.fill(gap, (x, z, 29, 2))

        def at(x, z, w, h):
            return pygame.Rect(int(x - LEFT), int(z), int(w), int(h))
        s.fill((0, 0, 0, 0), at(roam.X0, FACADE, roam.X1 - roam.X0, deep - FACADE))     # the cafe stands there
        for edge in (at(LEFT, RAIL, RIGHT - LEFT, 7), at(LEFT, RAIL, 7, END - RAIL), at(RIGHT - 7, RAIL, 7, END - RAIL),
                     at(LEFT, END - 7, roam.X0 - LEFT, 7), at(roam.X1, END - 7, RIGHT - roam.X1, 7)):
            s.fill(tuple(int(c * .55) for c in tones[1]), edge)
        mat = MATS[plan["styles"]["mats"]]
        if mat:
            pygame.draw.ellipse(s, (176, 72, 78) if plan["styles"]["mats"] == "teal" else mat, at(232, 300, 176, 92))
            pygame.draw.ellipse(s, (236, 190, 120), at(246, 308, 148, 76), 4)       # a rug to lounge on
            tables = [p for p in plan["pieces"] if state.porch_item(p["kind"])[6] == "tables"]
            for p in tables[2:]:                                                    # and a small one under the rest
                pygame.draw.ellipse(s, mat, at(p["x"] - 80, p["y"] - 40, 160, 86))
                pygame.draw.ellipse(s, (236, 190, 120), at(p["x"] - 68, p["y"] - 33, 136, 72), 3)
        for p in plan["pieces"]:
            if p["kind"] in state.RUGS:
                image = hd.made(*hd.decor(p["kind"], p["paint"], lights))
                if p.get("turn"):
                    image = pygame.transform.rotate(image, -90 * p["turn"])
                s.blit(pygame.transform.scale(image, (100, 62)), at(p["x"] - 50, p["y"] - 31, 0, 0))
        self.floor = s


class PorchScreen(roam.RoamScreen):
    deep = False
    place_name = "patio"
    wall_shelves = False        # the patio's pot shelf is its own thing
    way = "HOME: THE SIGNPOST"
    lost = "THE WAY HOME IS BY THE SIGNPOST"
    walk = (LEFT + 14, RIGHT - 14, RAIL + 14, END - 14)
    lens_room = (LEFT - 150, RIGHT + 150, RAIL - 150, END + 190)

    def __init__(self, app, back):
        super().__init__(app, back, customer=back.customer)
        self.pestered, self.visits = None, 0         # the doorman on his break
        self.mode = back.mode
        self.x, self.z = START
        self.horizon = STEEP[self.mode]
        self.guest = back.guest
        self.room, self.room_of = None, None
        self.lay()
        self.clocked, self.out, self.still = None, 0.0, 0.0
        if not (self.guest or back.resuming):
            app.cafe.count("porch_visits")
        self.picture = pygame.Surface((W, H), pygame.SRCALPHA)     # see-through wherever the view is
        self.coming = None              # [item, frames] while she is bringing it out
        self.serving = 0                # frames she stays after setting it down
        self.purring = 0                # frames the cat stays awake
        self.nipped = 0                 # and frames it is on the catnip
        self.greet = None               # down off its rail to say hello
        self.greet_wait = porch_cat.wait(porch_cat.FIRST_LOOK)
        self.visit = None               # her coming out to your bell: [what, frames]
        self.trip = COMING              # how long this walk out is
        self.playing = False
        self.peer = [pygame.Surface((w, h)) for _, _, w, h in PANES]
        self.peeked, self.glass = [None, None], {}

    # -- what is out here: your plan, or the one on a visitor's card --
    def plan(self):
        if self.guest:
            return (self.back.shown or {}).get("porch") or state.porch_default()
        return self.app.cafe.data["porch"]

    def lay(self):
        """The floor again if the plan has changed, with you kept clear of what was moved."""
        plan = self.plan()
        key = repr((plan["styles"], [p for p in plan["pieces"]
                                     if p["kind"] in state.RUGS or state.porch_item(p["kind"])[6] == "tables"]))
        if key != self.room_of:
            self.room, self.room_of = PorchRoom(plan, self.app.cafe.data["styles"]["lights"]), key
            self.mayhem.taken.clear()

    def arrange(self):
        import porch_arrange
        self.drag = self.pressed = None
        self.picking = False
        self.app.screen = porch_arrange.PorchArrange(self.app, self)

    def floor(self):
        return None                     # table service out here is her own walk

    def may_smash(self):
        return not self.guest and not self.seat and not self.playing and self.app.punching_allowed()

    # -- the cafe's three outside walls, and their glass --
    def outside(self, x, z, wall):
        """Is (x, z) on the open side of this wall, the side it is seen from?"""
        return z < FACADE if wall == "front" else x < roam.X0 if wall == "left" else x > roam.X1

    def cross(self, x, z, dx, dz, wall):
        """How many of (dx, dz) from (x, z) until that wall, and how far along it; or None."""
        if not self.outside(x, z, wall):
            return None
        if wall == "front":
            if dz <= 0:
                return None
            k = (FACADE - z) / dz
            at = x + dx * k
            return (k, at - roam.X0) if roam.X0 <= at <= roam.X1 else None
        line = roam.X0 if wall == "left" else roam.X1
        if (dx <= 0) == (wall == "left") or not dx:
            return None
        k = (line - x) / dx
        at = z + dz * k
        return (k, at - FACADE) if FACADE <= at <= END else None

    def panes(self, wall="front"):
        """[(from, to, top, bottom)] for that wall's windows, measured along it."""
        if wall == "front":
            wide = roam.X1 - roam.X0
            spots = [((640 - x - w) / 640 * wide, (640 - x) / 640 * wide, y, h) for x, y, w, h in PANES]
        else:
            long, (x, y, w, h) = END - FACADE, SIDE_PANE
            a, b = x / SIDE_WIDE * long, (x + w) / SIDE_WIDE * long
            spots = [(a, b, y, h) if wall == "left" else (long - b, long - a, y, h)]
        return [(a, b, roam.TALL * (1 - y / 200), roam.TALL * (1 - (y + h) / 200)) for a, b, y, h in spots]

    def world(self, wall, along, off=0.0):
        """The place that far along a wall, and that far out from it."""
        if wall == "front":
            return roam.X0 + along, FACADE - off
        return (roam.X0 - off if wall == "left" else roam.X1 + off), FACADE + along

    def glass_ahead(self, fx, fz):
        for wall, away in (("front", (0, -1)), ("left", (-1, 0)), ("right", (1, 0))):
            hit = self.cross(self.x, self.z, fx, fz, wall)
            if not hit or not 0 <= hit[0] <= 110 or hit[0] * abs(fx * away[0] + fz * away[1]) > 110:
                continue
            along = hit[1]
            for n, (a, b, top, bottom) in enumerate(self.panes(wall)):
                if (wall, n) not in self.mayhem.windows and a - 8 <= along <= b + 8:
                    up = (top + bottom) / 2
                    return "window", (*self.world(wall, along, 6), up), away, b - a, (wall, n), (along, up)
        return None

    def at_station(self):
        """Holding a pot by the wheel or its shelf: you are working, so it cannot be thrown."""
        return isinstance(self.mayhem.held, dict) and (self.near(WHEEL) or self.near(SHELF))

    def fling(self):
        if not self.mayhem.held or not self.may_smash() or self.at_station():
            return
        yaw = self.camera()[3]
        if self.mode == "third" and self.toward:
            yaw += math.pi
        up = self.hopper.up + 40 if self.mode == "third" else self.camera()[2] - 8
        start = self.x + math.sin(yaw) * 10, self.z - math.cos(yaw) * 10, up
        targets = [(*self.world(wall, (a + b) / 2), (top + bottom) / 2)
                   for wall in WALLS if self.outside(self.x, self.z, wall)
                   for n, (a, b, top, bottom) in enumerate(self.panes(wall)) if (wall, n) not in self.mayhem.windows]
        what = self.mayhem.held
        self.mayhem.throw(start, yaw, targets)
        self.flung(what)

    def into_a_wall(self):
        """What the cup in the air breaks on the cafe this frame, if it gets that far."""
        fly = self.mayhem.flying
        if not fly:
            return None
        x, z, up, vx, vz, vy, what, _ = fly
        for wall in WALLS:
            hit = self.cross(x, z, vx, vz, wall)
            if not hit or not 0 <= hit[0] <= 1 or up + vy * hit[0] > roam.TALL:
                continue
            along, high = hit[1], max(0.0, up + vy * hit[0])
            at, away = self.world(wall, along, 6), {"front": (0, -1), "left": (-1, 0), "right": (1, 0)}[wall]
            for n, (a, b, top, bottom) in enumerate(self.panes(wall)):
                if a - 4 <= along <= b + 4 and bottom - 6 <= high <= top + 6 and (wall, n) not in self.mayhem.windows:
                    self.mayhem.windows[wall, n] = along, high
                    self.mayhem.shatter(*at, high, away, 46, b - a)
                    return self.mayhem.landed(what, *at, high, away, "glass", "window")
            return self.mayhem.landed(what, *at, high, away, "cup", "cup")
        return None

    def breakages(self):
        fly = self.mayhem.flying
        if fly:                             # over the rail: gone into the valley
            x, z = fly[0] + fly[3], fly[1] + fly[4]
            if not LEFT < x < RIGHT or not RAIL - 140 < z < END + 140:
                self.mayhem.flying = None
        struck = self.into_a_wall()
        room = (-3000.0, 3000.0, -3000.0, 3000.0, roam.TALL, [], -9000.0, (0, 0), 0, 0, hop.TABLE_TOP)
        broke = self.mayhem.step(room, self.folk, self.tables()) or struck
        for bit in self.mayhem.bits:        # shards stay out of the cafe
            if roam.X0 < bit[0] < roam.X1 and bit[1] > FACADE - 3:
                bit[1] = FACADE - 3
        self.count_broken(broke, "cup")
        if self.glass_due:
            self.glass_due[0] -= 1
            if self.glass_due[0] <= 0:
                what, at, away, wide, which, hit = self.glass_due[1]
                self.glass_due, broke = None, self.mayhem.punched(what, at, away, wide, which, hit)
                self.count_broken(broke, "punched")
        if not broke:
            return
        sound, what, _ = broke
        if what == "window":
            self.glass = {}                # paint the walls again, broken
        self.mayhem.react(smash.CRY[what], ["waitress", "barista"])     # they heard that inside
        self.crash(sound)

    def near_door(self):
        return False

    def tables(self):
        return [(float(p["x"]), float(p["y"])) for p in self.plan()["pieces"]
                if state.porch_item(p["kind"])[6] == "tables"]

    def ledges(self):
        out = []
        for p in self.plan()["pieces"]:
            if state.porch_item(p["kind"])[6] == "tables":
                out.append((hop.TABLE_TOP, solid.over_top(p["kind"], p["x"], p["y"])))
            elif p["kind"] in state.ITEMS:
                found = solid.obstacle(dict(p, plan_y=999))     # no counter out here to keep a way round
                if found:
                    out.append(found)
        return out

    def around(self, x, z):
        for tx, tz in self.tables():
            nx, nz = (x - tx) / 44, (z - tz) / 22
            far = math.hypot(nx, nz)
            if far < 1:
                nx, nz = (nx / far, nz / far) if far else (0, 1)
                x, z = tx + nx * 44, tz + nz * 22
        if self.potting():
            for (cx, cz), wide, deep in ((WHEEL, 34, 16), (SHELF, 46, 12), (COFFEE, 24, 12)):
                nx, nz = (x - cx) / wide, (z - cz) / deep
                far = math.hypot(nx, nz)
                if far < 1:
                    nx, nz = (nx / far, nz / far) if far else (0, 1)
                    x, z = cx + nx * wide, cz + nz * deep
        return self.hold(x, z, (self.x, self.z))

    def hold(self, x, z, was):
        """Keep on the deck: inside the rails and out of the cafe itself."""
        x, z = roam.clamp(x, *self.walk[:2]), roam.clamp(z, *self.walk[2:])
        if roam.X0 - 12 < x < roam.X1 + 12 and z > FACADE - 6:
            if was[1] <= FACADE - 6:                    # walked into its front
                z = FACADE - 6
            else:                                       # or into a side of it
                x = roam.X0 - 12 if was[0] < 320 else roam.X1 + 12
        return x, z

    # ---- sitting out ------------------------------------------------------
    def chairs_here(self):
        return [(x + side * CHAIR, z - 4, side) for x, z in self.tables() for side in (-1, 1)]

    # -- the pottery corner: your own, never on a visit or as a customer -------
    def potting(self):
        return not (self.guest or self.customer)

    def shelf_pots(self):
        held = self.mayhem.held
        return [pot for pot in self.app.cafe.data["pottery"]["pots"]
                if pot["where"] == "shelf" and "wall" not in pot and "floor" not in pot and not (isinstance(held, dict) and held["id"] == pot["id"])]

    def held_pot(self):
        return self.mayhem.held if isinstance(self.mayhem.held, dict) else None

    def keep_hold(self):
        """Saved at once, so closing the game does not take it out of your hands."""
        pottery.pick_up(self.app.cafe.data["pottery"], self.mayhem.held["id"])
        self.app.save()

    def out_pots(self):
        held = self.held_pot()
        return [pot for pot in self.app.cafe.data["pottery"]["pots"]
                if pot["where"] in pottery.OUT and not (held and held["id"] == pot["id"])]

    def nearest_out(self):
        near = [pot for pot in self.out_pots() if self.near((pot["x"], pot["z"]))]
        return min(near, key=lambda pot: math.hypot(pot["x"] - self.x, pot["z"] - self.z), default=None)

    def holding_pot_offers(self):
        out = []
        if rail_spot(self.x, self.z)[0] <= (60 if self.mode == "third" else 100):
            out.append(("ON THE RAIL", GOLD, "pot_rail"))
        out += [("SET DOWN", TEAL, "pot_floor"), ("ON SHELF", WOOD, "put_back")]
        if self.may_smash() and not self.at_station():
            out.append(("THROW", ROSE, "fling"))
        if self.near(CAFE_DOOR):                    # the pot comes in with you, so X is the door
            out.insert(0, ("TO THE CAFE", WOOD, "cafe"))
        if self.near(STEPS):
            out.append(("LEAVE" if self.guest else "MAIN SCREEN", ROSE, "home"))
        return out

    def taken_spots(self, but):
        """(x, z, room needed) of what a pot must not sit in: the cat, telescopes and other pots."""
        spots = [(*WHEEL, 40), (*SHELF, 46), (*COFFEE, 28)]
        spots += [(*CAT, 44)] if self.plan()["styles"]["cat"] != "none" else []
        for q in self.plan()["pieces"]:
            if q["kind"] not in state.RUGS:
                wide = 62 if state.porch_item(q["kind"])[6] == "tables" else 46 if q["kind"] == "telescope" else 30
                spots.append((float(q["x"]), float(q["y"]), wide))
        spots.append((*STEPS, 30))
        return spots + [(q["x"], q["z"], 26) for q in self.out_pots() if q["id"] != but]

    def free_spot(self, x, z, along, but):
        """The nearest clear place to (x, z), sliding the way given, or else the other way across."""
        taken = self.taken_spots(but)
        for ax, az in (along, (along[1], along[0])):
            for step in range(0, 400, 6):
                for way in (1, -1):
                    px = roam.clamp(x + ax * step * way, LEFT + 8, RIGHT - 8)
                    pz = roam.clamp(z + az * step * way, RAIL, END)
                    if all(math.hypot(px - tx, pz - tz) >= room for tx, tz, room in taken):
                        return px, pz
        return x, z

    def set_pot(self, where):
        pot = self.held_pot()
        if not pot:
            return
        if where == "rail":
            _, x, z, inward = rail_spot(self.x, self.z)
            x, z = self.free_spot(x, z, (abs(inward[1]), abs(inward[0])), pot["id"])
        else:                                       # on the deck, a step ahead, never past the rails
            yaw = self.camera()[3] + (math.pi if self.mode == "third" and self.toward else 0)
            x = roam.clamp(self.x + math.sin(yaw) * 34, LEFT + 14, RIGHT - 14)
            z = roam.clamp(self.z - math.cos(yaw) * 34, RAIL + 14, END - 14)
            x, z = self.hold(*self.free_spot(x, z, (1, 0), pot["id"]), (self.x, self.z))
        pottery.place(self.app.cafe.data["pottery"], pot["id"], where, x, z)
        self.mayhem.held = None
        self.app.save()

    def pottery_offers(self):
        if not self.potting():
            return []
        out = []
        if self.near(WHEEL):
            out.append(("POTTERY WHEEL", GOLD, "pottery"))
        free = not (self.mayhem.held or self.mayhem.flying)
        if free and self.nearest_out():             # moving decoration is not rough play
            out.insert(0, ("PICK UP POT", WOOD, "grab_out"))
        if free and self.near(SHELF) and self.shelf_pots():
            take = ("TAKE POT", WOOD, "grab_pot")
            nearer = math.dist(SHELF, (self.x, self.z)) < math.dist(WHEEL, (self.x, self.z))
            out.insert(0 if nearer else len(out), take)
        return out

    def near_telescope(self):
        return any(self.near((p["x"], p["y"])) for p in self.plan()["pieces"] if p["kind"] == "telescope")

    def custom(self):
        self.act("arrange")

    def near_cat(self):
        if self.plan()["styles"]["cat"] == "none":
            return False
        if self.greet:                  # off the rail: it can be petted where it sits
            return self.greet.what == "hello" and math.hypot(self.greet.x - self.x, self.greet.z - self.z) <= 200
        return self.near(CAT)

    def cat_goal(self):
        """Where it sits to say hello: at your side, or in front of you if you see through your own eyes."""
        fx, fz = math.sin(self.yaw), -math.cos(self.yaw)
        ahead, aside = (62, -56) if self.mode == "third" else (max(110, self.camera()[2] * 1.7), 0)
        return state.porch_clamp("planter", self.x + fx * ahead - fz * aside, self.z + fz * ahead + fx * aside)

    def greeting(self):
        """Now and then, the more it likes you, it comes over."""
        coat = self.plan()["styles"]["cat"]
        if self.greet:
            was = self.greet.what
            if not self.greet.step(self.cat_goal(), (self.x, self.z)):
                self.greet, self.greet_wait = None, porch_cat.wait(porch_cat.NEXT_LOOK)
                return
            if was == "coming" and self.greet.what == "hello":
                self.meow()
                if self.mode != "third":            # glance down at it
                    far = math.hypot(self.greet.x - self.x, self.greet.z - self.z)
                    look = min(320.0, max(20.0, 270 - roam.LENS * (self.camera()[2] - 12) / max(40.0, far)))
                    self.greet.tipped = (self.horizon, look, self.mode)
            if self.greet.tipped and (self.greet.tipped[2] != self.mode or self.seat or self.drag or self.controls()[3]):
                self.greet.tipped = None            # you are looking for yourself now
            if self.greet.tipped:
                back, look, _ = self.greet.tipped
                if self.greet.what == "hello":
                    self.horizon += (look - self.horizon) * .2
                elif abs(self.horizon - look) < 8:  # you have not looked elsewhere since
                    self.horizon, self.greet.tipped = back, None
            return
        if self.guest or coat == "none" or self.purring or self.nipped:
            return
        self.greet_wait -= 1
        if self.greet_wait <= 0:
            if porch_cat.fancies_it(self.app.cafe.data.get("deeds", {})):
                self.greet = porch_cat.Greeting(CAT, FACADE - 34)
            else:
                self.greet_wait = porch_cat.wait(porch_cat.NEXT_LOOK)

    def near_chair(self):
        if isinstance(self.mayhem.held, dict):          # not with a pot in your hands
            return None
        if self.seat or self.hopper.up or not self.tables():
            return None
        best = min(self.chairs_here(), key=lambda c: math.dist(c[:2], (self.x, self.z)))
        reach = roam.SIT_REACH * (1.5 if self.mode == "free" else 1)
        return best if math.dist(best[:2], (self.x, self.z)) <= reach else None

    def sit(self):
        chair = self.near_chair()
        if not chair:
            return
        self.hopper.reset()
        self.card, self.left, self.chew = True, roam.eat.MOUTHFULS, 0
        self.seat, self.picking, self.focus = chair, False, 2
        self.checked, self.waited = False, 0
        self.x, self.z = chair[0], chair[1] + 3
        self.yaw, self.horizon = self.face(), SEATED[self.mode]

    def stand(self):
        x, z, side = self.seat
        self.seat, self.mmm, self.coming = None, 0, None
        self.visit, self.playing = None, False
        self.app.floor.served.pop(floor.YOU, None)
        self.horizon = STEEP[self.mode]
        self.x, self.z = self.around(x + side * 16, z + 34)

    def ordered(self):
        return self.coming[0] if self.coming else None

    def called(self):
        return bool(self.visit and self.visit[0] in ("notice", "coming"))

    def asking_you(self):
        """She is at your table, waiting to hear what you would like."""
        return bool(self.visit and self.visit[0] == "offer")

    def walk_frames(self):
        path = self.way_out()
        return max(COMING, int(sum(math.dist(a, b) for a, b in zip(path, path[1:])) / 3))

    def sat_at(self, n):
        """Are you at your own table number n?"""
        tables = self.tables()
        return bool(self.seat) and not self.guest and n < len(tables) \
            and abs(self.seat[0] - tables[n][0]) < 60 and abs(self.seat[1] - tables[n][1]) < 30

    def at_chess(self):
        return self.sat_at(CHESS)

    def at_journal(self):
        return not self.customer and self.sat_at(JOURNAL)

    def holding_card(self):
        return bool(not self.guest and self.customer and self.card and self.seat and not self.mmm and not self.coming
                    and self.asking_you() and floor.YOU not in self.app.floor.served)

    def waitress_at(self):
        """Where she is between the door and your table, or None while she is inside getting it ready."""
        path, k = self.way_out(), 1.0
        if self.coming:
            item, left, total = self.coming
            walk, gone = self.walk_frames(), total - left
            if total <= walk:                           # ordered without her at the table
                k = gone / total
            elif gone < walk:                           # off with your order
                k = 1 - gone / walk
            elif gone < walk + MAKING:
                return None
            else:
                k = (gone - walk - MAKING) / walk
        elif self.visit:
            what, n = self.visit
            k = 1 - n / self.trip if what == "coming" else n / self.trip if what == "going" else 1.0
        else:
            k = self.serving / 60
        left = min(1.0, max(0.0, k)) * sum(math.dist(a, b) for a, b in zip(path, path[1:]))
        for a, b in zip(path, path[1:]):
            long = math.dist(a, b)
            if left <= long:
                k = left / long if long else 0.0
                return a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
            left -= long
        return path[-1]

    def bringing(self):
        """Is she on her way out with it in her hands?"""
        if not self.coming:
            return False
        walk, total, left = self.walk_frames(), self.coming[2], self.coming[1]
        return total <= walk or total - left >= walk + MAKING

    def way_out(self):
        """From the door to where she stops: across your table from you, not at your elbow."""
        door_ = CAFE_DOOR[0], CAFE_DOOR[1] + 10
        if not self.seat:
            return [door_, START]
        x, z, side = self.seat
        to = x - side * 57, z - 90
        if to[1] < RAIL + 14:                       # no room beyond the table: off to its far side
            to = x - side * 118, z - 14
        if to[1] > FACADE - 30:                     # down a side: round the corner of the cafe first
            return [door_, (-60.0 if x < 320 else 700.0, FACADE - 34), to]
        return [door_, to]

    def visiting(self):
        """She hears the bell, then walks out to you; or walks back in."""
        if self.visit is None or self.visit[0] == "offer":
            return
        what, n = self.visit
        self.visit[1] = n - 1
        if n <= 1:
            self.visit = {"notice": ["coming", self.trip], "coming": ["offer", 0], "going": None}[what]

    def look_in(self):
        """Sit a while without ringing and she comes out anyway: everyone gets served. Once a sitting."""
        if not self.seat or self.guest:
            return
        self.waited += 1
        if self.waited < LOOK_IN or self.checked or self.coming or self.visit or self.serving \
                or floor.YOU in self.app.floor.served:
            return
        self.checked, self.visit = True, ["notice", NOTICING]

    def linger(self):
        """Time out here, and whether you have sat back long enough to take in the view."""
        now = time.monotonic()
        passed = min(1.0, now - self.clocked) if self.clocked else 0.0      # a menu or sleep is not time outside
        self.clocked = now
        self.out += passed
        if self.out >= 10 and not self.guest:
            self.app.cafe.count("porch_seconds", 10)
            self.out -= 10
        sat = self.seat and not self.playing
        if not sat:
            self.still = 0.0
        elif self.still < VIEW_AFTER <= self.still + passed and not self.guest:
            self.app.cafe.count("views")
        if sat:
            self.still += passed

    def score(self, table):
        """Count a game once it is under way, and its result once."""
        if table.game.history and not getattr(table, "counted", False):
            table.counted = True
            self.app.cafe.count("chess_games")
        if table.over and not getattr(table, "scored", False):
            table.scored = True
            result = "drawn" if table.over != "mate" else "lost" if table.game.now.white else "won"
            self.app.cafe.count(f"chess_{result}")

    def step(self):
        self.linger()
        self.lay()
        if self.playing:
            self.app.chess_table.step()
            self.score(self.app.chess_table)
            return
        self.visiting()
        self.look_in()
        self.purring = max(0, self.purring - 1)
        self.nipped = max(0, self.nipped - 1)       # worn out, it goes back to sleep
        self.greeting()
        was = self.x, self.z
        super().step()
        if not self.seat:
            self.x, self.z = self.hold(self.x, self.z, was)
        if self.seat:
            self.z = self.seat[1] + 3
        if self.coming:
            self.coming[1] -= 1
            if self.coming[1] <= 0:
                self.app.floor.served[floor.YOU] = self.coming[0]
                self.coming, self.serving = None, 90
                self.paid = not self.customer
                if not self.paid:
                    self.settle()
        elif self.serving:
            self.serving -= 1

    # ---- what can be done -------------------------------------------------
    def by_the_cat(self):
        """Step to where you can both be seen."""
        self.drag = self.pressed = None
        if self.mode == "third":
            self.x, self.z = CAT[0] - 46, RAIL + 30
        else:
            self.x, self.z, self.yaw = CAT[0], RAIL + 118, 0.0
            high = self.camera()[2]                 # tip the view to put it mid-screen
            self.horizon = min(320.0, max(20.0, 200 - roam.LENS * (high - 40) / (self.z - CAT[1])))

    def purr(self):
        self.voice("purr", hop.purr)

    def meow(self):
        self.voice("meow", hop.meow)

    def voice(self, name, make):
        app = self.app
        if app.sound_ok and awards.sound_on(app.root):
            if name not in self.boings:
                freq, _, channels = pygame.mixer.get_init()
                self.boings[name] = pygame.mixer.Sound(buffer=make(freq, channels).tobytes())
            self.boings[name].play()

    def level(self):
        self.horizon, self.height = STEEP["free"], 110.0

    def near(self, at):
        return math.hypot(at[0] - self.x, at[1] - self.z) <= (REACH if self.mode == "third" else FAR_REACH)

    def offers(self):
        if self.seat:
            return []
        out = []
        if self.playing:
            return out
        if self.held_pot():
            return self.holding_pot_offers()
        if self.near_chair():
            out.append(("SIT DOWN", TEAL, "sit"))
        out += self.pottery_offers()
        if self.near_telescope():
            out.append(("TELESCOPE", GOLD, "stars"))
        if self.near_cat():
            out.append(("PET CAT", GOLD, "petcat"))
            if not self.greet:
                out.append(("CATNIP", TEAL, "catnip"))
        if self.may_smash():
            if self.at_station():
                pass
            elif self.mayhem.held:                  # hands full: X throws, as indoors
                out.insert(0, ("THROW", ROSE, "fling"))
            elif not self.mayhem.flying:
                if self.cup_near() is not None:
                    out.append(("TAKE CUP", WOOD, "grab"))
                elif self.mayhem.glass_near(self.x, self.z, self.reach()):
                    out.append(("TAKE GLASS", WOOD, "grab"))
        if self.near(CAFE_DOOR) and not (self.greet and self.greet.what == "hello"):
            out.append(("TO THE CAFE", WOOD, "cafe"))           # not while the cat has your attention
        if self.near(STEPS):
            out.append(("LEAVE" if self.guest else "MAIN SCREEN", ROSE, "home"))
        pot = self.nearest_out() if self.potting() and self.near_cat() else None
        if pot and math.dist(CAT, (self.x, self.z)) < math.hypot(pot["x"] - self.x, pot["z"] - self.z):
            out.sort(key=lambda o: o[2] == "grab_out")      # to the end; the rest keep their order
        return out

    def seat_buttons(self):
        if self.asking or not self.seat:
            out = super().seat_buttons()
            if not (self.asking or self.playing or self.guest or self.customer):
                out.append(("CUSTOM", GOLD, "arrange", None, W - 80, 8, 72))
            return out
        out = [("STAND UP", roam.BTN, "stand", None, 8, 38, 108)]
        if self.asking_you():
            if self.at_chess():
                out.append(("PLAY CHESS", GOLD, "play", None, 166, 38, 150))
        if self.at_journal():
            out.append(("OPEN JOURNAL", GOLD, "journal", None, 245, 38, 150))
        served = self.app.floor.served.get(floor.YOU)
        if self.guest:
            pass                                # a visit is for the view
        elif served:
            label = "ENJOY IT"
            if self.customer:
                label = "TAKE A SIP" if roam.eat.drink(served) else "TAKE A BITE"
            out.append((label, GOLD, "enjoy", None, 245, H - 52, 150))
        elif not self.coming and not self.mmm and not self.asking_you():
            if not self.called():
                out.append(("RING BELL", GOLD, "bell", None, 245, H - 52, 150))
        elif not self.coming and not self.mmm:
            if self.customer:
                if not self.card:
                    out.append(("MENU", GOLD, "card", None, 245, H - 52, 150))
            else:
                for n, item in enumerate(roam.MENU):
                    out.append((item, WOOD, "order", item, 12 + n % 5 * 124, H - 78 + n // 5 * 27, 120))
        if self.asking_you() and not self.holding_card():
            out.append(("NO THANKS", WOOD, "notnow", None, 408, 38, 100))
        return out

    def act(self, name, arg=None):
        if name == "play" and self.visit and self.visit[0] == "offer":
            if not getattr(self.app, "chess_table", None):
                self.app.chess_table = chesstable.Table()
            self.playing, self.picking, self.drag, self.focus = True, False, None, 0
        elif name == "bell" and self.seat and not (self.guest or self.coming or self.visit):
            self.ring()
            self.trip = self.walk_frames()
            self.visit, self.focus = ["notice", NOTICING], 2
        elif name == "notnow" and self.asking_you():
            self.visit, self.focus = ["going", self.trip], 2
        elif name == "journal" and self.at_journal():
            self.drag = self.pressed = None
            self.app.screen = journal_screen.JournalScreen(self.app, self)
        elif name == "board_back":
            self.playing, self.focus = False, 2
        elif name == "undo" and self.playing:
            self.app.chess_table.undo()
        elif name == "new_game" and self.playing:
            self.app.chess_table.stop()
            self.app.chess_table = chesstable.Table(self.app.chess_table.level)
        elif name == "level" and self.playing:
            table = self.app.chess_table
            table.level = "SHARP" if table.level == "GENTLE" else "GENTLE"
        elif name == "crown" and self.playing:
            self.app.chess_table.crown(arg)
        elif name == "order" and self.seat and not self.coming:
            self.left, self.chew, self.focus = roam.eat.MOUTHFULS, 0, 2
            frames = self.walk_frames()             # further out takes her longer
            if self.visit:                          # back in with it first, then out again
                frames = frames * 2 + MAKING
                self.visit = None
            self.coming = [arg, frames, frames]
        elif name == "arrange" and not (self.seat or self.guest or self.customer):
            self.arrange()
        elif name == "pottery" and not self.seat and self.potting():
            from pottery_screen import PotteryScreen
            self.drag = self.pressed = None
            self.picking, self.mayhem.held = False, None
            self.app.screen = PotteryScreen(self.app, self)
        elif name == "put_back" and self.held_pot():
            pottery.set_where(self.app.cafe.data["pottery"], self.mayhem.held["id"], "shelf")
            self.mayhem.held = None
            self.app.save()
        elif name in ("pot_rail", "pot_floor"):
            self.set_pot(name[4:])
        elif name == "grab_out" and not self.mayhem.held and self.nearest_out():
            self.mayhem.held = self.nearest_out()
            self.keep_hold()
        elif name == "grab_pot" and not self.mayhem.held and self.shelf_pots():
            self.mayhem.held = self.shelf_pots()[-1]
            self.keep_hold()
        elif name == "stars" and not self.seat and self.near_telescope():
            self.drag = self.pressed = None
            self.picking = False
            if not self.guest:
                self.app.cafe.count("stargazes")
            self.app.screen = porch_sky.StarScreen(self.app, self)
        elif name == "petcat" and not self.seat and self.near_cat():
            if not (self.purring or self.guest):
                self.app.cafe.count("cat_pets")
            self.purring = PURRS
            self.purr()
            if self.greet:
                self.greet.stay()
            else:
                self.by_the_cat()
        elif name == "catnip" and not (self.seat or self.greet) and self.near_cat():
            if not (self.nipped or self.guest):
                self.app.cafe.count("catnip")
            self.nipped, self.purring = NIP, 0
            self.purr()
            self.by_the_cat()
        elif name == "cafe" and self.near(CAFE_DOOR):
            self.brawl.clear()
            self.back.hush = roam.SETTLE
            self.back.arrive(0.0)                   # in at the front door, facing up the room
            self.back.mayhem.held = self.carried()
            self.app.screen = self.back
        elif name == "home" and self.near(STEPS):
            self.asking, self.picking, self.drag, self.focus = True, False, None, 0
        elif name == "leave" and self.asking:
            self.asking = False
            self.app.screen = self.back
            self.back.act("back")               # a customer gets waved off on the way
        elif name in ("sit", "stand", "enjoy", "card", "view", "stay", "grab", "fling"):
            super().act(name, arg)
            if name == "view":
                self.horizon = (SEATED if self.seat else STEEP)[self.mode]

    # ---- at the board -----------------------------------------------------
    def square_at(self, pos):
        c, r = int((pos[0] - chesstable.LEFT) // chesstable.SIDE), int((pos[1] - chesstable.TOP) // chesstable.SIDE)
        return (c, r) if 0 <= c < 8 and 0 <= r < 8 else None

    def press(self, button):
        if not self.playing:
            return super().press(button)
        table = self.app.chess_table
        if button == "start":
            self.act("board_back")
        elif button == "b":
            if table.promote or table.picked is not None:
                table.promote = table.picked = None
            else:
                self.act("board_back")                  # B is back, as everywhere; the game is kept
        elif button == "a":
            if table.cursor[0] < 8 and not table.promote:
                table.choose(table.cursor[1] * 8 + table.cursor[0])
            else:
                View.press(self, "a")
        elif button == "x":
            table.undo()

    def move(self, dx, dy):
        if not self.playing:
            return super().move(dx, dy)
        table = self.app.chess_table
        col, row = table.cursor
        if table.promote:
            View.move(self, dx, dy)
        elif col < 8:
            if col + dx < 0:                            # off the left edge, to the buttons
                table.cursor, self.focus = [8, row], 0
            else:
                table.cursor = [min(7, col + dx), min(7, max(0, row + dy))]
        elif dx > 0:
            table.cursor = [0, row]
        else:
            View.move(self, dx, dy)

    def tap(self, pos):
        if not self.playing:
            return super().tap(pos)
        square, table = self.square_at(pos), self.app.chess_table
        if square and not table.promote:
            table.cursor = list(square)
            table.choose(square[1] * 8 + square[0])
        else:
            View.tap(self, pos)

    def hover(self, pos):
        if not self.playing:
            return super().hover(pos)
        square, table = self.square_at(pos), self.app.chess_table
        if square and not table.promote:
            table.cursor = list(square)
        elif self.at(pos) is not None:
            table.cursor = [8, table.cursor[1]]
            View.hover(self, pos)

    def release(self):
        if not self.playing:
            super().release()

    def draw(self, s):
        if not self.playing:
            return super().draw(s)
        table, tick = self.app.chess_table, self.app.tick
        maid = hd.made(*hd.figure(hd.WAITRESS, apron=hd.WAITRESS_APRON, cat=hd.CAT, mood="sweet"))
        cup = hd.made(*hd.served("COFFEE"))
        scene = self.app.scene_surface()
        table.scene(scene, tick, maid, cup)
        s.fill((0, 0, 0, 0))
        art.behind = scene
        self.s, self.buttons = s, []
        words, line = [], ""                            # what she says, above her
        for word in table.says.split():
            if line and art.width(f"{line} {word}") > 132:
                words.append(line)
                line = word
            else:
                line = f"{line} {word}".strip()
        words.append(line)
        rect(s, 6, 8, 144, 14 + 13 * len(words), CREAM, INK)
        for n, line in enumerate(words):
            center(s, 78, 17 + n * 13, line, INK)
        for n, (label, colour, name) in enumerate((("TAKE BACK", WOOD, "undo"), ("NEW GAME", WOOD, "new_game"),
                                                   (f"SHE: {table.level}", TEAL, "level"), ("THE PATIO", roam.BTN, "board_back"))):
            self.button(12, 272 + n * 27, 128, label, colour, name)
        if table.promote:
            rect(s, 208, 150, 224, 80, CREAM, INK)
            center(s, 320, 158, "CROWN IT AS", INK)
            for n, kind in enumerate("qrbn"):
                box = pygame.Rect(216 + n * 53, 174, 48, 48)
                rect(s, *box, WOOD, INK)
                s.blit(pygame.transform.smoothscale(chesstable.piece(kind.upper()), (44, 44)), (box.x + 2, box.y + 2))
                self.spot(box, "crown", kind)
            table.cursor = [8, table.cursor[1]]
            self.focus = max(4, self.focus)
            self.outline()
        elif table.cursor[0] < 8:
            box = (chesstable.LEFT + table.cursor[0] * chesstable.SIDE, chesstable.TOP + table.cursor[1] * chesstable.SIDE)
            pygame.draw.rect(s, TEAL, (*box, chesstable.SIDE, chesstable.SIDE), 3)
        else:
            self.outline()
        a, b, x = (self.app.button_name(n) for n in "abx")
        hint = f"{a}: PICK OR PUT DOWN   {b}: LET GO   {x}: TAKE BACK"
        rect(s, 390 - art.width(hint) // 2 - 8, H - 20, art.width(hint) + 16, 16, INK, roam.BTN)
        center(s, 390, H - 16, hint, CREAM)

    # ---- the windows ------------------------------------------------------
    def peek(self, side):
        """Draw the cafe as it is this moment, seen in through one window."""
        back, floor_ = self.back, self.app.floor
        kept = {k: getattr(back, k) for k in ("mode", "x", "z", "yaw", "horizon", "height", "seat", "mine", "folk", "view", "peered") if hasattr(back, k)}   # a visited cafe was never drawn
        stood = floor_.waitress
        mark = None
        out_here = self.visit and self.visit[0] != "notice" or self.serving or self.coming and self.waitress_at()
        if out_here:
            floor_.waitress = (-900.0, -900.0)          # she is out here with you
        elif self.visit:                                # on her way to the door
            k = 1 - self.visit[1] / NOTICING
            floor_.waitress = (stood[0] + (320 - stood[0]) * k * .8, stood[1] + (470 - stood[1]) * k * .8)
            mark = floor_.waitress
        back.peered = True
        back.mode, back.seat, back.yaw, back.horizon, back.height = "free", None, 0.0, 150.0, 92.0
        back.x, back.z = PEER_FROM[side], 500.0
        try:
            back.render()
            if mark:
                at = back.project(mark[0], mark[1], 74)
                if at:
                    from cafe_screens import bubble
                    bubble(back.picture, int(at[0]), int(at[1]), None, "!")
            view = back.picture.subsurface((110, 50, 420, 262))
            pygame.transform.smoothscale(view, self.peer[side].get_size(), self.peer[side])
        finally:
            floor_.waitress = stood
            for k, v in kept.items():
                setattr(back, k, v)

    def painted(self, wall, phase):
        """A wall's picture, windows filled in or broken."""
        look = self.plan()["styles"]["boards"], self.plan()["styles"]["awning"]
        name = "THEIR CAFE" if self.guest else self.app.me.cafe_name()
        key = wall, phase, look, name
        if key not in self.glass:
            picture = (front(phase, *look, name) if wall == "front" else side(*look)).copy()
            spots = [(n, self.peer[n], PANES[n]) for n in (0, 1)] if wall == "front" else \
                [(0, pygame.transform.smoothscale(self.peer[wall == "right"], SIDE_PANE[2:]), SIDE_PANE)]
            for n, seen, (x, y, w, h_) in spots:
                picture.blit(seen, (x, y))
                hit = self.mayhem.windows.get((wall, n))
                if hit:                             # no glass left to shine, and no bars
                    long = roam.X1 - roam.X0 if wall == "front" else END - FACADE
                    u = hit[0] / long
                    u = 1 - u if wall in ("front", "right") else u
                    smash.break_window(picture, (x, y, w, h_), (u * picture.get_width(), (1 - hit[1] / roam.TALL) * 200),
                                       n, dark=None)
                    continue
                shine = pygame.Surface((w, h_), pygame.SRCALPHA)
                pygame.draw.polygon(shine, (255, 255, 255, 26), [(w * .12, 0), (w * .34, 0), (w * .1, h_), (0, h_), (0, h_ * .5)])
                picture.blit(shine, (x, y))
                for bar in ((x + w // 2 - 2, y, 4, h_), (x, y + h_ // 2 - 2, w, 4)):
                    picture.fill((112, 74, 52), bar)
            self.glass[key] = picture
        return self.glass[key]

    def facade(self, s):
        """The cafe from outside, a column of the view at a time: the nearest wall facing you, and its roof."""
        cx, cz, h, yaw = self.view
        fx, fz = math.sin(yaw), -math.cos(yaw)
        walls = [wall for wall in WALLS if self.outside(cx, cz, wall)]
        self.walled = []                    # (screen column, how far) wherever the cafe was drawn
        if not walls:
            return
        columns = []
        for u in range(0, W, 2):
            off = (u + 1 - W / 2) / roam.LENS
            dx, dz = fx - fz * off, fz + fx * off
            hits = [(*hit, wall) for wall in walls for hit in [self.cross(cx, cz, dx, dz, wall)] if hit and hit[0] > 8]
            if hits:
                columns.append((u, *min(hits)))
        if not columns:
            return
        self.walled = [(u, t) for u, t, _, _ in columns]
        tick = self.app.tick
        for n in (0, 1):
            if self.peeked[n] is None or tick - self.peeked[n] >= 8 and (tick // 4) % 2 == n:
                self.peek(n)
                self.peeked[n], self.glass = tick, {}
        phase = clock.phase()
        dim = {"night": .5, "sunset": .8, "sunrise": .8}.get(phase, 1.0)
        for u, t, along, wall in columns:
            picture = self.painted(wall, phase)
            top, foot = self.horizon - roam.LENS * (roam.TALL - h) / t, self.horizon + roam.LENS * h / t
            eave = self.horizon - roam.LENS * (roam.TALL + 34 - h) / t
            tile = (150, 62, 66) if int(along // 26) % 2 else (132, 52, 60)     # the roof above it
            if top > 0 and eave < H:
                s.fill(tuple(int(c * dim) for c in tile), (u, int(eave), 2, int(top - eave) + 1))
                s.fill(INK, (u, int(eave), 2, max(1, int(3 * roam.LENS / t / 2))))
            tall = foot - top
            y0, y1 = max(0.0, top), min(float(H), foot)
            if y1 - y0 < 1:
                continue
            v0 = int((y0 - top) / tall * 200)
            v1 = min(200, max(v0 + 1, int(math.ceil((y1 - top) / tall * 200))))
            v0 = min(v0, v1 - 1)
            long = roam.X1 - roam.X0 if wall == "front" else END - FACADE
            k = along / long
            k = k if wall == "left" else 1 - k          # each is painted as seen from outside
            tu = min(picture.get_width() - 1, max(0, int(k * picture.get_width())))
            column = pygame.transform.scale(picture.subsurface((tu, v0, 1, v1 - v0)), (2, int(y1 - y0) + 1))
            if wall != "front":                         # the sides catch less light
                column.fill((200, 196, 206), special_flags=pygame.BLEND_RGB_MULT)
            s.blit(column, (u, int(y0)))

    def unseen(self, x, z):
        return self.hidden(x, z)

    def hidden(self, x, z):
        """Is the cafe itself between the camera and that place?"""
        cx, cz = self.view[:2]
        for wall in WALLS:
            hit = self.cross(cx, cz, x - cx, z - cz, wall)
            if hit and 0 < hit[0] < .98:
                return True
        return False

    def put(self, s, x, z, parts):
        mine = self.mode == "third" and (x, z) == (self.x, self.z)
        def show():
            if callable(parts):
                parts(s)
            else:
                super(PorchScreen, self).put(s, x, z, parts)

        # the rails trim themselves; you are never cut in half; everything else is cut at the cafe's edge
        if mine or getattr(parts, "trims", False):
            return show()
        for left, wide in self.clear_of_wall(x, z):
            if wide == W:
                show()
            else:
                s.set_clip((left, 0, wide, H))
                show()
                s.set_clip(None)

    def clear_of_wall(self, x, z):
        """[(left, wide)]: the columns of the view where the cafe does not stand in front of that place."""
        cx, cz, _, yaw = self.view
        far = (x - cx) * math.sin(yaw) - (z - cz) * math.cos(yaw)
        covered = [u for u, t in self.walled if t < far * .98]
        if not covered:
            return [(0, W)]
        spans, left = [], 0
        for u in covered:
            if u > left:
                spans.append((left, u - left))
            left = u + 2
        if left < W:
            spans.append((left, W - left))
        return spans

    def rails(self):
        """The railing all the way round, in short lengths so each sorts among the things by distance."""
        corners = [(roam.X0 - 2, END), (LEFT, END), (LEFT, RAIL), (RIGHT, RAIL), (RIGHT, END), (roam.X1 + 2, END)]
        out = []
        for n, (a, b) in enumerate(zip(corners, corners[1:])):
            if n == 2:
                pieces = 18
            else:
                pieces = max(1, round(math.dist(a, b) / 60))
            for i in range(pieces):
                p, q = [(a[0] + (b[0] - a[0]) * k / pieces, a[1] + (b[1] - a[1]) * k / pieces) for k in (i, i + 1)]
                length = lambda s, p=p, q=q: self.rail_length(s, p, q)
                length.trims = True
                out.append(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, length))
        return out

    def in_sight(self, a, b):
        """(from, to), each 0 to 1: the part of the line a-b that the cafe does not stand in front of. Or None."""
        def seen(k):
            return not self.hidden(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)

        marks = [k / 8 for k in range(9)]
        shown = [k for k in marks if seen(k)]
        if not shown:
            return None
        ends = []
        for k, step in ((shown[0], -1 / 8), (shown[-1], 1 / 8)):
            out = k + step
            if 0 <= out <= 1:                   # close in on where the wall's edge cuts it
                for _ in range(7):
                    half = (k + out) / 2
                    k, out = (half, out) if seen(half) else (k, half)
            ends.append(k)
        return ends

    def rail_length(self, s, p, q):
        """Two balusters, a post and the top beam, in true perspective."""
        cx, cz, h, yaw = self.view
        fx, fz = math.sin(yaw), -math.cos(yaw)
        near = 46.0 if self.mode != "third" else self.clear_to()
        far = [(x - cx) * fx + (z - cz) * fz for x, z in (p, q)]
        if max(far) < near:
            return
        ends = [p, q]
        for i in (0, 1):                        # cut off what is right against the lens
            if far[i] < near:
                k = (near - far[i]) / (far[1 - i] - far[i])
                ends[i] = tuple(ends[i][j] + (ends[1 - i][j] - ends[i][j]) * k for j in (0, 1))
        (a, b) = ends
        span = self.in_sight(a, b)
        if not span:
            return
        first, last = span

        def at(k, up):
            return self.project(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, up)

        def bar(k, wide, up, colour):
            if not first <= k <= last:
                return
            foot, head = at(k, 0), at(k, up)
            if foot and head and -60 < foot[0] < W + 60:
                half = max(1.0, wide * roam.LENS / foot[2] / 2)
                s.fill(INK, (foot[0] - half - 1, head[1], half * 2 + 2, foot[1] - head[1]))
                s.fill(colour, (foot[0] - half, head[1], half * 2, foot[1] - head[1]))

        baluster, post, top = RAILS[self.plan()["styles"]["rail"]]
        for k in (.33, .66):
            bar(k, 4, 32, baluster)
        bar(0, 8, 42, post)
        beam = [at(first, 38), at(last, 38), at(last, 31), at(first, 31)]
        if all(beam):
            points = [(x, y) for x, y, _ in beam]
            pygame.draw.polygon(s, top, points)
            pygame.draw.polygon(s, INK, points, 1)

    # ---- drawing ----------------------------------------------------------
    def things(self):
        out, says = [], []
        self.folk, self.mine = {}, None

        def part(image, tall, dx=0, up=0):
            return dx, up, image, tall

        def sprite(made, per, dx=0, up=0):
            image = hd.made(*made)
            return part(image, image.get_height() / per * roam.UNIT, dx, up)

        lights = self.app.cafe.data["styles"]["lights"]
        plan = self.plan()
        out += self.rails()
        resting = self.app.shift.resting()
        if resting is not None:                 # the doorman off duty, waiting for his turn
            man, hat = hd.DOORMEN[resting]
            near = math.dist((self.x, self.z), RESTING) < NEAR_HIM
            if near:
                if self.pestered is None:
                    self.pestered = self.app.tick
                    self.visits += 1
                line = self.visits - 1 + (self.app.tick - self.pestered) // NAG
                says.append(RESTING + (68, None, GRUMBLES[min(line, len(GRUMBLES) - 1)]))
            else:
                self.pestered = None
            image = hd.made(*hd.figure(man, cap=hat, mood="fierce" if near else
                                       "happy" if self.app.tick % 300 < 90 else "", crossed=near))
            at = RESTING[0] + 24, RESTING[1] + 8
            out.append((*at, solid.Crate(self, *at, (0, 1))))
            out.append((*RESTING, [part(image, image.get_height() / 27 * roam.UNIT)]))
        cup = self.app.floor.served.get(floor.YOU)
        chair = art.CHAIRS[plan["styles"]["chairs"]]
        out_here = [] if self.guest else list(self.app.town.outside)        # townsfolk taking the air
        n = -1
        for p in plan["pieces"]:
            x, z, kind = float(p["x"]), float(p["y"]), p["kind"]
            if kind in state.RUGS:
                continue
            image, tall = picture_of(kind, p["paint"], lights)
            if state.porch_item(kind)[6] != "tables":
                out.append(self.stood(kind, x, z, part(image, tall), roam.X0 + 20, roam.X1 - 20, p.get("turn")))
                continue
            n += 1
            parts = []
            if n == CHESS and not self.guest:
                parts += [part(chessboard(), 21, 0, 27), sprite(hd.served("COFFEE"), 28, 24, 33)]
            else:
                parts.append(sprite(hd.candle(), 30, 0, 33))
                if n == JOURNAL and not self.guest:
                    parts.append(part(diary(), 26, 22, 24))     # by the edge, at the right hand chair
                if n not in self.mayhem.taken:
                    parts.append(sprite(hd.cup(), 28, -22, 33))
            if cup and self.seat and abs(self.seat[0] - x) < 60 and abs(self.seat[1] - z) < 60:
                parts.append(sprite(hd.served(cup), 28, self.seat[2] * 14, 33))
            mine = bool(self.seat) and abs(self.seat[0] - x) < 60 and abs(self.seat[1] - z) < 60
            parts.append(sprite(hd.bell(), 29, *self.swung(mine, -24 if n == CHESS else 10)))
            for side in (-1, 1):
                out.append((x + side * CHAIR, z - 4, solid.Chair(self, x + side * CHAIR, z - 4, chair, (-side, 0))))
            taken = self.seat and abs(self.seat[0] - x) < 90 and abs(self.seat[1] - z) < 60
            if out_here and n not in (CHESS, JOURNAL) and not taken and math.dist((x, z), RESTING) > 130:   # his
                key = out_here.pop(0)
                person = townsfolk.PEOPLE[key]
                seat_x = x - CHAIR
                out.append((seat_x, z - 1, [sprite(hd.figure(person["look"], sit=True), 27, 0, 8)]))
                parts.append(sprite(hd.served(person["order"]), 28, -14, 33))
                if math.dist((self.x, self.z), (seat_x, z)) < 90:
                    says.append((seat_x, z, 68, None, (said := townsfolk.lines(key))[self.app.tick // 150 % len(said)]))
            out.append((x, z, solid.Table(self, x, z, image, kind, parts)))
        out.append((*STEPS, solid.Box(self, *STEPS, signpost(), 56, solid.DEPTH["signpost"], (0, 1))))
        if self.potting():
            out.append((*SHELF, solid.Box(self, *SHELF, pot_shelf(self.shelf_pots()[-6:]), 62, solid.DEPTH["potshelf"], (0, 1))))
            out.append((*WHEEL, [part(potter_wheel(), 42)]))
            out.append((*COFFEE, [part(coffee_table(self.app.tick), 46)]))
            for pot in self.out_pots():
                x, z, up = pot["x"], pot["z"], 0
                if pot["where"] == "rail":          # nudged indoors, to sort in front of its own rail
                    inward = rail_spot(x, z)[3]
                    x, z, up = x + inward[0] * 4, z + inward[1] * 4, 41
                out.append((x, z, [part(pot_sprite(pot), 28, 0, up)]))
        coat, awake = plan["styles"]["cat"], self.purring > 0
        if coat != "none" and self.greet:
            g = self.greet
            image = g.image(coat, CATS[coat], self.app.tick)
            out.append((g.x, g.z, [part(image, 36, 0, g.up)]))
            if g.what == "hello":
                says.append((g.x, g.z, 42, None, "PURRRR..." if awake else "MEOW!"))
        elif coat != "none" and self.nipped:
            roll = round(math.sin(self.app.tick / 7) * 6)         # rolling about on the beam
            out.append((CAT[0], CAT[1], [part(cat_nip(coat, self.app.tick // 4), 40, roll, 24)]))
            says.append((*CAT, 66, None, NIP_SAYS[(NIP - self.nipped) // 80 % len(NIP_SAYS)]))
        elif coat != "none":
            frame = self.app.tick // (5 if awake else 22)
            out.append((CAT[0], CAT[1], [part(cat(coat, awake, frame), 40, 0, 22)]))
            if awake or math.hypot(CAT[0] - self.x, CAT[1] - self.z) < 190:
                says.append((*CAT, 58, None, "PURRRR..." if awake else "Z" * (1 + self.app.tick // 20 % 3)))

        if self.mayhem.alarm:                           # voices from inside
            for n, words in enumerate(self.mayhem.cries.values()):
                left, right, top, _ = self.panes()[n % 2]
                says.append((*self.world("front", (left + right) / 2, 4), top - 10, None, words))
        visit = self.visit[0] if self.visit and self.visit[0] != "notice" else None
        at = self.waitress_at() if self.coming or self.serving or visit else None
        if at:
            x, z = at
            walking = bool(self.coming) or visit in ("coming", "going")
            body = hd.made(*hd.figure(hd.WAITRESS, apron=hd.WAITRESS_APRON, cat=hd.CAT, arm=1,
                                      step=1 + self.app.tick // 4 % 2 if walking else 0, mood="sweet"))
            tall = body.get_height() / 27 * roam.UNIT
            out.append((x, z, [part(body, tall)]))
            if visit == "offer":
                says.append((x, z, tall + 6, None,
                             "A GAME OF CHESS, OR A DRINK?" if self.at_chess() else "WHAT CAN I GET YOU?"))
            elif self.bringing():
                image = hd.made(*hd.served(self.coming[0]))
                out.append((x + 15, z + 1, [part(image, image.get_height() / 26 * roam.UNIT, 0, 26)]))
            elif not (visit or walking):
                says.append((x, z, tall + 6, None, "HERE YOU GO. ENJOY THE VIEW!"))
        if self.seat:
            x, z, side = self.seat
            if self.mode == "third":
                body = sprite(hd.figure(self.me(), sit=True, back=False), 27, 0, 8)
                out.append((x, z + 3, [body]))
        elif self.mode == "third":
            body = hd.made(*hd.figure(self.me(), back=not self.toward,
                                      step=1 + self.walked // 5 % 2 if self.moving else 0))
            self.mine = (self.x, self.z, [part(body, body.get_height() / 27 * roam.UNIT, 0, self.hopper.up)])
            out.append(self.mine)
        return out, says

    def backdrop(self, scene):
        """The valley goes straight onto the HD picture, sharper than the patio in front of it."""
        vista.draw(scene, self.view[3], self.horizon * scene.get_height() / H, self.app.tick)

    def render(self):
        hd.BIG_HEADS = self.app.cafe.cheat("bigheads")
        self.view = self.camera()
        s, tick = self.picture, self.app.tick
        s.fill((0, 0, 0, 0))
        land.draw(s, self.view, self.horizon, roam.LENS, roam.TURN, clock.phase(), clock.season(), self.app.tick)
        self.ground(s)
        self.facade(s)
        self.shards(s, True)
        things, says = self.things()
        fx, fz = math.sin(self.view[3]), -math.cos(self.view[3])
        things.sort(key=lambda t: -((t[0] - self.view[0]) * fx + (t[1] - self.view[1]) * fz))
        if self.mine and self.hopper.up >= hop.TABLE_TOP - hop.STEP:
            self.raise_up(things, self.mine)
        for thing in things:
            self.put(s, *thing)
        tables = self.tables()
        if not (self.seat or self.guest) and tables:       # a little tag, so it is not mistaken for a menu
            jx, jz = tables[JOURNAL]
            at = self.project(jx + 22, jz, 62 + 3 * math.sin(tick / 12))
            if at and 40 < at[2] < 420:
                says = says + [(jx + 22, jz, 60 + 3 * math.sin(tick / 12), None, "JOURNAL")]
        dark = {"night": 1.0, "sunset": .55, "sunrise": .4}.get(clock.phase(), .12)
        for x, z in tables:
            if not self.hidden(x, z):
                self.glow(s, x, z, 40, 34, tuple(int(c * (.3 + .7 * dark)) for c in (130, 76, 30)))
        for x, z in [(p["x"], p["y"]) for p in self.plan()["pieces"] if p["kind"] == "lantern"]:
            if not self.hidden(x, z):
                self.glow(s, x, z, 72, 34, tuple(int(c * dark) for c in (150, 108, 52)))
        # the eaves overhead, strung with little lights
        s.fill((74, 46, 40), (0, 0, W, 9)); s.fill((150, 104, 66), (0, 9, W, 4)); s.fill(INK, (0, 13, W, 2))
        points = [(x, 17 + 9 * math.sin((x % 160) / 160 * math.pi)) for x in range(0, W + 1, 20)]
        pygame.draw.lines(s, (60, 44, 44), False, points)
        for n, (x, y) in enumerate(points[1::2]):
            colour = BULBS[self.plan()["styles"]["bulbs"]][n % 3]
            pygame.draw.circle(s, colour, (int(x), int(y) + 3), 3 if (tick // 30 + n) % 5 else 2)
        self.shards(s, False)
        self.fist(s)
        self.thrown(s)
        if self.mayhem.flash:
            s.scroll(4 if self.mayhem.flash % 2 else -4, 0)
        return says
