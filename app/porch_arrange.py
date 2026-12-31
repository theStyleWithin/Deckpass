"""The patio's CUSTOM screen: the deck seen from above, to furnish and dress as you like.

The patio wraps round the cafe, so it is arranged on a plan: drag a piece, or pick it and use the
D-pad. Looks are bought once. The money is the cafe's own, and it has its own storage.
"""
import pygame

import art
import hd
import porch
import solid
import state
from art import BTN, CREAM, GOLD, INK, ROSE, TEAL, WHITE, WOOD, WOOD_L, center, rect
from cafe_screens import coins
from ui import View

W, H = 640, 400
CATEGORIES = ("tables", "plants", "decor", "season", "chairs", "deck", "walls", "awning", "rails", "mats", "lights", "cat")
GROUPS = {"chairs": "chairs", "deck": "deck", "walls": "boards", "awning": "awning", "rails": "rail",
          "mats": "mats", "lights": "bulbs", "cat": "cat"}
SCALE = (560 - 80) / (state.RIGHT - state.LEFT)     # plan pixels to a point of the patio
LEFT, TOP = 80, 36
GUIDE = (140, 240, 190)
STEP = 12


def spot(x, z):
    return LEFT + (x - state.LEFT) * SCALE, TOP + (z - state.RAIL) * SCALE


def world(px, py):
    return (px - LEFT) / SCALE + state.LEFT, (py - TOP) / SCALE + state.RAIL


def swatch(group, key):
    if group == "chairs":
        return art.CHAIRS[key]
    if group == "cat":
        return porch.CATS[key] and porch.CATS[key][0]
    table = {"deck": porch.DECKS, "boards": porch.BOARDS, "awning": porch.AWNINGS, "rail": porch.RAILS,
             "mats": porch.MATS, "bulbs": porch.BULBS}[group]
    value = table[key]
    return value[0] if value and isinstance(value[0], tuple) else value


