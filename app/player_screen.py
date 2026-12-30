"""The music player screen and the file picker."""
import os
from pathlib import Path

import pygame

import art
import library as songs
from art import GOLD, INK, ROSE, TEAL, WHITE, WOOD, WOOD_L, center, rect, text
from player import REPEATS, SEASONAL, TRACKS
from setup_screens import Screens

ROWS = 5


def clock(value):
    return f"{int(value) // 60}:{int(value) % 60:02d}" if value else "-:--"


def removable_drive():
    """Windows' first card or stick, such as E:, or a path that is not there."""
    import ctypes
    import string
    for letter in string.ascii_uppercase[2:]:
        if ctypes.windll.kernel32.GetDriveTypeW(f"{letter}:\\") == 2 and Path(f"{letter}:\\").is_dir():
            return Path(f"{letter}:\\")
    return Path("no card")


class PlayerScreen(Screens):
    def __init__(self, player, data, on_volume, on_done, button_name=None):
        self.button_name = button_name or (lambda action: action.upper())      # as printed on your controller
        self.player, self.data = player, data
        self.library = player.library
        self.on_volume, self.on_done = on_volume, on_done
        self.buttons, self.focus, self.note = [], 0, ""
        self.typing, self.external = None, False
        self.tab = "mine" if player.current else "lofi"
        self.track_page = player.data["track"] % len(TRACKS) // ROWS
        self.view, self.page = "songs", 0       # songs, lists, pick, browse
        self.list_at = None                     # open playlist
        self.chosen = None                      # song the small buttons act on
        self.folder, self.finding = Path.home(), None
        self.bar = None

    # ---- what is listed ---------------------------------------------------
    def rows(self):
        lib = self.library
        if self.view == "lists":
            return lib.playlists
        if self.view == "browse":
            folders, files = songs.listing(self.folder)
            return ([self.folder.parent] if self.folder != self.folder.parent else []) + folders + files
        if self.view == "songs" and self.list_at is not None:
            order = lib.playlists[self.list_at]["paths"]
            known = {s["path"]: s for s in lib.songs}
            return [known[p] for p in order if p in known]
        return lib.songs

    def pages(self):
        return max(1, (len(self.rows()) + ROWS - 1) // ROWS)

    def show(self, view, keep_list=False):
        self.view, self.page, self.focus, self.chosen = view, 0, 0, None
        if not keep_list:
            self.list_at = None

    # ---- actions ----------------------------------------------------------
    def act(self, name, arg=None):
        lib, player = self.library, self.player
        self.note = ""
        if name == "tab":
            self.tab = arg
            self.show("songs")
        elif name == "lofi":
            self.data["seasonal"] = False
            player.lofi(arg)
        elif name == "seasonal":
            player.follow(not self.data["seasonal"])
        elif name == "skip":
            self.skip(arg)
        elif name == "trackpage":
            self.track_page = (self.track_page + arg) % ((len(TRACKS) + ROWS - 1) // ROWS)
        elif name == "song":
            self.chosen = arg
            queue = [s["path"] for s in self.rows()]
            if not player.play(arg, queue):
                if Path(arg).is_file():
                    self.note = "COULD NOT PLAY THAT FILE"
                else:
                    self.finding = arg
                    self.show("browse", keep_list=True)
                    self.note = "PICK WHERE THE FILE IS NOW"
        elif name == "remove" and self.chosen:
            if self.list_at is not None:
                paths = lib.playlists[self.list_at]["paths"]
                paths.remove(self.chosen)
            else:
                lib.remove(self.chosen)
            lib.save()
            self.chosen, self.page = None, min(self.page, self.pages() - 1)
        elif name == "browse":
            self.finding = None
            self.show("browse", keep_list=True)
        elif name == "open":
            if arg.is_dir():
                self.folder, self.page, self.focus = arg, 0, 0
            elif self.finding:
                if lib.relocate(self.finding, arg):
                    lib.save()
                    self.finding = None
                    self.show("songs", keep_list=True)
                    self.note = "FOUND IT"
                else:
                    self.note = "THAT SONG IS ALREADY LISTED"
            else:
                self.note = "ADDED" if lib.add(arg) else "ALREADY IN YOUR LIBRARY"
                lib.save()
        elif name == "folder":
            count = lib.add_folder(self.folder)
            lib.save()
            self.note = f"ADDED {count} SONGS"
        elif name == "sdcard":
            self.folder = removable_drive() if os.name == "nt" else Path("/run/media")
            self.page = 0
            if not self.folder.is_dir():
                self.folder, self.note = Path.home(), "NO SD CARD FOUND"
        elif name == "home":
            self.folder, self.page = Path.home(), 0
        elif name == "lists":
            self.show("lists")
        elif name == "newlist":
            lib.new_playlist()
            lib.save()
        elif name == "openlist":
            self.list_at = arg
            self.show("songs", keep_list=True)
        elif name == "droplist":
            lib.playlists.pop(self.list_at)
            lib.save()
            self.show("lists")
        elif name == "pick":
            self.show("pick", keep_list=True)
        elif name == "toggle":
            paths = lib.playlists[self.list_at]["paths"]
            paths.remove(arg) if arg in paths else paths.append(arg)
            lib.save()
        elif name == "page":
            self.page = (self.page + arg) % self.pages()
        elif name == "back":
            self.back()
        elif name == "close_player":
            self.on_done()
        elif name == "prev":
            player.skip(-1)
        elif name == "next":
            player.skip(1)
        elif name == "pause":
            player.pause()
        elif name == "shuffle":
            self.data["shuffle"] = not self.data["shuffle"]
        elif name == "repeat":
            self.data["repeat"] = REPEATS[(REPEATS.index(self.data["repeat"]) + 1) % len(REPEATS)]
        elif name == "volume":
            key, step = arg
            self.data[key] = max(0, min(8, self.data[key] + step))
            self.on_volume()

    def back(self):
        if self.view in ("browse", "pick"):
            self.finding = None
            self.show("songs", keep_list=True)
        elif self.view == "songs" and self.list_at is not None:
            self.show("lists")
        elif self.view == "lists":
            self.show("songs")
        else:
            self.on_done()

    def press(self, button):
        if button == "a" and self.buttons:
            _, name, arg = self.buttons[self.focus % len(self.buttons)]
            self.act(name, arg)
        elif button == "b":
            self.back()
        elif button == "start":
            self.on_done()
        elif button == "x":
            if self.buttons:                        # the song that is lit, not the last one played
                _, name, arg = self.buttons[self.focus % len(self.buttons)]
                if name == "song":
                    self.chosen = arg
                    self.act("remove")
                elif name == "remove":
                    self.act("remove")
        elif button in ("l", "r"):                  # previous and next, on whichever list is showing
            self.act("trackpage" if self.tab == "lofi" else "page", 1 if button == "r" else -1)

    def skip(self, by):
        """Ten seconds back or on, for a controller, which cannot tap the bar."""
        if self.bar:
            self.player.seek(min(max(0, self.player.position() + by), max(0, self.bar[1] - 1)))

    def tap(self, pos):
        if self.bar and self.bar[0].collidepoint(pos):
            box, length = self.bar
            return self.player.seek(length * (pos[0] - box.x) / box.width)
        super().tap(pos)

    # ---- drawing ----------------------------------------------------------
    def row(self, y, title, sub, right, name, arg, active=False, bad=False):
        s = self.s
        rect(s, 58, y, 524, 30, (250, 210, 130) if active else WHITE, INK)
        text(s, 68, y + 3, art.fit(title, 46), WOOD if bad else INK)
        text(s, 68, y + 17, art.fit(sub, 50), ROSE if bad else WOOD)
        text(s, 572 - art.width(right), y + 10, right, ROSE if bad else INK)
        self.spot((58, y, 524, 30), name, arg)

    def draw(self, canvas, _picture=None):
        self.s, self.buttons, self.bar = canvas, [], None
        shade = pygame.Surface((art.W, art.H), pygame.SRCALPHA)
        shade.fill((20, 12, 20, 175))
        canvas.blit(shade, (0, 0))
        self.panel(44, 6, 552, 388)
        text(canvas, 62, 20, "MUSIC PLAYER")
        for x, label, tab in ((372, "LOFI", "lofi"), (468, "MY MUSIC", "mine")):
            self.button(x, 16, 90 if tab == "lofi" else 108, label, TEAL if self.tab == tab else WOOD,
                        "tab", tab, h=20)
        rect(canvas, 62, 40, 512, 2, GOLD)
        (self.draw_lofi if self.tab == "lofi" else self.draw_mine)()
        self.draw_controls()
        # a note takes the hint's line, so the two never sit on top of each other
        center(canvas, 320, 374, self.note or f"{self.button_name('x')}: REMOVE FROM {'THIS LIST' if self.list_at is not None else 'LIBRARY'}. THE FILE STAYS.",
               ROSE if self.note else WOOD_L)
        self.outline()

    def draw_lofi(self):
        first = self.track_page * ROWS
        for n, name in enumerate(TRACKS[first:first + ROWS], first):
            playing = self.player.current is None and n == self.data["track"]
            kind = next((when for when, track in SEASONAL.items() if track == name), None)
            self.row(60 + (n - first) * 32, name.replace("-", " ").upper(),
                     f"FOR {kind.upper()}" if kind else "CAFE LOFI", "PLAYING" if playing else "", "lofi", n, playing)
        on = self.data["seasonal"]
        self.button(62, 224, 250, "BY SEASON: ON" if on else "BY SEASON: OFF", TEAL if on else WOOD, "seasonal", h=20)
        center(self.s, 420, 230, f"PAGE {self.track_page + 1}/{(len(TRACKS) + ROWS - 1) // ROWS}", WOOD)
        self.button(500, 224, 30, "-", WOOD, "trackpage", -1, h=20)
        self.button(544, 224, 30, "+", WOOD, "trackpage", 1, h=20)

    def draw_mine(self):
        s, lib = self.s, self.library
        rows = self.rows()
        self.page = min(self.page, self.pages() - 1)
        head = {"songs": "YOUR FILES STAY WHERE THEY ARE.", "lists": "PLAYLISTS",
                "pick": "CHOOSE SONGS FOR THE PLAYLIST", "browse": str(self.folder) if len(str(self.folder)) <= 52 else ".." + str(self.folder)[-50:]}[self.view]
        if self.view == "songs" and self.list_at is not None:
            head = lib.playlists[self.list_at]["name"]
        text(s, 62, 48, art.fit(head, 52), TEAL)
        if not rows:
            empty = {"songs": "NO SONGS YET. USE ADD.", "lists": "NO PLAYLISTS YET.",
                     "pick": "ADD SONGS TO YOUR LIBRARY FIRST.", "browse": "NOTHING TO ADD HERE."}
            center(s, 320, 130, empty[self.view], WOOD)
        for n, item in enumerate(rows[self.page * ROWS:][:ROWS]):
            y = 62 + n * 32
            if self.view == "lists":
                index = self.page * ROWS + n
                self.row(y, item["name"], f"{len(item['paths'])} SONGS", "OPEN", "openlist", index)
            elif self.view == "browse":
                up = item == self.folder.parent
                kind = "UP ONE FOLDER" if up else "FOLDER" if item.is_dir() else "SONG"
                right = "ADDED" if not item.is_dir() and lib.has(item) else ""
                self.row(y, ".." if up else item.name, kind, right, "open", item)
            else:
                path = Path(item["path"])
                missing = not path.is_file()
                try:
                    where = str(path.parent.relative_to(Path.home()))
                except ValueError:
                    where = str(path.parent)
                if self.view == "pick":
                    inside = item["path"] in lib.playlists[self.list_at]["paths"]
                    self.row(y, path.stem, where, "IN" if inside else "", "toggle", item["path"], inside)
                else:
                    self.row(y, path.stem, "FILE WAS MOVED - FIND IT" if missing else where,
                             "MISSING" if missing else clock(item["seconds"]), "song", item["path"],
                             item["path"] in (self.player.current, self.chosen), missing)
        y = 224
        if self.view == "songs":
            if self.list_at is None:
                self.button(62, y, 150, "ADD", WOOD, "browse", h=20)
                self.button(220, y, 150, "PLAYLISTS", WOOD, "lists", h=20)
            else:
                self.button(62, y, 90, "SONGS", WOOD, "pick", h=20)
                self.button(160, y, 140, "DELETE LIST", ROSE, "droplist", h=20)
                self.button(308, y, 70, "BACK", WOOD, "back", h=20)
            if self.chosen:
                self.button(386, y, 108, "REMOVE", ROSE, "remove", h=20)
        elif self.view == "lists":
            self.button(62, y, 150, "NEW LIST", WOOD, "newlist", h=20)
            self.button(220, y, 150, "BACK", WOOD, "back", h=20)
        elif self.view == "pick":
            self.button(62, y, 150, "DONE", TEAL, "back", h=20)
        else:
            self.button(62, y, 150, "ADD FOLDER", TEAL, "folder", h=20)
            self.button(220, y, 66, "HOME", WOOD, "home", h=20)
            self.button(292, y, 90, "SD CARD", WOOD, "sdcard", h=20)
            self.button(388, y, 70, "BACK", WOOD, "back", h=20)
        if self.pages() > 1:
            self.button(500, y, 30, "-", WOOD, "page", -1, h=20)
            self.button(544, y, 30, "+", WOOD, "page", 1, h=20)

    def draw_controls(self):
        s, player, d = self.s, self.player, self.data
        rect(s, 62, 250, 512, 2, GOLD)
        if player.current is None:
            title, length = TRACKS[d["track"] % len(TRACKS)].replace("-", " ").upper(), 0
        else:
            title = Path(player.current).stem
            length = next((x["seconds"] for x in self.library.songs if x["path"] == player.current), 0)
        text(s, 62, 258, "NOW PLAYING: " + art.fit(title, 40))
        at = min(player.position(), length) if length else 0
        text(s, 62, 275, clock(at) if length else "LOOP")
        rect(s, 110, 277, 414, 6, WHITE, INK)
        if length:
            rect(s, 110, 277, int(414 * at / length), 6, TEAL)
            rect(s, 106 + int(414 * at / length), 273, 8, 14, INK)
            self.bar = (pygame.Rect(110, 270, 414, 20), length)
            text(s, 532, 275, clock(length))
        self.button(62, 294, 70, "PREV", ROSE, "prev", h=22)
        self.button(138, 294, 90, "PLAY" if player.paused else "PAUSE", TEAL, "pause", h=22)
        self.button(234, 294, 70, "NEXT", ROSE, "next", h=22)
        self.button(316, 294, 130, "SHUFFLE", TEAL if d["shuffle"] else WOOD, "shuffle", h=22)
        self.button(452, 294, 122, "REP " + d["repeat"].upper(), WOOD, "repeat", h=22)
        for x, label, key in ((62, "MUSIC", "music"), (330, "RAIN", "rain")):
            text(s, x, 326, label)
            self.button(x + 46, 322, 20, "-", WOOD, "volume", (key, -1), h=18)
            for i in range(8):
                rect(s, x + 72 + i * 17, 323, 13, 16, TEAL if i < d[key] else WHITE, INK)
            self.button(x + 212, 322, 20, "+", WOOD, "volume", (key, 1), h=18)
        if self.bar:            # the bar can be tapped; these do the same job from a controller
            self.button(62, 346, 76, "-10 SEC", WOOD, "skip", -10, h=20)
            self.button(498, 346, 76, "+10 SEC", WOOD, "skip", 10, h=20)
        self.button(278, 346, 84, "CLOSE", WOOD, "close_player", h=20)
