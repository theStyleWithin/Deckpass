"""The cafe's calendar: the month with its seasons and holidays, and a switch for each effect."""
import calendar
import datetime
import time

import art
import clock
import day_screen
import journal_screen
import hd
import plans
import pottery
from art import BTN, CREAM, GOLD, INK, ROSE, TEAL, WHITE, WOOD, center, rect, text
from ui import View

SWITCHES = (("daynight", "DAY AND NIGHT"), ("sun", "SUNLIGHT"), ("seasons", "SEASONS"),
            ("holidays", "HOLIDAY DECOR"), ("music", "MUSIC BY SEASON"),
            ("games", "GAMES ON CALENDAR"))
MONTHS = ("JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST", "SEPTEMBER", "OCTOBER",
          "NOVEMBER", "DECEMBER")
TINTS = {"holidays": (150, 210, 150), "new year": (250, 214, 110), "halloween": (244, 160, 90),
         "valentine": (248, 164, 190)}
DATES = (("holidays", "HOLIDAYS", "DEC 1-26"), ("new year", "NEW YEAR", "DEC 27-JAN 2"),
         ("valentine", "VALENTINE", "FEB 7-14"), ("halloween", "HALLOWEEN", "OCT 15-31"))


class CalendarScreen(View):
    def __init__(self, app, back):
        super().__init__()
        self.app, self.back = app, back
        today = clock.now()
        self.year, self.month = today.tm_year, today.tm_mon
        app.note_game(force=True)

    def on(self, key):
        data = self.app.cafe.data
        if key in ("music", "games"):
            return data["seasonal" if key == "music" else "track_games"]
        return key not in data["effects_off"]

    def act(self, name, arg=None):
        app, data = self.app, self.app.cafe.data
        if name == "close":
            app.screen = self.back
            return
        if name == "journal":
            app.screen = journal_screen.JournalScreen(app, self)
            return
        if name == "month":
            months = min(2199 * 12, max(1971 * 12, self.year * 12 + self.month - 1 + arg))
            self.year, self.month = months // 12, months % 12 + 1
            return
        if name == "day":
            app.screen = day_screen.DayScreen(app, self, arg)
            return
        if name == "switch":
            if arg == "games":                  # the calendar stays; only the games leave it
                data["track_games"] = not data["track_games"]
                app.note_game(force=True)
            elif arg == "music":
                app.player.follow(not data["seasonal"])
            else:
                data["effects_off"] = sorted(set(data["effects_off"]) ^ {arg})
                app.effects()
        elif name == "hours":
            data["clock"] = "12" if clock.long_form(data["clock"]) else "24"
        app.save()

    def press(self, button):
        if button in ("b", "start"):
            self.act("close")
        elif button in ("l", "r"):
            self.act("month", 1 if button == "r" else -1)
        else:
            View.press(self, button)

    def draw(self, s):
        app, today = self.app, clock.now()
        self.back.draw(s)
        self.s, self.buttons = s, []
        if art.HD:
            s.fill((0, 0, 0, 0))
            art.behind = hd.dim(app.cafe.data["styles"])
        rect(s, 44, 8, 552, 384, CREAM, INK)
        text(s, 62, 22, "CALENDAR")
        long = clock.long_form(app.cafe.data["clock"])
        text(s, 578 - art.width(clock.text(long)), 22, clock.text(long), ROSE)
        rect(s, 62, 40, 512, 2, GOLD)
        # the month
        self.button(62, 50, 30, "<", WOOD, "month", -1, h=20)
        center(s, 188, 55, f"{MONTHS[self.month - 1]} {self.year}")
        self.button(284, 50, 30, ">", WOOD, "month", 1, h=20)
        for n, day in enumerate(("MO", "TU", "WE", "TH", "FR", "SA", "SU")):
            center(s, 80 + n * 36, 78, day, WOOD)
        ahead = plans.load(app.folder)
        planned = {p["at"][:10] for p in ahead}
        kiln = app.cafe.data["pottery"]
        auctions = bool(kiln["pots"])                       # the event is only for those who have thrown a pot
        now_date = datetime.date(today.tm_year, today.tm_mon, today.tm_mday)
        for row, week in enumerate(calendar.monthcalendar(self.year, self.month)):
            for n, day in enumerate(week):
                if not day:
                    continue
                date = time.struct_time((self.year, self.month, day, 12, 0, 0, 0, 1, -1))
                mine = (self.year, self.month, day) == (today.tm_year, today.tm_mon, today.tm_mday)
                x, y = 62 + n * 36, 90 + row * 22
                rect(s, x + 1, y, 34, 20, TINTS.get(clock.holiday(date), WHITE), INK if mine else None)
                if mine:
                    rect(s, x + 3, y + 2, 30, 16, TEAL)
                center(s, x + 18, y + 5, str(day), WHITE if mine else INK)
                key = f"{self.year}-{self.month:02}-{day:02}"
                if app.cafe.data["track_games"] and key in app.cafe.data["played"]:
                    rect(s, x + 28, y + 2, 5, 5, ROSE, INK)         # a game was played
                if key in planned:
                    rect(s, x + 3, y + 2, 5, 5, GOLD, INK)          # something is planned
                this = datetime.date(self.year, self.month, day)
                if auctions and this >= now_date and pottery.is_auction_day(kiln, this):
                    rect(s, x + 28, y + 13, 6, 6, BTN if mine else ROSE, INK)      # auction day
                    s.fill(GOLD, (x + 30, y + 15, 2, 2))
                self.spot((x + 1, y, 34, 20), "day", key)
        now = clock.holiday()
        name = next((label for key, label, _ in DATES if key == now), None)
        line = f"TODAY: {clock.true_season().upper()}" + (f", {name}" if name else "")
        center(s, 188, 228, line, TEAL)
        for n, (key, label, when) in enumerate(DATES):
            y = 246 + n * 18
            rect(s, 64, y, 12, 12, TINTS[key], INK)
            text(s, 82, y + 1, label)
            text(s, 200, y + 1, when, WOOD)
        if auctions:
            coming_up = pottery.next_auction(kiln, now_date)
            rect(s, 64, 317, 12, 12, ROSE, INK)
            s.fill(GOLD, (68, 321, 4, 4))
            text(s, 82, 318, "AUCTION")
            if coming_up:
                text(s, 200, 318, "TODAY!" if coming_up == now_date else
                     f"{coming_up.day} {MONTHS[coming_up.month - 1][:3]}", WOOD)
        # the switches
        for n, (key, label) in enumerate(SWITCHES):
            y = 50 + n * 29
            on = self.on(key)
            text(s, 336, y + 8, label)
            self.button(518, y, 60, "ON" if on else "OFF", TEAL if on else BTN, "switch", key)
        coming = next((p for p in ahead if plans.moment(p["at"]) > plans.datetime.datetime.now()), None)
        if coming:
            at = plans.moment(coming["at"])
            words = f"NEXT: {at.day} {MONTHS[at.month - 1][:3]} {day_screen.printable(coming['text'])}"
            text(s, 62, 331, art.fit(words, 33), ROSE)
        center(s, 188, 343, "PICK A DAY TO PLAN.", WOOD)
        text(s, 336, 232, "CLOCK")
        self.button(482, 224, 96, "24 HOUR" if long else "12 HOUR", BTN, "hours")
        for n, words in enumerate(("THE CAFE FOLLOWS YOUR", "COMPUTER'S DATE AND TIME.", "SWITCH ANYTHING OFF",
                                   "WHENEVER YOU LIKE.")):
            text(s, 336, 262 + n * 16, words, WOOD)
        self.button(62, 354, 100, "CLOSE", WOOD, "close")
        self.button(172, 354, 110, "JOURNAL", TEAL, "journal")
        self.outline()
