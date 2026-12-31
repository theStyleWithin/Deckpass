"""BUTTON MAP: a drawing of each kind of controller, with what every button does in this game.

The drawings are our own simple shapes. What the labels say follows your CONTROLLER settings.
"""
import pygame

import art
import pads
from art import BTN, CREAM, DARK, GOLD, INK, TEAL, WHITE, WOOD, WOOD_L, center, rect, text
from ui import View

TABS = (("xbox", "XBOX"), ("playstation", "PLAYSTATION"), ("nintendo", "NINTENDO"),
        ("deck", "STEAM DECK"), ("keyboard", "KEYBOARD"))
PARTS = (("main", "MAIN"), ("foot", "ON FOOT"), ("seat", "SEATED"), ("chess", "CHESS"), ("arrange", "CUSTOM"),
         ("kitchen", "KITCHEN"), ("pottery", "POTTERY"), ("sky", "SKY"), ("activity", "BOOK"), ("journal", "DATES"),
         ("music", "MUSIC"), ("closet", "CLOSET"), ("menus", "MENUS"))
# what each thing does in each part of the game; anything not named is not used there
DOES = {
    "main": {"a": "PRESS WHAT IS LIT", "x": "GUEST BOOK", "y": "CAMERA", "start": "CUSTOM",
             "ls_move": "MOVE THE HIGHLIGHT", "dpad": "MOVE THE HIGHLIGHT", "ls": "PICK SOMEONE UP", "back": "HIDE OR SHOW MENU"},
    "foot": {"a": "JUMP", "b": "STOP PICKING", "start": "CUSTOM", "x": "USE, PUNCH; HOLD: RUN", "y": "CHANGE THE CAMERA",
             "l": "LEFT FIST (FREE:DOWN)", "r": "RIGHT FIST (FREE: UP)", "ls_move": "WALK", "rs_move": "LOOK AROUND",
             "dpad": "PICK ANOTHER OFFER", "rs": "LEVEL THE FREE VIEW"},
    "seat": {"a": "PRESS WHAT IS LIT", "b": "STAND UP", "y": "CHANGE THE CAMERA",
             "ls_move": "PICK FROM THE MENU", "rs_move": "LOOK AROUND", "dpad": "PICK FROM THE MENU"},
    "chess": {"start": "LEAVE THE BOARD", "a": "PICK / PUT A PIECE", "b": "LET GO, THEN BACK", "x": "TAKE BACK",
              "ls_move": "MOVE ON THE BOARD", "dpad": "MOVE ON THE BOARD"},
    "arrange": {"a": "PICK UP, PUT DOWN", "b": "CANCEL, THEN DONE", "x": "STORE", "y": "PAINT", "l": "TAB/TURN BACK",
                "r": "TAB/TURN ON", "start": "DONE", "back": "NEXT PIECE (CAFE)", "ls": "UNDO", "rs": "MIRROR (CAFE)",
                "ls_move": "MOVE IT", "dpad": "MOVE IT"},
    "kitchen": {"a": "JUMP; CUSTOM: PICK UP", "b": "STOP; CUST: BACK OUT", "x": "USE, HIT; CUST: STORE",
                "y": "CAMERA; CUSTOM: PAINT", "l": "FIST; CUST: LAST/TURN", "r": "FIST; CUST: NEXT/TURN",
                "start": "CUSTOM, OR DONE", "ls_move": "WALK; MOVE A PIECE", "rs_move": "LOOK AROUND",
                "dpad": "PICK ANOTHER OFFER", "rs": "LEVEL THE FREE VIEW"},
    "pottery": {"a": "NEXT; PAINTING: PAINT", "b": "BACK", "x": "UNDO; RUB OUT; PEEL", "y": "SHAPES, BRUSH; SPACE",
                "l": "SHORTER; LAST COLOUR", "r": "TALLER; NEXT COLOUR", "lt": "SMOOTH THE CLAY", "rt": "NEXT STEP",
                "start": "LEAVE; NAMING: DONE", "ls_move": "MOULD; MOVE BRUSH", "dpad": "MOULD; MOVE BRUSH"},
    "sky": {"a": "STOP LOOKING", "b": "STOP LOOKING", "start": "STOP LOOKING", "ls_move": "AIM", "rs_move": "AIM",
            "dpad": "AIM"},
    "menus": {"a": "PRESS WHAT IS LIT", "b": "BACK", "start": "BACK", "x": "CARD: BLOCK, TWICE",
              "y": "A VISIT: WALK IN", "l": "LESS, OR ONE BACK", "r": "MORE, OR ONE ON",
              "ls_move": "MOVE THE HIGHLIGHT", "dpad": "MOVE THE HIGHLIGHT"},
    "activity": {"a": "PRESS WHAT IS LIT", "b": "CLOSE", "x": "CLOSE; STICKER: BACK", "y": "NEXT BUTTON",
                 "l": "PAGE OR TAB BACK", "r": "PAGE OR TAB ON", "start": "CLOSE", "ls_move": "MOVE THE HIGHLIGHT",
                 "dpad": "MOVE THE HIGHLIGHT"},
    "journal": {"a": "PRESS WHAT IS LIT", "b": "BACK", "l": "PAGE OR MONTH BACK", "r": "PAGE OR MONTH ON",
                "start": "BACK", "ls_move": "MOVE THE HIGHLIGHT", "dpad": "MOVE THE HIGHLIGHT"},
    "music": {"a": "PRESS WHAT IS LIT", "b": "BACK", "x": "REMOVE SONG",
              "l": "PAGE BACK", "r": "PAGE ON", "start": "CLOSE THE PLAYER", "ls_move": "MOVE THE HIGHLIGHT",
              "dpad": "MOVE THE HIGHLIGHT"},
    "closet": {"a": "PRESS WHAT IS LIT", "b": "DONE", "l": "TAB BACK", "r": "TAB ON", "start": "DONE",
               "ls_move": "MOVE THE HIGHLIGHT", "dpad": "MOVE THE HIGHLIGHT"},
}
NOT_USED = "NOT USED HERE"
KEYS = (("SPACE, ENTER", "a"), ("ESC", "b"), ("X", "x"), ("Y", "y"), ("Q", "l"), ("E", "r"), ("TAB", "start"),
        ("G", "back"), ("Z", "ls"), ("M", "rs"), ("ARROWS", "dpad"), ("A D, R F", "rs_move"))
