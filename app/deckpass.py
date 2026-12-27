#!/usr/bin/env python3
"""Deckpass: Cafe Deckadia. First playable cafe; passing is not built yet."""
import argparse
import array
import os
import random
import sys
import time
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
# never pop up Steam's keyboard by ourselves; Steam + X still opens it
os.environ.setdefault("SDL_ENABLE_SCREEN_KEYBOARD", "0")
import pygame  # noqa: E402
from pygame._sdl2 import controller  # noqa: E402

import art  # noqa: E402
import pads  # noqa: E402
from me import Me  # noqa: E402
from setup_screens import Screens  # noqa: E402
from art import (BTN, CREAM, DARK, GOLD, GUIDE, INK, ROSE, TEAL, WHITE, WOOD,  # noqa: E402
                 WOOD_L, W, H, center, rect, text)
from state import GRID, ITEMS, Cafe  # noqa: E402

HERE = Path(__file__).resolve().parent
MUSIC = [p for p in (HERE / "music", HERE.parent / "assets" / "music") if p.is_dir()]
TRACKS = ["rainy-window", "morning-pour", "last-table"]
CATALOGUE = ["oak", "square", "bench", "marble", "plant"]
SALE_EVERY = 45      # seconds between purchases by each seated visitor
TEST_NAMES = ["RAINYDAY77", "MOSSY CAT", "NIGHT OWL", "PIXEL PIP", "TEA LEAF", "SOFT RESET"]
TEST_GAMES = ["STARFALL FARM", "MOSSLIGHT", "HEXRUNNER", "ORBITAL", "PIXEL DRIFT"]


def test_visitor(n):
    rng = random.Random(n)
    return {"name": TEST_NAMES[n % len(TEST_NAMES)], "pic": rng.choice(["hills", "pet", "sunset", "flower"]),
            "status": rng.choice(["CHILL NIGHT", "SNACK BREAK", "ONE MORE RUN"]),
            "games": rng.sample(TEST_GAMES, 3) if rng.random() < .75 else [],
            "revealed": False}


def rain_sound():
    """Soft rain made on the spot: filtered noise, three seconds, looped."""
    freq, _, channels = pygame.mixer.get_init()
    rng, level, out = random.Random(5), 0.0, array.array("h")
    for _ in range(freq * 3):
        level += 0.25 * (rng.uniform(-1, 1) - level)
        out.extend([int(level * 9000)] * channels)
    return pygame.mixer.Sound(buffer=out.tobytes())


