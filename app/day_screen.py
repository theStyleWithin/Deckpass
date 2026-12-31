"""One day from the calendar: what was played, what is planned, and adding a plan."""
import datetime

import art
import clock
import hd
import plans
from art import BTN, CREAM, GOLD, INK, ROSE, TEAL, WHITE, WOOD, center, rect, text
from ui import View

SHOWN = 4


def told_at(app, at):
    """A time the way this player reads it."""
    return clock.text(clock.long_form(app.cafe.data["clock"]), at.timetuple())


def printable(words):
    return "".join(c if c in art.FONT else "?" for c in words.upper())


class DayScreen(View):
    def __init__(self, app, back, day):
        super().__init__()
        self.app, self.back = app, back
        self.day = datetime.date.fromisoformat(day)
        soon = datetime.datetime.now() + datetime.timedelta(hours=1)
        self.hour = soon.hour if self.day == soon.date() else 18
        self.minute, self.note, self.page = 0, "", 0
        self.settle = True                      # start the selection on a button that deletes nothing

    def mine(self):
        return [p for p in plans.load(self.app.folder) if p["at"].startswith(self.day.isoformat())]

    def when(self):
        return datetime.datetime.combine(self.day, datetime.time(self.hour, self.minute))

    def act(self, name, arg=None):
        app = self.app
        self.note = ""
        if name == "back":
            app.screen = self.back
        elif name == "hour":
            self.hour = (self.hour + arg) % 24
        elif name == "minute":
            self.minute = (self.minute + arg) % 60
        elif name == "page":
            self.page += arg or 1
        elif name == "remove":
            try:
                plans.remove(app.folder, arg)
                self.settle = True              # one press, one plan gone
            except OSError:
                self.note = "COULD NOT SAVE"
        elif name == "write":
            if self.when() <= datetime.datetime.now():
                self.note = "THAT TIME HAS ALREADY PASSED"
            else:
                app.write_note(self.add)

    def add(self, words):
        try:
            added = plans.add(self.app.folder, self.when(), words)
            self.note = "IT'S ON THE CALENDAR" if added else "THE CALENDAR IS FULL: REMOVE A PLAN"
        except OSError:
            self.note = "COULD NOT SAVE"

    def press(self, button):
        if button in ("b", "start"):
            self.act("back")
        elif button in ("l", "r"):
            self.act("page", 1 if button == "r" else -1)
        else:
            View.press(self, button)

    def draw(self, s):
        app, day = self.app, self.day
        self.back.back.draw(s)
        self.s, self.buttons = s, []
        if art.HD:
            s.fill((0, 0, 0, 0))
            art.behind = hd.dim(app.cafe.data["styles"])
        rect(s, 44, 8, 552, 384, CREAM, INK)
        text(s, 62, 22, day.strftime("%A %d %B %Y").upper())
        rect(s, 62, 40, 512, 2, GOLD)
        game = app.cafe.data["played"].get(day.isoformat()) if app.cafe.data["track_games"] else None
        if game:
            text(s, 62, 52, art.fit(f"PLAYED: {printable(game)}", 42), ROSE)
        text(s, 62, 72, "PLANS", TEAL)
        mine = self.mine()
        pages = max(1, (len(mine) + SHOWN - 1) // SHOWN)
        self.page %= pages
        if not mine:
            center(s, 320, 116, "NOTHING PLANNED YET.", WOOD)
        for n, p in enumerate(mine[self.page * SHOWN:][:SHOWN]):
            y = 86 + n * 30
            rect(s, 62, y, 512, 26, WHITE, INK)
            text(s, 70, y + 8, told_at(app, plans.moment(p["at"])), TEAL)
            text(s, 174, y + 8, printable(p["text"]))
            self.button(544, y + 3, 26, "X", ROSE, "remove", p, h=20)
        if pages > 1:
            self.button(470, 66, 104, f"MORE {self.page + 1}/{pages}", WOOD, "page", h=18)
        rect(s, 62, 214, 512, 2, GOLD)
        if day >= datetime.date.today():
            text(s, 62, 228, "NEW PLAN AT")
            shown = told_at(app, self.when())
            text(s, 320 - art.width(shown, 4) // 2, 250, shown, INK, 4)
            for x, label, name, by in ((62, "HOUR -", "hour", -1), (140, "HOUR +", "hour", 1),
                                       (426, "MIN -", "minute", -5), (504, "MIN +", "minute", 5)):
                self.button(x, 250, 72 if name == "hour" else 70, label, WOOD, name, by, h=22)
            self.button(220, 286, 200, "WRITE THE PLAN", TEAL, "write")
        if self.note:
            center(s, 320, 320, self.note, ROSE)
        center(s, 320, 336, "YOU GET A REMINDER AT THAT TIME.", WOOD)
        self.button(62, 354, 100, "BACK", BTN, "back")
        if self.settle:
            self.settle = False
            names = [b[1] for b in self.buttons]
            self.focus = names.index("write" if "write" in names else "back")
        self.outline()
