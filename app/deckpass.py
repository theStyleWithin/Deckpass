#!/usr/bin/env python3
"""Deckpass: pass people, and they visit your Cafe Deckadia."""
import argparse
import datetime
import array
import math
import io
import os
import random
import sys
import subprocess
import threading
import time
import traceback
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
# never pop up Steam's keyboard by ourselves; Steam + X still opens it
os.environ.setdefault("SDL_ENABLE_SCREEN_KEYBOARD", "0")
# buttons by where they are, not what is printed on them: press() swaps A and B for Nintendo pads itself
os.environ.setdefault("SDL_GAMECONTROLLER_USE_BUTTON_LABELS", "0")
# Windows handhelds scale their screens by 150% or more: draw real pixels, or everything is blurred
os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
# mappings for pads SDL does not know by itself, so any pad's buttons sit in the same places
os.environ.setdefault("SDL_GAMECONTROLLERCONFIG_FILE",
                      os.path.join(os.path.dirname(os.path.abspath(__file__)), "gamecontrollerdb.txt"))
import pygame  # noqa: E402
from pygame._sdl2 import controller  # noqa: E402

import art  # noqa: E402
import awards  # noqa: E402
import backup  # noqa: E402
import floor  # noqa: E402
import antics  # noqa: E402
import calendar_screen  # noqa: E402
import chef  # noqa: E402
import clock  # noqa: E402
import day_screen  # noqa: E402
import dimmer  # noqa: E402
import plans  # noqa: E402
import pottery  # noqa: E402
import punch  # noqa: E402
import hd  # noqa: E402
import kitchen_layout  # noqa: E402
import nature  # noqa: E402
import pads  # noqa: E402
import pat  # noqa: E402
import payroll  # noqa: E402
import plugins  # noqa: E402
import simulate  # noqa: E402
import service  # noqa: E402
from art import CREAM, GOLD, INK, W, H, center, rect  # noqa: E402
import cafe_screens
from porch_arrange import PorchArrange
from cafe_screens import (BackupScreen, ArrangeScreen, BookScreen, CafeScreen, CardScreen, LayoutScreen,  # noqa: E402
                          SettingsMenu, LightsScreen)
from guests import Guests, ordinal, seating  # noqa: E402
import card  # noqa: E402
import family  # noqa: E402
import games  # noqa: E402
import playtime  # noqa: E402
import hardware  # noqa: E402
import recipes  # noqa: E402
import shifts  # noqa: E402
import townsfolk  # noqa: E402
from library import Library  # noqa: E402
from player import MUSIC, Player  # noqa: E402
from player_screen import PlayerScreen  # noqa: E402
from family_screens import FamilyScreen, PickerScreen  # noqa: E402
from wardrobe import WardrobeScreen  # noqa: E402
from roam import RoamScreen  # noqa: E402
from porch import PorchScreen
from porch_sky import StarScreen
from setup_screens import Screens  # noqa: E402
import boss  # noqa: E402
import state  # noqa: E402
import trackpad  # noqa: E402
import watch  # noqa: E402
import traylink  # noqa: E402
from state import Cafe  # noqa: E402
from store import data_dir, read_json, single_instance, write_json  # noqa: E402

SALE_EVERY = 45      # seconds between purchases by each seated visitor
SCENE = 120          # frames the doorman takes to see someone off
SMOOTH_LIMIT = 0.02  # seconds; a device slower than this at smoothing gets plain scaling
REPEAT_WAIT, REPEAT_EVERY = 0.45, 0.13
STICK_ON, STICK_OFF = 0.6, 0.5       # how far to push, and how far to let go
SAME_PRESS = 0.15                    # one press reported twice arrives within this many seconds
DEMO_NAMES = ["RAINYDAY77", "MOSSY CAT", "NIGHT OWL", "PIXEL PIP", "TEA LEAF", "SOFT RESET",
              "LOW BATTERY", "SIDE QUEST", "HALF HEART", "SAVE POINT", "COZY CRAB", "LATE TRAIN"]
DEMO_GAMES = ["STARFALL FARM", "MOSSLIGHT", "HEXRUNNER", "ORBITAL", "PIXEL DRIFT"]
ART = ["hills", "pet", "sunset", "flower"]


def demo_visitor(n):
    """A pretend person, for trying the game out. Only ever used with --demo."""
    rng = random.Random(n)
    sharing = rng.random() < .75
    games = rng.sample(DEMO_GAMES, 3)
    return {"id": f"{n:016x}", "name": DEMO_NAMES[n % len(DEMO_NAMES)],
            "status": rng.choice(["CHILL NIGHT", "SNACK BREAK", "ONE MORE RUN"]), "picture": b"",
            "last": games[0] if sharing else "", "fav": games[1:2] if sharing else [],
            "most": games if sharing else [],
            "device": rng.choice(hardware.DEVICES), "os": rng.choice(["SteamOS", "Bazzite", "CachyOS", "Arch"]),
            "bring": rng.choice(recipes.INGREDIENTS), "cafe": state.made_up(rng),
            "record": [rng.randrange(n) for n in (30, 60, 25, 9, 80)]}


def rain_sound():
    """Soft rain made on the spot: filtered noise, three seconds, looped."""
    freq, _, channels = pygame.mixer.get_init()
    rng, level, out = random.Random(5), 0.0, array.array("h")
    for _ in range(freq * 3):
        level += 0.25 * (rng.uniform(-1, 1) - level)
        out.extend([int(level * 9000)] * channels)
    return pygame.mixer.Sound(buffer=out.tobytes())


DISPLAY_MODES = ("fullscreen", "windowed", "borderless")


