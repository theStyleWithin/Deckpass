"""The porch, out of the front door: an outdoor lounge over a painted valley.

Sit down and the cat girl brings your order out. There is nowhere further to walk; the view is
for looking at. The steps at one end are the way home to the main screen.
"""
import math

import pygame

import art
import clock
import door
import floor
import hd
import hop
import looks
import roam
import state
import vista
from art import CREAM, GOLD, INK, ROSE, TEAL, WHITE, WOOD

W, H = roam.W, roam.H
RAIL = 190                                  # the porch's far edge
TABLES = ((200.0, 262.0), (440.0, 262.0))
CHAIR = 41
CAFE_DOOR = (88.0, 300.0)
STEPS = (552.0, 300.0)
START = (200.0, 345.0)
REACH, FAR_REACH = 66, 130
STEEP = {"third": 165.0, "first": 235.0, "free": 222.0}       # a level look, out over the valley
SEATED = {"third": 150.0, "first": 225.0, "free": 225.0}
_made = {}


def _art(key, wide, high, draw):
    if key not in _made:
        s = pygame.Surface((wide, high), pygame.SRCALPHA)
        draw(s)
        _made[key] = s
    return _made[key]


def rail():
    def draw(s):
        for x in (6, 18, 30, 42):
            s.fill(INK, (x - 1, 6, 6, 24)); s.fill((214, 170, 112), (x, 7, 4, 22))
        s.fill(INK, (0, 1, 58, 8)); s.fill((232, 190, 128), (0, 2, 58, 4)); s.fill((160, 108, 66), (0, 6, 58, 2))
        s.fill(INK, (48, 0, 10, 34)); s.fill((188, 138, 86), (49, 1, 8, 32))
    return _art("rail", 58, 34, draw)


def signpost():
    def draw(s):
        s.fill(INK, (18, 14, 8, 36)); s.fill((140, 96, 62), (19, 15, 6, 34))
        s.fill(INK, (0, 0, 45, 18)); s.fill((232, 190, 128), (1, 1, 43, 16))
        art.center(s, 23, 2, "WAY", INK); art.center(s, 23, 10, "HOME", INK)
    return _art("sign", 45, 50, draw)


def lantern():
    def draw(s):
        s.fill(INK, (6, 16, 4, 44)); s.fill((90, 70, 60), (7, 16, 2, 44))
        s.fill(INK, (1, 2, 14, 16)); s.fill((255, 214, 120), (3, 4, 10, 12)); s.fill(INK, (7, 4, 2, 12))
        s.fill((120, 70, 60), (0, 0, 16, 4))
    return _art("lantern", 16, 60, draw)


class PorchRoom(roam.Room):
    """A deck of warm boards. Everything past its edge is left clear, for the view."""

    def __init__(self):
        self.windows, self.turned, self.walls = [], {}, {}
        s = pygame.Surface((640, roam.FLOOR_DEEP), pygame.SRCALPHA)
        for n, x in enumerate(range(roam.X0, roam.X1, 29)):
            tone = ((190, 134, 84), (176, 122, 76), (198, 144, 92))[n % 3]
            s.fill(tone, (x, RAIL, min(29, roam.X1 - x), roam.FLOOR_DEEP - RAIL))
            s.fill((120, 80, 52), (x, RAIL, 2, roam.FLOOR_DEEP - RAIL))
            for z in range(RAIL + 30 + n % 4 * 23, roam.FLOOR_DEEP, 96):
                s.fill((120, 80, 52), (x, z, 29, 2))
        s.fill((100, 64, 44), (roam.X0, RAIL, roam.X1 - roam.X0, 7))
        pygame.draw.ellipse(s, (176, 72, 78), (232, 300, 176, 92))             # a rug to lounge on
        pygame.draw.ellipse(s, (236, 190, 120), (246, 308, 148, 76), 4)
        self.floor = s


