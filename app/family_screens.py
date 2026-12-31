"""Who's playing, your family, and a child's play time."""
import time

import pygame

import art
import family
import frames
import looks
import playtime
from cafe_screens import antics_table
from state import Cafe
from art import (BTN, CREAM, DARK, GOLD, INK, ROSE, TEAL, WHITE, WOOD, center, rect, text)
from cafe_screens import dim_behind
from guests import Guests
from ui import View

ART = ("pet", "hills", "flower", "sunset")


def plain(value, limit):
    return "".join(c if c in art.FONT else "?" for c in value)[:limit]


def face(app, s, pid, me, x, y, size):
    kind, image = me.data["picture"], None
    if kind == "own":
        try:
            image = pygame.image.load(str(family.folder_of(app.root, pid) / "picture.png"))
        except (pygame.error, OSError):
            pass
    if image is None:
        image = art.picture(kind if kind in ART else "pet")
    rect(s, x - 3, y - 3, size + 6, size + 6, art.WOOD, INK)
    s.blit(pygame.transform.scale(image, (size, size)), (x, y))
    frames.draw(s, (x, y, size, size), (looks.clean(me.data["avatar"]) or {}).get("frame", 0))


class FamilyView(View):
    def __init__(self, app):
        super().__init__()
        self.app = app

    def panel(self, s, x, y, w, h):
        self.s, self.buttons = s, []
        dim_behind(self.app, s)
        rect(s, x, y, w, h, CREAM, INK)
        pygame.draw.rect(s, GOLD, (x + 3, y + 3, w - 6, h - 6), 1)


