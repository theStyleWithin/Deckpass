"""The passport: blank pages you turn. Whatever you unlock turns into a sticker, and you put it where you like.

Stickers come from achievements, the cafe's stamps and the constellations. Where each one is stays on this
device and is never shared.
"""
import math

import pygame

import art
import awards
import porch_sky
import recipes
from art import CREAM, GOLD, INK, ROSE, TEAL, WHITE, WOOD, WOOD_L, BTN, center, rect, text

PAGES = ("THE CAFE", "PATIO AND CHESS", "MISCHIEF", "KITCHEN AND POTTERY", "THE SKY", "ACHIEVEMENTS",
         "MY PAGE", "ANOTHER PAGE")
PAPER = pygame.Rect(112, 80, 416, 206)
WIDE, HIGH = 56, 44             # a sticker
TRAY, TRAY_Y = 6, 299           # how many wait in view, and where
NUDGE, TURN = 8, 10             # pixels a press moves a held sticker; frames a page takes to turn
GLIDE = 0.55                    # how much of the way to the pointer a held sticker comes each frame
PAPER_WHITE, RULE = (250, 242, 224), (226, 212, 184)

# the word on each sticker
CAFE_WORDS = {"hello": "HELLO", "regular": "AGAIN", "five": "USUAL", "crowd": "CROWD", "town": "TOWN",
              "legend": "LEGEND", "busy": "BUSY", "full": "FULL", "crossplay": "CROSS", "name": "NAMED",
              "buy": "NEW", "paint": "PAINT", "style": "STYLE", "layout": "SAVED", "hire": "HIRED",
              "upgrade": "LEVEL", "maxed": "TOP", "dish": "CHEF", "menu": "MENU", "tunes": "TUNES"}
LADDER_WORDS = {"glass": "GLASS", "cups": "CUPS", "punch": "PUNCH", "lift": "LIFT", "bounce": "HOP",
                "pat": "PATS", "chess": "CHESS", "win": "WINS", "porch": "PATIO", "view": "VIEW",
                "cook": "BAKE", "stars": "GAZE", "cat": "CAT", "order": "ORDER"}
# cafe stamps whose own words are too long for a sticker
STAMP_WORDS = {"visitor": ("FIRST", "GUEST"), "regular": ("FIRST", "PAL"), "five": ("5X", "PAL"),
               "handheld": ("OTHER", "DEVICE")}
COLOURS = ((196, 92, 104), (78, 142, 140), (214, 150, 66), (122, 104, 168), (104, 146, 88), (170, 108, 74))


def catalogue():
    """{id: (what is written on it, its full name, colour, constellation or None)}, in tray order."""
    out = {}
    for n, (key, title, _) in enumerate(awards.AWARDS):
        ladder = next((k for k, *_ in awards.LADDERS for step in awards.STEPS if key == f"{k}{step}"), None)
        if ladder:
            words = LADDER_WORDS.get(ladder, ladder.upper()[:5]), key[len(ladder):] + "X"
            colour = COLOURS[list(LADDER_WORDS).index(ladder) % len(COLOURS)]
        elif key.startswith("sky"):
            words, colour = ("SKY", key[3:]), (60, 72, 134)
        else:
            words, colour = (CAFE_WORDS.get(key, key.upper()[:6]), ""), COLOURS[n % len(COLOURS)]
        out["a:" + key] = words, title, colour, None
    for key, first, second in recipes.STAMPS:
        out["s:" + key] = STAMP_WORDS.get(key, (first, second)), f"{first} {second}", ROSE, None
    for figure in porch_sky.FIGURES:
        out["c:" + figure[0]] = ("", ""), figure[1], (34, 42, 86), figure
    return out


CATALOGUE = catalogue()
_made = {}