class App:
    def __init__(self, save_path, windowed=False):
        pygame.mixer.pre_init(44100, -16, 2, 1024)
        pygame.init()
        controller.init()
        flags = pygame.RESIZABLE if windowed else pygame.FULLSCREEN
        self.window = pygame.display.set_mode((1280, 800), flags)
        pygame.display.set_caption("Deckpass")
        self.canvas = pygame.Surface((W, H))
        self.cafe = Cafe(save_path)
        self.data = self.cafe.data
        self.is_deck = pads.on_steam_deck()
        self.is_docked = pads.docked()
        self.pads = {}
        self.last_used = None
        for i in range(controller.get_count()):
            self.open_pad(i)
        self.mode = "cafe"          # cafe, arrange, card, music
        self.sel = 0                # selected piece in arrange mode
        self.held = None            # (piece, partner, start position) while moving
        self.drag = None            # (dx, dy) while dragged by pointer
        self.item = 0               # catalogue position
        self.row = 0                # music menu position
        self.visitors = []
        self.next_test = 0
        self.pick = 0               # selected visitor in the cafe
        self.sales = 0.0
        self.message, self.message_until = "", 0
        self.buttons = []           # (rect, action) drawn this frame
        self.tick = 0
        self.running = True
        self.repeat = 0.0
        self.sound_ok = pygame.mixer.get_init() is not None
        self.rain = None
        if self.sound_ok:
            self.rain = rain_sound()
            self.rain.play(loops=-1)
            self.play_track()
            self.volume()
        self.me = Me(Path(save_path).parent)
        self.screens = None
        if not self.me.data["done"]:
            self.open_setup()

    def open_setup(self, start="who"):
        self.set_mode("cafe")
        self.screens = Screens(self.me, on_done=self.close_setup, start=start)
        pygame.key.start_text_input()

    def close_setup(self):
        self.screens = None
        self.me.data.update(Me(self.me.folder).data)    # drop unsaved changes

    def my_picture(self):
        if self.me.data["picture"] == "own":
            try:
                return pygame.image.load(str(self.me.folder / "picture.png"))
            except (pygame.error, OSError):
                pass
        kind = self.me.data["picture"]
        return art.picture(kind if kind != "own" else "pet")

    # ---- sound -----------------------------------------------------------
    def play_track(self):
        if not self.sound_ok or not MUSIC:
            return
        path = MUSIC[0] / (TRACKS[self.data["track"] % len(TRACKS)] + ".mp3")
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.play(loops=-1)
        except pygame.error as e:
            self.say("COULD NOT PLAY THAT TRACK")
            print("music:", e, file=sys.stderr)

    def volume(self):
        if self.sound_ok:
            pygame.mixer.music.set_volume(self.data["music"] / 8)
            self.rain.set_volume(self.data["rain"] / 8)

    # ---- helpers ---------------------------------------------------------
    def say(self, message):
        self.message, self.message_until = message, time.monotonic() + 2.5

    def open_pad(self, index):
        if controller.is_controller(index):
            pad = controller.Controller(index)
            self.pads[pad.as_joystick().get_instance_id()] = pad

    def pad_kind(self):
        names = [p.name for p in self.pads.values()]
        return pads.choose(self.data["pad"], self.is_deck, self.is_docked, names, self.last_used)

    def seated(self):
        """(visitor, piece index, side) for everyone who has a chair."""
        return [(v, i, s) for v, (i, s) in zip(self.visitors, self.cafe.seats())]

    def add_test_visitor(self):
        if len(self.visitors) >= len(self.cafe.seats()):
            return self.say("EVERY SEAT IS TAKEN")
        free = [n for n in range(self.next_test, self.next_test + len(TEST_NAMES))
                if TEST_NAMES[n % len(TEST_NAMES)] not in self.me.data["blocked"]]
        if not free:
            return self.say("ALL TEST GUESTS ARE BLOCKED")
        visitor = test_visitor(free[0])
        visitor["number"], visitor["approved"] = free[0] + 1, False
        self.visitors.append(visitor)
        self.next_test = free[0] + 1

    def waiting_for_parent(self):
        return self.me.rule("approve") and not self.visitors[self.pick % len(self.visitors)]["approved"]

    def set_mode(self, mode):
        self.drop(cancel=True)
        self.drag = None
        self.mode = mode

    # ---- arranging -------------------------------------------------------
    def grab(self):
        if not self.cafe.pieces:
            return
        self.cafe.remember()
        partner = self.cafe.partner(self.sel) if self.data["mirror"] else None
        p = self.cafe.pieces[self.sel]
        self.held = (self.sel, partner, (p["x"], p["y"]))

    def drop(self, cancel=False):
        if not self.held:
            return
        i, partner, start = self.held
        moved = (self.cafe.pieces[i]["x"], self.cafe.pieces[i]["y"]) != start
        if cancel and moved:
            self.cafe.undo()
        elif not moved and self.cafe.history:
            self.cafe.history.pop()
        self.held = None
        self.cafe.save()

    def nearest(self, dx, dy):
        """The next piece in a direction."""
        here = self.cafe.pieces[self.sel]
        best = None
        for i, p in enumerate(self.cafe.pieces):
            ahead = (p["x"] - here["x"]) * dx + (p["y"] - here["y"]) * dy
            aside = abs((p["x"] - here["x"]) * dy) + abs((p["y"] - here["y"]) * dx)
            if i != self.sel and ahead > 0:
                score = ahead + 2 * aside
                if best is None or score < best[0]:
                    best = (score, i)
        if best:
            self.sel = best[1]

    def action(self, name, arg=None):
        """Everything a button, key or touch can do."""
        d, cafe = self.data, self.cafe
        if name == "quit":
            self.running = False
        elif name == "me":
            self.open_setup()
        elif name == "parents":
            self.open_setup("parents")
        elif name == "approve":
            visitor = self.visitors[self.pick]
            if not self.me.data["pin"]:
                visitor["approved"] = True
                return
            self.screens = Screens(self.me, pictures=[], game_list=[], on_done=self.close_setup,
                                   unlock=lambda: (visitor.update(approved=True), self.close_setup()))
        elif name == "arrange":
            self.set_mode("arrange")
            self.sel = min(self.sel, max(0, len(cafe.pieces) - 1))
        elif name == "cafe":
            self.set_mode("cafe")
        elif name == "music":
            self.set_mode("music")
        elif name == "test":
            self.add_test_visitor()
        elif name == "card":
            if self.visitors:
                self.pick = arg if arg is not None else self.pick % len(self.visitors)
                self.set_mode("card")
        elif name == "reveal" and not self.me.rule("blurred") and not self.waiting_for_parent():
            v = self.visitors[self.pick]
            v["revealed"] = not v["revealed"]
        elif name == "block":
            gone = self.visitors.pop(self.pick)["name"]
            if gone not in self.me.data["blocked"]:
                self.me.data["blocked"].append(gone)
                self.me.save()
            self.visitors = [v for v in self.visitors if v["name"] != gone]
            self.set_mode("cafe")
        elif name == "item":
            self.item = arg
        elif name == "add":
            first = cafe.add(CATALOGUE[self.item])
            if first is None:
                self.say("NOT ENOUGH COINS")
            else:
                self.sel = first
                self.grab()
                cafe.history.pop()      # adding and placing undo together
        elif name == "away" and cafe.pieces:
            self.drop()
            cafe.put_away(self.sel)
            self.sel = max(0, min(self.sel, len(cafe.pieces) - 1))
            cafe.save()
        elif name == "undo":
            self.held = None
            if not cafe.undo():
                self.say("NOTHING TO UNDO")
            self.sel = max(0, min(self.sel, len(cafe.pieces) - 1))
            cafe.save()
        elif name in ("grid", "mirror"):
            self.drop()
            d[name] = not d[name]
            cafe.save()
        elif name == "track":
            d["track"] = arg
            self.play_track()
            cafe.save()
        elif name in ("music_vol", "rain_vol"):
            key = name.split("_")[0]
            d[key] = max(0, min(8, d[key] + arg))
            self.volume()
            cafe.save()
        elif name == "padtype":
            kinds = list(pads.TITLES)
            d["pad"] = kinds[(kinds.index(d["pad"]) + 1) % len(kinds)] if d["pad"] in kinds else "auto"
            cafe.save()

    # ---- input -----------------------------------------------------------
    def direction(self, dx, dy):
        if self.screens:
            return self.screens.move(dx, dy)
        if self.mode == "arrange" and self.cafe.pieces:
            if self.held:
                i, partner, _ = self.held
                step = GRID if self.data["grid"] else 2
                p = self.cafe.pieces[i]
                self.cafe.move(i, p["x"] + dx * step, p["y"] + dy * step, partner)
            else:
                self.nearest(dx, dy)
        elif self.mode == "cafe" and self.visitors:
            self.pick = (self.pick + (dx or dy)) % max(1, len(self.seated()))
        elif self.mode == "card" and self.visitors and dx:
            self.pick = (self.pick + dx) % len(self.visitors)
        elif self.mode == "music":
            if dy:
                self.row = (self.row + dy) % (len(TRACKS) + 3)
            elif dx and self.row in (len(TRACKS), len(TRACKS) + 1):
                self.action("music_vol" if self.row == len(TRACKS) else "rain_vol", dx)

    def press(self, button):
        """button: a b x y l r start back ls rs (positions, not labels)."""
        if self.data["pad"] == "nintendo" or (self.data["pad"] == "auto" and self.pad_kind() == "nintendo"):
            button = {"a": "b", "b": "a"}.get(button, button)   # confirm is on the right
        if self.screens:
            return self.screens.press(button)
        if self.mode == "cafe":
            {"a": lambda: self.action("card"), "start": lambda: self.action("arrange"),
             "y": lambda: self.action("music"), "x": lambda: self.action("test")}.get(button, lambda: None)()
        elif self.mode == "arrange":
            if button == "a":
                self.drop() if self.held else self.grab()
            elif button == "b":
                self.drop(cancel=True) if self.held else self.action("cafe")
            elif button == "x":
                self.action("away")
            elif button == "y":
                self.action("add")
            elif button in ("l", "r"):
                self.item = (self.item + (1 if button == "r" else -1)) % len(CATALOGUE)
            elif button in ("start", "back", "ls", "rs"):
                self.action({"start": "cafe", "back": "grid", "ls": "undo", "rs": "mirror"}[button])
        elif self.mode == "card":
            if button == "a":
                self.action("approve" if self.waiting_for_parent() else "reveal")
            elif button == "x":
                self.action("block")
            elif button in ("b", "start"):
                self.action("cafe")
            elif button in ("l", "r"):
                self.direction(1 if button == "r" else -1, 0)
        elif self.mode == "music":
            if button == "a":
                if self.row < len(TRACKS):
                    self.action("track", self.row)
                elif self.row == len(TRACKS) + 2:
                    self.action("padtype")
            elif button in ("b", "y", "start"):
                self.action("cafe")

    def to_canvas(self, pos):
        ww, wh = self.window.get_size()
        scale = min(ww / W, wh / H)
        return ((pos[0] - (ww - W * scale) / 2) / scale, (pos[1] - (wh - H * scale) / 2) / scale)

    def pointer_down(self, pos):
        if self.screens:
            return self.screens.tap(pos)
        x, y = pos
        for box, name, arg in reversed(self.buttons):
            if box.collidepoint(pos):
                return self.action(name, arg)
        if self.mode == "cafe":
            for n, (_, i, side) in enumerate(self.seated()):
                p = self.cafe.pieces[i]
                if pygame.Rect(p["x"] + side * 38 - 12, p["y"] - 20, 24, 50).collidepoint(pos) or \
                        pygame.Rect(p["x"] + (-23 if side < 0 else 1), p["y"] + 13, 22, 13).collidepoint(pos):
                    return self.action("card", n)
        elif self.mode == "arrange":
            for i in range(len(self.cafe.pieces) - 1, -1, -1):
                p = self.cafe.pieces[i]
                half = 46 if ITEMS[p["kind"]][2] else 10
                if pygame.Rect(p["x"] - half, p["y"], half * 2, 42 if half > 10 else 30).collidepoint(pos):
                    self.drop()
                    self.sel = i
                    self.grab()
                    self.drag = (x - p["x"], y - p["y"])
                    return

    def pointer_move(self, pos):
        if self.drag and self.held:
            i, partner, _ = self.held
            self.cafe.move(i, pos[0] - self.drag[0], pos[1] - self.drag[1], partner)

    def handle(self, event):
        buttons = {pygame.CONTROLLER_BUTTON_A: "a", pygame.CONTROLLER_BUTTON_B: "b",
                   pygame.CONTROLLER_BUTTON_X: "x", pygame.CONTROLLER_BUTTON_Y: "y",
                   pygame.CONTROLLER_BUTTON_LEFTSHOULDER: "l", pygame.CONTROLLER_BUTTON_RIGHTSHOULDER: "r",
                   pygame.CONTROLLER_BUTTON_START: "start", pygame.CONTROLLER_BUTTON_BACK: "back",
                   pygame.CONTROLLER_BUTTON_LEFTSTICK: "ls", pygame.CONTROLLER_BUTTON_RIGHTSTICK: "rs"}
        arrows = {pygame.CONTROLLER_BUTTON_DPAD_LEFT: (-1, 0), pygame.CONTROLLER_BUTTON_DPAD_RIGHT: (1, 0),
                  pygame.CONTROLLER_BUTTON_DPAD_UP: (0, -1), pygame.CONTROLLER_BUTTON_DPAD_DOWN: (0, 1)}
        keys = {pygame.K_RETURN: "a", pygame.K_ESCAPE: "b", pygame.K_x: "x", pygame.K_y: "y",
                pygame.K_q: "l", pygame.K_e: "r", pygame.K_TAB: "start", pygame.K_g: "back",
                pygame.K_z: "ls", pygame.K_m: "rs"}
        key_arrows = {pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1)}
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.CONTROLLERDEVICEADDED:
            self.open_pad(event.device_index)
            self.is_docked = pads.docked()
        elif event.type == pygame.CONTROLLERDEVICEREMOVED:
            self.pads.pop(event.instance_id, None)
            self.last_used = None
            self.is_docked = pads.docked()
        elif event.type == pygame.CONTROLLERBUTTONDOWN:
            pad = self.pads.get(event.instance_id)
            self.last_used = pad.name if pad else self.last_used
            if event.button in arrows:
                self.direction(*arrows[event.button])
            elif event.button in buttons:
                self.press(buttons[event.button])
        elif event.type == pygame.TEXTINPUT:
            if self.screens:
                self.last_used = "keyboard"
                self.screens.outside_text(event.text)
        elif event.type == pygame.KEYDOWN and self.screens and self.screens.typing:
            # letters arrive as TEXTINPUT; only editing keys are handled here
            self.last_used = "keyboard"
            if event.key == pygame.K_BACKSPACE:
                self.screens.act("delete")
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.screens.act("typed")
            elif event.key == pygame.K_ESCAPE:
                self.screens.act("cancel")
            elif event.key in key_arrows:
                self.screens.move(*key_arrows[event.key])
        elif event.type == pygame.KEYDOWN:
            self.last_used = "keyboard"
            if event.key in key_arrows:
                self.direction(*key_arrows[event.key])
            elif event.key in keys:
                self.press(keys[event.key])
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.pointer_down(self.to_canvas(event.pos))
        elif event.type == pygame.MOUSEMOTION:
            self.pointer_move(self.to_canvas(event.pos))
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.drag:
            self.drag = None
            self.drop()

    def stick(self, dt):
        """Left stick moves like the D-pad, repeating while held."""
        x = y = 0
        for pad in self.pads.values():
            ax = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTX) / 32767
            ay = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTY) / 32767
            if max(abs(ax), abs(ay)) > 0.5:       # dead zone
                x, y = ((1 if ax > 0 else -1), 0) if abs(ax) > abs(ay) else (0, (1 if ay > 0 else -1))
                self.last_used = pad.name
        if not (x or y):
            self.repeat = 0
            return
        self.repeat -= dt
        if self.repeat <= 0:
            self.repeat = 0.14
            self.direction(x, y)

    def update(self, dt):
        self.tick += 1
        self.stick(dt)
        if self.screens:
            return
        if self.tick % 120 == 0:
            self.is_docked = pads.docked()
        self.sales += dt * len(self.seated()) / SALE_EVERY
        if self.sales >= 1:
            earned = int(self.sales)
            self.sales -= earned
            self.data["coins"] += earned * 3
            self.cafe.save()

    # ---- drawing ---------------------------------------------------------
    def button(self, x, y, w, h, label, color, name, arg=None, ink=WHITE, k=2):
        rect(self.canvas, x, y, w, h, color, INK)
        center(self.canvas, x + w // 2, y + (h - 5 * k) // 2, label, ink, k)
        self.buttons.append((pygame.Rect(x, y, w, h), name, arg))

    def draw_cafe(self):
        s, cafe = self.canvas, self.cafe
        art.room(s, self.tick)
        occupants = {(i, side): v for v, i, side in self.seated()}
        for i in sorted(range(len(cafe.pieces)), key=lambda n: cafe.pieces[n]["y"]):
            p = cafe.pieces[i]
            if not ITEMS[p["kind"]][2]:
                art.plant(s, p["x"], p["y"])
                continue
            art.table(s, p["kind"], p["x"], p["y"])
            for side in (-1, 1):
                v = occupants.get((i, side))
                if v:
                    x = p["x"] + side * 38 - 9
                    rect(s, x - 2, p["y"] - 18, 22, 22, CREAM, INK)
                    s.blit(art.picture(v["pic"], not v["revealed"]), (x, p["y"] - 16))
                    pygame.draw.polygon(s, CREAM, [(x + 7, p["y"] + 4), (x + 11, p["y"] + 4), (x + 9, p["y"] + 7)])
                    art.handheld(s, p["x"] + (-22 if side < 0 else 2), p["y"] + 15, TEAL if side < 0 else GOLD)

    def draw_side(self):
        s = self.canvas
        kind = self.pad_kind()
        a, b, x, y, _, _ = pads.LABELS[kind]
        pygame.draw.ellipse(s, GOLD, (8, 8, 10, 10))
        text(s, 22, 8, str(self.data["coins"]), GOLD)
        if self.mode != "cafe":
            return
        self.button(564, 8, 72, 24, "ARRANGE", BTN, "arrange")
        self.button(564, 38, 72, 24, "MUSIC", BTN, "music")
        self.button(4, 330, 72, 24, "+ GUEST", BTN, "test")
        self.button(564, 370, 72, 24, "QUIT", BTN, "quit")
        self.button(4, 30, 72, 24, "SETUP", BTN, "me")
        self.button(4, 60, 72, 24, "PARENT", BTN, "parents")
        for n, line in enumerate(("TEST", "GUESTS", "ONLY")):
            center(s, 40, 358 + n * 12, line, WOOD_L)
        for n, (label, what) in enumerate(((a, "CARD"), (y, "MUSIC"), (x, "GUEST"))):
            center(s, 600, 90 + n * 30, label, GOLD)
            center(s, 600, 102 + n * 30, what, CREAM)
        center(s, 600, 182, "START", GOLD)
        center(s, 600, 194, "MOVE", CREAM)
        seated = self.seated()
        if seated:
            _, i, side = seated[self.pick % len(seated)]
            p = self.cafe.pieces[i]
            pygame.draw.rect(s, WHITE, (p["x"] + side * 38 - 13, p["y"] - 20, 26, 28), 2)

    def draw_arrange(self):
        s, cafe = self.canvas, self.cafe
        labels = pads.LABELS[self.pad_kind()]
        if cafe.pieces:
            shown = [self.sel]
            if self.data["mirror"]:
                other = self.held[1] if self.held else cafe.partner(self.sel)
                if other is not None:
                    shown.append(other)
            for i in shown:
                p = cafe.pieces[i]
                half = 49 if ITEMS[p["kind"]][2] else 12
                pygame.draw.rect(s, GUIDE, (p["x"] - half, p["y"] - 2, half * 2, 46 if half > 12 else 34), 2)
            if self.held:
                p = cafe.pieces[self.sel]
                for gx in range(82, 558, 8):
                    s.fill(GUIDE, (gx, p["y"] - 2, 4, 1))
        rect(s, 0, 24, 78, H - 24, DARK)
        rect(s, 562, 0, 78, H, DARK)
        for n, kind in enumerate(CATALOGUE):
            title, price, _ = ITEMS[kind]
            y = 4 + n * 62
            have = self.data["stored"].get(kind, 0)
            rect(s, 566, y, 70, 58, BTN, GUIDE if n == self.item else WOOD_L)
            art.icon(s, kind, 601, y)
            center(s, 601, y + 36, title, CREAM)
            center(s, 601, y + 47, f"X{have}" if have else str(price), GUIDE if have else GOLD)
            self.buttons.append((pygame.Rect(566, y, 70, 58), "item", n))
        self.button(566, 318, 70, 24, "ADD", TEAL, "add")
        self.button(566, 346, 70, 24, "STORE", ROSE, "away")
        self.button(566, 374, 70, 22, "DONE", WOOD, "cafe")
        self.button(4, 30, 70, 30, "GRID", TEAL if self.data["grid"] else BTN, "grid")
        self.button(4, 66, 70, 30, "FREE", BTN if self.data["grid"] else TEAL, "grid")
        self.button(4, 102, 70, 30, "MIRROR", TEAL if self.data["mirror"] else BTN, "mirror")
        self.button(4, 138, 70, 30, "UNDO", BTN, "undo")
        hints = [(labels[0], "MOVE"), (labels[2], "STORE"), (labels[3], "ADD"), (f"{labels[4]}/{labels[5]}", "ITEM")]
        for n, (label, what) in enumerate(hints):
            center(s, 39, 188 + n * 34, label, GOLD, 2 if len(label) < 10 else 1)
            center(s, 39, 201 + n * 34, what, CREAM)

    def draw_card(self):
        s = self.canvas
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((20, 12, 20, 175))
        s.blit(shade, (0, 0))
        v = self.visitors[self.pick % len(self.visitors)]
        locked, waiting = self.me.rule("blurred"), self.waiting_for_parent()
        if locked or waiting:
            v["revealed"] = False
        rect(s, 170, 30, 300, 340, CREAM, INK)
        pygame.draw.rect(s, GOLD, (173, 33, 294, 334), 1)
        rect(s, 187, 49, 70, 70, WOOD_L, INK)
        s.blit(pygame.transform.scale(art.picture(v["pic"], not v["revealed"]), (64, 64)), (190, 52))
        name = f"VISITOR {v['number']}" if self.me.rule("hide_names") else v["name"] if v["revealed"] else "HIDDEN"
        text(s, 266, 56, name)
        text(s, 266, 76, "TEST GUEST", ROSE)
        if v["revealed"] and not self.me.rule("hide_status"):
            text(s, 266, 96, f"'{v['status']}'", TEAL)
        rect(s, 186, 128, 268, 2, GOLD)
        if waiting:
            center(s, 320, 210, "A PARENT NEEDS TO OKAY", WOOD)
            center(s, 320, 228, "THIS CARD FIRST.", WOOD)
        elif v["games"] and v["revealed"]:
            text(s, 188, 140, "LAST PLAYED", ROSE)
            text(s, 188, 156, v["games"][0])
            text(s, 188, 180, "FAVORITES", ROSE)
            text(s, 188, 196, v["games"][1])
            text(s, 188, 220, "PLAYED MOST LATELY", ROSE)
            for n, game in enumerate(v["games"]):
                text(s, 188, 236 + n * 16, f"{n + 1}. {game}")
        elif v["games"]:
            center(s, 320, 210, "BLUR IS LOCKED ON" if locked else "REVEAL TO SEE MORE", WOOD)
        else:
            center(s, 320, 200, "PLAYING SOMETHING.")
            center(s, 320, 224, "IT'S NONE OF YOUR", ROSE)
            center(s, 320, 240, "BUSINESS, MOVE ALONG.", ROSE)
        if waiting:
            self.button(186, 330, 84, 24, "OK IT", GOLD, "approve", ink=INK)
        elif not locked:
            self.button(186, 330, 84, 24, "BLUR" if v["revealed"] else "REVEAL", TEAL, "reveal")
        self.button(278, 330, 84, 24, "BLOCK", ROSE, "block")
        self.button(370, 330, 84, 24, "CLOSE", WOOD, "cafe")

    def draw_music(self):
        s = self.canvas
        rect(s, 100, 40, 440, 330, CREAM, INK)
        pygame.draw.rect(s, GOLD, (103, 43, 434, 324), 1)
        text(s, 118, 54, "CAFE MUSIC")
        for n, name in enumerate(TRACKS):
            y = 82 + n * 34
            playing = n == self.data["track"]
            self.button(118, y, 404, 28, name.replace("-", " ").upper() + ("  - PLAYING" if playing else ""),
                        GOLD if playing else WHITE, "track", n, INK)
        for n, (label, key) in enumerate((("MUSIC", "music"), ("RAIN", "rain"))):
            y = 196 + n * 34
            text(s, 122, y + 7, label)
            self.button(196, y, 28, 24, "-", WOOD, f"{key}_vol", -1)
            for i in range(8):
                rect(s, 236 + i * 24, y + 3, 18, 18, TEAL if i < self.data[key] else WHITE, INK)
            self.button(436, y, 28, 24, "+", WOOD, f"{key}_vol", 1)
        kind = pads.TITLES[self.data["pad"]]
        if self.data["pad"] == "auto":
            kind += ": " + pads.TITLES[self.pad_kind()]
        self.button(118, 266, 404, 26, "BUTTONS - " + kind, BTN, "padtype")
        self.button(278, 334, 84, 24, "CLOSE", WOOD, "cafe")
        focus = [(118, 82 + n * 34, 404, 28) for n in range(len(TRACKS))]
        focus += [(118, 196, 404, 24), (118, 230, 404, 24), (118, 266, 404, 26)]
        pygame.draw.rect(s, TEAL, pygame.Rect(focus[self.row]).inflate(6, 6), 3)

    def draw(self):
        self.buttons = []
        if self.screens:
            self.screens.draw(self.canvas, self.my_picture())
        else:
            self.draw_cafe()
            self.draw_side()
        if self.screens:
            pass
        elif self.mode == "arrange":
            self.draw_arrange()
        elif self.mode == "card" and self.visitors:
            self.buttons = []
            self.draw_card()
        elif self.mode == "music":
            self.buttons = []
            self.draw_music()
        if time.monotonic() < self.message_until:
            w = art.width(self.message) + 16
            rect(self.canvas, 320 - w // 2, 372, w, 20, INK, GOLD)
            center(self.canvas, 320, 377, self.message, CREAM)
        ww, wh = self.window.get_size()
        scale = min(ww / W, wh / H)
        size = (int(W * scale), int(H * scale))
        self.window.fill((0, 0, 0))
        self.window.blit(pygame.transform.scale(self.canvas, size), ((ww - size[0]) // 2, (wh - size[1]) // 2))
        pygame.display.flip()

    def run(self, frames=None):
        clock = pygame.time.Clock()
        n = 0
        while self.running and (frames is None or n < frames):
            dt = clock.tick(30) / 1000
            for event in pygame.event.get():
                self.handle(event)
            self.update(dt)
            self.draw()
            n += 1
        self.drop(cancel=True)
        self.cafe.save()


def main():
    parser = argparse.ArgumentParser(description="Deckpass: Cafe Deckadia")
    parser.add_argument("--windowed", action="store_true")
    parser.add_argument("--smoke", action="store_true", help="draw a few frames and exit (for testing)")
    args = parser.parse_args()
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    app = App(base / "deckpass" / "cafe.json", windowed=args.windowed)
    app.run(frames=10 if args.smoke else None)
    if args.smoke:
        print("smoke ok: sound", app.sound_ok, "music folder", bool(MUSIC))
    pygame.quit()


if __name__ == "__main__":
    main()