class PorchScreen(roam.RoamScreen):
    way = "HOME: THE SIGNPOST"

    def __init__(self, app, back):
        super().__init__(app, back, customer=back.customer)
        self.mode = back.mode
        self.x, self.z = START
        self.horizon = STEEP[self.mode]
        self.room = PorchRoom()
        self.picture = pygame.Surface((W, H), pygame.SRCALPHA)     # see-through wherever the view is
        self.coming = None              # [item, frames] while she is bringing it out
        self.serving = 0                # frames she stays after setting it down

    def floor(self):
        return None                     # table service out here is her own walk

    def may_smash(self):
        return False

    def near_door(self):
        return False

    def tables(self):
        return list(TABLES)

    def ledges(self):
        return [(hop.TABLE_TOP, lambda x, z, at=at: math.hypot((x - at[0]) / 44, (z - at[1]) / 22) < 1) for at in TABLES]

    def around(self, x, z):
        for tx, tz in TABLES:
            nx, nz = (x - tx) / 44, (z - tz) / 22
            far = math.hypot(nx, nz)
            if far < 1:
                nx, nz = (nx / far, nz / far) if far else (0, 1)
                x, z = tx + nx * 44, tz + nz * 22
        return x, max(RAIL + 16, z)

    # ---- sitting out ------------------------------------------------------
    def chairs_here(self):
        return [(x + side * CHAIR, z - 4, side) for x, z in TABLES for side in (-1, 1)]

    def near_chair(self):
        if self.seat or self.hopper.up:
            return None
        best = min(self.chairs_here(), key=lambda c: math.dist(c[:2], (self.x, self.z)))
        reach = roam.SIT_REACH * (1.5 if self.mode == "free" else 1)
        return best if math.dist(best[:2], (self.x, self.z)) <= reach else None

    def sit(self):
        chair = self.near_chair()
        if not chair:
            return
        self.hopper.reset()
        self.card, self.left, self.chew = True, roam.eat.MOUTHFULS, 0
        self.seat, self.picking, self.focus = chair, False, 2
        self.x, self.z = chair[0], chair[1] + 3
        self.yaw, self.horizon = self.face(), SEATED[self.mode]

    def stand(self):
        x, z, side = self.seat
        self.seat, self.mmm, self.coming = None, 0, None
        self.app.floor.served.pop(floor.YOU, None)
        self.horizon = STEEP[self.mode]
        self.x, self.z = self.around(x + side * 16, z + 34)

    def ordered(self):
        return self.coming[0] if self.coming else None

    def holding_card(self):
        return bool(self.customer and self.card and self.seat and not self.mmm and not self.coming
                    and floor.YOU not in self.app.floor.served)

    def waitress_at(self):
        """Where she is on her way from the door with your order, or back again."""
        to = (self.seat[0] - self.seat[2] * 8, self.seat[1] + 34) if self.seat else START
        k = 1 - self.coming[1] / 120 if self.coming else min(1.0, self.serving / 60)
        k = min(1.0, max(0.0, k))
        return CAFE_DOOR[0] + (to[0] - CAFE_DOOR[0]) * k, CAFE_DOOR[1] + 10 + (to[1] - CAFE_DOOR[1] - 10) * k

    def step(self):
        super().step()
        self.z = max(self.z, RAIL + 14)         # the railing: nothing beyond it to walk on
        if self.seat:
            self.z = self.seat[1] + 3
        if self.coming:
            self.coming[1] -= 1
            if self.coming[1] <= 0:
                self.app.floor.served[floor.YOU] = self.coming[0]
                self.coming, self.serving = None, 90
                self.paid = not self.customer
                if not self.paid:
                    self.settle()
        elif self.serving:
            self.serving -= 1

    # ---- what can be done -------------------------------------------------
    def near(self, at):
        return math.hypot(at[0] - self.x, at[1] - self.z) <= (REACH if self.mode == "third" else FAR_REACH)

    def offers(self):
        if self.seat:
            return []
        out = []
        if self.near_chair():
            out.append(("SIT DOWN", TEAL, "sit"))
        if self.near(CAFE_DOOR):
            out.append(("TO THE CAFE", WOOD, "cafe"))
        if self.near(STEPS):
            out.append(("MAIN SCREEN", ROSE, "home"))
        return out

    def seat_buttons(self):
        if self.asking or not self.seat:
            return super().seat_buttons()
        out = [("STAND UP", roam.BTN, "stand", None, 8, 38, 108)]
        served = self.app.floor.served.get(floor.YOU)
        if served:
            label = "ENJOY IT"
            if self.customer:
                label = "TAKE A SIP" if roam.eat.drink(served) else "TAKE A BITE"
            out.append((label, GOLD, "enjoy", None, 245, H - 52, 150))
        elif not self.coming and not self.mmm:
            if self.customer:
                if not self.card:
                    out.append(("MENU", GOLD, "card", None, 245, H - 52, 150))
            else:
                for n, item in enumerate(roam.MENU):
                    out.append((item, WOOD, "order", item, 12 + n % 5 * 124, H - 78 + n // 5 * 27, 120))
        return out

    def act(self, name, arg=None):
        if name == "order" and self.seat and not self.coming:
            self.left, self.chew, self.focus = roam.eat.MOUTHFULS, 0, 2
            self.coming = [arg, 120]
        elif name == "cafe" and self.near(CAFE_DOOR):
            self.brawl.clear()
            self.app.screen = self.back
        elif name == "home" and self.near(STEPS):
            self.asking, self.picking, self.drag, self.focus = True, False, None, 0
        elif name == "leave" and self.asking:
            self.asking = False
            self.app.screen = self.back
            self.back.act("back")               # a customer gets waved off on the way
        elif name in ("sit", "stand", "enjoy", "card", "view", "stay"):
            super().act(name, arg)
            if name == "view":
                self.horizon = (SEATED if self.seat else STEEP)[self.mode]

    # ---- drawing ----------------------------------------------------------
    def things(self):
        out, says = [], []
        self.folk, self.mine = {}, None

        def part(image, tall, dx=0, up=0):
            return dx, up, image, tall

        def sprite(made, per, dx=0, up=0):
            image = hd.made(*made)
            return part(image, image.get_height() / per * roam.UNIT, dx, up)

        styles = self.app.cafe.data["styles"]
        for x in range(roam.X0 + 29, roam.X1 - 10, 58):
            out.append((float(x), float(RAIL), [part(rail(), 40)]))
        for x in (roam.X0 + 8, roam.X1 - 8):       # nothing in the middle of the view
            out.append((float(x), RAIL + 6.0, [part(lantern(), 82)]))
        for x, z in ((60, RAIL + 30), (580, RAIL + 30)):
            out.append((float(x), float(z), [sprite(hd.decor("palm", 0, styles["lights"]), 18)]))
        cup = self.app.floor.served.get(floor.YOU)
        for n, (x, z) in enumerate(TABLES):
            parts = [sprite(hd.table("oak", 0), 31), sprite(hd.candle(), 30, 0, 33)]
            if cup and self.seat and abs(self.seat[0] - x) < 60:
                parts.append(sprite(hd.served(cup), 28, self.seat[2] * 14, 33))
            for side in (-1, 1):
                out.append((x + side * CHAIR, z - 4, [sprite(hd.chair(art.CHAIRS[styles["chairs"]]), 21)]))
            out.append((x, z, parts))
        out.append((CAFE_DOOR[0], CAFE_DOOR[1], [part(door.picture(clock.phase(), "CAFE"), 100)]))
        out.append((STEPS[0], STEPS[1], [part(signpost(), 56)]))

        if self.coming or self.serving:
            x, z = self.waitress_at()
            walking = bool(self.coming)
            body = hd.made(*hd.figure(hd.WAITRESS, apron=hd.WAITRESS_APRON, cat=hd.CAT, arm=1,
                                      step=1 + self.app.tick // 4 % 2 if walking else 0, mood="sweet"))
            tall = body.get_height() / 27 * roam.UNIT
            out.append((x, z, [part(body, tall)]))
            if walking:
                image = hd.made(*hd.served(self.coming[0]))
                out.append((x + 15, z + 1, [part(image, image.get_height() / 26 * roam.UNIT, 0, 26)]))
            else:
                says.append((x, z, tall + 6, None, "HERE YOU GO. ENJOY THE VIEW!"))
        if self.seat:
            x, z, side = self.seat
            if self.mode == "third":
                body = sprite(hd.figure(self.me(), sit=True, back=False), 27, 0, 8)
                out.append((x, z + 3, [body]))
        elif self.mode == "third":
            body = hd.made(*hd.figure(self.me(), back=not self.toward,
                                      step=1 + self.walked // 5 % 2 if self.moving else 0))
            self.mine = (self.x, self.z, [part(body, body.get_height() / 27 * roam.UNIT, 0, self.hopper.up)])
            out.append(self.mine)
        return out, says

    def backdrop(self, scene):
        """The valley goes straight onto the HD picture, sharper than the porch in front of it."""
        vista.draw(scene, self.view[3], self.horizon * scene.get_height() / H, self.app.tick)

    def render(self):
        hd.BIG_HEADS = self.app.cafe.cheat("bigheads")
        self.view = self.camera()
        s, tick = self.picture, self.app.tick
        s.fill((0, 0, 0, 0))
        self.ground(s)
        things, says = self.things()
        fx, fz = math.sin(self.view[3]), -math.cos(self.view[3])
        things.sort(key=lambda t: -((t[0] - self.view[0]) * fx + (t[1] - self.view[1]) * fz))
        if self.mine and self.hopper.up >= hop.TABLE_TOP - hop.STEP:
            self.raise_up(things, self.mine)
        for thing in things:
            self.put(s, *thing)
        dark = {"night": 1.0, "sunset": .55, "sunrise": .4}.get(clock.phase(), .12)
        for x, z in TABLES:
            self.glow(s, x, z, 40, 34, tuple(int(c * (.3 + .7 * dark)) for c in (130, 76, 30)))
        for x in (roam.X0 + 8, roam.X1 - 8):
            self.glow(s, x, RAIL + 6, 72, 34, tuple(int(c * dark) for c in (150, 108, 52)))
        # the eaves overhead, strung with little lights
        s.fill((74, 46, 40), (0, 0, W, 9)); s.fill((150, 104, 66), (0, 9, W, 4)); s.fill(INK, (0, 13, W, 2))
        points = [(x, 17 + 9 * math.sin((x % 160) / 160 * math.pi)) for x in range(0, W + 1, 20)]
        pygame.draw.lines(s, (60, 44, 44), False, points)
        for n, (x, y) in enumerate(points[1::2]):
            colour = ((255, 214, 120), (255, 160, 170), (170, 230, 220))[n % 3]
            pygame.draw.circle(s, colour, (int(x), int(y) + 3), 3 if (tick // 30 + n) % 5 else 2)
        self.fist(s)
        return says