def picture(key):
    """The sticker itself: a white cut edge, then its colour, then its words or its stars."""
    if key not in _made:
        (first, second), _, colour, figure = CATALOGUE[key]
        s = pygame.Surface((WIDE, HIGH), pygame.SRCALPHA)
        pygame.draw.rect(s, INK, (0, 0, WIDE, HIGH), border_radius=9)
        pygame.draw.rect(s, WHITE, (1, 1, WIDE - 2, HIGH - 2), border_radius=8)
        pygame.draw.rect(s, colour, (4, 4, WIDE - 8, HIGH - 8), border_radius=6)
        if figure:
            stars, joins = figure[4], figure[5]
            xs, ys = [a for a, _ in stars], [b for _, b in stars]
            k = min((WIDE - 16) / max(1, max(xs) - min(xs)), (HIGH - 16) / max(1, max(ys) - min(ys)))
            points = [(round(WIDE / 2 + (a - (min(xs) + max(xs)) / 2) * k),
                       round(HIGH / 2 + (b - (min(ys) + max(ys)) / 2) * k)) for a, b in stars]
            for a, b in joins:
                pygame.draw.line(s, (150, 168, 232), points[a], points[b], 1)
            for x, y in points:
                s.fill((255, 244, 206), (x - 1, y - 1, 3, 3))
        else:
            if key.startswith("a:"):            # achievements carry a little gold star
                cx, cy = WIDE // 2, 10
                points = [(cx + math.cos(i * math.pi / 5 - math.pi / 2) * (5 if i % 2 == 0 else 2),
                           cy + math.sin(i * math.pi / 5 - math.pi / 2) * (5 if i % 2 == 0 else 2)) for i in range(10)]
                pygame.draw.polygon(s, GOLD, points)
                lines = [(first, 17), (second, 29)] if second else [(first, 23)]
            else:
                lines = [(first, 11), (second, 25)]
            for words, y in lines:
                center(s, WIDE // 2, y, words, INK if words == "" else CREAM)
        _made[key] = s
    return _made[key]


class Passport:
    """The open book inside the guest book's PASSPORT tab."""

    def __init__(self, screen):
        self.screen, self.page, self.shelf = screen, 0, 0
        self.held, self.where, self.pulled = None, PAPER.center, None
        self.turned = None          # (tick it started, which way)
        self.shown = PAPER.center   # where the held sticker is drawn: it glides after `where`
        self.grip, self.dragged = (0, 0), False      # pointer to sticker middle; has the mouse moved it?

    # ---- what there is -----------------------------------------------------
    @property
    def data(self):
        return self.screen.app.data

    def earned(self):
        d = self.data
        have = {"a:" + k for k in d["awards"]} | {"s:" + k for k in d["stamps"]} | {"c:" + k for k in d["sky"]}
        return [k for k in CATALOGUE if k in have]

    def waiting(self):
        return [k for k in self.earned() if k not in self.data["stickers"]]

    # ---- doing things ------------------------------------------------------
    def pick(self, key, at=None):
        self.held = key
        spot = self.data["stickers"].get(key)
        self.where = at or (spot and spot[0] == self.page and (PAPER.x + spot[1], PAPER.y + spot[2])) or PAPER.center
        self.shown, self.pulled, self.grip, self.dragged = self.where, None, (0, 0), False

    def under(self, pos):
        """The middle of the held sticker when the pointer is here."""
        return pos[0] + self.grip[0], pos[1] + self.grip[1]

    @property
    def dragging(self):
        return bool(self.held and self.pulled)

    def place(self, at=None):
        if not self.held:
            return
        x, y = at or self.where
        x = int(min(PAPER.w - WIDE // 2, max(WIDE // 2, x - PAPER.x)))
        y = int(min(PAPER.h - HIGH // 2, max(HIGH // 2, y - PAPER.y)))
        stickers = self.data["stickers"]
        stickers.pop(self.held, None)               # the last one put down lies on top
        stickers[self.held] = [self.page, x, y]
        self.held = None
        self.screen.app.save()

    def put_back(self):
        """Off the page and into the tray again."""
        if self.held and self.data["stickers"].pop(self.held, None) is not None:
            self.screen.app.save()
        self.held = None

    def cancel(self):
        self.held = None                            # it was never taken from where it lay

    def turn(self, by):
        self.page = (self.page + by) % len(PAGES)
        self.turned = self.screen.app.tick, by

    def act(self, name, arg):
        if name == "leaf":
            self.turn(arg)
        elif name == "shelf":
            self.shelf += arg
        elif name == "peel":
            self.pick(arg)
        elif name == "put_back":
            self.put_back()

    # ---- hands -------------------------------------------------------------
    def move(self, dx, dy):
        """A held sticker is pushed about; past the side of the page it takes the page with it."""
        x, y = self.where[0] + dx * NUDGE, self.where[1] + dy * NUDGE
        if x < PAPER.left or x > PAPER.right:
            self.turn(dx)
            x = PAPER.right - WIDE // 2 if x < PAPER.left else PAPER.left + WIDE // 2
        self.where = x, min(PAPER.bottom - HIGH // 2, max(PAPER.top + HIGH // 2, y))

    def press(self, button):
        if button == "a":
            self.place()
        elif button == "b":
            self.cancel()
        elif button == "x":
            self.put_back()
        elif button in ("l", "r"):
            self.turn(1 if button == "r" else -1)

    def tap(self, pos):
        i = self.screen.at(pos)
        if PAPER.collidepoint(self.under(pos)):
            self.place(self.under(pos))
        elif i is not None:
            _, name, arg = self.screen.buttons[i]
            if name in ("tab", "close"):
                self.cancel()
                self.screen.act(name, arg)
            elif name in ("leaf", "put_back"):
                self.act(name, arg)

    def hover(self, pos):
        if self.pulled and math.dist(pos, self.pulled) > 3:
            self.dragged = True
        self.where = self.under(pos)

    def grab(self, pos, middle=None):
        """The mouse or a finger took hold, at pos, of a sticker whose middle is at `middle`."""
        middle = middle or pos
        self.grip = middle[0] - pos[0], middle[1] - pos[1]        # it does not jump to the pointer
        self.pulled, self.dragged = pos, False
        self.where = self.shown = middle

    def release(self):
        """Letting go of a drag: on the page it sticks, on the tray it goes back, elsewhere nothing changes.
        A click that never moved leaves it in hand, to be clicked into place."""
        if self.held and self.pulled and self.dragged:
            x, y = self.where
            if PAPER.collidepoint(x, y):
                self.place(self.where)
            elif y >= TRAY_Y - 6:
                self.put_back()
            else:
                self.cancel()
        self.pulled = None

    # ---- drawing -----------------------------------------------------------
    def draw(self, s):
        screen, got, waiting = self.screen, self.earned(), self.waiting()
        screen.button(112, 58, 28, "<", TEAL, "leaf", -1, h=18)
        screen.button(500, 58, 28, ">", TEAL, "leaf", 1, h=18)
        center(s, 320, 63, f"{PAGES[self.page]}  {self.page + 1}/{len(PAGES)}", WOOD)

        since = screen.app.tick - self.turned[0] if self.turned else TURN
        paper = PAPER.copy()
        if 0 <= since < TURN:               # the leaf swings over from the side you turned to
            paper.w = max(8, PAPER.w * (since + 1) // TURN)
            paper.x = PAPER.right - paper.w if self.turned[1] > 0 else PAPER.left
        rect(s, PAPER.x, PAPER.y, PAPER.w, PAPER.h, RULE, INK)
        rect(s, paper.x, paper.y, paper.w, paper.h, PAPER_WHITE, INK)
        pygame.draw.rect(s, RULE, paper.inflate(-10, -10), 1)
        aimed = None
        if paper.w == PAPER.w:
            for key, spot in self.data["stickers"].items():
                if spot[0] != self.page or key not in got or key == self.held:
                    continue
                box = pygame.Rect(0, 0, WIDE, HIGH)
                box.center = PAPER.x + spot[1], PAPER.y + spot[2]
                box.clamp_ip(PAPER)
                s.blit(picture(key), box)
                if not self.held:
                    screen.spot(box, "peel", key)

        last = max(0, (len(waiting) - 1) // TRAY)
        self.shelf = min(last, max(0, self.shelf))
        if last:
            screen.button(112, TRAY_Y + 10, 24, "<", BTN, "shelf", -1, h=20)
            screen.button(504, TRAY_Y + 10, 24, ">", BTN, "shelf", 1, h=20)
        for n, key in enumerate(waiting[self.shelf * TRAY:(self.shelf + 1) * TRAY]):
            box = pygame.Rect(145 + n * 59, TRAY_Y, WIDE, HIGH)
            if key != self.held:
                s.blit(picture(key), box)
                if not self.held:
                    screen.spot(box, "peel", key)
        if not got:
            center(s, 320, 180, "UNLOCK SOMETHING AND ITS STICKER WAITS HERE.", WOOD_L)

        here = screen.focused()
        if self.held:
            self.shown = tuple(a + (b - a) * GLIDE for a, b in zip(self.shown, self.where))
            box = picture(self.held).get_rect(center=(round(self.shown[0]), round(self.shown[1])))
            lift = 6 if self.dragging else 3                  # it casts a longer shadow while carried
            shade = pygame.Surface((box.w - 6, box.h - 6), pygame.SRCALPHA)
            pygame.draw.rect(shade, (0, 0, 0, 60), shade.get_rect(), border_radius=8)
            s.blit(shade, (box.x + 3 + lift, box.y + 3 + lift))
            s.blit(picture(self.held), box)
            aimed = self.held
            screen.button(112, 344, 110, "PUT BACK", ROSE, "put_back", h=20)
            key = screen.app.button_name
            text(s, 230, 350, f"{key('a')}: STICK   {key('b')}: CANCEL", WOOD)
        elif here and here[1] == "peel":
            aimed = here[2]
        if aimed:                           # what you are pointing at takes the count's line
            center(s, 320, 289, CATALOGUE[aimed][1], INK)
        else:
            center(s, 320, 289, f"{len(waiting)} TO PLACE    {len(got)} OF {len(CATALOGUE)} EARNED", WOOD)
        if not self.held and got:
            text(s, 112, 350, "PICK A STICKER, THEN A SPOT. ANY PAGE.", WOOD)