class PickerScreen(FamilyView):
    """WHO'S PLAYING? Shown at the start when there is more than one profile."""

    def __init__(self, app, trusted=False):
        super().__init__(app)
        self.trusted = trusted          # a parent has just typed their PIN
        # read once: profiles cannot change while this screen is up
        self.everyone = [(pid, me, family.locked(app.root, pid)) for pid, me in family.members(app.root)]
        self.can_add = len(self.everyone) < family.LIMIT and bool(family.parent_pins(app.root))

    def act(self, name, arg=None):
        if name == "pick":
            self.app.pick(arg, self.trusted)
        elif name == "add":
            self.app.ask_parent(lambda: self.app.add_profile("adult"), "A PARENT PIN IS NEEDED")
        elif name == "quit":
            self.app.running = False

    def draw(self, s):
        app = self.app
        self.panel(s, 44, 20, 552, 360)
        center(s, 320, 40, "WHO'S PLAYING?")
        rect(s, 62, 60, 516, 2, GOLD)
        everyone = self.everyone
        rows = (len(everyone) + 2) // 3
        for n, (pid, me, locked) in enumerate(everyone):
            in_row = min(3, len(everyone) - (n // 3) * 3)
            x = 320 - in_row * 80 + (n % 3) * 160
            y = (92 if rows == 1 else 68) + (n // 3) * 122
            face(app, s, pid, me, x + 48, y + 8, 64)
            role = me.data["role"]
            center(s, x + 80, y + 80, plain(me.data["name"] or "NEW", 16))
            label = "CHILD" if role == "child" else "PARENT" if role == "parent" else "ADULT"
            if locked:
                label += " - PIN"
            center(s, x + 80, y + 96, label, ROSE if role == "child" else TEAL)
            self.spot((x + 8, y, 144, 116), "pick", pid)
        if self.can_add:
            self.button(250, 326, 140, "ADD PROFILE", WOOD, "add")
        self.button(62, 350, 70, "QUIT", BTN, "quit", h=22)
        self.outline()


class FamilyScreen(FamilyView):
    ROWS = 3

    def __init__(self, app):
        super().__init__(app)
        self.page = 0

    def act(self, name, arg=None):
        app = self.app
        if name == "back":
            app.screen = app.home
        elif name == "time":
            app.screen = TimeScreen(app, arg, self)
        elif name == "settings":
            app.child_settings(arg)
        elif name == "child":
            app.add_profile("child")
        elif name == "parent":
            app.add_profile("parent")
        elif name == "more":
            self.page += arg or 1

    def press(self, button):
        if button in ("l", "r"):
            return self.act("more", 1 if button == "r" else -1)
        if button in ("b", "start"):
            self.act("back")
        else:
            View.press(self, button)

    def draw(self, s):
        app = self.app
        self.panel(s, 44, 8, 552, 372)
        text(s, 62, 22, "YOUR FAMILY")
        rect(s, 62, 42, 512, 2, GOLD)
        kids = family.children(app.root)
        pages = max(1, (len(kids) + self.ROWS - 1) // self.ROWS)
        self.page %= pages
        if not kids:
            center(s, 320, 100, "NO CHILD PROFILES YET.", WOOD)
        for n, (pid, me) in enumerate(kids[self.page * self.ROWS:][:self.ROWS]):
            y = 50 + n * 62
            rect(s, 62, y, 516, 56, WHITE, INK)
            face(app, s, pid, me, 72, y + 8, 40)
            days = playtime.week(playtime.load(family.folder_of(app.root, pid)))
            text(s, 124, y + 7, plain(me.data["name"], 16))
            text(s, 124, y + 23, "TODAY " + playtime.clock(days[-1][1]), TEAL)
            text(s, 124, y + 39, "THIS WEEK " + playtime.clock(sum(m for _, m in days)), WOOD)
            self.button(350, y + 16, 100, "PLAY TIME", TEAL, "time", pid)
            self.button(458, y + 16, 108, "SETTINGS", WOOD, "settings", pid)
        if pages > 1:
            self.button(270, 238, 100, "MORE", BTN, "more", h=20)
        if len(family.profiles(app.root)) < family.LIMIT:
            self.button(62, 264, 250, "ADD A CHILD", ROSE, "child")
            self.button(328, 264, 250, "ADD A PARENT", WOOD, "parent")
        center(s, 320, 300, "EACH PROFILE HAS ITS OWN CAFE AND CARD.", WOOD)
        center(s, 320, 316, "OPEN YOUR OWN PROFILE AFTER A CHILD PLAYS.", WOOD)
        self.button(62, 340, 82, "BACK", WOOD, "back")
        self.outline()


class TimeScreen(FamilyView):
    def __init__(self, app, pid, back):
        super().__init__(app)
        self.pid, self.back, self.sure = pid, back, False

    def act(self, name, arg=None):
        if name == "back":
            self.app.screen = self.back
        elif name == "activity":
            self.app.screen = ActivityScreen(self.app, self.pid, self)
        elif name == "remove":
            if not self.sure:
                self.sure = True
            else:
                family.remove(self.app.root, self.pid)
                self.app.screen = self.back

    def press(self, button):
        if button in ("b", "start"):
            self.act("back")
        else:
            View.press(self, button)

    def draw(self, s):
        app = self.app
        folder = family.folder_of(app.root, self.pid)
        me = family.open_me(app.root, self.pid)
        self.panel(s, 44, 8, 552, 372)
        text(s, 62, 22, f"{plain(me.data['name'] or 'NEW', 16)}: PLAY TIME")
        rect(s, 62, 42, 512, 2, GOLD)
        text(s, 62, 50, "LAST 7 DAYS IN DECKPASS", WOOD)
        visits = playtime.load(folder)
        days = playtime.week(visits)
        most = max(60, max(m for _, m in days))
        for n, (day, minutes) in enumerate(days):
            x, high = 80 + n * 70, minutes * 88 // most
            rect(s, x, 184 - high, 38, max(high, 2), TEAL, INK)
            center(s, x + 19, 170 - high, playtime.clock(minutes))
            center(s, x + 19, 192, day, WOOD)
        rect(s, 62, 208, 512, 2, GOLD)
        text(s, 62, 216, "TODAY", ROSE)
        real = [(start, end) for start, end in playtime.today(visits) if end - start >= 60]
        if not real:
            text(s, 62, 232, "NOT PLAYED YET.", WOOD)
        for n, (start, end) in enumerate(real[-3:]):
            span = " TO ".join(time.strftime("%H:%M", time.localtime(t)) for t in (start, end))
            minutes = int((end - start) // 60)
            long = f"{minutes} MIN" if minutes < 60 else f"{minutes // 60} H {minutes % 60:02d} MIN"
            text(s, 62, 232 + n * 14, f"{span}   {long}")
        waiting = len(Guests(folder).at_gate())
        text(s, 62, 278, f"NEW VISITORS AT THEIR GATE: {waiting}")
        text(s, 62, 306, "KEPT ON THIS DEVICE FOR 30 DAYS.", WOOD)
        self.button(62, 340, 82, "BACK", WOOD, "back")
        self.button(152, 340, 140, "ACTIVITY", TEAL, "activity")
        self.button(378, 340, 196, "SURE? PRESS AGAIN" if self.sure else "REMOVE PROFILE", ROSE, "remove")
        self.outline()


class ActivityScreen(FamilyView):
    """What a child got up to in the cafe, beside how long they played."""

    def __init__(self, app, pid, back):
        super().__init__(app)
        self.pid, self.back = pid, back
        self.name = plain(family.open_me(app.root, pid).data["name"] or "NEW", 16)
        self.counts = Cafe(family.folder_of(app.root, pid) / "cafe.json").data["antics"]

    def act(self, name, arg=None):
        if name == "back":
            self.app.screen = self.back

    def press(self, button):
        if button in ("b", "start"):
            self.act("back")
        else:
            View.press(self, button)

    def draw(self, s):
        self.panel(s, 44, 8, 552, 372)
        text(s, 62, 22, f"{self.name}: CAFE ACTIVITY")
        rect(s, 62, 42, 512, 2, GOLD)
        antics_table(s, self.counts, 60)
        text(s, 62, 278, "IT IS ALL CARTOON SLAPSTICK.", WOOD)
        text(s, 62, 306, "KEPT ON THIS DEVICE ONLY.", WOOD)
        self.button(62, 340, 82, "BACK", WOOD, "back")
        self.outline()
