"""First-time setup and the built-in keyboard."""
import pygame

import art
import games
import me as profile
from art import (BTN, CREAM, DARK, GOLD, INK, ROSE, TEAL, WHITE, WOOD, WOOD_L,
                 center, rect, text)

BUILT_IN = ["pet", "hills", "sunset", "flower"]
LETTERS = ["1234567890", "qwertyuiop", "asdfghjkl'", "zxcvbnm,.?"]
SYMBOLS = ["1234567890", "!?'.,:-_+/"]
PER_PAGE = 6


class Screens:
    """One focusable screen at a time: D-pad moves, confirm presses, touch taps."""

    def __init__(self, me, pictures=None, game_list=None, on_done=None):
        self.me, self.on_done = me, on_done
        self.d = me.data
        self.pictures = profile.find_pictures() if pictures is None else pictures
        self.games = games.installed() if game_list is None else game_list
        self.buttons, self.focus = [], 0
        self.note = ""
        self.typing = None          # field being typed: name, status or pin
        self.entry, self.shift, self.symbols = "", True, False
        self.external = False       # text is coming from another keyboard
        self.picture_at, self.page = -1, 0
        self.step = "pin" if (self.d["done"] and self.d["pin"]) else "who"
        if self.step == "pin":
            self.open_keyboard("pin")

    # ---- keyboard ---------------------------------------------------------
    def open_keyboard(self, field):
        self.typing, self.focus, self.external = field, 0, False
        self.entry = "" if field == "pin" else self.d[field]
        self.shift, self.symbols = not self.entry, False

    def limit(self):
        return {"name": profile.NAME_MAX, "status": profile.STATUS_MAX, "pin": 4}[self.typing]

    def type(self, chars):
        for c in chars:
            ok = c.isdigit() if self.typing == "pin" else c in art.FONT
            if ok and len(self.entry) < self.limit():
                self.entry += c
                self.shift = False

    def finish_typing(self, keep=True):
        field, value = self.typing, self.entry.strip()
        if field == "pin":
            if not keep:
                self.typing = None
                if self.step == "pin":
                    self.close()
                return
            if len(value) != 4:
                self.note = "A PIN IS 4 DIGITS"
                return
            if self.step == "pin":
                if not self.me.check_pin(value):
                    self.entry, self.note = "", "WRONG PIN"
                    return
                self.step = "who"
            else:
                self.me.set_pin(value)
                self.note = "PIN SET"
        elif keep:
            self.d[field] = value
        self.typing, self.focus = None, 0

    def close(self):
        if self.on_done:
            self.on_done()

    # ---- actions ----------------------------------------------------------
    def act(self, name, arg=None):
        d = self.d
        self.note = ""
        if name == "char":
            self.type(arg)
        elif name == "delete":
            self.entry = self.entry[:-1]
        elif name == "shift":
            self.shift = not self.shift
        elif name == "symbols":
            self.symbols = not self.symbols
        elif name == "typed":
            self.finish_typing()
        elif name == "cancel":
            self.finish_typing(keep=False)
        elif name == "field":
            self.open_keyboard(arg)
        elif name == "picture":
            self.next_picture()
        elif name == "share":
            if arg in d["shared"]:
                d["shared"].remove(arg)
                if arg in d["favorites"]:
                    d["favorites"].remove(arg)
            else:
                d["shared"].append(arg)
        elif name == "favorite" and arg in d["shared"]:
            d["favorites"].remove(arg) if arg in d["favorites"] else d["favorites"].append(arg)
        elif name == "page":
            pages = max(1, (len(self.games) + PER_PAGE - 1) // PER_PAGE)
            self.page = (self.page + arg) % pages
        elif name == "child":
            d["child"] = not d["child"]
        elif name == "passing":
            d["passing"] = not d["passing"]
        elif name == "go":
            if arg == "games" and self.step == "who" and not d["name"]:
                self.note = "TYPE A NAME FIRST"
            elif arg == "open" and d["child"] and not d["pin"]:
                self.note = "CHILD MODE NEEDS A PIN"
            else:
                self.step, self.focus = arg, 0
        elif name == "finish":
            d["done"] = True
            self.me.save()
            self.close()

    def next_picture(self):
        choices = BUILT_IN + self.pictures
        for _ in range(len(choices)):
            self.picture_at = (self.picture_at + 1) % len(choices)
            choice = choices[self.picture_at]
            if choice in BUILT_IN:
                self.d["picture"] = choice
                return
            try:
                self.me.use_picture(choice)
                self.note = choice.name[:28]
                return
            except (pygame.error, OSError, ValueError):
                continue        # not a picture after all

    # ---- input ------------------------------------------------------------
    def move(self, dx, dy):
        self.external = False
        if not self.buttons:
            return
        here = self.buttons[self.focus % len(self.buttons)][0]
        best = None
        for i, (box, _, _) in enumerate(self.buttons):
            ahead = (box.centerx - here.centerx) * dx + (box.centery - here.centery) * dy
            aside = abs((box.centerx - here.centerx) * dy) + abs((box.centery - here.centery) * dx)
            if ahead > 0 and (best is None or ahead + 3 * aside < best[0]):
                best = (ahead + 3 * aside, i)
        if best:
            self.focus = best[1]

    def press(self, button):
        was_external, self.external = self.external, False
        if button == "a" and self.buttons and not was_external:
            _, name, arg = self.buttons[self.focus % len(self.buttons)]
            self.act(name, arg)
        elif self.typing:
            {"b": lambda: self.act("cancel"), "x": lambda: self.act("delete"),
             "y": lambda: self.type(" "), "l": lambda: self.act("shift"),
             "r": lambda: self.act("symbols"), "start": lambda: self.act("typed")
             }.get(button, lambda: None)()
        elif self.step == "games" and button in ("l", "r"):
            self.act("page", 1 if button == "r" else -1)
        elif button == "b":
            back = {"games": "who", "child": "games", "open": "child"}.get(self.step)
            if back:
                self.step, self.focus = back, 0
            elif self.d["done"]:
                self.me.save()
                self.close()

    def tap(self, pos):
        self.external = False
        for i, (box, name, arg) in enumerate(self.buttons):
            if box.collidepoint(pos):
                self.focus = i
                return self.act(name, arg)

    def outside_text(self, chars):
        """Steam's keyboard or a plugged-in one: ours steps aside."""
        if self.typing:
            self.external = True
            self.type(chars)

    # ---- drawing ----------------------------------------------------------
    def button(self, x, y, w, label, color, name, arg=None, h=24, ink=WHITE):
        rect(self.s, x, y, w, h, color, INK)
        center(self.s, x + w // 2, y + (h - 10) // 2, label, ink)
        self.buttons.append((pygame.Rect(x, y, w, h), name, arg))

    def panel(self, x, y, w, h):
        rect(self.s, x, y, w, h, CREAM, INK)
        pygame.draw.rect(self.s, GOLD, (x + 3, y + 3, w - 6, h - 6), 1)

    def draw(self, canvas, my_picture):
        self.s, self.buttons = canvas, []
        canvas.fill(DARK)
        if self.typing:
            self.draw_keyboard()
        else:
            self.panel(64, 24, 512, 352)
            getattr(self, "draw_" + self.step)(my_picture)
        if self.note:
            center(canvas, 320, 384, self.note, CREAM)
        if self.buttons and not self.external:
            box = self.buttons[self.focus % len(self.buttons)][0]
            pygame.draw.rect(canvas, TEAL, box.inflate(6, 6), 3)

    def title(self, number, words):
        rect(self.s, 80, 38, 18, 18, ROSE, INK)
        center(self.s, 89, 42, str(number), WHITE)
        text(self.s, 108, 42, words)
        rect(self.s, 80, 62, 480, 2, GOLD)

    def draw_who(self, my_picture):
        s = self.s
        self.title(1, "WHO ARE YOU?")
        rect(s, 84, 78, 102, 102, WOOD_L, INK)
        s.blit(pygame.transform.scale(my_picture, (96, 96)), (87, 81))
        self.button(84, 190, 102, "PICTURE", WOOD, "picture")
        for n, (label, field) in enumerate((("NAME", "name"), ("STATUS", "status"))):
            y = 80 + n * 56
            text(s, 204, y, label, ROSE)
            self.button(204, y + 14, 356, "", WHITE, "field", field, h=28)
            text(s, 214, y + 23, self.d[field])
        for n, line in enumerate(("ONLY A SMALL COPY OF YOUR PICTURE", "IS KEPT, WITHOUT LOCATION DATA.",
                                  "PICTURES COME FROM YOUR PICTURES", "AND DOWNLOADS FOLDERS.")):
            text(s, 84, 236 + n * 18, line, WOOD)
        self.button(478, 334, 82, "NEXT", TEAL, "go", "games")

    def draw_games(self, _):
        s = self.s
        self.title(2, "WHAT CAN PEOPLE SEE?")
        text(s, 84, 74, "EVERY GAME STARTS PRIVATE.", TEAL)
        text(s, 84, 90, "KEEP VIOLENT AND ADULT GAMES HIDDEN.", ROSE)
        if not self.games:
            center(s, 320, 180, "NO STEAM GAMES FOUND.", WOOD)
        for n, (appid, name) in enumerate(self.games[self.page * PER_PAGE:][:PER_PAGE]):
            y = 112 + n * 32
            shown = "".join(c if c in art.FONT else "?" for c in name)
            text(s, 84, y + 7, shown[:38])
            fav = appid in self.d["favorites"]
            self.button(404, y, 68, "FAV", GOLD if fav else BTN, "favorite", appid, ink=INK if fav else CREAM)
            on = appid in self.d["shared"]
            self.button(482, y, 78, "SHOWN" if on else "HIDDEN", TEAL if on else BTN, "share", appid)
        if len(self.games) > PER_PAGE:
            pages = (len(self.games) + PER_PAGE - 1) // PER_PAGE
            self.button(232, 306, 40, "-", WOOD, "page", -1)
            center(s, 320, 313, f"{self.page + 1}/{pages}")
            self.button(368, 306, 40, "+", WOOD, "page", 1)
        self.button(84, 334, 82, "BACK", WOOD, "go", "who")
        self.button(478, 334, 82, "NEXT", TEAL, "go", "child")

    def draw_child(self, _):
        s = self.s
        self.title(3, "IS A CHILD USING THIS?")
        for n, line in enumerate(("A PARENT PIN LOCKS THESE SETUP", "SCREENS. CHILD MODE KEEPS STRANGERS",
                                  "BLURRED. BOTH ARE OPTIONAL.")):
            text(s, 84, 84 + n * 18, line)
        on = self.d["child"]
        self.button(170, 164, 300, "CHILD MODE: " + ("ON" if on else "OFF"), ROSE if on else BTN, "child", h=32)
        self.button(170, 208, 300, "CHANGE PIN" if self.d["pin"] else "SET PIN", TEAL, "field", "pin", h=32)
        self.button(84, 334, 82, "BACK", WOOD, "go", "games")
        self.button(478, 334, 82, "NEXT" if self.d["pin"] else "SKIP", TEAL, "go", "open")

    def draw_open(self, _):
        s = self.s
        self.title(4, "OPEN THE CAFE")
        on = self.d["passing"]
        text(s, 84, 87, "PASSING")
        self.button(482, 80, 78, "ON" if on else "OFF", TEAL if on else BTN, "passing")
        for n, line in enumerate(("PASSING IS NOT BUILT YET. YOUR CHOICE", "IS SAVED FOR WHEN IT IS.", "",
                                  "STRANGERS START BLURRED.")):
            text(s, 84, 124 + n * 18, line, WOOD)
        self.button(84, 334, 82, "BACK", WOOD, "go", "child")
        self.button(416, 334, 144, "OPEN CAFE", TEAL, "finish")

    def draw_keyboard(self):
        s = self.s
        self.panel(72, 30, 496, 92)
        title = {"name": "NAME", "status": "STATUS", "pin": "PARENT PIN"}[self.typing]
        text(s, 90, 44, title, ROSE)
        center(s, 520, 44, f"{len(self.entry)}/{self.limit()}", WOOD)
        rect(s, 90, 62, 460, 44, WHITE, INK)
        shown = "*" * len(self.entry) if self.typing == "pin" else self.entry
        k = 3 if art.width(shown, 3) < 430 else 2
        text(s, 102, 76, shown + "_", k=k)
        if self.external:
            center(s, 320, 180, "TYPING FROM YOUR KEYBOARD.", CREAM)
            center(s, 320, 204, "ENTER: DONE   ESC: CANCEL", CREAM)
            center(s, 320, 228, "OR TAP HERE FOR OURS.", GOLD)
            self.buttons.append((pygame.Rect(150, 170, 340, 80), "noop", None))
            return
        self.panel(30, 138, 580, 232)
        pin = self.typing == "pin"
        rows = ["123", "456", "789", "0"] if pin else (SYMBOLS if self.symbols else LETTERS)
        for j, row in enumerate(rows):
            left = 320 - (len(row) * 55 - 6) // 2
            for i, ch in enumerate(row):
                ch = ch.upper() if self.shift and not self.symbols else ch
                self.button(left + i * 55, 150 + j * 36, 49, ch, WHITE, "char", ch, h=30, ink=INK)
        y = 300
        if not pin:
            self.button(48, y, 104, "SHIFT", GOLD if self.shift else WOOD, "shift", h=30)
            self.button(158, y, 104, "ABC" if self.symbols else "SYMBOLS", WOOD, "symbols", h=30)
            self.button(268, y, 159, "SPACE", WHITE, "char", " ", h=30, ink=INK)
        self.button(433, y, 79, "DELETE", ROSE, "delete", h=30)
        self.button(518, y, 74, "DONE", TEAL, "typed", h=30)
        center(s, 320, 340, "TOUCH, D-PAD OR A REAL KEYBOARD")
        center(s, 320, 354, "STEAM + X: STEAM'S KEYBOARD", WOOD)
