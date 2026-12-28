"""The journal on screen: the list, one entry, and choosing a game or a screenshot."""
import pygame

import art
import games
import hd
import journal
from art import BTN, CREAM, GOLD, INK, ROSE, TEAL, WHITE, WOOD, center, rect, text
from ui import View

ROWS, GAMES, SHOTS = 5, 8, 6
MARKED = {"": ("NO MARK", "SHOW: ALL", BTN), "stuck": ("STUCK", "STUCK ONLY", ROSE),
          "moment": ("MOMENT", "MOMENTS ONLY", TEAL)}       # on an entry, as a filter, and its color
DAYS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()


def printable(words):
    return "".join(c if c in art.FONT else "?" for c in words.upper())


def day(at):
    try:
        return f"{int(at[8:10])} {DAYS[int(at[5:7]) - 1]} {at[:4]}"
    except (ValueError, IndexError):
        return ""


def wrap(words, width):
    lines, line = [], ""
    for word in words.split():
        while len(word) > width:                    # no spaces to break at
            if line:
                lines.append(line)
            lines.append(word[:width])
            word, line = word[width:], ""
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return lines + [line] if line else lines


def picture(path, box):
    """A screenshot no bigger than box, or None."""
    size = journal.png_size(path)
    if not size:
        return None
    try:
        image = pygame.image.load(str(path))
        small = pygame.Surface(image.get_size(), 0, 24)
        small.blit(image, (0, 0))
        return pygame.transform.smoothscale(small, journal.fitted(size, box))
    except (pygame.error, OSError, MemoryError):
        return None


class Page(View):
    """A sheet of paper over the dimmed cafe; B goes back."""

    def __init__(self, app, back):
        super().__init__()
        self.app, self.back = app, back
        self.note = ""

    def paper(self, s, title):
        self.s, self.buttons = s, []
        if art.HD:
            s.fill((0, 0, 0, 0))
            art.behind = hd.dim(self.app.cafe.data["styles"])
        else:
            self.app.home.draw(s)
        rect(s, 44, 8, 552, 384, CREAM, INK)
        text(s, 62, 22, title)
        rect(s, 62, 40, 512, 2, GOLD)

    def press(self, button):
        if button in ("b", "start"):
            self.act("back")
        elif button in ("l", "r"):
            self.act("page", 1 if button == "r" else -1)
        else:
            View.press(self, button)


