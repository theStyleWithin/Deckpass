"""LOOK 3D in CUSTOM: fly about the room you are arranging, then go straight back to arranging it.

Nothing can be punched or sat on from here, so no chair or door can get in the way. Indoors, BUILD
moves the furniture about on a floor grid; what is allowed is whatever CUSTOM allows.
"""
import math

import pygame

import porch
import roam
import state
from art import BTN, GOLD, INK, TEAL, center, rect, text, width
from roam import W
from state import GRID, ITEMS

BEHIND, ABOVE, SIGHT = 190, 175, 240    # the building camera: how far back, how high, where the piece sits on screen

# name, how far across and back in the room (0 to 1), which way it faces, how high, where the horizon sits
ANGLES = (("FRONT", .5, 1.0, 0.0, 170.0, 100.0), ("LEFT CORNER", .04, .96, .62, 170.0, 95.0),
          ("RIGHT CORNER", .96, .96, -.62, 170.0, 95.0), ("FROM ABOVE", .5, .72, 0.0, 172.0, 20.0),
          ("EYE LEVEL", .5, .82, 0.0, 80.0, 170.0))
# the patio is a U round the cafe, so it has its own: none of them puts the cafe's wall in your face
PATIO = (("THE VIEW", .5, .55, 0.0, 165.0, 100.0), ("LEFT END", .02, .28, math.pi / 2, 150.0, 90.0),
         ("RIGHT END", .98, .28, -math.pi / 2, 150.0, 90.0), ("THE RAIL", .5, .03, math.pi, 170.0, 90.0),
         ("FROM ABOVE", .5, .55, 0.0, 172.0, 20.0), ("EYE LEVEL", .5, .50, 0.0, 80.0, 170.0))


class Looking:
    angles = ANGLES

    def look_from(self, came_from):
        self.came_from = came_from
        self.way = f"BACK: {self.app.button_name('b')}"
        self.mode, self.angle = "free", 0
        self.stand_at()

    def stand_at(self):
        _, across, back, yaw, height, horizon = self.angles[self.angle]
        left, right, far, near = self.walk
        self.x, self.z = left + (right - left) * across, far + (near - far) * back
        self.yaw, self.height, self.horizon = yaw % math.tau, height, horizon

    def act(self, name, arg=None):
        if name == "back":
            self.app.screen = self.came_from
        elif name == "angle":
            self.angle = (self.angle + 1) % len(self.angles)
            self.stand_at()

    def press(self, button):
        if button in ("b", "start", "a"):
            self.act("back")
        elif button in ("x", "y"):
            self.act("angle")
        elif button == "rs" and not any(self.controls()[2:4]):
            self.level()

    def release(self):
        self.drag = self.pressed = None

    def offers(self):
        return ()

    def seat_buttons(self):
        return []

    def may_custom(self):
        return False

    def may_punch(self):
        return False

    def near_door(self):
        return False

    def near_kitchen(self):
        return False

    def near_calendar(self):
        return False

    def draw(self, s):
        super().draw(s)
        self.buttons, self.focus = [], 0
        self.button(8, 8, 172, "BACK TO CUSTOM", TEAL, "back")
        self.button(W - 180, 8, 172, f"{self.app.button_name('y')}: {self.angles[self.angle][0]}", BTN, "angle")