MIDDLE = 320


def does(part, kind, place, data):
    """What the button in this place does, in this part of the game, with your settings."""
    nintendo = pads.nintendo_like(data["layout"], kind)
    action = pads.action_of(place, data["binds"], nintendo)
    return DOES[part].get(action, NOT_USED)


def places(kind):
    """Where each part sits in the drawing: (left stick, D-pad, right stick, face buttons)."""
    if kind == "playstation":
        return (282, 210), (260, 162), (358, 210), (382, 162)
    if kind == "deck":
        return (254, 138), (232, 178), (386, 138), (408, 178)
    return (260, 156), (286, 208), (356, 208), (382, 156)


def names(kind):
    labels = pads.LABELS[kind]
    out = dict(zip(("a", "b", "x", "y", "l", "r"), labels))
    out["start"] = pads.START.get(kind, "START")
    out["back"] = {"nintendo": "MINUS", "playstation": "SHARE", "deck": "VIEW"}.get(kind, "BACK")
    out["lt"], out["rt"] = {"xbox": ("LT", "RT"), "nintendo": ("ZL", "ZR")}.get(kind, ("L2", "R2"))
    out["ls"], out["rs"] = ("L3", "R3") if kind in ("playstation", "deck") else ("LS CLICK", "RS CLICK")
    return out


