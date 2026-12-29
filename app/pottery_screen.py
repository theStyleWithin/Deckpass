"""The pottery on screen: the wheel, the shelf and the weekly auction. Calm: big buttons, plain words, no clock."""
import datetime
import math
import time

import pygame

import art
import clock
import hd
import pottery
from art import BTN, CREAM, GOLD, GREEN, INK, ROSE, TEAL, WHITE, WOOD, WOOD_D, WOOD_L, center, rect, text
from ui import View

CX, BASE, TALL = 222, 290, 192      # the pot on the wheel: middle, foot and height
CLAY_AREA = pygame.Rect(62, 82, 320, 222)
NUDGE = .04                         # one press of WIDER or NARROWER
UNDOS = 200
PAGE = 8                            # pots to a page of the shelf
CRATE = 4                           # pots to a page of the crate
FIRING = 4.0                        # seconds in the kiln
SKIN = (214, 164, 124)


def draw_pot(surface, pot, cx, base_y, height):
    """A pot standing on (cx, base_y). Full width is `height` across, so any size keeps its shape."""
    shape, bands, rings = pot["shape"], pot["bands"], pottery.RINGS
    tall = max(4, int(height))
    half = []
    for row in range(tall):                             # from the foot up, smoothed between rings
        at = min(rings - 1, max(0, (row + .5) / tall * rings - .5))
        low = int(at)
        high = min(rings - 1, low + 1)
        half.append(max(1, round((shape[low] + (shape[high] - shape[low]) * (at - low)) * height * .5)))
    edge = max(1, tall // 90)
    for row, w in enumerate(half):
        band = min(pottery.BANDS - 1, row * pottery.BANDS // tall)
        base = pottery.COLOURS[bands[band]][1]
        y = base_y - 1 - row
        for a, b, k in ((-1, -.72, .72), (-.72, -.42, 1.0), (-.42, -.2, 1.18), (-.2, .35, 1.0),
                        (.35, .7, .84), (.7, 1, .66)):      # light from the left
            x0, x1 = cx + round(a * w), cx + round(b * w)
            surface.fill(art._shade(base, k), (x0, y, max(1, x1 - x0), 1))
        # the outline, joined to the row below so a sudden step stays closed
        under = half[row - 1] if row else 0
        over = half[row + 1] if row + 1 < tall else w
        if not row:
            surface.fill(INK, (cx - w, y, 2 * w, 1))
            continue
        step = min(w, max(edge, w - min(under, over)))
        surface.fill(INK, (cx - w, y, step, 1))
        surface.fill(INK, (cx + w - step, y, step, 1))
    top, lip = base_y - tall, half[-1]                  # the open mouth
    deep = max(3, min(lip * 2 // 3, tall // 7))
    rim = pottery.COLOURS[bands[-1]][1]
    box = pygame.Rect(cx - lip, top - deep // 2, lip * 2 + 1, deep + 1)
    pygame.draw.ellipse(surface, art._shade(rim, 1.12), box)
    pygame.draw.ellipse(surface, INK, box, 1)
    if lip > 3 and deep > 3:
        hole = box.inflate(-max(3, lip // 4), -max(2, deep // 3))
        pygame.draw.ellipse(surface, art._shade(rim, .45), hole)


class PotteryScreen(View):
    def __init__(self, app, back):
        super().__init__()
        self.app, self.back = app, back
        self.ring, self.stripe, self.colour = pottery.RINGS // 2, pottery.BANDS - 1, 1
        self.undos, self.drag, self.page, self.shown = [], None, 0, None
        self.sold, self.turn, self.since = [], 0, 0.0
        self.want = None                                # the button to outline next draw
        self.view = "shape"
        self.draft()

    # ---- the saved pots -----------------------------------------------------
    @property
    def data(self):
        return self.app.cafe.data["pottery"]

    def draft(self):
        if self.data["draft"] is None:
            self.data["draft"] = pottery.new_pot()
        return self.data["draft"]

    def today(self):
        return datetime.date(*clock.now()[:3])

    def find(self, key):
        return next((p for p in self.data["pots"] if p["id"] == key), None)

    def go(self, view, want=None):
        self.view, self.want, self.drag, self.note = view, want, None, ""
        self.focus = 0

    def leave(self):
        self.release()
        self.app.save()                                 # an unfinished pot stays on the wheel
        self.app.screen = self.back

    # ---- shaping and painting -------------------------------------------------
    def snapshot(self):
        pot = self.draft()
        return list(pot["shape"]), list(pot["bands"])

    def remember(self, before):
        if before != self.snapshot():
            self.undos = self.undos[1 - UNDOS:] + [before]

    def undo(self):
        if not self.undos:
            self.note = "NOTHING TO UNDO"
            return
        pot = self.draft()
        pot["shape"], pot["bands"] = self.undos.pop()

    def widen(self, amount):
        before = self.snapshot()
        pottery.push(self.draft(), self.ring, amount)
        self.remember(before)

    def hands(self, up):
        self.ring = min(pottery.RINGS - 1, max(0, self.ring + up))

    def paint(self, stripe=None, colour=None):
        if stripe is not None:
            self.stripe = stripe % pottery.BANDS
        if colour is not None:
            self.colour = colour % len(pottery.COLOURS)
        before = self.snapshot()
        self.draft()["bands"][self.stripe] = self.colour
        self.remember(before)

    def fire(self):
        if len(self.data["pots"]) >= pottery.MOST:
            self.note = "YOUR SHELF IS FULL. SELL SOME AT AUCTION."
            return
        pot = pottery.finish(self.data)                 # kept at once, so leaving now loses nothing
        if pot:
            self.shown, self.undos, self.since = pot["id"], [], time.monotonic()
            self.go("firing")
            self.app.cafe.count("pots_made")
            self.app.save()

    # ---- the pointer --------------------------------------------------------
    def ring_at(self, y):
        return min(pottery.RINGS - 1, max(0, int((BASE - y) * pottery.RINGS / TALL)))

    def touch_clay(self, pos):
        if not CLAY_AREA.collidepoint(pos):
            return False
        if self.view == "shape":
            self.ring = self.ring_at(pos[1])
            self.drag = (abs(pos[0] - CX), self.snapshot())
            return True
        if self.view == "paint":
            self.paint(stripe=self.ring_at(pos[1]) * pottery.BANDS // pottery.RINGS)
            return True
        return False

    def tap(self, pos):
        if self.at(pos) is not None:
            View.tap(self, pos)
        else:
            self.touch_clay(pos)

    def alt_tap(self, pos):
        """The right button: hold it on the clay and move."""
        if self.view in ("shape", "paint"):
            self.touch_clay(pos)

    def hover(self, pos):
        if self.drag is None:
            View.hover(self, pos)
            return
        out, before = self.drag
        self.ring = self.ring_at(pos[1])
        now = abs(pos[0] - CX)
        if now != out:                                  # pull outwards to widen, push in to narrow
            pottery.push(self.draft(), self.ring, (now - out) * 2 / TALL)
        self.drag = (now, before)

    def release(self):
        if self.drag is not None:
            self.remember(self.drag[1])
            self.drag = None

    def wheel(self, dy):
        if not dy:
            return
        step = 1 if dy > 0 else -1
        if self.view == "shape":
            self.widen(NUDGE * step)
        elif self.view == "paint":
            self.paint(colour=self.colour + step)
        elif self.view in ("shelf", "auction"):
            self.page -= step

    # ---- buttons --------------------------------------------------------------
    def move(self, dx, dy):
        if self.view == "shape":
            if dy:
                self.hands(-dy)
            else:
                self.widen(NUDGE * dx)
        elif self.view == "paint":
            if dy:
                self.stripe = min(pottery.BANDS - 1, max(0, self.stripe - dy))
            else:
                self.paint(colour=self.colour + dx)
        else:
            View.move(self, dx, dy)

    def press(self, button):
        view = self.view
        if button == "start":
            self.leave()
        elif button == "b":
            self.act("back")
        elif view == "shape":
            if button == "a":
                self.act("next")
            elif button == "x":
                self.act("undo")
            elif button == "y":
                self.act("shelf")
        elif view == "paint":
            if button == "a":
                self.act("next")
            elif button == "x":
                self.act("undo")
            elif button in ("l", "r"):
                self.paint(colour=self.colour + (1 if button == "r" else -1))
        elif button in ("l", "r"):
            self.act("page", 1 if button == "r" else -1)
        else:
            View.press(self, button)

    def act(self, name, arg=None):
        app, view = self.app, self.view
        self.release()                                  # a drag cut short can still be undone
        self.note = ""
        if name == "back":
            if view == "paint":
                self.go("shape")
            elif view == "fire":
                self.go("paint")
            elif view == "firing":
                self.go("done", "keep")
            elif view == "look":
                self.go("shelf")
            elif view in ("shelf", "auction"):
                self.go("shape")
                self.draft()
            elif view == "reveal":
                self.go("auction")
            else:
                self.leave()
        elif name == "next":
            self.go({"shape": "paint", "paint": "fire"}[view], "fire" if view == "paint" else None)
        elif name == "undo":
            self.undo()
        elif name == "wider":
            self.widen(NUDGE * arg)
        elif name == "hands":
            self.hands(arg)
        elif name == "colour":
            self.paint(colour=arg)
        elif name == "all":
            before = self.snapshot()
            self.draft()["bands"] = [self.colour] * pottery.BANDS
            self.remember(before)
        elif name == "fire":
            self.fire()
        elif name == "shelf":
            self.page = 0
            self.go("shelf")
            app.save()
        elif name == "auction":
            self.page = 0
            self.go("auction", "start" if pottery.auction_ready(self.data, self.today()) else None)
        elif name == "new":
            self.draft()
            self.undos = []
            self.go("shape")
        elif name == "keep":
            self.go("shelf")
            self.page = max(0, (len(self.data["pots"]) - 1) // PAGE)
        elif name == "sell":
            pottery.set_where(self.data, self.shown, "crate")
            app.save()
            self.page = 0
            self.go("auction")
        elif name == "look":
            self.shown = arg
            self.go("look", "move")
        elif name == "move":
            pot = self.find(self.shown)
            if pot:
                pottery.set_where(self.data, pot["id"], "shelf" if pot["where"] == "crate" else "crate")
                app.save()
            self.want = "move"
        elif name == "take":
            pottery.set_where(self.data, arg, "shelf")
            app.save()
        elif name == "page":
            self.page += arg
        elif name == "day":
            self.data["day"] = (self.data["day"] + arg) % len(pottery.DAYS)
            self.want = ("day", arg)
            app.save()
        elif name == "start":
            self.auction()
        elif name == "sold":
            self.turn += 1
            self.want = "sold" if self.turn < len(self.sold) else "back"

    def auction(self):
        sold = pottery.run_auction(self.data, self.today())
        if not sold:
            return
        coins = sum(price for _, price in sold)
        self.app.cafe.data["wallet"] += coins           # paid at once: nothing to lose by leaving
        self.app.cafe.count("pots_sold", len(sold))
        self.app.cafe.count("pot_coins", coins)
        self.app.save()
        self.sold, self.turn = sold, 0
        self.go("reveal", "sold")

    def step(self):
        if self.view == "firing" and time.monotonic() - self.since >= FIRING:
            self.go("done", "keep")

    # ---- drawing --------------------------------------------------------------
    def sheet(self, s, title):
        self.s, self.buttons = s, []
        if art.HD:
            s.fill((0, 0, 0, 0))
            art.behind = hd.dim(self.app.cafe.data["styles"])
        else:
            self.app.home.draw(s)
        rect(s, 44, 8, 552, 384, CREAM, INK)
        text(s, 62, 20, title, INK, 4 if len(title) < 15 else 3)
        rect(s, 62, 44, 516, 2, GOLD)

    def big(self, x, y, w, label, color, name, arg=None, h=34):
        self.button(x, y, w, label, color, name, arg, h=h)

    def arrows(self, pages, y):
        if pages > 1:
            self.big(236, y, 48, "<", WOOD, "page", -1, h=30)
            center(self.s, 320, y + 10, f"{self.page + 1}/{pages}")
            self.big(356, y, 48, ">", WOOD, "page", 1, h=30)

    def draw(self, s):
        self.step()
        getattr(self, "draw_" + self.view)(s)
        if self.note:
            w = art.width(self.note) + 16
            rect(s, 320 - w // 2, 300, w, 20, WHITE, ROSE)
            center(s, 320, 305, self.note, INK)
        if self.want is not None:                       # start on the sensible button
            for i, (_, name, arg) in enumerate(self.buttons):
                if self.want in (name, (name, arg)):
                    self.focus = i
                    break
            self.want = None
        if self.view not in ("shape", "paint", "firing"):    # there the arrows move the clay
            self.outline()

    def steps(self, s, now):
        x = 326
        for n, word in enumerate(("1 SHAPE", "2 PAINT", "3 FIRE")):
            wide = art.width(word) + 14
            rect(s, x, 20, wide, 18, TEAL if n == now else CREAM, INK)
            center(s, x + wide // 2, 25, word, WHITE if n == now else WOOD)
            x += wide + 6

    def wheel_and_pot(self, s, turning):
        rect(s, CX - 62, BASE + 10, 124, 22, WOOD_D, INK)
        pygame.draw.ellipse(s, (120, 110, 112), (CX - 112, BASE - 10, 224, 30))
        pygame.draw.ellipse(s, (158, 148, 146), (CX - 112, BASE - 14, 224, 30))
        pygame.draw.ellipse(s, INK, (CX - 112, BASE - 14, 224, 30), 1)
        if turning:                                     # a slow mark goes round with the wheel
            a = time.monotonic() * 2.0
            x, y = CX + int(104 * math.cos(a)), BASE + 1 + int(12 * math.sin(a))
            s.fill(CREAM, (x - 3, y - 1, 7, 3))
        draw_pot(s, self.draft(), CX, BASE, TALL)

    def width_at(self, ring):
        return int(self.draft()["shape"][ring] * TALL * .5)

    def hint(self, s, words):
        center(s, 320, 376, words, WOOD)

    def draw_shape(self, s):
        key = self.app.button_name
        self.sheet(s, "POTTERY")
        self.steps(s, 0)
        center(s, 320, 54, "HOLD THE MOUSE BUTTON ON THE CLAY AND MOVE,")
        center(s, 320, 70, "OR USE THE BIG BUTTONS. YOU CANNOT SPOIL IT.")
        self.wheel_and_pot(s, True)
        y = BASE - int((self.ring + .5) * TALL / pottery.RINGS)
        w = self.width_at(self.ring)
        for side in (-1, 1):                            # two hands on the clay
            x = CX + side * (w + 2)
            left = x if side > 0 else x - 20
            rect(s, left, y - 7, 20, 14, SKIN, INK)
            rect(s, left + (2 if side > 0 else 8), y - 11, 10, 5, SKIN, INK)
            s.fill(TEAL, (left + (15 if side > 0 else 0), y - 6, 5, 12))
        self.big(412, 92, 166, "HANDS UP", WOOD, "hands", 1)
        self.big(412, 134, 166, "WIDER  < >", TEAL, "wider", 1)
        self.big(412, 176, 166, "NARROWER > <", TEAL, "wider", -1)
        self.big(412, 218, 166, "HANDS DOWN", WOOD, "hands", -1)
        self.big(412, 270, 166, "UNDO", BTN, "undo")
        self.big(62, 342, 90, "LEAVE", BTN, "back", h=30)
        self.big(164, 342, 128, "MY SHELF", WOOD, "shelf", h=30)
        self.big(304, 342, 128, "AUCTION", WOOD, "auction", h=30)
        self.big(444, 342, 134, "NEXT >", GREEN, "next", h=30)
        self.hint(s, f"ARROWS: SHAPE  {key('a')}: NEXT  {key('x')}: UNDO  {key('y')}: SHELF")

    def draw_paint(self, s):
        key = self.app.button_name
        self.sheet(s, "POTTERY")
        self.steps(s, 1)
        center(s, 320, 54, "PICK A COLOUR. THEN TAP A STRIPE ON THE POT.")
        self.wheel_and_pot(s, False)
        band = TALL / pottery.BANDS
        y = int(BASE - (self.stripe + .5) * band)
        ring = int((self.stripe + .5) * pottery.RINGS / pottery.BANDS)
        for side in (-1, 1):                            # arrows point at the stripe
            x = CX + side * (self.width_at(ring) + 8)
            points = [(x, y), (x + side * 16, y - 9), (x + side * 16, y + 9)]
            pygame.draw.polygon(s, ROSE, points)
            pygame.draw.polygon(s, INK, points, 1)
        name = pottery.COLOURS[self.colour][0]
        center(s, 494, 76, name)
        for i, (_, rgb) in enumerate(pottery.COLOURS):
            x, y = 412 + (i % 3) * 57, 94 + (i // 3) * 40
            rect(s, x, y, 52, 34, INK)
            s.fill(rgb, (x + 2, y + 2, 48, 30))
            if i == self.colour:
                pygame.draw.rect(s, TEAL, (x - 3, y - 3, 58, 40), 3)
            self.spot((x, y, 52, 34), "colour", i)
        self.big(412, 258, 166, "PAINT IT ALL", WOOD, "all", h=30)
        self.big(412, 294, 166, "UNDO", BTN, "undo", h=30)
        self.big(62, 342, 128, "< BACK", BTN, "back", h=30)
        self.big(444, 342, 134, "NEXT >", GREEN, "next", h=30)
        self.hint(s, f"ARROWS: STRIPE AND COLOUR   {key('a')}: NEXT   {key('x')}: UNDO")

    def kiln(self, s, glow):
        rect(s, 372, 120, 178, 170, (166, 94, 68), INK)
        rect(s, 392, 92, 30, 28, (146, 80, 58), INK)
        for row in range(132, 288, 16):
            s.fill((140, 76, 56), (374, row, 174, 1))
        rect(s, 390, 152, 142, 124, INK)
        s.fill(glow, (394, 156, 134, 116))

    def draw_fire(self, s):
        self.sheet(s, "POTTERY")
        self.steps(s, 2)
        center(s, 320, 58, "HAPPY WITH IT? PUT IT IN THE OVEN TO FINISH.")
        draw_pot(s, self.draft(), 196, 290, 180)
        self.kiln(s, (70, 44, 48))
        self.big(62, 334, 150, "< BACK", BTN, "back", h=44)
        self.big(330, 334, 248, "FIRE IT", ROSE, "fire", h=44)

    def draw_firing(self, s):
        self.sheet(s, "POTTERY")
        self.steps(s, 2)
        center(s, 320, 58, "THE OVEN IS WARM. YOUR POT IS BAKING...")
        done = min(1.0, (time.monotonic() - self.since) / FIRING)
        t = time.monotonic()
        self.kiln(s, (214, 110, 60))
        pot = self.find(self.shown)
        if pot:
            draw_pot(s, pot, 461, 268, 92)
        for n in range(6):                              # small gentle flames
            x = 406 + n * 22
            h = 12 + int(5 * math.sin(t * 5 + n * 1.7))
            pygame.draw.polygon(s, GOLD, [(x - 8, 272), (x, 272 - h), (x + 8, 272)])
        rect(s, 100, 196, 220, 20, WHITE, INK)
        s.fill(GOLD, (102, 198, int(216 * done), 16))
        center(s, 210, 172, "PLEASE WAIT")

    def draw_done(self, s):
        self.sheet(s, "ALL FINISHED!")
        center(s, 320, 58, "WHAT A LOVELY POT. WHERE SHALL IT GO?")
        pot = self.find(self.shown)
        if pot:
            pygame.draw.ellipse(s, (222, 196, 150), (230, 250, 180, 26))
            draw_pot(s, pot, 320, 264, 166)
        self.big(62, 290, 250, "KEEP IT", GREEN, "keep", h=40)
        self.big(328, 290, 250, "SELL AT AUCTION", WOOD, "sell", h=40)
        self.big(186, 344, 268, "MAKE ANOTHER POT", TEAL, "new", h=34)

    def draw_shelf(self, s):
        pots = self.data["pots"]
        self.sheet(s, "MY SHELF")
        pages = max(1, (len(pots) + PAGE - 1) // PAGE)
        self.page %= pages
        if not pots:
            center(s, 320, 150, "YOUR SHELF IS EMPTY.")
            center(s, 320, 176, "MAKE A POT AND IT WILL SIT HERE.")
        else:
            center(s, 320, 54, "PICK A POT TO LOOK AT IT.")
        for n, pot in enumerate(pots[self.page * PAGE:][:PAGE]):
            x, y = 62 + (n % 4) * 131, 72 + (n // 4) * 116
            crated = pot["where"] == "crate"
            rect(s, x, y, 123, 108, WHITE, INK)
            rect(s, x + 4, y + 84, 115, 5, WOOD_L, INK)
            draw_pot(s, pot, x + 61, y + 84, 70)
            center(s, x + 61, y + 94, "TO SELL" if crated else "KEEPING", ROSE if crated else TEAL)
            self.spot((x, y, 123, 108), "look", pot["id"])
        self.arrows(pages, 308)
        self.big(62, 346, 166, "< THE WHEEL", BTN, "back")
        self.big(412, 346, 166, "AUCTION >", WOOD, "auction")

    def draw_look(self, s):
        pot = self.find(self.shown)
        if not pot:
            self.go("shelf")
            return self.draw_shelf(s)
        crated = pot["where"] == "crate"
        self.sheet(s, "YOUR POT")
        center(s, 320, 58, "IT IS IN THE CRATE, TO BE SOLD." if crated else "IT IS ON YOUR SHELF. YOU ARE KEEPING IT.")
        rect(s, 190, 278, 260, 10, WOOD_L, INK)
        draw_pot(s, pot, 320, 278, 184)
        self.big(62, 334, 150, "< BACK", BTN, "back", h=44)
        self.big(250, 334, 328, "KEEP IT INSTEAD" if crated else "PUT IT UP FOR AUCTION",
                 GREEN if crated else WOOD, "move", h=44)

    def draw_auction(self, s):
        data, today = self.data, self.today()
        crate = [p for p in data["pots"] if p["where"] == "crate"]
        self.sheet(s, "AUCTION")
        center(s, 248, 60, "AUCTION DAY IS EVERY")
        self.big(350, 50, 40, "<", WOOD, "day", -1, h=28)
        center(s, 462, 60, pottery.DAYS[data["day"]])
        self.big(534, 50, 40, ">", WOOD, "day", 1, h=28)
        ready = pottery.auction_ready(data, today)
        year, week, _ = today.isocalendar()
        held = data["last_auction"] == f"{year:04d}-W{week:02d}"
        if ready:
            words = "IT IS AUCTION DAY! PRESS THE GREEN BUTTON!"
        elif held:
            words = "THIS WEEK'S AUCTION IS DONE. SEE YOU NEXT WEEK."
        elif not crate:
            words = "THE CRATE IS EMPTY. ADD A POT FROM MY SHELF."
        else:
            words = f"YOUR POTS WILL WAIT FOR {pottery.DAYS[data['day']]}. NO HURRY."
        center(s, 320, 90, words)
        rect(s, 62, 108, 516, 150, WOOD, INK)
        for y in (132, 232):
            s.fill(WOOD_D, (64, y, 512, 3))
        pages = max(1, (len(crate) + CRATE - 1) // CRATE)
        self.page %= pages
        for n, pot in enumerate(crate[self.page * CRATE:][:CRATE]):
            x = 70 + n * 127
            rect(s, x, 116, 119, 134, WHITE, INK)
            draw_pot(s, pot, x + 59, 212, 80)
            rect(s, x + 6, 222, 107, 22, BTN, INK)
            center(s, x + 59, 228, "TAKE BACK", WHITE)
            self.spot((x, 116, 119, 134), "take", pot["id"])
        if not crate:
            center(s, 320, 176, "NOTHING IN THE CRATE", CREAM)
        self.arrows(pages, 268)
        if ready:
            self.big(196, 302, 248, "START AUCTION", GREEN, "start", h=36)
        self.big(62, 346, 166, "< THE WHEEL", BTN, "back")
        self.big(412, 346, 166, "MY SHELF", WOOD, "shelf")

    def draw_reveal(self, s):
        self.sheet(s, "AUCTION")
        total = sum(price for _, price in self.sold)
        if self.turn >= len(self.sold):
            center(s, 320, 120, "ALL SOLD. WELL DONE!", INK, 4)
            center(s, 320, 176, f"YOU EARNED {total} COINS.", INK, 4)
            center(s, 320, 228, "THEY ARE IN YOUR WALLET NOW.")
            center(s, 320, 252, f"YOU HAVE {self.app.cafe.data['wallet']} COINS.", WOOD)
            self.big(196, 310, 248, "FINISHED", GREEN, "back", h=44)
            return
        pot, price = self.sold[self.turn]
        center(s, 320, 58, f"POT {self.turn + 1} OF {len(self.sold)}")
        pygame.draw.ellipse(s, (222, 196, 150), (220, 232, 200, 28))
        draw_pot(s, pot, 320, 246, 160)
        center(s, 320, 272, f"SOLD FOR {price} COINS!", INK, 4)
        self.big(196, 320, 248, "NEXT POT" if self.turn + 1 < len(self.sold) else "SEE THE TOTAL", GREEN,
                 "sold", h=44)