class JournalScreen(Page):
    def __init__(self, app, back):
        super().__init__(app, back)
        self.page, self.game, self.mark = 0, None, ""
        self.entries = journal.load(app.folder)

    def reload(self):
        self.entries = journal.load(self.app.folder)
        if self.game is not None and self.game not in [e["game"] for e in self.entries]:
            self.game = None

    def shown(self):
        return [e for e in self.entries
                if (self.game is None or e["game"] == self.game) and (not self.mark or e["mark"] == self.mark)]

    def act(self, name, arg=None):
        app = self.app
        self.note = ""
        if name == "back":
            app.screen = self.back
        elif name == "page":
            self.page += arg
        elif name == "show":
            self.mark, self.page = journal.MARKS[(journal.MARKS.index(self.mark) + 1) % 3], 0
        elif name == "filter":
            choices = [(None, "ALL GAMES")] + [(game, f"{printable(game) or 'NO GAME'} ({n})")
                                               for game, n in journal.games_in(self.entries)]
            app.screen = ChooseScreen(app, self, "SHOW NOTES FOR", choices, self.filter_by)
        elif name == "open":
            app.screen = EntryScreen(app, self, dict(arg))
        elif name == "new":
            if len(self.entries) >= journal.MOST:
                self.note = "THE JOURNAL IS FULL: REMOVE AN ENTRY"
                return
            app.screen = EntryScreen(app, self, journal.new(*app.current_game()))

    def filter_by(self, game):
        self.game, self.page = game, 0

    def draw(self, s):
        self.paper(s, "GAME JOURNAL")
        what = "ALL GAMES" if self.game is None else printable(self.game) or "NO GAME"
        self.button(62, 48, 370, "GAME: " + art.fit(what, 34), WOOD, "filter", h=22)
        self.button(440, 48, 134, MARKED[self.mark][1], MARKED[self.mark][2], "show", h=22)
        shown = self.shown()
        pages = max(1, (len(shown) + ROWS - 1) // ROWS)
        self.page %= pages
        if not shown:
            for n, line in enumerate(("NOTHING HERE YET.", "SAVE THE MOMENTS YOU WANT TO REMEMBER,",
                                      "OR WHERE YOU ARE STUCK, WITH A PNG SCREENSHOT.")):
                center(s, 320, 140 + n * 22, line, WOOD)
        for n, e in enumerate(shown[self.page * ROWS:][:ROWS]):
            y = 78 + n * 50
            rect(s, 62, y, 512, 44, WHITE, INK)
            text(s, 72, y + 8, art.fit(printable(e["game"]) or "NO GAME", 34), ROSE)
            text(s, 564 - art.width(day(e["at"])), y + 8, day(e["at"]), WOOD)
            first = printable(e["text"]) or "A SCREENSHOT"
            text(s, 72, y + 26, art.fit(first, 48 if e["mark"] or e["shot"] else 60))
            right = 564
            if e["mark"]:
                label, _, color = MARKED[e["mark"]]
                wide = art.width(label) + 14
                right -= wide
                rect(s, right, y + 22, wide, 16, color, INK)
                center(s, right + wide // 2, y + 25, label, WHITE)
                right -= 6
            if e["shot"]:
                right -= 30
                rect(s, right, y + 22, 30, 16, WOOD, INK)
                center(s, right + 15, y + 25, "PNG", WHITE)
            self.spot((62, y, 512, 44), "open", e)
        if pages > 1:
            self.button(246, 354, 40, "<", WOOD, "page", -1)
            center(s, 320, 361, f"{self.page + 1}/{pages}")
            self.button(354, 354, 40, ">", WOOD, "page", 1)
        if self.note:
            center(s, 320, 336, self.note, ROSE)
        self.button(62, 354, 100, "CLOSE", BTN, "back")
        self.button(434, 354, 140, "NEW ENTRY", TEAL, "new")
        self.outline()


class EntryScreen(Page):
    def __init__(self, app, back, entry):
        super().__init__(app, back)
        self.entry, self.sure, self.big = entry, False, False
        self.shown = (None, None, None)         # (file, small picture, big one): read once

    def keep(self):
        """Save as you go. An entry with nothing in it is not kept."""
        try:
            if journal.worth_keeping(self.entry):
                if not journal.save(self.app.folder, self.entry):
                    self.note = "THE JOURNAL IS FULL"
            else:
                journal.remove(self.app.folder, self.entry)
        except OSError:
            self.note = "COULD NOT SAVE"

    def act(self, name, arg=None):
        app = self.app
        self.note = ""
        sure, self.sure = self.sure, False
        if self.big:                            # any press puts the screenshot away
            self.big = False
        elif name == "back":
            self.back.reload()
            app.screen = self.back
        elif name == "write":
            app.write_note(self.written, "WHAT DO YOU WANT TO REMEMBER?", journal.LONGEST, self.entry["text"])
        elif name == "mark":
            self.entry["mark"] = journal.MARKS[(journal.MARKS.index(self.entry["mark"]) + 1) % 3]
            self.keep()
        elif name == "game":
            app.screen = ChooseScreen(app, self, "WHICH GAME?", self.game_choices(), self.tag)
        elif name == "add":
            app.screen = ShotScreen(app, self)
        elif name == "unshot":
            old, self.entry["shot"] = self.entry["shot"], ""
            self.keep()
            journal.drop_shot(app.folder, old)
        elif name == "look":
            self.big = True
        elif name == "remove":
            if not sure:
                self.sure, self.note = True, "PRESS AGAIN TO DELETE THIS ENTRY"
                return
            try:
                journal.remove(app.folder, self.entry)
            except OSError:
                self.note = "COULD NOT SAVE"
                return
            self.back.reload()
            app.screen = self.back

    def game_choices(self):
        """Your installed games, any you typed before, and room for another."""
        here = games.installed()
        choices = [((appid, name), printable(name)) for appid, name in here]
        names = {name for _, name in here}
        choices += [(("", game), printable(game)) for game, _ in journal.games_in(journal.load(self.app.folder))
                    if game and game not in names]
        choices.sort(key=lambda c: c[1])
        return [(None, "TYPE A NAME..."), (("", ""), "NO GAME")] + choices

    def tag(self, chosen):
        if chosen is None:
            self.app.write_note(self.named, "NAME OF THE GAME", journal.NAMED, self.entry["game"])
            return
        self.entry["appid"], self.entry["game"] = chosen[0], chosen[1][:journal.NAMED]
        self.keep()

    def named(self, name):
        self.entry["appid"], self.entry["game"] = "", name
        self.keep()

    def written(self, words):
        self.entry["text"] = words
        self.keep()

    def shot(self, source):
        try:
            name = journal.keep_shot(self.app.folder, source)
        except ValueError:
            self.note = "COULD NOT READ THAT PICTURE"
            return
        old, self.entry["shot"] = self.entry["shot"], name
        self.keep()
        journal.drop_shot(self.app.folder, old)

    def press(self, button):
        if self.big:
            self.big = False
        elif button not in ("l", "r"):
            Page.press(self, button)

    def pictures(self):
        name = self.entry["shot"]
        if name != self.shown[0]:
            path = journal.shot_path(self.app.folder, name)
            self.shown = (name, picture(path, (256, 160)), picture(path, journal.FIT)) if name else (name, None, None)
        return self.shown[1:]

    def draw(self, s):
        entry = self.entry
        small, large = self.pictures()
        if self.big and large:          # drawn at full sharpness, so the small print on a map can be read
            self.s, self.buttons = s, []
            if art.HD:
                s.fill((0, 0, 0, 0))
                art.behind = pygame.Surface(journal.FIT)
                art.behind.fill((10, 8, 12))
                art.behind.blit(large, large.get_rect(center=(640, 400)))
            else:
                s.fill((10, 8, 12))
                fit = pygame.transform.smoothscale(large, journal.fitted(large.get_size(), (640, 400)))
                s.blit(fit, fit.get_rect(center=(320, 200)))
            self.spot((0, 0, 640, 400), "shut")
            return
        self.paper(s, "ENTRY, " + day(entry["at"]))
        self.button(62, 48, 370, "GAME: " + art.fit(printable(entry["game"]) or "NONE", 34), WOOD, "game", h=22)
        self.button(440, 48, 134, MARKED[entry["mark"]][0], MARKED[entry["mark"]][2], "mark", h=22)
        rect(s, 62, 78, 512, 62, WHITE, INK)
        for n, line in enumerate(wrap(printable(entry["text"]), 60)[:3]):
            text(s, 72, 86 + n * 17, line)
        if not entry["text"]:
            text(s, 72, 86, "NOTHING WRITTEN YET.", WOOD)
        self.button(62, 146, 512, "CHANGE THE NOTE" if entry["text"] else "WRITE A NOTE", TEAL, "write", h=22)
        if small:
            box = small.get_rect(center=(320, 256))
            rect(s, box.x - 2, box.y - 2, box.w + 4, box.h + 4, INK)
            s.blit(small, box)
            self.spot(box, "look")
            center(s, 112, 244, "SELECT IT", WOOD)
            center(s, 112, 260, "TO SEE IT", WOOD)
            center(s, 112, 276, "FULL SIZE", WOOD)
            self.button(468, 226, 106, "CHANGE", WOOD, "add", h=22)
            self.button(468, 254, 106, "TAKE OFF", BTN, "unshot", h=22)
        else:
            rect(s, 192, 176, 256, 160, WHITE, INK)
            center(s, 320, 232, "PICTURE MISSING" if entry["shot"] else "NO SCREENSHOT", WOOD)
            self.button(236, 256, 168, "ADD A PNG", WOOD, "add", h=22)
        if self.note:
            center(s, 320, 340, self.note, ROSE)
        self.button(62, 354, 100, "BACK", BTN, "back")
        self.button(474, 354, 100, "DELETE", ROSE, "remove")
        center(s, 320, 362, "KEPT ON THIS DEVICE ONLY", WOOD)
        self.outline()


class ChooseScreen(Page):
    """A list to pick one thing from."""

    def __init__(self, app, back, title, choices, then):
        super().__init__(app, back)
        self.title, self.choices, self.then, self.page = title, choices, then, 0

    def act(self, name, arg=None):
        if name == "page":
            self.page += arg
            return
        self.app.screen = self.back
        if name == "pick":
            self.then(self.choices[arg][0])

    def draw(self, s):
        self.paper(s, self.title)
        pages = max(1, (len(self.choices) + GAMES - 1) // GAMES)
        self.page %= pages
        for n, (_, label) in enumerate(self.choices[self.page * GAMES:][:GAMES]):
            self.button(62, 50 + n * 36, 512, art.fit(label, 58), BTN, "pick", self.page * GAMES + n, h=30)
        if pages > 1:
            self.button(246, 354, 40, "<", WOOD, "page", -1)
            center(s, 320, 361, f"{self.page + 1}/{pages}")
            self.button(354, 354, 40, ">", WOOD, "page", 1)
        self.button(62, 354, 100, "BACK", BTN, "back")
        self.outline()


class ShotScreen(Page):
    """PNG pictures from this device, newest first."""

    def __init__(self, app, back):
        super().__init__(app, back)
        self.files, self.page, self.small = journal.find_shots(), 0, {}

    def act(self, name, arg=None):
        if name == "page":
            self.page += arg
            return
        self.app.screen = self.back
        if name == "pick":
            self.back.shot(arg)

    def draw(self, s):
        self.paper(s, "PICK A PNG SCREENSHOT")
        pages = max(1, (len(self.files) + SHOTS - 1) // SHOTS)
        self.page %= pages
        if not self.files:
            for n, line in enumerate(("NO PNG PICTURES FOUND IN PICTURES,", "SCREENSHOTS OR DOWNLOADS.", "",
                                      "STEAM SAVES JPG. FOR PNG, TURN ON ITS",
                                      "UNCOMPRESSED SCREENSHOT COPY AND CHOOSE", "YOUR PICTURES FOLDER.")):
                center(s, 320, 120 + n * 22, line, WOOD)
        here = self.files[self.page * SHOTS:][:SHOTS]
        self.small = {p: self.small[p] for p in here if p in self.small}
        waiting = [p for p in here if p not in self.small]
        if waiting:                         # one a frame: a page of big pictures never stalls the cafe
            self.small[waiting[0]] = picture(waiting[0], (160, 100))
        for n, path in enumerate(here):
            x, y = 62 + (n % 3) * 174, 50 + (n // 3) * 148
            rect(s, x, y, 164, 126, WHITE, INK)
            image = self.small.get(path)
            if image:
                s.blit(image, image.get_rect(center=(x + 82, y + 54)))
            else:
                center(s, x + 82, y + 50, "..." if path not in self.small else "CANNOT OPEN", WOOD)
            center(s, x + 82, y + 110, art.fit(printable(path.stem), 19), INK)
            self.spot((x, y, 164, 126), "pick", path)
        if pages > 1:
            self.button(246, 354, 40, "<", WOOD, "page", -1)
            center(s, 320, 361, f"{self.page + 1}/{pages}")
            self.button(354, 354, 40, ">", WOOD, "page", 1)
        self.button(62, 354, 100, "BACK", BTN, "back")
        self.outline()