class CafeLook(Looking, roam.RoamScreen):
    """LOOK 3D indoors, with BUILD. came_from is the CUSTOM screen, which does the holding."""
    building = False

    place_name = None           # a look round from BUILD, not you walking about

    def __init__(self, app, came_from):
        super().__init__(app, came_from)
        self.look_from(came_from)
        self.hands = (320.0, 200.0)      # where the empty hands are, on the floor
        self.dragging = False

    # ---- what is where -------------------------------------------------------
    @property
    def held(self):
        return self.came_from.held

    def pieces(self):
        return self.app.cafe.pieces

    def at_spot(self, x, z):
        """The piece standing at a point of the floor, rugs only if nothing else is."""
        found = []
        for i, p in enumerate(self.pieces()):
            half = ITEMS[p["kind"]][2]
            dx, dz = abs(x - p["x"]), abs(z - p["y"])
            if dx <= half + 2 and dz <= max(14, half * .7):
                found.append((p["kind"] in state.RUGS, math.hypot(dx, dz), i))
        return min(found)[2] if found else None

    def stored(self):
        return [k for k, n in self.app.cafe.data["stored"].items() if n and k in ITEMS]

    # ---- building ------------------------------------------------------------
    def set_building(self, on):
        if not on:
            self.came_from.drop()
            self.building = self.dragging = False
            self.lit = False
            self.stand_at()
            return
        self.building = self.lit = True
        self.yaw = round(self.yaw / (math.pi / 2)) % 4 * (math.pi / 2)     # square to the grid
        self.glide = [0.0] * 5
        self.follow()

    grip = (0, 0)

    def follow(self):
        """Third person: stand behind whatever is being moved, or behind the empty hands."""
        if self.held:
            p = self.pieces()[self.held[0]]
            self.hands = (float(p["x"]), float(p["y"]))
        self.height, self.horizon = ABOVE, SIGHT - roam.LENS * ABOVE / BEHIND
        if self.dragging is not False:          # the pointer is down: a moving camera would run away with the piece
            return
        x, z = self.hands
        z = self.depth(z)               # everything BUILD holds is on the plan; the room walked is deeper
        self.x, self.z = x - math.sin(self.yaw) * BEHIND, z + math.cos(self.yaw) * BEHIND

    def put_at(self, x, z):
        """Take the held piece, or the empty hands, to a point of the floor."""
        if self.held:
            i, partner, _ = self.held
            self.app.cafe.move(i, int(round(x)), int(round(z)), partner)
        else:
            self.hands = (min(574.0, max(66.0, x)), min(332.0, max(-36.0, z)))           # as far back as CUSTOM lets a piece go

    def cancel(self):
        """Put it back where it was, and go back there with it."""
        i, bought = self.held[0], self.came_from.bought
        self.came_from.drop(cancel=True)
        if not bought:
            p = self.pieces()[i]
            self.hands = (float(p["x"]), float(p["y"]))

    def grab_or_drop(self):
        if self.held:
            self.came_from.drop()
            return
        i = self.at_spot(*self.hands)
        if i is None:
            return self.app.say("NOTHING HERE TO PICK UP")
        self.came_from.grab(i)

    def bring_out(self):
        """The next kind of thing in storage, into your hands where you are."""
        if self.held:
            return self.app.say("PUT THIS ONE DOWN FIRST")
        kinds = self.stored()
        if not kinds:
            return self.app.say("STORAGE IS EMPTY - BUY IN CUSTOM")
        self.turns = (getattr(self, "turns", -1) + 1) % len(kinds)
        first = self.app.cafe.add(kinds[self.turns])
        if first is None:
            return self.app.say("THE ROOM IS FULL")
        self.came_from.grab(first, bought=True)
        self.put_at(*self.hands)

    def put_back(self):
        i = self.held[0] if self.held else self.at_spot(*self.hands)
        if i is None:
            return self.app.say("NOTHING HERE TO PUT AWAY")
        self.came_from.drop()
        self.came_from.apply("store", i)

    def act(self, name, arg=None):
        if name == "build":
            self.set_building(not self.building)
        elif name == "cancel":
            if self.held:
                self.cancel()
        elif name in ("grab", "turn", "out", "store"):
            if name == "grab":
                self.grab_or_drop()
            elif name == "out":
                self.bring_out()
            elif name == "store":
                self.put_back()
            elif self.held:
                self.came_from.spin(1)
        else:
            if name == "back":
                self.came_from.drop()
            super().act(name, arg)

    def press(self, button):
        if not self.building:
            if button == "x":
                return self.act("build")
            return super().press(button)
        if button == "a":
            self.grab_or_drop()
        elif button == "b":
            if self.held:
                self.cancel()
            else:
                self.set_building(False)
        elif button == "start":
            self.act("back")
        elif button in ("l", "r") and self.held:
            self.came_from.spin(1 if button == "r" else -1)
        elif button == "x":
            self.put_back()
        elif button == "y":
            self.bring_out()

    def move(self, dx, dy):
        """One square of the grid, the way the camera is facing."""
        if not self.building:
            return super().move(dx, dy)
        quarter = round(self.yaw / (math.pi / 2)) % 4
        fx, fz = ((0, -1), (1, 0), (0, 1), (-1, 0))[quarter]
        step = GRID if self.app.cafe.data["grid"] else 4
        ox, oz = (-dy * fx - dx * fz) * step, (-dy * fz + dx * fx) * step
        if self.held:
            p = self.pieces()[self.held[0]]
            self.put_at(p["x"] + ox, p["y"] + oz)
        else:
            self.put_at(self.hands[0] + ox, self.hands[1] + oz)

    def controls(self):
        forward, side, turn, tilt, rise = super().controls()
        if self.building:       # sticks and arrows step the grid; the right stick goes round the piece
            return 0, 0, turn, 0, 0
        return forward, side, turn, tilt, rise

    def step(self):
        super().step()
        if self.building:
            self.follow()

    # ---- the mouse -----------------------------------------------------------
    def floor_at(self, pos):
        """The point of the floor under the pointer, or None for the wall and the sky."""
        cx, cz, h, yaw = self.view
        down = pos[1] - self.horizon
        if down < 4:
            return None
        far = roam.LENS * h / down
        side = (pos[0] - W / 2) * far / roam.LENS
        fx, fz = math.sin(yaw), -math.cos(yaw)
        x, z = cx + fx * far - fz * side, cz + fz * far + fx * side
        return x, roam.unfar(z) if self.deep else z                  # as the plan has it

    def under(self, pos):
        """The piece drawn under the pointer, the nearest one first, by its picture rather than its feet."""
        best = None
        for n, p in enumerate(self.pieces()):
            if p["kind"] in state.RUGS:
                continue
            at = self.project(float(p["x"]), self.depth(float(p["y"])))
            if not at or at[2] < 40:
                continue
            half, height = state.ITEMS[p["kind"]][2:4]
            wide, high = max(24, half * 2 * roam.LENS / at[2]), max(24, height * roam.LENS / at[2])
            if pygame.Rect(at[0] - wide / 2, at[1] - high, wide, high + 8).collidepoint(pos) \
                    and (best is None or at[2] < best[0]):
                best = at[2], n
        return best and best[1]

    def tap(self, pos):
        if not self.building or self.at(pos) is not None:
            return super().tap(pos)
        if pos[1] >= 328:                       # the bar along the bottom is not the floor
            return
        point = self.floor_at(pos)
        if self.held:
            if point:
                self.put_at(*point)
                self.came_from.drop()
            return
        i = self.under(pos)
        if i is None and point:
            i = self.at_spot(*point)
        if i is None:
            if point:
                self.hands = point
            return
        p = self.pieces()[i]
        foot = self.project(float(p["x"]), self.depth(float(p["y"])))
        self.grip = (pos[0] - foot[0], pos[1] - foot[1]) if foot else (0, 0)     # where on it you took hold
        self.hands = (float(p["x"]), float(p["y"]))
        self.came_from.grab(i)
        self.dragging = None                    # taken hold of; becomes a drag once the pointer goes somewhere
        self.pressed = pos

    def hover(self, pos):
        if not self.building:
            return super().hover(pos)
        if self.held and (self.dragging or self.dragging is None and math.dist(pos, self.pressed) > 6):
            self.dragging = True
            point = self.floor_at((pos[0] - self.grip[0], pos[1] - self.grip[1]))
            if point:
                self.put_at(*point)

    def alt_tap(self, pos):
        if self.building and self.held:
            self.press("r")                     # a right click turns what you hold

    def release(self):
        if self.building and self.dragging:
            self.came_from.drop()
        self.dragging = False
        super().release()

    # ---- drawing -------------------------------------------------------------
    def line(self, s, colour, a, b, thick=1):
        a, b = self.project(a[0], self.depth(a[1])), self.project(b[0], self.depth(b[1]))
        if a and b and a[2] > 24 and b[2] > 24:
            pygame.draw.line(s, colour, a[:2], b[:2], thick)

    def ground(self, s):
        super().ground(s)
        if not self.building:
            return
        xs = [320 + GRID * n for n in range(-16, 17)]
        zs = [80 + GRID * n for n in range(-3, 16)]
        for x in xs:
            for a, b in zip(zs, zs[1:]):
                self.line(s, (150, 128, 96), (x, a), (x, b))
        for z in zs:
            for a, b in zip(xs, xs[1:]):
                self.line(s, (150, 128, 96), (a, z), (b, z))

    def draw(self, s):
        super().draw(s)
        if not self.building:
            self.button(W - 180, 36, 172, f"{self.app.button_name('x')}: BUILD", TEAL, "build")
            return
        self.follow()
        if self.held:
            p = self.pieces()[self.held[0]]
            x, z, half = p["x"], p["y"], ITEMS[p["kind"]][2]
            title, colour = ITEMS[p["kind"]][0], (110, 230, 200)
        else:
            i = self.at_spot(*self.hands)
            (x, z), half = self.hands, ITEMS[self.pieces()[i]["kind"]][2] if i is not None else GRID // 2
            title, colour = ITEMS[self.pieces()[i]["kind"]][0] if i is not None else "EMPTY FLOOR", GOLD
        deep = max(10, half * .6)
        corners = [(x - half, z - deep), (x + half, z - deep), (x + half, z + deep), (x - half, z + deep)]
        for a, b in zip(corners, corners[1:] + corners[:1]):
            self.line(s, colour, a, b, 2)
        key = self.app.button_name
        self.buttons = []
        self.button(8, 8, 172, "BACK TO CUSTOM", TEAL, "back")
        self.button(W - 180, 8, 172, f"{key('b')}: DONE BUILDING" if not self.held else f"{key('b')}: CANCEL",
                    BTN, "build" if not self.held else "cancel")
        words = [(f"{key('a')}: " + ("PLACE" if self.held else "PICK UP"), "grab"),
                 (f"{key('l')}/{key('r')}: TURN", "turn"), (f"{key('x')}: PUT AWAY", "store"),
                 (f"{key('y')}: FROM STORAGE", "out")]
        wide = [width(w) + 14 for w, _ in words]
        left = 320 - (sum(wide) + 6 * 3) // 2
        for (label, name), w in zip(words, wide):
            self.button(left, 352, w, label, BTN, name, h=22)
            left += w + 6
        title = f"{title}   {sum(self.app.cafe.data['stored'].values())} IN STORAGE"
        way = "STICK OR D-PAD" if self.app.pad_kind() != "keyboard" else "ARROWS OR CLICK"
        turn = "R STICK" if self.app.pad_kind() != "keyboard" else "A D"
        hint = f"MOVE: {way}   LOOK ROUND: {turn}"
        rect(s, 320 - 312, 400 - 22, 624, 18, INK, BTN)
        center(s, 320, 400 - 17, hint, (246, 230, 200))
        rect(s, 320 - width(title) // 2 - 8, 330, width(title) + 16, 17, INK, GOLD)
        center(s, 320, 334, title, colour)


class PatioLook(Looking, porch.PorchScreen):
    angles = PATIO
    place_name = None           # a look round from CUSTOM, not you walking about

    def __init__(self, app, came_from):
        super().__init__(app, came_from.back)
        self.look_from(came_from)