class ButtonMapScreen(View):
    def __init__(self, app, back):
        super().__init__()
        self.app, self.back = app, back
        kind = app.pad_kind()
        self.tab = next((n for n, (k, _) in enumerate(TABS) if k == kind), 0)
        self.part = 0

    def act(self, name, arg=None):
        if name == "close":
            self.app.screen = self.back
        elif name == "tab":
            self.tab = arg % len(TABS)
        elif name == "part":
            self.part = arg % len(PARTS)

    def press(self, button):
        if button == "a":
            View.press(self, button)
        elif button in ("b", "start"):
            self.act("close")
        elif button in ("x", "y"):
            self.act("part", self.part + (1 if button == "y" else -1))
        elif button in ("l", "r"):
            self.act("tab", self.tab + (1 if button == "r" else -1))

    def pad(self, s, kind):
        lx, dp, rx, face = places(kind)
        body = (96, 62, 82)
        if kind == "deck":
            pygame.draw.rect(s, INK, (206, 108, 228, 142), border_radius=28)
            pygame.draw.rect(s, body, (209, 111, 222, 136), border_radius=26)
            rect(s, 276, 122, 88, 62, (30, 40, 60), INK)
            for x in (232, 376):                                    # the trackpads
                rect(s, x, 204, 32, 32, (60, 40, 56), GOLD if x > MIDDLE else INK)
        else:
            shape = ((238, 118), (284, 112), (356, 112), (402, 118), (430, 170), (440, 248), (412, 258),
                     (374, 228), (266, 228), (228, 258), (200, 248), (210, 170))
            pygame.draw.polygon(s, body, shape)
            pygame.draw.polygon(s, INK, shape, 3)
            if kind == "playstation":
                rect(s, 292, 124, 56, 34, (60, 40, 56), INK)
        for x, w in ((230, 46), (364, 46)):                         # shoulder buttons
            pygame.draw.rect(s, INK, (x, 98 if kind != "deck" else 96, w, 14), border_radius=6)
        for x, y in (lx, rx):
            pygame.draw.circle(s, INK, (x, y), 15)
            pygame.draw.circle(s, (70, 56, 72), (x, y), 11)
        rect(s, dp[0] - 5, dp[1] - 15, 10, 30, INK)
        rect(s, dp[0] - 15, dp[1] - 5, 30, 10, INK)
        for x in (MIDDLE - 24, MIDDLE + 16):
            rect(s, x, 190 if kind == "deck" else 166, 9, 6, CREAM, INK)
        labels = pads.LABELS[kind]
        for n, (dx, dy) in enumerate(((0, 15), (15, 0), (-15, 0), (0, -15))):    # bottom right left top
            x, y = face[0] + dx, face[1] + dy
            pygame.draw.circle(s, CREAM, (x, y), 8)
            pygame.draw.circle(s, INK, (x, y), 8, 1)
            if kind != "playstation":
                center(s, x + 1, y - 3, labels[n], INK)
            elif n == 0:
                pygame.draw.line(s, TEAL, (x - 3, y - 3), (x + 3, y + 3), 2)
                pygame.draw.line(s, TEAL, (x + 3, y - 3), (x - 3, y + 3), 2)
            elif n == 1:
                pygame.draw.circle(s, (176, 66, 74), (x, y), 4, 1)
            elif n == 2:
                pygame.draw.rect(s, (150, 80, 140), (x - 3, y - 3, 7, 7), 1)
            else:
                pygame.draw.polygon(s, (60, 130, 80), ((x, y - 4), (x + 4, y + 3), (x - 4, y + 3)), 1)

    def callout(self, s, right, y, at, title, what):
        x = 448 if right else 24
        text(s, x if right else 192 - art.width(title), y, title, WOOD)
        text(s, x if right else 192 - art.width(what), y + 11, what, INK)
        edge = (444, y + 8) if right else (196, y + 8)
        pygame.draw.line(s, WOOD_L, edge, at, 1)
        pygame.draw.circle(s, GOLD, at, 2)

    def diagram(self, s, kind):
        data, call, part = self.app.data, names(kind), PARTS[self.part][0]
        lx, dp, rx, face = places(kind)
        if "rt" in DOES[part]:                                      # the triggers, above the shoulders
            for x in (236, 376):
                pygame.draw.rect(s, INK, (x, 84, 28, 10), border_radius=4)
        self.pad(s, kind)
        here = lambda place: does(part, kind, place, data)
        other = lambda key: DOES[part].get(key, NOT_USED)
        middle = 193 if kind == "deck" else 169
        left = [(call["l"], here("l"), (234, 104)), (call["back"], other("back"), (300, middle)),
                ("LEFT STICK", other("ls_move"), (lx[0] - 12, lx[1])), ("D-PAD", other("dpad"), (dp[0] - 12, dp[1])),
                (call["ls"], other("ls"), (lx[0], lx[1] + 12))]
        if kind == "deck":
            left.append(("LEFT TRACKPAD", "NOT USED", (248, 220)))
        right = [(call["r"], here("r"), (406, 104)), (call["y"], here("y"), (face[0], face[1] - 15)),
                 (call["b"], here("b"), (face[0] + 15, face[1])), (call["a"], here("a"), (face[0], face[1] + 15)),
                 (call["x"], here("x"), (face[0] - 15, face[1])), (call["start"], here("start"), (344, middle)),
                 ("RIGHT STICK", other("rs_move"), (rx[0] + 12, rx[1])), (call["rs"], other("rs"), (rx[0], rx[1] + 12))]
        if "lt" in DOES[part] or "rt" in DOES[part]:     # only the pottery pulls a trigger
            left.insert(0, (call["lt"], other("lt"), (250, 88)))
            right.insert(0, (call["rt"], other("rt"), (390, 88)))
        if kind == "deck":
            right.append(("RIGHT TRACKPAD", "POINTER AND CLICK", (392, 220)))
        for side, entries in ((False, left), (True, right)):
            step = 260 // max(len(entries), 6)
            for n, (title, what, at) in enumerate(entries):
                self.callout(s, side, 70 + n * step, at, title, what)

    def draw(self, s):
        self.s, self.buttons = s, []
        rect(s, 0, 0, 640, 400, DARK)
        rect(s, 8, 6, 624, 388, CREAM, INK)
        for y, rows, picked, name in ((12, TABS, self.tab, "tab"), (34, PARTS, self.part, "part")):
            x = 18
            for n, (_, label) in enumerate(rows):
                wide = art.width(label) + (22 if name == "tab" else 4)
                self.button(x, y, wide, label, (TEAL if name == "tab" else WOOD) if n == picked else BTN, name, n, h=20)
                x += wide + (6 if name == "tab" else 1)
        rect(s, 18, 58, 604, 2, GOLD)
        kind, part = TABS[self.tab][0], PARTS[self.part][0]
        if kind == "keyboard":
            rows = [(key, DOES[part][what]) for key, what in KEYS
                    if what in DOES[part]]
            if part in ("foot", "kitchen"):             # out walking, the arrows walk and do not pick
                rows = [("ARROWS, W S", DOES[part]["ls_move"])] + [r for r in rows if r[0] != "ARROWS"]
            rows += [("CLICK", "PRESS WHAT YOU POINT AT")]
            for n, (key, what) in enumerate(rows):
                text(s, 150, 72 + n * 19, key, WOOD)
                text(s, 290, 72 + n * 19, what, INK)
        else:
            drawing = pygame.Surface((640, 340), pygame.SRCALPHA)
            self.diagram(drawing, kind)
            s.blit(drawing, (0, 16))
        a, x, y, l, r = (self.app.button_name(n) for n in "axylr")
        text(s, 24, 362, f"{l} AND {r}: CONTROLLER", WOOD)
        text(s, 24, 376, f"{x} AND {y}: PART OF THE GAME", WOOD)
        self.button(528, 362, 92, "CLOSE", WOOD, "close")
        self.outline(WHITE)