class PorchArrange(View):
    def __init__(self, app, back):
        super().__init__()
        self.app, self.back = app, back
        self.porch = state.Porch(app.cafe)
        self.category, self.page = 0, 0
        self.held = None            # (piece, where it started)
        self.grip, self.want, self.tool, self.bought = None, None, None, False

    # ---- holding ------------------------------------------------------------
    def grab(self, i, bought=False):
        self.bought = bought
        if not bought:
            self.porch.remember()
        p = self.porch.pieces[i]
        self.held = i, (p["x"], p["y"])

    def drop(self, cancel=False):
        if not self.held:
            return
        i, start = self.held
        moved = (self.porch.pieces[i]["x"], self.porch.pieces[i]["y"]) != start
        self.held = self.grip = None
        if cancel and (moved or self.bought):
            self.porch.undo()
        elif not moved and not self.bought:
            self.porch.history.pop()
        self.want = "piece", min(i, len(self.porch.pieces) - 1)
        self.app.save()

    def apply(self, tool, i):
        if not 0 <= i < len(self.porch.pieces):
            return
        if tool == "turn":
            if not self.porch.turn(i):
                self.app.say("ROUND TABLES LOOK THE SAME FROM EVERY SIDE")
        elif tool == "paint":
            self.porch.paint(i)
        elif not self.porch.put_away(i):
            self.app.say("THE PATIO KEEPS TWO TABLES: JOURNAL AND CHESS")
        self.want = "piece", min(i, len(self.porch.pieces) - 1)
        self.app.save()

    # ---- actions ------------------------------------------------------------
    def act(self, name, arg=None):
        if name not in ("piece", "store", "paint", "turn"):
            self.tool = None
        if name == "piece" and not 0 <= arg < len(self.porch.pieces):
            return                              # it was stored a moment ago, and not yet redrawn
        if name == "piece":
            if self.tool:
                return self.apply(self.tool, arg)
            self.drop() if self.held else self.grab(arg)
        elif name == "category":
            self.drop()
            self.category, self.page = arg, 0
        elif name == "page":
            self.drop()
            self.page += 1
        elif name == "item":
            self.drop()
            i = self.porch.add(arg)
            if i is None:
                full = len(self.porch.pieces) >= state.PORCH_MOST
                return self.app.say("THE PATIO IS FULL" if full else "NOT ENOUGH COINS")
            self.grab(i, bought=True)
            self.want = "piece", i
        elif name == "style":
            self.drop()
            if not self.porch.style(*arg):
                self.app.say("NOT ENOUGH COINS")
        elif name == "undo":
            self.held = self.grip = None
            if not self.porch.undo():
                self.app.say("NOTHING TO UNDO")
        elif name in ("store", "paint", "turn"):
            if name == "turn" and self.held:
                return self.spin(1)
            if self.held:
                i = self.held[0]
                self.drop()
                return self.apply(name, i)
            self.tool = None if self.tool == name else name
            if self.tool:
                self.app.say(f"NOW PICK A PIECE TO {name.upper()}")
        elif name == "look3d":
            self.drop()
            import lookaround
            self.app.screen = lookaround.PatioLook(self.app, self)
        elif name == "done":
            self.drop()
            self.app.save()
            self.back.lay()
            self.back.x, self.back.z = self.back.around(self.back.x, self.back.z)
            self.app.screen = self.back
            return
        self.app.save()

    def spin(self, by):
        """Turn the piece you are carrying, and keep hold of it."""
        p = self.porch.pieces[self.held[0]]
        if state.porch_item(p["kind"])[6] == "tables":
            return self.app.say("ROUND TABLES LOOK THE SAME FROM EVERY SIDE")
        p["turn"] = (solid.turn_of(p, state.roam_x0 + 20, state.roam_x1 - 20) + by) % 4
        self.bought = True
        self.app.save()

    def alt_tap(self, pos):
        i = self.at(pos)
        if i is not None and self.buttons[i][1] == "piece":
            if self.held:
                self.spin(1)
            else:
                self.apply("turn", self.buttons[i][2])

    def press(self, button):
        if button in ("l", "r") and self.held:
            return self.spin(1 if button == "r" else -1)
        if button == "a":
            self.drop() if self.held else View.press(self, button)
        elif button == "b":
            if self.held:
                self.drop(cancel=True)
            elif self.tool:
                self.tool = None
            else:
                self.act("done")
        elif button == "start":
            self.act("done")
        elif button in ("x", "y"):
            here, tool = self.focused(), "store" if button == "x" else "paint"
            if not self.held and here and here[1] == "piece":
                self.apply(tool, here[2])
            else:
                self.act(tool)
        elif button in ("l", "r"):
            self.category = (self.category + (1 if button == "r" else -1)) % len(CATEGORIES)
            self.page = 0
        elif button == "ls":
            self.act("undo")

    def move(self, dx, dy):
        if not self.held:
            return View.move(self, dx, dy)
        i = self.held[0]
        p = self.porch.pieces[i]
        x, y = p["x"] + dx * STEP, p["y"] + dy * STEP
        self.porch.move(i, x, y)
        if (p["x"], p["y"]) != (x, y) and state.WALL_L - 90 < p["x"] < state.WALL_R + 90:
            # the cafe is in the way: carry on round to its other side
            if dx and p["y"] > state.FRONT - 50:
                self.porch.move(i, state.WALL_R + 90 if dx > 0 else state.WALL_L - 90, p["y"])

    # ---- pointer ------------------------------------------------------------
    def tap(self, pos):
        i = self.at(pos)
        if i is None:
            return
        _, name, arg = self.buttons[i]
        self.focus = i
        if name == "piece" and not self.tool:
            self.drop()
            if not 0 <= arg < len(self.porch.pieces):
                return                          # stored a moment ago, and not yet redrawn
            self.grab(arg)
            p, (x, z) = self.porch.pieces[arg], world(*pos)
            self.grip = x - p["x"], z - p["y"]
        else:
            self.act(name, arg)

    def hover(self, pos):
        if self.grip and self.held:
            x, z = world(*pos)
            self.porch.move(self.held[0], round(x - self.grip[0]), round(z - self.grip[1]))
        elif not self.held:
            View.hover(self, pos)

    def release(self):
        if self.grip:
            self.drop()

    # ---- drawing ------------------------------------------------------------
    def small(self, kind, paint, turn=None):
        """A piece's sprite at plan size, and the box it fills when stood at (0, 0)."""
        image, _ = porch.picture_of(kind, paint, self.app.cafe.data["styles"]["lights"])
        table = state.porch_item(kind)[6] == "tables"
        if turn:
            image = hd.made(*solid.turned((("plan", kind, paint, image), lambda flat=image: flat), kind, turn))
        k = min((40 if table else 26) / image.get_width(), (30 if table else 34) / image.get_height())
        wide, high = max(4, int(image.get_width() * k)), max(4, int(image.get_height() * k))
        return pygame.transform.scale(image, (wide, high)), pygame.Rect(-wide // 2, 6 - high, wide, high)

    def box(self, p):
        x, y = spot(p["x"], p["y"])
        if p["kind"] in state.RUGS:
            return pygame.Rect(int(x) - 23, int(y) - 14, 46, 28)
        return self.small(p["kind"], p["paint"], p.get("turn"))[1].move(int(x), int(y))

    def ground(self, s):
        styles = self.porch.data["styles"]
        tones, rails = porch.DECKS[styles["deck"]], porch.RAILS[styles["rail"]]
        (x0, y0), (x1, y1) = spot(state.LEFT, state.RAIL), spot(state.RIGHT, state.END)
        for n, x in enumerate(range(int(x0), int(x1), 13)):
            s.fill(tones[n % 3], (x, y0, min(13, x1 - x), y1 - y0))
        cx0, cy = map(int, spot(state.WALL_L, state.FRONT))
        cx1 = int(spot(state.WALL_R, state.FRONT)[0])
        rect(s, cx0, cy, cx1 - cx0, int(y1) - cy + 2, porch.BOARDS[styles["boards"]], INK)
        s.fill(porch.AWNINGS[styles["awning"]], (cx0 + 2, cy + 2, cx1 - cx0 - 4, 9))
        s.fill(WOOD, ((cx0 + cx1) / 2 - 16, cy - 2, 32, 7))
        center(s, (cx0 + cx1) / 2, cy + 30, "THE CAFE", CREAM, 2)
        center(s, (cx0 + cx1) / 2, y1 - 20, "KITCHEN AT THE BACK", CREAM)
        for a, b in (((x0, y0), (x1, y0)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1)), ((x0, y1), (cx0, y1)),
                     ((cx1, y1), (x1, y1))):
            pygame.draw.line(s, rails[2], a, b, 4)
        mat = porch.MATS[styles["mats"]]
        if mat:
            tables = [p for p in self.porch.pieces if state.porch_item(p["kind"])[6] == "tables"]
            for p in tables[2:]:
                x, y = spot(p["x"], p["y"])
                pygame.draw.ellipse(s, mat, (x - 36, y - 18, 72, 40))
        coat = self.porch.data["styles"]["cat"]
        if coat != "none":
            x, y = spot(*porch.CAT)
            image = porch.cat(coat, False, 0)
            s.blit(pygame.transform.scale(image, (23, 20)), (x - 11, y - 14))
        at = spot(*porch.STEPS)
        rect(s, int(at[0]) - 18, int(at[1]) - 7, 36, 14, CREAM, INK)
        center(s, at[0], at[1] - 3, "HOME", INK)

    def draw(self, s):
        app, styles = self.app, self.porch.data["styles"]
        self.s = s
        was = self.focused()[1:] if self.buttons else None
        self.buttons = []
        s.fill((38, 30, 52))
        self.ground(s)
        order = sorted(range(len(self.porch.pieces)),
                       key=lambda i: (self.porch.pieces[i]["kind"] not in state.RUGS, self.porch.pieces[i]["y"]))
        tables = -1
        numbers = {}
        for i, p in enumerate(self.porch.pieces):
            if state.porch_item(p["kind"])[6] == "tables":
                tables += 1
                numbers[i] = tables
        for i in order:
            p = self.porch.pieces[i]
            x, y = spot(p["x"], p["y"])
            if p["kind"] in state.RUGS:
                image = hd.made(*hd.decor(p["kind"], p["paint"], app.cafe.data["styles"]["lights"]))
                s.blit(pygame.transform.scale(image, (46, 28)), (x - 23, y - 14))
            else:
                if i in numbers:
                    for side in (-1, 1):
                        rect(s, int(x) + side * 22 - 5, int(y) - 8, 10, 10, art.CHAIRS[styles["chairs"]], INK)
                image, box = self.small(p["kind"], p["paint"], p.get("turn"))
                s.blit(image, box.move(int(x), int(y)))
                tag = {porch.JOURNAL: "JOURNAL", porch.CHESS: "CHESS"}.get(numbers.get(i))
                if tag:
                    center(s, x, y + 9, tag, INK)
            self.spot(self.box(p), "piece", i)
        for x in (0, 562):
            rect(s, x, 0, 78, H, (44, 26, 34), INK)
        coins(app, s, 8, 6)
        for n, name in enumerate(CATEGORIES):
            picked = n == self.category
            self.button(2, 22 + n * 21, 74, name.upper(), GOLD if picked else BTN, "category", n,
                        h=20, ink=INK if picked else CREAM)
        a, x, y, l, r = (app.button_name(n) for n in "axylr")
        lines = []
        for button, what in ((a, "PICK"), (x, "STORE"), (y, "PAINT"), (f"{l}/{r}", "TABS")):
            one = f"{button} {what}"
            lines += [one] if len(one) <= 9 else [button, what]     # long button names get two lines
        for n, line in enumerate(lines):
            center(s, 39, 290 + n * 15, line, WOOD_L)
        self.panel(CATEGORIES[self.category])
        rect(s, 80, 368, 480, 32, (30, 22, 40)); rect(s, 80, 368, 480, 2, GOLD)
        left = 112
        for label, colour, name in (("UNDO", BTN, "undo"), ("TURN", TEAL if self.tool == "turn" else BTN, "turn"), ("PAINT", TEAL if self.tool == "paint" else BTN, "paint"),
                                    ("STORE", GOLD if self.tool == "store" else ROSE, "store"), ("3D", BTN, "look3d"), ("DONE", WOOD, "done")):
            width = art.width(label) + 30
            self.button(left, 374, width, label, colour, name, h=22)
            left += width + 12
        want, self.want = self.want, None
        for i, (_, name, arg) in enumerate(self.buttons):
            if (want or was) and (name, arg) == tuple(want or was):
                self.focus = i
        here = self.focused()
        if here and here[1] == "piece":
            i = self.held[0] if self.held else here[2]
            pygame.draw.rect(s, GUIDE if self.held else WHITE, self.box(self.porch.pieces[i]).inflate(6, 6), 2)
        else:
            self.outline(WHITE)
        title = "YOUR PATIO FROM ABOVE: THE VIEW IS AT THE TOP"
        wide = art.width(title) + 12
        rect(s, 320 - wide // 2, 4, wide, 16, (38, 30, 52), INK)
        center(s, 320, 8, title, WOOD_L)

    def panel(self, category):
        s, cafe = self.s, self.app.cafe
        price = lambda value: "FREE" if cafe.cheat("free") else str(value)
        entries = []                    # (title, note, its colour, action, argument, picture)
        group = GROUPS.get(category)
        if group:
            for key, title, cost in state.PORCH_STYLES[group]:
                tag = f"{group}:{key}" if group == "chairs" else f"porch_{group}:{key}"
                owned = not cost or tag in cafe.data["owned"]
                using = self.porch.data["styles"][group] == key
                entries.append((title, "IN USE" if using else "OWNED" if owned else price(cost),
                                GUIDE if owned else GOLD, "style", (group, key), swatch(group, key) or "bare"))
        else:
            for kind, item in (*state.ITEMS.items(), *state.PORCH_EXTRA.items()):
                if item[6] == category:
                    have = self.porch.data["stored"].get(kind, 0)
                    entries.append((item[0], f"X{have}" if have else price(item[1]), GUIDE if have else GOLD,
                                    "item", kind, kind))
        pages = max(1, (len(entries) + 4) // 5)
        self.page %= pages
        for n, (title, note, colour, name, arg, picture) in enumerate(entries[self.page * 5:][:5]):
            y = 4 + n * 66
            rect(s, 566, y, 70, 62, BTN, GUIDE if note == "IN USE" else WOOD_L)
            if picture == "bare":
                center(s, 601, y + 14, "BARE", WOOD_L)
            elif isinstance(picture, tuple):
                rect(s, 583, y + 6, 36, 26, picture, INK)
            else:
                image = self.small(picture, 0)[0]
                s.blit(image, (601 - image.get_width() // 2, y + 34 - image.get_height()))
            center(s, 601, y + 36, title, CREAM)
            center(s, 601, y + 50, note, colour)
            self.spot((566, y, 70, 62), name, arg)
        if pages > 1:
            self.button(566, 336, 70, f"MORE {self.page + 1}/{pages}", WOOD, "page", h=28)