class App:
    def __init__(self, folder, windowed=False, demo=False):
        folder = Path(folder)
        self.demo = demo
        self.notes = folder                 # where the tray and the cafe leave each other notes
        self.in_tray, self.noted_window = False, 0.0
        self.told_tray = (0.0, None)
        self.rain_channel, self.quiet = None, False
        self.falls_sound, self.falls_channel, self.falls_loud = None, None, 0.0
        self.wild, self.wild_sounds = {}, {}                # sounds of nature playing, and loaded
        self.hail = boss.Hail()
        traylink.cafe_gone(folder)          # nothing left over from last time
        # the demo keeps its own cafe, so it never touches the real one
        self.root = folder / "demo" if demo else folder
        self.plugins, self.restart = plugins.Plugins(self), False
        self.mods = plugins.Plugins(self, "mods")
        self.addons = (self.mods, self.plugins)     # mods first, so plugins see the changed game
        self.rain, self.screens, self.chosen = None, None, False
        self.chime = None
        self.frozen = False
        try:
            pygame.mixer.pre_init(44100, -16, 2, 1024)
            mixer = True
        except NotImplementedError as e:          # a system missing a sound library
            print("no sound:", e, file=sys.stderr)
            mixer = False
        pygame.init()
        controller.init()
        self.trackpad, self.pointer, self.pointed = trackpad.Pad() if pads.on_steam_deck() else None, None, 0.0
        self.system_moved = -10.0       # when the system's own pointer last did something
        self.pad_press = None           # where our trackpad press began, until it is let go
        # as last chosen: full screen unless told otherwise. --windowed wins for this run only
        saved = read_json(self.root / "display.json", {}).get("mode")
        self.display_mode = "windowed" if windowed else saved if saved in DISPLAY_MODES else "fullscreen"
        self.doubled = False
        self.open_window()
        self.sharp = None                  # a work surface for in-between screen sizes
        self.smooth_cost, self.smooth = 0.0, True
        pygame.display.set_caption("Deckpass")
        self.canvas = pygame.Surface((W, H), pygame.SRCALPHA)
        self.scene_art = self.frame = None          # the HD room, and the room with the menus on it
        self.large, self.hidden = None, False       # the menus at HD size; nobody can see the window
        self.behind_another = False                 # something else has the keyboard
        self.is_deck = pads.on_steam_deck()
        self.handheld = hardware.device() in ("ROG Ally", "Legion Go", "AYN Thor")
        self.is_docked = pads.docked()
        self.pads = {}
        self.last_used = None
        for i in range(controller.get_count()):
            self.open_pad(i)
        self.message, self.message_until, self.news = "", 0, []
        self.tick = 0
        self.running = True
        self.held_way, self.repeat = None, 0.0
        self.pulled = set()                     # triggers that are in
        self.stick_way, self.stick_pad, self.heard = None, None, {}
        self.helper_state, self.checked = "", 0.0
        self.sound_ok = mixer and pygame.mixer.get_init() is not None
        if self.sound_ok:
            pygame.mixer.set_num_channels(16)       # room for nature alongside the falls and the knocks
        if self.sound_ok:
            self.rain = rain_sound()
            self.rain_channel = self.rain.play(loops=-1)
        pygame.key.stop_text_input()
        # opening the cafe ends a pause; Game Mode has no tray to resume from
        (self.root / "paused").unlink(missing_ok=True)
        family.tidy(self.root)
        imported = self.root / "imported.json"
        arrived = imported.is_file()
        imported.unlink(missing_ok=True)
        self.adding = None              # a profile being set up, if any
        self.open_profile(family.load(self.root)["active"])
        if len(family.profiles(self.root)) > 1:     # ask who's playing before anyone plays
            self.screens, self.chosen = None, False
            self.screen = PickerScreen(self)
        if arrived:
            self.say("BACKUP IMPORTED")

    # ---- backups -------------------------------------------------------------
    def open_backup(self, back=None):
        """Export and import. Never from a child's cafe, and behind a PIN where there is one."""
        if backup.is_child(self.me):
            return

        def show():
            self.screen = BackupScreen(self, back or self.home)

        if self.me.data["role"] != "parent" and family.children(self.root):
            return self.ask_parent(show, "A PARENT'S PIN")
        self.ask(self.me, show)

    def import_backup(self, incoming):
        """Write the profiles in, then start again so nothing old is saved over them."""
        self.leave()
        self.chosen, self.frozen = False, True
        try:
            backup.restore(self.root, self.profile, incoming)
        except OSError as e:
            print(f"import: {e}", file=sys.stderr)
        self.restart, self.running = True, False

    # ---- the window ------------------------------------------------------------
    def open_window(self):
        try:
            desktop = pygame.display.get_desktop_sizes()[0]
        except (IndexError, pygame.error):
            desktop = (1280, 800)
        size, flags = {
            "fullscreen": ((0, 0), pygame.FULLSCREEN),
            "windowed": ((min(1280, desktop[0]), min(800, desktop[1])), pygame.RESIZABLE),
            "borderless": (desktop, pygame.NOFRAME),
        }[self.display_mode]
        # On a 4K television, draw at half size and let the graphics chip double it:
        # enlarging every frame in software is what would make the cafe choppy there
        large = self.display_mode != "windowed" and (desktop[0] > 2560 or desktop[1] > 1600)
        if large:
            size, flags = (desktop[0] // 2, desktop[1] // 2), flags | pygame.SCALED
        if large != self.doubled:       # SDL cannot change this on a window that is already open
            pygame.display.quit()
            pygame.display.init()
            pygame.display.set_caption("Deckpass")
            pygame.key.stop_text_input()
            self.doubled = large
        self.window = pygame.display.set_mode(size, flags)
        if self.display_mode == "borderless" and not large:
            try:        # over the whole screen; some desktops place windows themselves
                pygame.Window.from_display_module().position = (0, 0)
            except (AttributeError, pygame.error):
                pass

    def set_display(self, mode):
        """Change how the game sits on the screen, and remember it for this device."""
        if mode not in DISPLAY_MODES or mode == self.display_mode:
            return
        before, self.display_mode = self.display_mode, mode
        try:
            self.open_window()
        except pygame.error as e:
            print(f"display: {e}", file=sys.stderr)
            self.display_mode = before
            self.open_window()
            return self.say("THIS SCREEN CAN'T DO THAT")
        try:
            write_json(self.root / "display.json", {"mode": mode})
        except OSError:
            self.say("COULD NOT SAVE")

    # ---- the tray ------------------------------------------------------------
    def can_minimize(self):
        """Steam's Game Mode has one screen and no tray or taskbar, so there is nothing to offer."""
        return os.environ.get("XDG_CURRENT_DESKTOP") != "gamescope" and not os.environ.get("SteamGamepadUI")

    def to_tray(self):
        """Carry on out of sight. Without a tray icon to come back from, the taskbar instead."""
        try:
            window = pygame.Window.from_display_module()
            if traylink.tray_there(self.notes):
                window.hide()
                self.in_tray = True
            else:
                window.minimize()
        except (AttributeError, pygame.error) as e:
            print(f"minimize: {e}", file=sys.stderr)
            return
        self.noted_window = 0.0             # tell the tray straight away

    def from_tray(self, windowed=False):
        if self.in_tray or self.hidden:
            self.hail.expect(back=True)
        self.in_tray = self.hidden = self.behind_another = False
        try:
            window = pygame.Window.from_display_module()
            window.show()
            window.restore()
            if windowed and self.display_mode != "windowed":
                self.display_mode = "windowed"      # for now: the saved choice is not changed
                self.open_window()
            self.window = pygame.display.get_surface()
            pygame.Window.from_display_module().focus()
        except (AttributeError, pygame.error) as e:
            print(f"window: {e}", file=sys.stderr)
        self.noted_window = 0.0

    def hush(self):
        """Pause or resume the music and rain, from the tray."""
        self.quiet = not self.quiet
        self.player.hush(self.quiet)
        if self.rain_channel:
            self.rain_channel.pause() if self.quiet else self.rain_channel.unpause()

    def mind_the_tray(self):
        now = time.monotonic()
        if now - self.noted_window < .5:
            return
        self.noted_window = now
        what = traylink.asked(self.notes)
        if what == "close":
            self.running = False
        elif what == "tray":
            self.to_tray()
        elif what in ("show", "window"):
            self.from_tray(what == "window")
        elif what == "sound":
            self.hush()
        if self.in_tray and not traylink.tray_there(self.notes):
            self.from_tray()                # the icon has gone: never leave anyone with no way back
        told = (self.in_tray, self.quiet)
        if told != self.told_tray[1] or now - self.told_tray[0] > 2 or self.noted_window != now:
            self.told_tray = (now, told)
            traylink.cafe_says(self.notes, *told)

    # ---- profiles ------------------------------------------------------------
    def open_profile(self, pid):
        """Load one person's save: their cafe, visitors, settings and music."""
        self.hail.expect()
        self.profile, self.folder = pid, family.folder_of(self.root, pid)
        self.chess_table = None                 # the next person gets their own board
        self.cafe = Cafe(self.folder / "cafe.json")
        self.data = self.cafe.data
        self.me = family.open_me(self.root, pid)
        if any(a.ran for a in self.addons) and self.me.data["done"] and not self.plugins.allowed():
            # plugin code is still in memory and cannot be taken back out: start clean
            self.restart, self.running = True, False
        self.guests = Guests(self.folder)
        gone = [gid for gid in self.me.parent_blocks if gid in self.guests.all]
        for gid in gone:            # a parent blocked them since this cafe was last open
            self.guests.forget(gid)
        try:        # the same key the passing helper signs with, so both agree on your ingredient
            self.card_id = card.id_for(card.public_bytes(card.load_key(self.folder / "key")))
        except (OSError, ValueError):
            self.card_id = ""
        self.pictures = {}          # decoded guest pictures
        self.found, self.noted = None, -60.0
        self.sales = 0.0
        self.floor, self.floor_clock = floor.Floor(), 0     # who is walking in and being served
        self.chef = chef.Chef()     # the pastry chef's routine, wherever you are looking
        self.shift = shifts.Shifts()        # which of the two doormen is on
        self.town = townsfolk.Town()        # the built-in visitors
        self.patting = self.patted = self.purring = None    # head pats: [since, answer], the last one, the sound
        self.antics = antics.Antics()                       # who the player is dangling
        self.antics.can_lift = self.punching_allowed
        self.brawl = punch.Brawl()                          # who has just been punched
        self.my_seat = None                                 # the chair you are sitting in
        self.noted = -60.0                                  # when the calendar last looked for a game
        self.looking = self.found = None                    # that look, and what it found
        self.reminded = -60.0                               # and for a plan that is due
        self.turned, self.scene = 0, 0      # people to turn away, frames left of the current one
        self.demo_next = len(self.guests.all)
        self.simulate_in = simulate.FIRST_AFTER
        self.message, self.message_until, self.news = "", 0, []
        self.helper_state, self.checked = "", 0.0
        self.chosen = True          # someone is really playing, not just at the picker
        if gone:
            self.save_guests()
        self.visit = None           # [start, last seen] of a child's play time
        self.player = Player(self.data, Library(self.folder), self.sound_ok)
        self.player.quiet = self.quiet
        if self.sound_ok:
            self.player.lofi()
            self.volume()
        self.screens = None         # setup or music, drawn over everything
        self.home = CafeScreen(self)
        self.screen = self.home
        self.settle()               # guests from before recipes and stamps count too
        if not self.me.data["done"]:
            self.open_setup()
        else:
            self.publish()
        self.collect()

    def enter(self, pid):
        """Switch to a profile and remember it: passing now uses its card."""
        self.leave()
        family.set_active(self.root, pid)
        pygame.key.stop_text_input()
        self.open_profile(pid)
        if self.me.data["role"] == "child" and self.me.data["done"]:
            self.say("A GROWN-UP CAN SEE HOW LONG YOU PLAY")

    def leave(self):
        """Save what is open before another profile takes over."""
        if self.chosen:
            self.count_time(force=True)
            self.close()

    def count_time(self, force=False):
        """Keep a child's play time, saved every half minute."""
        if not self.chosen or self.me.data["role"] != "child" or not self.me.data["done"]:
            return
        now = time.time()
        # a new visit after sleep, a changed clock or midnight, so each day keeps its own time
        if (not self.visit or not 0 <= now - self.visit[1] <= 120
                or playtime.date(now) != playtime.date(self.visit[0])):
            self.visit = [now, now]
            force = True
        if force or now - self.visit[1] >= 30:
            self.visit[1] = now
            try:
                playtime.record(self.folder, *self.visit)
            except OSError:
                pass

    def cancel_keyboard(self):
        self.screens = None
        pygame.key.stop_text_input()

    def ask(self, lock, then, prompt=None):
        """Show the PIN pad, and do something only if the PIN is right."""
        if not lock.data["pin"]:
            return then()

        def passed():
            self.cancel_keyboard()
            then()

        self.screens = Screens(lock, pictures=[], game_list=[], on_done=self.cancel_keyboard,
                               unlock=passed, prompt=prompt)
        pygame.key.start_text_input()

    def current_game(self):
        """(app id, name) of the game last played, for a new journal entry to start on."""
        played = self.data["played"]
        if not played:
            return "", ""
        name = played[max(played)]
        return next((appid for appid, n in games.installed() if n == name), ""), name

    def write_note(self, then, title="WHAT'S THE PLAN?", limit=plans.LONGEST, start=""):
        """The keyboard, for a line of text."""
        self.screens = Screens(self.me, pictures=[], game_list=[], on_done=self.cancel_keyboard, trusted=True)
        self.screens.on_note = then
        self.screens.step = "note"
        self.screens.note_title, self.screens.note_limit = title, limit
        self.screens.open_keyboard("note")
        self.screens.entry = "".join(c for c in start if c in art.FONT)[:limit]
        self.screens.shift = not self.screens.entry
        pygame.key.start_text_input()

    def remind(self):
        """Say when something on the calendar is due."""
        if not self.chosen or time.monotonic() - self.reminded < 5:
            return
        self.reminded = time.monotonic()
        self.call_auction()
        try:
            now = plans.due(self.folder)
        except OSError:
            return
        for plan in now:
            words = f"{day_screen.told_at(self, plans.moment(plan['at']))}  {plan['text']}"
            self.news.append(f"PLAN: {day_screen.printable(plan['text'])}"[:44])
            self.play_chime()
            awards.pop_up(words, "Deckpass reminder")

    def call_auction(self):
        """An in-game event: tell a potter, once, on the morning of their auction day."""
        data, today = self.cafe.data["pottery"], datetime.date(*clock.now()[:3])
        if not data["pots"] or pottery.next_auction(data, today) != today \
                or getattr(self, "auction_told", None) == (today, self.folder):
            return
        self.auction_told = (today, self.folder)
        crated = any(p["where"] == "crate" for p in data["pots"])
        words = "IT IS AUCTION DAY!" + (" POTTERY, THEN AUCTION" if crated else " CRATE A POT TO SELL")
        self.news.append(words[:44])
        self.play_chime()
        awards.pop_up(words, "Deckpass event")

    def ask_parent(self, then, prompt=None):
        self.ask(family.gatekeeper(self.root), then, prompt)

    def pick(self, pid, trusted=False):
        if trusted or not family.locked(self.root, pid):
            return self.enter(pid)
        self.ask(family.lock_for(self.root, pid), lambda: self.enter(pid))

    def switch(self):
        """Back to WHO'S PLAYING. Leaving a child's cafe takes a parent."""
        def go(trusted=False):
            self.leave()
            self.chosen, self.visit = False, None       # nobody is playing until they pick
            self.screen = PickerScreen(self, trusted)

        if self.me.data["role"] != "child":
            return go()
        name = "".join(c if c in art.FONT else "?" for c in self.me.data["name"])[:12]
        self.ask_parent(lambda: go(True), f"LEAVE {name.upper()}'S CAFE? ASK A PARENT")

    def open_family(self):
        def show():
            self.screen = FamilyScreen(self)

        self.ask(family.open_me(self.root, self.profile), show)

    def add_profile(self, role):
        """A new child, parent or other adult, straight into their setup."""
        before = family.load(self.root)["active"]     # whoever last played, not what is loaded
        pid = family.add(self.root)
        if not pid:
            return
        if role == "child":
            try:
                family.new_child(self.root, pid)
            except OSError:         # never leave a child's profile without its locks
                try:
                    family.remove(self.root, pid)
                except OSError:
                    pass
                return self.say("COULD NOT SAVE")
        self.enter(pid)
        self.adding = pid
        family.set_active(self.root, before)        # passing stays on whoever last played
        if role == "parent":
            self.me.data["role"] = "parent"         # the tick box starts ticked
        if self.save_me():      # says "not finished", so quitting here leaves nothing behind
            try:
                (family.folder_of(self.root, pid) / family.NEW).touch()
            except OSError:
                self.say("COULD NOT SAVE")
        self.screens = Screens(self.me, on_done=self.close_setup, trusted=True, cancel=self.abandon,
                               wardrobe=self.cafe.data["owned"])
        pygame.key.start_text_input()

    def abandon(self):
        """Give up on a half-made profile."""
        pid, self.adding = self.adding, None
        self.chosen = False
        self.cancel_keyboard()
        try:
            family.remove(self.root, pid)
        except OSError:                 # a full disk: the half-made profile waits for a later start
            pass
        self.open_profile(family.load(self.root)["active"])
        self.chosen = False
        self.screen = PickerScreen(self)

    def child_settings(self, pid):
        """A parent changes a child's safety settings without opening their cafe."""
        self.screens = Screens(family.open_me(self.root, pid), pictures=[], game_list=[],
                               on_done=self.cancel_keyboard, start="parents", trusted=True)

    # ---- screens -----------------------------------------------------------
    def open_setup(self, start="who"):
        self.screen = self.home
        others = self.me.data["role"] == "parent" and bool(family.children(self.root))
        self.screens = Screens(self.me, on_done=self.close_setup, start=start, others=others,
                               wardrobe=self.cafe.data["owned"])
        pygame.key.start_text_input()

    def close_setup(self):
        self.screens = None
        pygame.key.stop_text_input()
        self.me.data.clear()
        self.me.data.update(family.open_me(self.root, self.profile).data)       # drop unsaved changes
        if self.me.data["done"]:
            self.publish()
        if self.adding and self.me.data["done"]:       # hand back to whoever is next
            self.adding = None
            self.leave()
            self.chosen, self.visit = False, None
            self.screen = PickerScreen(self)

    def close_player(self):
        self.screens = None
        self.save()

    def action(self, name, arg=None):
        """Buttons on the cafe screen, and moves between screens."""
        if name == "quit":
            self.running = False
        elif name == "roam" and self.hd_on():
            self.screen = RoamScreen(self, self.screen)
            self.screen.mayhem.held = pottery.carried(self.cafe.data["pottery"])     # as you left off
            self.screen.resume()
        elif name == "wardrobe":
            self.screen = WardrobeScreen(self, self.screen)
        elif name == "me":
            self.open_setup()
        elif name == "settings":
            self.screen = SettingsMenu(self, self.screen)
        elif name == "parents":
            self.open_setup("parents")
        elif name == "family":
            self.open_family()
        elif name == "switch":
            self.switch()
        elif name == "arrange":
            self.screen = ArrangeScreen(self)
        elif name == "cafe":
            self.screen = self.home
        elif name in ("gift", "polish"):
            # that button is about to go: leave the selection where pressing again does no harm
            self.screen.focus = next((i for i, b in enumerate(self.screen.buttons) if b[1] == "calendar"), 0)
            self.spend(name)
        elif name == "calendar":
            self.screen = calendar_screen.CalendarScreen(self, self.screen)
        elif name == "music":
            self.screens = PlayerScreen(self.player, self.data, self.volume, self.close_player, self.button_name)
        elif name == "book":
            self.screen = BookScreen(self, self.screen)
        elif name == "card" and arg in townsfolk.PEOPLE:
            person = townsfolk.PEOPLE[arg]
            self.say(f"{person['name']}: {person['lines'][self.tick // 90 % len(person['lines'])]}")
        elif name == "card" and self.guest(arg):
            self.screen = CardScreen(self, arg, self.screen)
        elif name == "greet":
            self.greet()
        elif name == "letall":
            self.let_all_in()
        elif name == "layouts":
            self.screen = LayoutScreen(self, self.screen)
        elif name == "demo" and self.demo:
            self.add_demo_visitor()
        elif name == "dim":
            self.screen = LightsScreen(self, self.screen)
        elif name == "look":
            self.data["look"] = "classic" if self.data["look"] == "hd" else "hd"
            art.HD = self.hd_on()
            self.save()
        elif name == "padtype":
            import cafe_screens
            self.screen = cafe_screens.ControllerScreen(self, self.screen)

    # ---- you, as others see you --------------------------------------------
    def my_picture(self):
        kind = self.me.data["picture"]
        if kind == "own":
            try:
                return pygame.image.load(str(self.folder / "picture.png"))
            except (pygame.error, OSError):
                kind = "pet"
        return art.picture(kind if kind in ART else "pet")

    def publish(self):
        """Make the small picture for your card and start or stop passing."""
        try:
            image = self.my_picture()
            small = pygame.Surface((96, 96))
            small.blit(pygame.transform.scale(image, (96, 96)), (0, 0))
            for side in (96, 64, 48):
                out = pygame.transform.smoothscale(small, (side, side))
                buffer = io.BytesIO()
                pygame.image.save(out, buffer, "card.jpg")
                if len(buffer.getvalue()) <= 9000:
                    break
            self.folder.mkdir(parents=True, exist_ok=True)
            (self.folder / "card.jpg").write_bytes(buffer.getvalue())
            (self.folder / "card.dirty").touch()
        except (pygame.error, OSError) as e:
            print("card picture:", e, file=sys.stderr)
        if not self.demo:
            service.request(self.me.data["done"] and self.me.data["passing"] != "off")
        self.checked = 0

    def passing_state(self):
        if self.demo:
            return "DEMO"
        if self.me.data["passing"] == "off":
            return "OFF"
        if time.monotonic() - self.checked > 2:
            self.checked = time.monotonic()
            status = read_json(self.root / "status.json", {})
            fresh = isinstance(status.get("at"), (int, float)) and time.time() - status["at"] < 90
            self.helper_state = {"ON": "ON", "OFF": "PAUSED", "NO BLUETOOTH": "NO BT",
                                 "BLUETOOTH OFF": "BT OFF",
                                 "BLUETOOTH BLOCKED": "BT OFF"}.get(
                status.get("state"), "STARTING") if fresh else "STARTING"
        return self.helper_state

    # ---- visitors -----------------------------------------------------------
    def everyone(self):
        return self.guests.ordered()

    def guest(self, guest_id):
        return self.guests.all.get(guest_id)

    def staff(self):
        if self.data["staff"] != "guests":
            return []
        return [g for g in self.everyone() if g.get("staff")][:3]

    def sitting(self, seats):
        away = {g["id"] for g in self.staff() + self.guests.at_gate()}
        if self.hd_on():                    # pretend visitors are the cast: they come and go as townsfolk
            away |= {g["id"] for g in self.everyone() if g.get("simulated")}
        there = seating([g for g in self.everyone() if g["id"] not in away], seats)
        mine = self.my_seat
        if mine is not None and mine in there:          # you have that chair: they take another
            free = next((n for n in range(seats) if n != mine and n not in there), None)
            moved = there.pop(mine)
            if free is not None:
                there[free] = moved
        if self.hd_on():                    # townsfolk take only what is left
            there.update(self.town.seated(there, seats, mine, {n for n in range(seats) if self.cafe.blocker(n)}))
        return there

    # ---- the gate -------------------------------------------------------------
    def needs_parent(self, g):
        return self.me.rule("approve") and not g["approved"]

    def greet(self):
        waiting = self.guests.at_gate()
        if waiting:
            self.screen = CardScreen(self, waiting[0]["id"], self.home)

    def welcome(self, guest_id):
        """Let one in. Children's cafes wait for a parent first."""
        g = self.guest(guest_id)
        if not g or self.needs_parent(g):
            return False
        g["waiting"] = False
        self.save_guests()
        self.come_in(g)
        self.settle([g])
        return True

    def let_all_in(self):
        held, came = 0, []
        for g in self.guests.at_gate():
            if self.needs_parent(g):
                held += 1
            else:
                g["waiting"] = False
                came.append(g)
        self.save_guests()
        for g in came:
            self.come_in(g)
        self.settle(came)
        if held:
            self.say(f"{held} WAITING FOR A PARENT")

    def come_in(self, g):
        """Past the doorman: they walk to a seat and the waitress takes their order."""
        if g.get("simulated"):
            key = simulate.townsperson(g["id"])
            if key and self.hd_on() and key not in self.town.inside and len(self.town.inside) < townsfolk.INDOORS:
                self.town.outside.pop(key, None)
                self.town.inside[key] = {"since": self.floor_clock, "seat": None}
                self.floor.arrive(key, g["count"], self.floor_clock)
                self.floor.wants[key] = townsfolk.PEOPLE[key]["order"]
            return
        self.town.quiet = self.floor_clock
        if self.hd_on():
            self.floor.arrive(g["id"], g["count"], self.floor_clock)

    def met(self, person):
        """Is this someone real, met by passing? Not a pretend visitor or one of the townsfolk."""
        g = self.guest(person)
        return bool(g and not g.get("simulated"))

    def chairs(self):
        """{person: where their chair is}, for everyone who has one."""
        seats = self.cafe.seats()

        def at(n):
            return self.cafe.pieces[seats[n][0]]["x"] + seats[n][1] * 36, self.cafe.pieces[seats[n][0]]["y"]
        chairs = {g["id"]: at(n) for n, g in self.sitting(len(seats)).items()}
        if self.my_seat is not None and self.my_seat < len(seats):
            chairs[floor.YOU] = at(self.my_seat)
        return chairs

    def effects(self):
        """Tell the clock which of the calendar's effects this person has switched off."""
        clock.off = set(self.cafe.data["effects_off"])
        clock.set_fast(self.cafe.data["fast_time"])

    def note_game(self, force=False):
        """Put the game being played today on the calendar. One a day, the latest; never a blocked one.

        Steam's records can be large, so the regular look happens on the side. force waits for it."""
        if not self.chosen or not self.me.data["done"] or not self.cafe.data["track_games"]:
            return
        if force:
            self.noted = time.monotonic()
            self.look_for_games()
        elif time.monotonic() - self.noted >= 60 and not (self.looking and self.looking.is_alive()):
            self.noted = time.monotonic()
            self.looking = threading.Thread(target=self.look_for_games, daemon=True)
            self.looking.start()
        if not self.found:
            return
        day, names = self.found
        self.found = None
        name = next((n for n in names if not self.me.game_blocked(n)), None)
        if name and self.cafe.data["played"].get(day) != name:
            self.cafe.data["played"][day] = name
            self.cafe.save()

    def spend(self, name):
        """The day's gift, or coins spent on a polish."""
        if name == "gift":
            coins = self.cafe.take_gift()
            if coins:
                self.save()
                self.say(f"TODAY'S GIFT: {coins} COINS!")
        elif self.cafe.polish():
            self.save()
            self.say("ALL POLISHED AND SHINY UNTIL MIDNIGHT")
        else:
            self.say(f"A POLISH COSTS {state.POLISH} COINS")

    def look_for_games(self):
        day = playtime.date(time.time())
        try:
            self.found = day, games.played_on(day)
        except (OSError, ValueError, OverflowError) as e:
            print("games:", e, file=sys.stderr)

    def stand_up(self):
        self.my_seat = None
        self.floor.cancel(floor.YOU)

    def pat_her(self):
        """A click on the waitress: a head pat. Holding still lifts her instead."""
        if self.patting and self.tick - self.patting[0] < pat.AGAIN:
            return
        self.patted = pat.pick(self.patted)
        self.patting = [self.tick, self.patted]
        self.purr()

    def purr(self):
        if self.sound_ok and awards.sound_on(self.root):
            if self.purring is None:
                freq, _, channels = pygame.mixer.get_init()
                self.purring = pygame.mixer.Sound(buffer=pat.purr(freq, channels).tobytes())
            self.purring.stop()
            self.purring.play()

    def goof_about(self):
        """Lifting people works only with the painted cafe in view; anything else puts them back."""
        if self.hd_on() and self.chosen and not self.screens and self.screen is self.home:
            self.antics.step(self.floor, self.chairs(), self.tick)
        elif self.antics.held or self.antics.loose or self.antics.press:
            self.antics.clear()
            self.floor.held.clear()
        if not isinstance(self.screen, RoamScreen) and self.my_seat is not None:
            self.stand_up()
        if not isinstance(self.screen, RoamScreen) and self.brawl.hurt:
            self.brawl.release(self.floor, self.chairs())
        if self.antics.did:
            for what, key in self.antics.did:
                self.cafe.antic(what, key)
            self.antics.did.clear()
            self.cafe.save()

    def serve_tables(self):
        """Service goes on while the cafe is in view, and waits while a menu is open."""
        if not self.hd_on():
            self.floor.clear()
            self.town.clear()
        elif self.chosen and not self.screens and (
                self.screen is self.home or isinstance(self.screen, RoamScreen) and not self.screen.guest):
            self.floor_clock += 1
            self.floor.pace = 3 if self.cafe.cheat("turbo") else 1
            seats = len(self.cafe.seats())
            taken = set(self.sitting(seats)) | ({self.my_seat} - {None})
            blocked = {n: self.cafe.blocker(n) for n in range(seats) if n not in taken}
            free = sum(1 for q in blocked.values() if not q)
            in_the_way = next((((self.cafe.pieces[self.cafe.seats()[n][0]]["x"] + self.cafe.seats()[n][1] * 36,
                                 q["y"] + 26), q["kind"]) for n, q in blocked.items() if q), None)
            townsfolk.remember(self.cafe.data["pottery"]["fans"], datetime.date(*clock.now()[:3]))
            self.town.step(self.floor_clock, self.floor, free,
                           [g for g in self.guests.at_gate() if not g.get("simulated")], self.chairs, in_the_way)
            self.floor.step(self.floor_clock, self.chairs())
            self.shift.step()
            roam = self.screen if isinstance(self.screen, RoamScreen) else None
            if not (chef.KEY in self.brawl.hurt or roam and chef.KEY in roam.bonked):
                self.chef.step(self.floor.pace, kitchen_layout.of(self.cafe.data)["spots"])

    # ---- recipes and passport --------------------------------------------------
    def jar(self):
        return recipes.mine(self.card_id)

    def would_unlock(self, g):
        """Dishes that welcoming this visitor would put on the menu."""
        pantry = self.data["pantry"] + [g.get("bring")]
        return [n for n in recipes.unlocked(pantry, self.jar()) if n not in self.data["recipes"]]

    def settle(self, came=()):
        """Take in what new arrivals brought, then award any dishes and stamps."""
        d = self.data
        before = (list(d["pantry"]), list(d["recipes"]), list(d["stamps"]))
        have = set(d["pantry"]) | {g.get("bring") for g in came}
        d["pantry"] = [i for i in recipes.INGREDIENTS if i in have]
        new = [n for n in recipes.unlocked(d["pantry"], self.jar()) if n not in d["recipes"]]
        d["recipes"] = [n for n in recipes.NAMES if n in d["recipes"] or n in new]
        welcomed = [g for g in self.guests.all.values() if not g.get("waiting")]
        won = set(recipes.earned(welcomed, d["recipes"])) | set(d["stamps"])      # never taken back
        d["stamps"] = [s[0] for s in recipes.STAMPS if s[0] in won]
        if new:
            self.say(f"NEW ON THE MENU: {new[0].upper()}" if len(new) == 1 else f"{len(new)} NEW DISHES ON THE MENU")
        if before != (d["pantry"], d["recipes"], d["stamps"]):
            self.save()

    # ---- achievements ----------------------------------------------------------
    def play_chime(self):
        """The achievement sound, made the first time it is needed."""
        if not self.sound_ok or not awards.sound_on(self.root):
            return
        if self.chime is None:
            freq, _, channels = pygame.mixer.get_init()
            self.chime = pygame.mixer.Sound(buffer=awards.chime(freq, channels).tobytes())
        self.chime.play()

    def check_awards(self):
        """Unlock anything newly deserved, and say so: in the game, and outside it if asked."""
        if not self.chosen or not self.me.data["done"]:
            return
        d = self.data
        seats = len(self.cafe.seats())
        seated = len(self.guests.all) - len(self.guests.at_gate()) - len(self.staff())
        new = [k for k in awards.earned(d, list(self.guests.all.values()), self.me.cafe_name(),
                                        self.player.current is not None, 0 < seats <= seated)
               if k not in d["awards"]]
        if not new:
            return
        d["awards"] += new
        tip = sum(map(awards.pays, new))
        d["wallet"] += tip
        for k in new:
            for a in self.addons:
                a.emit("award", k, awards.TITLES[k])
        words = awards.TITLES[new[0]] if len(new) == 1 else f"{len(new)} ACHIEVEMENTS"
        self.news.append(f"UNLOCKED: {words}. +{tip} TO YOUR WALLET")
        if d["notify"]:
            self.play_chime()
            awards.pop_up(words.capitalize())
        self.save()

    def turn_away(self, count=1):
        self.turned = min(3, self.turned + count)   # a few scenes, never a long parade

    def save_guests(self):
        if self.frozen:
            return
        try:
            self.guests.save()
        except OSError:
            self.say("COULD NOT SAVE")

    def cheats_allowed(self):
        """Grown-ups always; a child only if a parent said so. Mods and plugins stay shut to them."""
        me = self.me.data
        if not me["done"]:
            return False
        return me["cheats_ok"] or (me.get("role") != "child" and not me.get("child"))

    def is_child(self):
        me = self.me.data
        return me.get("role") == "child" or bool(me.get("child"))

    def rough_permitted(self):
        """Grown-ups always; a child only if a parent said so."""
        me = self.me.data
        return me["punch_ok"] or (me.get("role") != "child" and not me.get("child"))

    def punching_allowed(self):
        """Punching, lifting, throwing and smashing: permitted, and not switched off."""
        return self.me.data["done"] and self.me.data["rough"] and self.rough_permitted()

    def pretend_visitor(self):
        """One of the cast drops by; the doorman waves them straight in. False if there is nobody new."""
        data = simulate.next_visitor(list(self.guests.all.values()), time.strftime("%Y-%m-%d"),
                                     self.me.blocked_ids())
        if not data or data["id"] in self.me.blocked_ids():
            return False
        g, counted = self.guests.meet(data)
        g.update(simulated=True, revealed=True, approved=True, waiting=False)   # not real: no gate for them
        self.save_guests()
        self.come_in(g)
        self.settle([g])
        self.announce(g, counted)
        if counted and self.data["notify"]:
            self.play_chime()
        return True

    def simulate(self, dt):
        """Bring a pretend visitor now and then, on an account where a parent asked for it."""
        if not (self.chosen and self.me.data["done"] and self.me.data["simulated"]) or self.screens:
            return
        self.simulate_in -= dt
        if self.simulate_in > 0:
            return
        self.simulate_in = simulate.EVERY
        self.pretend_visitor()

    def visible(self, g):
        if g.get("simulated"):      # made from our own lists: nothing a stranger wrote
            return True
        return bool(g["revealed"] and not self.me.rule("blurred")
                    and not (self.me.rule("approve") and not g["approved"]))

    def picture(self, g, visible=None, side=18):
        """A guest's picture, blurred unless you have revealed it."""
        visible = self.visible(g) if visible is None else visible
        key = (g["id"], g.get("picture_mark"), visible, side)
        if key not in self.pictures:
            image = None
            if g.get("has_picture"):
                try:
                    image = pygame.image.load(str(self.guests.picture_path(g["id"])))
                except (pygame.error, OSError):
                    pass
            if image is None:
                image = art.picture(ART[int(g["id"][-2:], 16) % len(ART)])
            flat = pygame.Surface(image.get_size(), 0, 32)
            flat.blit(image, (0, 0))
            if len(self.pictures) > 400:
                self.pictures.clear()
            self.pictures[key] = pygame.transform.scale(flat, (side, side)) if visible else art.soften(flat, side)
        return self.pictures[key]

    def approve(self, guest_id):
        def done():
            self.guest(guest_id)["approved"] = True
            self.save_guests()

        if not self.me.data["pin"]:
            return done()
        self.screens = Screens(self.me, pictures=[], game_list=[], on_done=self.close_setup,
                               unlock=lambda: (done(), self.close_setup()))
        pygame.key.start_text_input()

    def block_game(self, name, then):
        """A parent hides a game from every card, from now on."""
        def done():
            self.me.block_game(name)
            try:
                self.me.save()
            except OSError:
                return self.say("COULD NOT SAVE")
            then()

        if not self.me.data["pin"]:
            return done()
        self.screens = Screens(self.me, pictures=[], game_list=[], on_done=self.close_setup,
                               unlock=lambda: (done(), self.close_setup()))
        pygame.key.start_text_input()

    def block(self, guest_id):
        g = self.guest(guest_id)
        if not g:
            return
        if not any(b["id"] == guest_id for b in self.me.data["blocked"]):
            self.me.data["blocked"].append({"id": guest_id, "name": g["name"]})
            try:
                self.me.save()
            except OSError:
                return self.say("COULD NOT SAVE")
        self.guests.forget(guest_id)
        self.save_guests()
        self.turn_away()
        d = self.me.data
        away = d["hide_parent"] and d["role"] == "adult" and not d["child"]       # as the PARENT tab is
        self.say("BLOCKED. TO UNDO, SHOW PARENT IN PROFILE" if away else "BLOCKED. UNBLOCK IN PARENT CONTROLS")

    def collect(self):
        """Seat anyone the passing helper has brought in."""
        try:
            met, turned = self.guests.collect(self.me.blocked_ids())
        except OSError:
            return
        self.turn_away(turned)
        for g, counted in met:
            watch.say("game", "a visitor arrived at the cafe" + ("" if counted else " (already counted)"))
            self.announce(g, counted)

    def announce(self, g, counted):
        if not counted:
            return
        name = g["name"] if self.visible(g) and not self.me.rule("hide_names") else None
        if g["count"] > 1:
            who = "".join(c if c in art.FONT else "?" for c in name) if name else "A REGULAR"
            self.news.append(f"{who} IS BACK! {ordinal(g['count'])} VISIT")
        else:
            self.news.append(f"{name} DROPPED BY" if g.get("simulated") and name else "SOMEONE IS AT THE GATE")
        del self.news[:-4]
        for a in self.addons:
            a.emit("visitor", {"name": name, "visits": g["count"], "device": g.get("device", "")})

    def add_demo_visitor(self):
        if not self.cafe.seats():               # every table stored: nowhere to put anyone
            return self.turn_away()
        n = self.demo_next
        self.demo_next += 1
        if n >= len(self.cafe.seats()):
            n = random.randrange(len(self.cafe.seats()))      # someone comes back
        data = demo_visitor(n)
        if data["id"] in self.me.blocked_ids():
            return self.turn_away()
        old = self.guest(data["id"])
        if old:
            old["last_day"] = ""                 # count it as another day
        g, counted = self.guests.meet(data)
        g["demo"] = True
        self.save_guests()
        self.announce(g, counted)
        if counted and self.data["notify"]:
            self.play_chime()

    def waterfall(self):
        """Out on the patio you can hear the falls. Step indoors, or away, and it fades out."""
        at = self.screen.back if isinstance(self.screen, StarScreen) else self.screen     # you, on the patio
        here = ((isinstance(at, PorchScreen) or type(at).__name__ == "PotteryScreen") and not self.screens and not self.quiet
                and not (self.hidden or self.in_tray))
        if not self.sound_ok:
            return
        heard = here and awards.sound_on(self.root)
        want = .55 if heard and self.data["falls"] else 0.0
        self.nature(heard and self.data["nature"])
        self.falls_loud += max(-.03, min(.012, want - self.falls_loud))
        if self.falls_loud <= 0:
            self.falls_loud = 0.0
            if self.falls_channel:
                self.falls_channel.stop()
                self.falls_channel = None
            return
        if not self.falls_channel:
            if self.falls_sound is None:
                self.falls_sound = pygame.mixer.Sound(str(hd.FOLDERS[0] / "waterfall.ogg"))
            self.falls_channel = self.falls_sound.play(loops=-1)
        if self.falls_channel:
            # it comes from where the falls are in the view, and swells a little toward the railing
            near = 1.0 - .25 * min(1.0, max(0.0, (at.z - 200) / 200)) if here else .75
            turn = math.sin(getattr(at, "yaw", 0.0) + .5) if here else 0.0
            loud = self.falls_loud * near
            self.falls_channel.set_volume(loud * (1 + .35 * min(0, -turn)), loud * (1 - .35 * max(0, turn)))

    def nature(self, out_there):
        """Birds, crickets, frogs and weather, by the hour and season; each fades in and out."""
        wanted = nature.mix(clock.phase(), clock.season()) if out_there else {}
        for name in list(self.wild) + [n for n in wanted if n not in self.wild]:
            channel, loud = self.wild.get(name, (None, 0.0))
            loud += max(-.02, min(.008, wanted.get(name, 0.0) - loud))
            if loud <= 0:
                if channel:
                    channel.stop()
                self.wild.pop(name, None)
                continue
            if not channel:
                if name not in self.wild_sounds:
                    self.wild_sounds[name] = pygame.mixer.Sound(str(hd.FOLDERS[0] / f"nature_{name}.ogg"))
                channel = self.wild_sounds[name].play(loops=-1)
            if channel:
                channel.set_volume(loud)
            self.wild[name] = channel, loud

    # ---- sound and saving ---------------------------------------------------
    def volume(self):
        if self.sound_ok:
            pygame.mixer.music.set_volume(self.data["music"] / 8)
            self.rain.set_volume(self.data["rain"] / 8)

    def say(self, message):
        self.message, self.message_until = message, time.monotonic() + 3

    def save(self):
        if self.frozen:             # a backup was just written over these files
            return
        if not self.cafe.save():
            self.say("COULD NOT SAVE")

    def save_me(self):
        """Save the profile. False, with a message, if the disk will not take it."""
        try:
            self.me.save()
        except OSError:
            self.say("COULD NOT SAVE")
            return False
        return True

    # ---- input --------------------------------------------------------------
    def target(self):
        return self.screens or self.screen

    def open_pad(self, index):
        if controller.is_controller(index):
            pad = controller.Controller(index)
            self.pads[pad.as_joystick().get_instance_id()] = pad

    def pad_kind(self):
        names = [p.name for p in self.pads.values()]
        return pads.choose(self.data["pad"], self.is_deck, self.is_docked, names, self.last_used,
                           self.handheld)

    def behaves_nintendo(self):
        kind = self.pad_kind()
        if kind == "keyboard" and self.pads:        # a key was tapped: the pad is still the pad
            names = [p.name for p in self.pads.values()]
            kind = pads.choose(self.data["pad"], self.is_deck, self.is_docked, names, None, self.handheld)
        return pads.nintendo_like(self.data["layout"], kind)

    def press(self, button):
        """A controller button: a b x y l r start back ls rs (positions, not labels). Keys do not come here."""
        self.target().press(pads.action_of(button, self.data["binds"], self.behaves_nintendo()))

    eat_space = -1.0

    def button_name(self, action):
        """What is printed on the button, on the controller you hold, that does this."""
        kind = self.pad_kind()
        if action in ("lt", "rt"):              # the triggers: a keyboard has none
            names = {"xbox": ("LT", "RT"), "nintendo": ("ZL", "ZR")}.get(kind, ("L2", "R2"))
            return names[action == "rt"]
        if kind == "keyboard":
            return {"a": "ENTER", "b": "ESC", "x": "X", "y": "Y", "l": "Q", "r": "E", "start": "TAB"}[action]
        place = pads.place_of(action, self.data["binds"], self.behaves_nintendo())
        return dict(zip(pads.BUTTONS, (*pads.LABELS[kind], pads.START.get(kind, "START"))))[place]

    def held(self, action):
        """Is a controller button that does this being held down?"""
        place = pads.place_of(action, self.data["binds"], self.behaves_nintendo())
        raw = next((raw for raw, name in self.BUTTONS.items() if name == place), None)
        return raw is not None and any(pad.get_button(raw) for pad in self.pads.values())

    def trigger(self, event):
        """One press for each pull of a trigger, on the screens that use them: the pottery."""
        name = {pygame.CONTROLLER_AXIS_TRIGGERLEFT: "lt", pygame.CONTROLLER_AXIS_TRIGGERRIGHT: "rt"}.get(event.axis)
        if not name:
            return
        which = (event.instance_id, name)
        if event.value < 8000:
            self.pulled.discard(which)          # let well back before it counts again
        elif event.value > 16000 and which not in self.pulled:
            self.pulled.add(which)
            if type(self.target()).__name__ == "PotteryScreen" and self.first_report(name, event.instance_id):
                self.target().press(name)

    def direction(self, dx, dy):
        self.target().move(dx, dy)

    def to_canvas(self, pos):
        ww, wh = self.window.get_size()
        scale = max(0.01, min(ww / W, wh / H))
        return ((pos[0] - (ww - W * scale) / 2) / scale, (pos[1] - (wh - H * scale) / 2) / scale)

    BUTTONS = {pygame.CONTROLLER_BUTTON_A: "a", pygame.CONTROLLER_BUTTON_B: "b",
               pygame.CONTROLLER_BUTTON_X: "x", pygame.CONTROLLER_BUTTON_Y: "y",
               pygame.CONTROLLER_BUTTON_LEFTSHOULDER: "l", pygame.CONTROLLER_BUTTON_RIGHTSHOULDER: "r",
               pygame.CONTROLLER_BUTTON_START: "start", pygame.CONTROLLER_BUTTON_BACK: "back",
               pygame.CONTROLLER_BUTTON_LEFTSTICK: "ls", pygame.CONTROLLER_BUTTON_RIGHTSTICK: "rs"}
    DPAD = {pygame.CONTROLLER_BUTTON_DPAD_LEFT: (-1, 0), pygame.CONTROLLER_BUTTON_DPAD_RIGHT: (1, 0),
            pygame.CONTROLLER_BUTTON_DPAD_UP: (0, -1), pygame.CONTROLLER_BUTTON_DPAD_DOWN: (0, 1)}
    KEYS = {pygame.K_RETURN: "a", pygame.K_KP_ENTER: "a", pygame.K_ESCAPE: "b", pygame.K_x: "x",
            pygame.K_y: "y", pygame.K_q: "l", pygame.K_e: "r", pygame.K_TAB: "start",
            pygame.K_g: "back", pygame.K_z: "ls", pygame.K_m: "rs",
            pygame.K_SPACE: "a"}
    ARROWS = {pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1)}

    def first_report(self, what, source):
        """False if another device just reported this same press.

        A Deck can send one D-pad press twice (as its own controller, as Steam's, or as arrow
        keys), which would jump two keys. Quick presses on one device always count.
        """
        now = time.monotonic()
        before = self.heard.get(what)
        if before and before[0] != source and now - before[1] < SAME_PRESS:
            return False
        self.heard[what] = (source, now)
        return True

    CONTROLS = (pygame.KEYDOWN, pygame.TEXTINPUT, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION,
                pygame.MOUSEWHEEL, pygame.CONTROLLERBUTTONDOWN, pygame.CONTROLLERBUTTONUP, pygame.CONTROLLERAXISMOTION)

    def handle(self, event):
        if self.in_tray and event.type in self.CONTROLS:
            return                          # put away: a pad in another game must not play the cafe
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.JOYDEVICEADDED:       # SDL sends no controller event for a pad it cannot map
            if not controller.is_controller(event.device_index):
                self.say("THAT CONTROLLER IS NOT RECOGNISED")
        elif event.type == pygame.CONTROLLERDEVICEADDED:
            self.open_pad(event.device_index)
            self.is_docked = pads.docked()
        elif event.type == pygame.CONTROLLERDEVICEREMOVED:
            self.pads.pop(event.instance_id, None)
            self.last_used = None
            self.is_docked = pads.docked()
        elif event.type == pygame.CONTROLLERAXISMOTION:
            if abs(event.value) > 16000:
                pad = self.pads.get(event.instance_id)      # either stick or a trigger: show this pad's names
                self.last_used = pad.name if pad else self.last_used
            self.trigger(event)
        elif event.type == pygame.CONTROLLERBUTTONDOWN:
            pad = self.pads.get(event.instance_id)
            self.last_used = pad.name if pad else self.last_used
            if event.button in self.DPAD:
                way = self.DPAD[event.button]
                if self.first_report(way, event.instance_id):
                    self.direction(*way)
            elif event.button in self.BUTTONS:
                button = self.BUTTONS[event.button]
                listening = isinstance(self.screen, cafe_screens.ControllerScreen) and self.screen.waiting
                if not self.first_report(button, event.instance_id):
                    pass
                elif listening and button in pads.BUTTONS and not self.screens:
                    self.screen.captured(button)        # CONTROLLER is listening for the new button
                else:
                    self.press(button)
        elif event.type == pygame.TEXTINPUT:
            if event.text == " " and time.monotonic() - self.eat_space < .1:
                self.eat_space = -1.0
            elif self.screens and isinstance(self.screens, Screens) and self.screens.typing:
                self.last_used = "keyboard"
                self.screens.outside_text(event.text)
            elif not self.screens and getattr(self.screen, "typing", False):
                self.last_used = "keyboard"
                self.screen.outside_text(event.text)        # naming a pot
        elif event.type == pygame.KEYDOWN:
            self.last_used = "keyboard"
            typing = getattr(self.screens, "typing", None)
            naming = not self.screens and getattr(self.screen, "typing", False)
            what = self.ARROWS.get(event.key) or self.KEYS.get(event.key)
            aimed = typing and self.screens.aimed and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
            if event.key == pygame.K_SPACE and (aimed or not (typing or naming)):
                self.eat_space = time.monotonic()       # its letter follows: it was a press, not a space
            if what and not self.first_report(what, "keys"):
                pass
            elif aimed:
                self.screens.external = False
                self.screens.press("a")
            elif event.key in self.ARROWS:
                self.direction(*self.ARROWS[event.key])
            elif naming:
                edit = {pygame.K_BACKSPACE: "delete", pygame.K_RETURN: "typed",
                        pygame.K_KP_ENTER: "typed", pygame.K_ESCAPE: "cancel"}.get(event.key)
                if edit:
                    self.screen.type_key(edit)
            elif typing:
                # letters arrive as TEXTINPUT; only editing keys are handled here
                edit = {pygame.K_BACKSPACE: "delete", pygame.K_RETURN: "typed",
                        pygame.K_KP_ENTER: "typed", pygame.K_ESCAPE: "cancel"}.get(event.key)
                if edit:
                    self.screens.act(edit)
            elif event.key in self.KEYS:
                self.target().press(self.KEYS[event.key])      # keys keep their own jobs
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.target().tap(self.to_canvas(event.pos))
        elif event.type == pygame.MOUSEMOTION:
            self.target().hover(self.to_canvas(event.pos))
        elif event.type == pygame.MOUSEBUTTONUP and event.button in (1, 3):
            self.target().release()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3 and hasattr(self.target(), "alt_tap"):
            self.target().alt_tap(self.to_canvas(event.pos))
        elif event.type == pygame.MOUSEWHEEL and hasattr(self.target(), "wheel"):
            self.target().wheel(event.y)

    def note_system_pointer(self, event):
        """A real mouse, or Steam moving the system's pointer from the trackpad: ours steps aside."""
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            self.system_moved, self.pointer = time.monotonic(), None

    def read_trackpad(self):
        """The Deck's right trackpad, as mouse events of our own."""
        if not self.trackpad:
            return
        happened = self.trackpad.poll()
        names = [p.name.lower() for p in self.pads.values()]
        # Steam's own layout may be looking after the trackpads, or the game may not be in front
        away = (not any("steam deck" in n for n in names) or any("virtual" in n for n in names)
                or not pygame.key.get_focused())
        moving = time.monotonic() - self.system_moved < 3
        if away or moving:
            if moving:
                self.pointer = None     # the system's arrow is on the move: one arrow, and one click, are enough
            # but what we pressed, we let go: when the finger lifts, or at once if we will not hear of it
            if self.pad_press and (away or any(what == "up" for what, *_ in happened)):
                self.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=self.pad_press, button=1))
                self.pad_press = None
            return
        width, height = self.window.get_size()
        for what, *move in happened:
            if self.pointer is None:
                self.pointer = [width / 2, height / 2]
            self.pointed = time.monotonic()
            if what == "move":
                k = width / 1280
                self.pointer = [min(width - 1, max(0, self.pointer[0] + move[0] * k)),
                                min(height - 1, max(0, self.pointer[1] + move[1] * k))]
                self.handle(pygame.event.Event(pygame.MOUSEMOTION, pos=tuple(self.pointer)))
            else:
                kind = pygame.MOUSEBUTTONDOWN if what == "down" else pygame.MOUSEBUTTONUP
                self.pad_press = tuple(self.pointer) if what == "down" else None
                self.handle(pygame.event.Event(kind, pos=tuple(self.pointer), button=1))

    def stick_direction(self, pad):
        """The way a stick is pushed. It has to come well back before it counts as let go,
        and near a diagonal it stays with the way it was already going."""
        ax = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTX) / 32767
        ay = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTY) / 32767
        pushed = self.stick_way and self.stick_pad is pad       # one pad's push never arms another's drift
        if max(abs(ax), abs(ay)) < (STICK_OFF if pushed else STICK_ON):
            return None
        sideways = abs(ax) > abs(ay)
        if pushed and abs(abs(ax) - abs(ay)) < 0.2:
            sideways = self.stick_way[0] != 0
        return (1 if ax > 0 else -1, 0) if sideways else (0, 1 if ay > 0 else -1)

    def held_direction(self):
        """The direction being held on a stick, D-pad or arrow keys, and whether it is a stick."""
        for pad in self.pads.values():
            way = self.stick_direction(pad)
            if way:
                self.stick_way, self.stick_pad, self.last_used = way, pad, pad.name
                return way, True
        self.stick_way = None
        for pad in self.pads.values():
            for button, way in self.DPAD.items():
                if pad.get_button(button):
                    return way, False
        keys = pygame.key.get_pressed()
        for key, way in self.ARROWS.items():
            if keys[key]:
                return way, False
        return None, False

    def repeat_held(self, dt):
        way, stick = self.held_direction()
        wait, every = getattr(self.target(), "repeat_pace", None) or (REPEAT_WAIT, REPEAT_EVERY)
        if way != self.held_way:
            self.held_way, self.repeat = way, wait
            if way and stick and self.first_report(way, "stick"):     # D-pad and keys already sent a press
                self.direction(*way)
        elif way:
            self.repeat -= min(dt, 0.05)          # a slow frame must not bring a repeat early
            if self.repeat <= 0:
                self.repeat = every
                self.direction(*way)

    # ---- running ------------------------------------------------------------
    def update(self, dt):
        self.tick += 1
        self.mind_the_tray()
        self.read_trackpad()
        self.hail.update(self.tick, self.screen is self.home and not self.screens and self.chosen
                         and not (self.hidden or self.in_tray))
        self.player.update()
        self.effects()
        self.note_game()
        self.remind()
        if not self.in_tray:                # nobody is at the controls, or playing
            self.repeat_held(dt)
            self.count_time()
        if self.data["cheats"] and not self.cheats_allowed():
            self.data["cheats"] = {}        # a parent took them away
        self.simulate(dt)
        self.serve_tables()
        self.goof_about()
        self.waterfall()
        if (isinstance(self.screen, (RoamScreen, StarScreen)) or type(self.screen).__name__ == "PotteryScreen") and not self.screens:
            self.screen.step()
        if self.tick % 90 == 0 and not isinstance(self.screens, Screens):
            self.collect()
        if self.tick % 120 == 0:
            self.is_docked = pads.docked()
        if self.tick % 45 == 0 and not isinstance(self.screens, Screens):
            self.check_awards()
        if self.tick % 30 == 0 and self.chosen and not self.screens:
            for a in self.addons:
                a.sync()
        if not self.screens and self.chosen:
            for a in self.addons:
                a.emit("tick")
        if self.screens or isinstance(self.screen, PickerScreen):
            return
        if self.news and time.monotonic() >= self.message_until:
            words = self.news.pop(0)
            if words != "SOMEONE IS AT THE GATE" or self.guests.at_gate():     # not once all are let in
                self.say(words)
        if self.scene:
            self.scene -= 1
        elif self.turned and self.screen is self.home:
            self.turned, self.scene = self.turned - 1, SCENE
        seated = min(len(self.guests.all) - len(self.guests.at_gate()), len(self.cafe.seats()))
        self.pay_day()
        self.sales += dt * seated / SALE_EVERY
        if self.sales >= 1:
            earned = int(self.sales)
            self.sales -= earned
            self.data["coins"] += earned * self.cafe.sale_value()
            self.data["takings"] += earned * self.cafe.sale_value()
            self.save()

    def pay_day(self):
        """Once a week the staff are paid, and then you are."""
        before = self.data["payday"]
        slip = payroll.payday(self.data)
        if slip:
            self.news.append(f"PAYDAY! STAFF {slip['wages']}, YOU {slip['salary']}")
        if self.data["payday"] != before:
            self.save()

    def hd_on(self):
        return self.data["look"] == "hd" and hd.available()

    def scene_surface(self):
        if self.scene_art is None:
            self.scene_art = pygame.Surface(hd.SIZE)
        return self.scene_art

    def draw(self):
        s = self.canvas
        art.HD, art.behind = self.hd_on(), None
        art.menu_backdrop = lambda: hd.dim(self.data["styles"])
        if isinstance(self.screens, PlayerScreen):
            self.screen.draw(s)             # redrawn each frame, or the shade piles up to black
            self.screens.draw(s)
        elif self.screens:
            self.screens.button_name = None if self.pad_kind() == "keyboard" else self.button_name
            self.screens.draw(s, self.my_picture())
        else:
            self.screen.draw(s)
            if self.screen is self.home:
                for a in self.addons:
                    a.emit("draw", s)
        if time.monotonic() < self.message_until:
            w = art.width(self.message) + 16
            # along the bottom, clear of cards; above the toolbar while arranging
            # a friend's cafe keeps its BACK, WALK IN and PATIO buttons down there too
            raised = isinstance(self.screen, (ArrangeScreen, cafe_screens.VisitScreen)) and not self.screens
            y = 346 if raised else 379
            if self.screen is self.home and not self.screens and self.guests.at_gate():
                y = 354                     # leave the waiting count readable
            rect(s, 320 - w // 2, y, w, 19, INK, GOLD)
            center(s, 320, y + 5, self.message, CREAM)
        if self.pointer and time.monotonic() - self.pointed < 4:
            # drawn by us: with the trackpad off as far as the system knows, its own arrow cannot move
            x, y = self.to_canvas(self.pointer)
            arrow = [(x, y), (x, y + 15), (x + 4, y + 11), (x + 7, y + 17), (x + 10, y + 16), (x + 7, y + 10), (x + 12, y + 10)]
            pygame.draw.polygon(s, CREAM, arrow)
            pygame.draw.polygon(s, INK, arrow, 1)
        ww, wh = self.window.get_size()
        if art.behind is not None:          # the painted room, with words and menus laid over it
            if self.large is None:
                self.large = pygame.transform.scale(s, hd.SIZE)
            else:
                pygame.transform.scale(s, hd.SIZE, self.large)      # into the same surface each time
            if (ww, wh) == hd.SIZE:         # the Deck's own screen: straight onto it
                self.window.blit(art.behind, (0, 0))
                self.window.blit(self.large, (0, 0))
                pygame.display.flip()
                return
            if self.frame is None:
                self.frame = pygame.Surface(hd.SIZE)
            self.frame.blit(art.behind, (0, 0))
            self.frame.blit(self.large, (0, 0))
            s = self.frame
        scale = max(0.01, min(ww / W, wh / H))
        size = (max(1, int(W * scale)), max(1, int(H * scale)))
        self.window.fill((0, 0, 0))
        self.window.blit(self.scaled(s, size), ((ww - size[0]) // 2, (wh - size[1]) // 2))
        pygame.display.flip()

    def scaled(self, s, size):
        """The canvas at this size, with every pixel the same width.

        On a 1080p screen the picture is 2.7 times larger: plain enlarging would make
        some letter strokes 2 pixels wide and others 3. So enlarge by the next whole
        number and shrink that smoothly.
        """
        wide, high = s.get_size()
        if size == (wide, high):
            return s
        if wide > W:                        # the HD frame: smooth it to the screen if that is quick
            if not self.smooth:
                return pygame.transform.scale(s, size)
            started = time.perf_counter()
            out = pygame.transform.smoothscale(s, size)
            self.smooth_cost += 0.05 * (time.perf_counter() - started - self.smooth_cost)
            self.smooth = self.smooth_cost < SMOOTH_LIMIT
            return out
        whole, rest = divmod(size[0], wide)
        if not rest or size[0] < wide or not self.smooth:
            return pygame.transform.scale(s, size)
        big = (wide * (whole + 1), high * (whole + 1))
        if not self.sharp or self.sharp.get_size() != big:
            self.sharp = pygame.Surface(big, 0, s)
        started = time.perf_counter()
        pygame.transform.scale(s, big, self.sharp)
        out = pygame.transform.smoothscale(self.sharp, size)
        # a running average, so one hiccup changes nothing
        self.smooth_cost += 0.05 * (time.perf_counter() - started - self.smooth_cost)
        self.smooth = self.smooth_cost < SMOOTH_LIMIT     # the cafe must stay calm, not choppy
        return out

    def close(self):
        if isinstance(self.screen, (ArrangeScreen, PorchArrange)):
            self.screen.drop(cancel=True)
        self.save()
        self.save_guests()

    def watch_window(self, kind):
        """Note whether anyone can see the window, and whether they are busy with something else."""
        if kind in (pygame.WINDOWMINIMIZED, pygame.WINDOWHIDDEN):
            self.hidden = True
        elif kind in (pygame.WINDOWRESTORED, pygame.WINDOWSHOWN, pygame.WINDOWEXPOSED, pygame.WINDOWFOCUSGAINED):
            if self.hidden and kind in (pygame.WINDOWRESTORED, pygame.WINDOWSHOWN):
                self.hail.expect(back=True)
            self.hidden = False
        if kind == pygame.WINDOWFOCUSLOST:
            self.behind_another = True
        elif kind in (pygame.WINDOWFOCUSGAINED, pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN, pygame.CONTROLLERBUTTONDOWN):
            self.behind_another = False

    def frame_rate(self):
        """Full speed for someone looking; less for a window in the background; little for one unseen."""
        if self.hidden or self.in_tray:
            return 5
        if getattr(self.screen, "handling", False) and not self.behind_another:
            return 60                       # and so should clay under the hands
        if getattr(getattr(self.screen, "passport", None), "dragging", False):
            return 60                       # a sticker under the mouse should follow it smoothly
        return 15 if self.behind_another else 30

    def run(self, frames=None):
        clock = pygame.time.Clock()
        n = 0
        while self.running and (frames is None or n < frames):
            dt = min(0.25, clock.tick(self.frame_rate()) / 1000)     # no windfall after the Deck sleeps
            for event in pygame.event.get():
                self.note_system_pointer(event)
                self.watch_window(event.type)
                self.handle(event)
            self.update(dt)
            if not self.hidden and not self.in_tray:        # nothing to paint for a window nobody can see
                self.draw()
            n += 1
        self.leave()


def passing_module():
    if os.name == "nt":
        import winpassing
        return winpassing
    import passing
    return passing


def main():
    parser = argparse.ArgumentParser(description="Deckpass: Cafe Deckadia")
    parser.add_argument("--windowed", action="store_true")
    parser.add_argument("--demo", action="store_true",
                        help="try the game with pretend visitors, in a separate save")
    parser.add_argument("--passing", action="store_true", help="run only the background passing helper")
    parser.add_argument("--smoke", action="store_true", help="draw a few frames and exit (for testing)")
    args = parser.parse_args()
    if args.passing:
        return passing_module().main()
    if args.smoke:
        os.environ["DECKPASS_NO_SERVICE"] = "1"
        passing_module()        # checks that its parts are in the build
    lock = None
    if not args.smoke:
        try:        # two cafes open at once would overwrite each other's saves
            lock = single_instance(data_dir(), "cafe.lock")
        except SystemExit:
            traylink.ask(data_dir(), "window" if args.windowed else "show")      # it may be in the tray
            print("Deckpass is already open", file=sys.stderr)
            return
        except OSError as e:
            raise SystemExit(f"Deckpass cannot write to its data folder, {data_dir()}: {e.strerror}")
    try:
        app = App(data_dir(), windowed=args.windowed, demo=args.demo)
        watch.say("game", "game opened\n" + watch.hello())
        app.run(frames=10 if args.smoke else None)
        watch.say("game", "game closed")
        if app.restart:     # same process and lock, so nothing else can slip in
            service.settle()
            pygame.quit()
            if os.name != "nt":
                os.execv(sys.executable, [sys.executable, *sys.argv])
            lock.close()            # Windows cannot swap a program in place: start a fresh one
            lock = None
            subprocess.Popen(service.command()[:1] + sys.argv[1:], close_fds=True)
    except Exception:
        watch.crash("game")
        try:
            data_dir().mkdir(parents=True, exist_ok=True)
            (data_dir() / "error.log").write_text(traceback.format_exc())
        except OSError:
            pass
        raise
    finally:
        pygame.display.quit()           # the window goes at once; tidying up happens unseen
        service.stop_child()
        if lock:
            traylink.cafe_gone(data_dir())
            lock.close()
    if args.smoke:
        print("smoke ok: sound", app.sound_ok, "music folder", bool(MUSIC))
    pygame.quit()


if __name__ == "__main__":
    main()
