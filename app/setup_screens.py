"""First-time setup and the built-in keyboard."""
import random

import pygame

import art
import avatar
import hd
import looks
import games
import hardware
import pads
from ui import View
import me as profile
from art import (BTN, CREAM, DARK, GOLD, INK, ROSE, TEAL, WHITE, WOOD, WOOD_L,
                 center, rect, text)

BUILT_IN = ["pet", "hills", "sunset", "flower"]
LETTERS = ["1234567890", "qwertyuiop", "asdfghjkl'", "zxcvbnm,.?"]
SYMBOLS = ["1234567890", "!?'.,:-_+/"]
PER_PAGE = 6


class Screens(View):
    """One focusable screen at a time: D-pad moves, confirm presses, touch taps."""

    def __init__(self, me, pictures=None, game_list=None, on_done=None,
                 start="who", unlock=None, trusted=False, prompt=None, others=False,
                 cancel=None, wardrobe=()):
        self.me, self.on_done = me, on_done
        self.wardrobe = wardrobe            # what has been bought, so the maker offers it too
        self.d = me.data
        self.pictures = profile.find_pictures() if pictures is None else pictures
        self.games = games.installed() if game_list is None else game_list
        self.buttons, self.focus = [], 0
        self.machine = {"device": ("DEVICE", hardware.device()), "os": ("OS", hardware.system())}
        self.note = ""
        self.typing = None          # field being typed: name, status or pin
        self.entry, self.shift, self.symbols = "", True, False
        self.external = False       # text is coming from another keyboard
        self.picture_at, self.page = -1, 0
        self.target, self.after = start, unlock
        self.prompt, self.others, self.cancel = prompt, others, cancel
        self.on_set = None           # what to do once a new PIN is chosen
        self.unlocked = not self.d["pin"]
        locked = self.d["pin"] and (unlock or start == "parents" or
                                    (self.d["done"] and me.rule("lock_sharing")))
        locked = locked and not trusted
        self.unlocked = self.unlocked or trusted
        self.step = "pin" if locked else start
        if locked:
            self.open_keyboard("pin")

    def with_pin(self, then):
        """Run something that only a parent may do."""
        if self.unlocked:
            return then()
        self.after = then
        self.open_keyboard("pin")

    # ---- keyboard ---------------------------------------------------------
    def open_keyboard(self, field):
        self.typing, self.focus, self.external, self.aimed = field, 0, False, False
        self.entry = "" if field in ("pin", "note") else self.d[field]
        self.shift, self.symbols = not self.entry, False

    def limit(self):
        if self.typing == "note":
            return self.note_limit
        return {"name": profile.NAME_MAX, "status": profile.STATUS_MAX,
                "cafe": profile.CAFE_MAX, "pin": 4}[self.typing]

    def type(self, chars):
        if not self.typing:                 # DONE and a letter in the same frame
            return
        for c in chars:
            ok = c.isdigit() if self.typing == "pin" else c in art.FONT
            if ok and len(self.entry) < self.limit():
                self.entry += c
                self.shift = False

    def finish_typing(self, keep=True):
        field, value = self.typing, self.entry.strip()
        if not field:
            return
        if field == "note":                 # a line for the calendar, not part of the profile
            if keep and value:
                self.on_note(value)
            self.typing = None
            self.close()
            return
        if field == "pin":
            if not keep:
                self.typing, self.after, self.on_set = None, None, None
                if self.step == "pin":
                    self.close()
                return
            if len(value) != 4:
                self.note = "A PIN IS 4 DIGITS"
                return
            if self.step == "pin" or self.after:
                if not self.me.try_pin(value):
                    wait = self.me.waiting()
                    self.entry, self.note = "", f"WAIT {wait} SECONDS" if wait else "WRONG PIN"
                    return
                self.unlocked, self.typing, self.focus = True, None, 0
                after, self.after = self.after, None
                if self.step == "pin":
                    self.step = self.target
                if after:
                    after()
                return
            self.me.set_pin(value)
            self.unlocked, self.note = True, "PIN SET"
            then, self.on_set = self.on_set, None
            self.typing, self.focus = None, 0
            if then:
                then()
            return
        elif keep:
            self.d[field] = value
        self.typing, self.focus = None, 0

    def store(self):
        """Save the profile. False, with a note, if the disk will not take it."""
        try:
            self.me.save()
        except OSError:
            self.note = "COULD NOT SAVE"
            return False
        return True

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
            if arg == "pin" and d["role"] == "child":
                self.note = "PARENTS CHANGE THEIR OWN PIN"
            elif arg == "pin":
                self.with_pin(lambda: self.open_keyboard("pin"))
            else:
                self.open_keyboard(arg)
        elif name == "device":
            if d["child"] or d["hide_machine"]:
                self.note = "PARENTAL CONTROLS HIDE THIS"
            else:
                d[arg] = not d[arg]
        elif name == "picture":
            self.next_picture()
        elif name == "share":
            if arg in d["shared"]:
                d["shared"].remove(arg)
                if arg in d["favorites"]:
                    d["favorites"].remove(arg)
            else:
                d["shared"].append(arg)
                if games.looks_mature(dict(self.games).get(arg, "")):     # advice only: it stays your choice
                    self.note = "LOOKS VIOLENT OR ADULT: BETTER KEPT HIDDEN"
        elif name == "favorite" and arg in d["shared"]:
            d["favorites"].remove(arg) if arg in d["favorites"] else d["favorites"].append(arg)
        elif name == "page":
            pages = max(1, (len(self.games) + PER_PAGE - 1) // PER_PAGE)
            self.page = (self.page + arg) % pages
        elif name == "child":
            if d["child"]:
                self.with_pin(self.toggle_child)
            else:
                self.child_on(lambda: None)
        elif name == "adult":               # no PIN needed, nothing locked
            if d["child"]:
                self.with_pin(lambda: (self.toggle_child(), self.act("go", self.after_adult())))
            else:
                self.act("go", self.after_adult())
        elif name == "parent_button":
            d["hide_parent"] = not d["hide_parent"]
        elif name == "tick":
            def flip():
                d["role"] = "adult" if d["role"] == "parent" else "parent"
            if d["role"] == "parent" and self.others:
                self.note = "REMOVE THE CHILD PROFILES FIRST"
            elif d["pin"]:
                self.with_pin(flip)
            else:
                flip()
        elif name == "ticked":
            if d["role"] == "parent" and not d["pin"]:
                self.on_set = lambda: self.act("go", "open")
                self.open_keyboard("pin")
            else:
                self.act("go", "open")
        elif name == "kid":
            if self.others:
                self.note = "ADD A CHILD UNDER FAMILY"
            elif d["child"]:
                self.act("go", "open")
            else:
                self.child_on(lambda: self.act("go", "open"))
        elif name == "passing":
            self.with_pin(lambda: d.update(passing="off" if d["passing"] != "off" else "always"))
        elif name == "rule":
            if d["child"]:
                self.note = "TURN OFF CHILD MODE FIRST"
            else:
                d[arg] = not d[arg]
        elif name == "cheats_ok":           # a parent may let a child cheat; never use mods
            self.with_pin(lambda: d.update(cheats_ok=not d["cheats_ok"]))
        elif name == "punch_ok":            # slapstick, but a parent's call for a child
            self.with_pin(lambda: d.update(punch_ok=not d["punch_ok"], rough=True))
        elif name == "simulated":           # only a parent, and only for this account
            self.with_pin(lambda: d.update(simulated=not d["simulated"]))
        elif name == "mode":
            d["passing"] = arg
        elif name == "hour":
            end, step = arg
            d["hours"][end] = (d["hours"][end] + step) % 24
        elif name == "blocks":
            self.step, self.focus, self.page = arg, 0, 0
        elif name == "unblock":
            d["blocked"] = [b for b in d["blocked"] if b["id"] != arg]
            self.page = 0
        elif name == "unban":
            d["blocked_games"] = [g for g in d["blocked_games"] if g != arg]
            self.page = 0
        elif name == "more":
            self.page = (self.page + (arg or 1)) % max(1, (len(d["blocked_games" if self.step == "banned" else "blocked"]) + PER_PAGE - 1) // PER_PAGE)
        elif name == "save":
            if not d["pin"]:
                self.note = "SET A PIN FIRST"
                self.open_keyboard("pin")
                return
            if self.store():
                self.close()
        elif name == "go":
            if arg == "games" and self.step == "who" and not d["name"]:
                self.note = "TYPE A NAME FIRST"
            elif arg == "child" and d["role"] == "child":
                self.step, self.focus = "open", 0
            elif arg == "open" and d["child"] and not d["pin"]:
                self.note = "CHILD MODE NEEDS A PIN"
            else:
                self.step, self.focus = arg, 0
        elif name == "maker":
            if not looks.clean(d["avatar"]):    # start from someone, not a blank
                self.surprise()
            self.step, self.focus = "look", 0
        elif name == "change":
            key, by = arg
            have = [v for v in range(len(looks.PARTS[key][3])) if looks.has(self.wardrobe, key, v)]
            now = d["avatar"].get(key, 0)
            step = have.index(now) if now in have else 0
            d["avatar"] = {**d["avatar"], key: have[(step + by) % len(have)]}
        elif name == "surprise":
            self.surprise()
        elif name == "abandon":
            self.cancel()
        elif name == "finish":
            was, d["done"] = d["done"], True
            if self.store():
                self.close()
            else:
                d["done"] = was

    def child_on(self, then):
        """Child mode never runs without a PIN, or anyone could switch it off."""
        def done():
            self.toggle_child()
            then()

        if self.d["pin"]:
            return self.with_pin(done)
        self.on_set = done
        self.open_keyboard("pin")

    def toggle_child(self):
        d = self.d
        d["child"] = not d["child"]
        if d["child"]:
            d["before_child"] = {name: d[name] for name in profile.STRICT}
            d.update({name: True for name in profile.STRICT})
        else:       # give an adult back the settings they had, not the strict ones
            normal = profile.blank()
            d.update({name: bool(d["before_child"].get(name, normal[name])) for name in profile.STRICT})
            d["before_child"] = {}

    def surprise(self):
        self.d["avatar"] = avatar.from_id(random.random())

    def after_adult(self):
        """Once set up, the parent question is remembered rather than asked again."""
        return "open" if self.d["done"] else "tick"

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
    button_name = None      # set by the game while a controller is in use
    aimed = False           # have the arrows or D-pad moved to a key since the last typed letter?

    def move(self, dx, dy):
        self.external, self.aimed = False, True
        super().move(dx, dy)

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
        elif button == "start":                     # START is BACK, as in every other menu
            self.press("b")
        elif self.step == "games" and button in ("l", "r"):
            self.act("page", 1 if button == "r" else -1)
        elif self.step in ("blocks", "banned") and button in ("l", "r"):
            self.act("more", 1 if button == "r" else -1)
        elif button == "b" and self.step == "look":
            self.step, self.focus = "who", 0
        elif button == "b" and self.step in ("blocks", "banned"):
            self.act("blocks", "parents")
        elif button == "b" and self.step == "parents":
            self.close()                    # leave without saving
        elif button == "b":
            back = {"games": "who", "child": "games", "tick": "child",
                    "open": "games" if self.d["role"] == "child" else "child"}.get(self.step)
            if back:
                self.step, self.focus = back, 0
            elif self.d["done"] and not self.d["name"]:
                self.note = "TYPE A NAME FIRST"
            elif self.d["done"] and self.store():
                self.close()

    def tap(self, pos):
        self.external = False
        super().tap(pos)

    def outside_text(self, chars):
        """Steam's keyboard or a plugged-in one: ours steps aside."""
        if self.typing:
            self.external, self.aimed = True, False
            self.type(chars)

    # ---- drawing ----------------------------------------------------------
    def panel(self, x, y, w, h):
        rect(self.s, x, y, w, h, CREAM, INK)
        pygame.draw.rect(self.s, GOLD, (x + 3, y + 3, w - 6, h - 6), 1)

    def draw(self, canvas, my_picture):
        self.s, self.buttons = canvas, []
        if art.HD and art.menu_backdrop:
            canvas.fill((0, 0, 0, 0))
            art.behind = art.menu_backdrop()
        else:
            canvas.fill(DARK)
        if self.typing:
            self.draw_keyboard()
        elif self.step == "parents":
            self.draw_parents()
        else:
            self.panel(64, 24, 512, 352)
            getattr(self, "draw_" + self.step)(my_picture)
        if self.note:
            center(canvas, 320, 384, self.note, CREAM)
        if not self.external:
            self.outline()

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
        self.button(84, 185, 102, "PICTURE", WOOD, "picture")
        self.button(84, 215, 102, "MY VISITOR", TEAL, "maker")
        text(s, 84, 316, "YOUR CARD ALSO SAYS WHAT YOU PLAY ON:", ROSE)
        for n, (label, field) in enumerate((("NAME", "name"), ("STATUS", "status"),
                                             ("CAFE NAME", "cafe"))):
            y = 80 + n * 56
            text(s, 204, y, label, ROSE)
            self.button(204, y + 14, 356, "", WHITE, "field", field, h=28)
            if field == "cafe" and not self.d[field]:
                text(s, 214, y + 23, profile.CAFE_NAME, WOOD_L)
            else:
                text(s, 214, y + 23, "".join(c if c in art.FONT else "?" for c in self.d[field]))
        for n, line in enumerate(("ONLY A SMALL COPY OF YOUR PICTURE", "IS KEPT, WITHOUT LOCATION DATA.",
                                  "PICTURES COME FROM YOUR PICTURES", "AND DOWNLOADS FOLDERS.")):
            text(s, 84, 246 + n * 16, line, WOOD)
        locked = self.d["child"] or self.d["hide_machine"]
        for x, w, part in ((84, 176, "device"), (268, 200, "os")):
            title, value = self.machine[part]
            on = self.d[part] and not locked
            self.button(x, 334, w, f"{title}: {value if on else 'HIDDEN'}", TEAL if on else BTN, "device", part)
        self.button(478, 334, 82, "NEXT", TEAL, "go", "games")
        if self.cancel:
            self.button(474, 36, 86, "CANCEL", ROSE, "abandon")

    def draw_look(self, _):
        s = self.s
        mine = self.d["avatar"]
        center(s, 320, 36, "MAKE YOUR VISITOR", WOOD)
        rect(s, 76, 52, 168, 230, (62, 38, 52), INK)
        figure = hd.made(("maker", tuple(mine.values())), lambda: avatar.figure(mine, device=True))
        big = pygame.transform.scale(figure, (figure.get_width() * 4, figure.get_height() * 4))
        pygame.draw.ellipse(s, (34, 20, 30), (110, 252, 100, 18))
        s.blit(big, (160 - big.get_width() // 2, 62))
        center(s, 160, 292, "THIS IS WHO WALKS INTO", WOOD)
        center(s, 160, 306, "OTHER PEOPLE'S CAFES.", WOOD)
        colours = {"skin": avatar.SKINS, "colour": avatar.HAIR_COLOURS, "eyes": avatar.EYES,
                   "top": avatar.CLOTHES, "legs": avatar.CLOTHES}
        names = {"hair": avatar.HAIR, "hat": avatar.HATS}
        for n, (key, label, _) in enumerate(looks.CHOICES[:len(looks.BASIC)]):
            y = 52 + n * 34
            rect(s, 254, y, 306, 28, (250, 240, 214), INK)
            text(s, 260, y + 10, label, ROSE)
            self.button(360, y + 3, 24, "<", WOOD, "change", (key, -1))
            self.button(532, y + 3, 24, ">", WOOD, "change", (key, 1))
            if key in names:
                center(s, 458, y + 10, names[key][mine[key]], INK)
            else:
                word = f"TONE {mine[key] + 1}" if key == "skin" else looks.PARTS[key][3][mine[key]]
                rect(s, 458 - art.width(word) // 2 - 10, y + 7, 14, 14, colours[key][mine[key]], INK)
                center(s, 468, y + 10, word, INK)
        center(s, 160, 330, "MORE IN THE CLOSET.", ROSE)
        self.button(254, 340, 148, "SURPRISE ME", WOOD, "surprise")
        self.button(412, 340, 148, "DONE", TEAL, "go", "who")

    def draw_games(self, _):
        s = self.s
        self.title(2, "WHAT CAN PEOPLE SEE?")
        text(s, 84, 74, "EVERY GAME STARTS PRIVATE.", TEAL)
        text(s, 84, 90, "KEEP VIOLENT AND ADULT GAMES HIDDEN.", ROSE)
        if not self.games:
            center(s, 320, 180, "NO STEAM GAMES FOUND.", WOOD)
        for n, (appid, name) in enumerate(self.games[self.page * PER_PAGE:][:PER_PAGE]):
            y = 112 + n * 32
            text(s, 84, y + 7, art.fit(name, 38))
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
        self.title(3, "WHO WILL PLAY?")
        child = self.d["child"]
        self.button(170, 84, 300, "I'M AN ADULT", BTN if child else TEAL, "adult", h=36)
        center(s, 320, 126, "EVERYTHING STAYS YOUR CHOICE.", WOOD)
        self.button(170, 152, 300, "A CHILD WILL PLAY", ROSE if child else BTN, "kid", h=36)
        center(s, 320, 194, "PICK A PIN, AND CHILD MODE IS ON.", WOOD)
        rect(s, 170, 220, 300, 2, GOLD)
        center(s, 320, 232, "OPTIONAL: A PIN LOCKS SETTINGS.", WOOD)
        self.button(220, 254, 200, "CHANGE PIN" if self.d["pin"] else "SET PIN", WOOD, "field", "pin", h=28)
        if self.d["done"] and not child and self.d["role"] != "child":
            parent = self.d["role"] == "parent"
            self.button(180, 290, 280, f"PARENT OR GUARDIAN: {'YES' if parent else 'NO'}", BTN, "go", "tick", h=22)
            if not parent:          # only someone with nobody to look after can put it away
                hidden = self.d["hide_parent"]
                self.button(180, 318, 280, f"PARENT BUTTON: {'HIDDEN' if hidden else 'SHOWN'}",
                            TEAL if hidden else BTN, "parent_button", h=22)
        self.button(84, 334, 82, "BACK", WOOD, "go", "games")

    def draw_tick(self, _):
        s = self.s
        text(s, 84, 42, "ONE MORE THING")
        rect(s, 80, 62, 480, 2, GOLD)
        on = self.d["role"] == "parent"
        self.button(144, 92, 352, "     I'M A PARENT OR GUARDIAN", WHITE, "tick", h=40, ink=INK)
        rect(s, 154, 98, 28, 28, WHITE, INK)
        if on:
            pygame.draw.lines(s, TEAL, False, [(160, 112), (166, 119), (177, 104)], 4)
        for n, line in enumerate(("FOSTER CARERS, GODPARENTS AND", "OTHER GUARDIANS COUNT TOO.",
                                  "IT LETS YOU MAKE PROFILES FOR CHILDREN.", "THIS IS NEVER PUT ON YOUR CARD.",
                                  "", "PLAY TIME IS KEPT ON THIS DEVICE", "FOR 30 DAYS.")):
            center(s, 320, 146 + n * 18, line, WOOD)
        self.button(84, 334, 82, "BACK", WOOD, "go", "child")
        self.button(430, 334, 130, "PICK A PIN" if on and not self.d["pin"] else "NEXT", TEAL, "ticked")

    def draw_open(self, _):
        s = self.s
        self.title(4, "OPEN THE CAFE")
        on = self.d["passing"] != "off"
        text(s, 84, 87, "PASSING")
        self.button(482, 80, 78, "ON" if on else "OFF", TEAL if on else BTN, "passing")
        for n, line in enumerate(("IT KEEPS PASSING WHILE YOU PLAY.", "A SLEEPING DEVICE CAN'T PASS.", "",
                                  "STRANGERS START BLURRED.")):
            text(s, 84, 124 + n * 18, line, WOOD)
        before = "games" if self.d["role"] == "child" else "child"
        self.button(84, 334, 82, "BACK", WOOD, "go", before)
        self.button(416, 334, 144, "OPEN CAFE", TEAL, "finish")

    def draw_parents(self):
        s, d = self.s, self.d
        self.panel(44, 6, 552, 390)
        text(s, 62, 22, "PARENTAL CONTROLS")
        rect(s, 62, 42, 512, 2, GOLD)
        rows = [("child", "CHILD MODE", "TURNS ON THE STRICTEST SETTINGS"),
                ("blurred", "KEEP STRANGERS BLURRED", "NO REVEAL BUTTON"),
                ("hide_status", "HIDE STATUS MESSAGES", "OTHERS' STATUS IS NOT SHOWN"),
                ("hide_names", "HIDE NAMES", "SHOW VISITOR NUMBERS INSTEAD"),
                ("lock_sharing", "LOCK GAME SHARING", "SETUP ASKS FOR THE PIN"),
                ("approve", "APPROVE NEW PEOPLE", "A PARENT OKAYS EACH CARD FIRST"),
                ("hide_machine", "HIDE MY DEVICE AND OS", "YOUR CARD SAYS NEITHER")]
        shown = [r for r in rows]
        if d["child"] or d["role"] in ("child", "parent"):      # a parent's choice, account by account
            shown.append(("simulated", "SIMULATED PASSING", "ONLY THE CAFE'S OWN CAST VISITS"))
        if d["child"] or d["role"] == "child":
            shown.append(("cheats_ok", "ALLOW CHEATS", "BUILT-IN ONLY. NEVER MODS."))
            shown.append(("punch_ok", "ALLOW ROUGH PLAY", "PUNCH, LIFT, THROW AND SMASH"))
        for n, (key, label, _) in enumerate(shown):
            own = key in ("child", "simulated", "cheats_ok", "punch_ok")
            y = 48 + n * (21 if len(shown) < 10 else 19)
            if key == "child":
                rect(s, 58, y - 1, 520, 20, (250, 210, 130), INK)
            text(s, 68, y + 4, label)
            on = d[key] if own else self.me.rule(key)
            name, arg = (key, None) if own else ("rule", key)
            self.button(500, y, 70, "ON" if on else "OFF", TEAL if on else BTN, name, arg, h=18)
        text(s, 68, 256, "PASSING")
        for x, label, mode in ((200, "ALWAYS", "always"), (278, "SET HOURS", "hours"), (380, "OFF", "off")):
            picked = d["passing"] == mode
            self.button(x, 251, len(label) * 8 + 14, label, TEAL if picked else WHITE, "mode", mode,
                        h=20, ink=WHITE if picked else INK)
        if d["passing"] == "hours":
            for end, x in ((0, 120), (1, 340)):
                self.button(x, 277, 24, "-", WOOD, "hour", (end, -1), h=18)
                center(s, x + 70, 281, f"{'FROM' if end == 0 else 'TO'} {d['hours'][end]:02d}:00", TEAL)
                self.button(x + 116, 277, 24, "+", WOOD, "hour", (end, 1), h=18)
        center(s, 320, 300, "A SLEEPING DEVICE CAN'T PASS.", WOOD)
        self.button(62, 314, 94, f"PEOPLE {len(d['blocked'])}", ROSE, "blocks", "blocks", h=22)
        self.button(160, 314, 94, f"GAMES {len(d['blocked_games'])}", GOLD, "blocks", "banned", h=22, ink=INK)
        self.button(262, 314, 150, "CHANGE PIN" if d["pin"] else "SET PIN", WOOD, "field", "pin", h=22)
        self.button(422, 314, 152, "SAVE + LOCK", TEAL, "save", h=22)
        center(s, 320, 341, "A PIN STOPS YOUNG CHILDREN. SOMEONE WHO KNOWS", WOOD)
        center(s, 320, 355, "DESKTOP MODE CAN STILL DELETE THE APP'S DATA.", WOOD)
        center(s, 320, 369, "BACK: LEAVE WITHOUT SAVING")
        # what the selected switch does, in a line of its own
        _, name, arg = self.focused()
        about = next((sub for key, _, sub in shown if key == (arg if name == "rule" else name)), "")
        center(s, 320, 238, about, TEAL)

    def from_parents(self, y=308):
        if self.d["role"] == "child":
            center(self.s, 320, y, "PARENTS' BLOCKS APPLY HERE TOO.", TEAL)

    def draw_blocks(self, _):
        s, names = self.s, self.d["blocked"]
        text(s, 84, 42, "BLOCK LIST")
        rect(s, 80, 62, 480, 2, GOLD)
        if not names:
            center(s, 320, 170, "NOBODY IS BLOCKED.", WOOD)
        for n, name in enumerate(names[self.page * PER_PAGE:][:PER_PAGE]):
            y = 78 + n * 34
            text(s, 84, y + 7, "".join(c if c in art.FONT else "?" for c in name["name"]))
            self.button(450, y, 110, "UNBLOCK", WOOD, "unblock", name["id"])
        self.from_parents()
        if len(names) > PER_PAGE:
            self.button(268, 334, 104, "MORE", WOOD, "more")
        self.button(84, 334, 82, "BACK", WOOD, "blocks", "parents")

    def draw_banned(self, _):
        s, names = self.s, self.d["blocked_games"]
        text(s, 84, 42, "BLOCKED GAMES")
        rect(s, 80, 62, 480, 2, GOLD)
        if not names:
            center(s, 320, 170, "NO GAMES ARE BLOCKED.", WOOD)
        for n, game in enumerate(names[self.page * PER_PAGE:][:PER_PAGE]):
            y = 78 + n * 34
            text(s, 84, y + 7, art.fit(game, 44))
            self.button(450, y, 110, "UNBLOCK", WOOD, "unban", game)
        self.from_parents(290)
        text(s, 84, 308, "REPORTS ARE SAVED IN THE GAME'S DATA FOLDER.", WOOD)
        if len(names) > PER_PAGE:
            self.button(268, 334, 104, "MORE", WOOD, "more")
        self.button(84, 334, 82, "BACK", WOOD, "blocks", "parents")

    def draw_keyboard(self):
        s = self.s
        self.panel(72, 30, 496, 92)
        title = {"note": getattr(self, "note_title", ""), "name": "NAME", "status": "STATUS", "cafe": "CAFE NAME",
                 "pin": self.prompt or "PARENT PIN"}[self.typing]
        text(s, 90, 44, title, ROSE)
        center(s, 520, 44, f"{len(self.entry)}/{self.limit()}", WOOD)
        rect(s, 90, 62, 460, 44, WHITE, INK)
        shown = "*" * len(self.entry) if self.typing == "pin" else self.entry
        k = 4 if art.width(shown + "_", 4) <= 436 else 2      # double size when it fits
        if art.width(shown + "_", 2) <= 436:
            text(s, 102, 84 - 5 * k // 2, shown + "_", k=k)
        else:                       # a long note: over three lines
            whole = shown + "_"
            lines = []
            while len(whole) > 54:
                cut = whole.rfind(" ", 0, 55)
                cut = cut if cut > 0 else 54
                lines.append(whole[:cut])
                whole = whole[cut:].lstrip(" ")
            for n, line in enumerate((lines + [whole])[-3:]):
                text(s, 102, 68 + n * 13, line)
        if self.external:
            center(s, 320, 180, "TYPING FROM YOUR KEYBOARD.", CREAM)
            center(s, 320, 204, "ENTER: DONE   ESC: CANCEL", CREAM)
            center(s, 320, 228, "OR TAP HERE FOR OURS.", GOLD)
            self.spot((150, 170, 340, 80), "noop")
            return
        self.panel(30, 138, 580, 232)
        pin = self.typing == "pin"
        rows = ["123", "456", "789", "0"] if pin else (SYMBOLS if self.symbols else LETTERS)
        for j, row in enumerate(rows):
            left = 320 - (len(row) * 55 - 6) // 2
            for i, ch in enumerate(row):
                ch = ch.upper() if self.shift and not self.symbols else ch
                # the key you are on turns gold, and every letter is drawn double size
                here = len(self.buttons) == self.focus and not self.external
                self.button(left + i * 55, 150 + j * 36, 49, ch, GOLD if here else WHITE, "char", ch,
                            h=30, ink=INK, k=4)
        y = 300
        if not pin:
            self.button(48, y, 104, "SHIFT", GOLD if self.shift else WOOD, "shift", h=30)
            self.button(158, y, 104, "ABC" if self.symbols else "SYMBOLS", WOOD, "symbols", h=30)
            self.button(268, y, 159, "SPACE", WHITE, "char", " ", h=30, ink=INK)
        self.button(433, y, 79, "DELETE", ROSE, "delete", h=30)
        self.button(518, y, 74, "DONE", TEAL, "typed", h=30)
        name = self.button_name
        if not name:
            lines = ["TOUCH, D-PAD OR A REAL KEYBOARD"]
        else:
            jobs = [("x", "DELETE")] + ([] if self.typing == "pin" else [("y", "SPACE"), ("l", "SHIFT"), ("r", "SYMBOLS")])
            words = [f"{name(b)}: {what}" for b, what in jobs + [("start", "DONE"), ("b", "CANCEL")]]
            half = (len(words) + 1) // 2                    # two lines: long button names must fit
            lines = ["   ".join(words[:half]), "   ".join(words[half:])]
        for n, line in enumerate(lines):
            center(s, 320, 340 + n * 13, line)
        if pads.on_steam_deck():
            center(s, 320, 341 + len(lines) * 13, "STEAM + X: STEAM'S KEYBOARD", WOOD)
