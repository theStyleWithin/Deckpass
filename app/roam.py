"""Walk or fly around the cafe while it carries on: first person, third person or a free camera.

Still HD-2D: a real room in perspective (your own floor, walls and curtains), with the people and
furniture as flat pixel sprites standing in it. It draws with pygame alone.

Places are game points, as the cafe uses them: x across (0 to 640), z towards the door.
"""
import math
import random

import pygame

import art
import buttonmap
import avatar
import awards
import bakecase
import chef
import dimmer
import bonk
import clock
import daylight
import door
import eat
import floor
import hd
import hop
import looks
import menucard
import pat
import payroll
import pottery
import punch
import smash
import solid
import state
import wallshelf
import wind
from art import BTN, CREAM, GOLD, INK, ROSE, TEAL, WHITE, WOOD, center, rect
from ui import View

W, H = 640, 400                 # the picture, before it is doubled
LENS = 430.0
UNIT = 36.0                     # game points in one unit of the painted room
X0, X1, Z0, Z1 = 12, 628, 50, 420
TALL = 180                      # wall height
FLOOR_DEEP = 454                # where the front wall stands, with the door in it
COUNTER_Z, COUNTER_X, COUNTER_HIGH = 92, (240, 400), 40
COUNTER_BACK, COUNTER_FRONT = 76, 110        # its two long faces: a block you walk round
SIDE_WINDOWS = (110, 340)       # where the two go along a side or front wall, of its 640
CALENDAR_AT = 262               # and where the calendar hangs on the left one, between them
TURN = math.radians(1.5)        # the floor is turned in steps this big
MODES = (("third", "THIRD PERSON"), ("first", "FIRST PERSON"), ("free", "FREE CAMERA"))
MENU = floor.DRINKS + floor.PASTRIES
GOODBYE = 120                   # frames of being waved off
SIT_REACH = 60                  # how near a free chair before you can take it
SEATED_EYES = 46
SEATED_BEHIND, SEATED_UP = 235, 138
EYES = 58                       # how high you see from in first person
PACE, SWING = 4.6, 0.065        # walking and turning, a frame
DEAD = .25                      # how far a stick moves before it counts, so a worn one does not drift
SETTLE = 8                      # frames a button's new job is shown before a press counts for it
EASE = .3                       # how quickly the free camera gets up to speed and stops
FLY = (1.0, 1.0, .8, .8, .85)   # and its share of the usual walk, walk, turn, tilt and lift
LEVEL = 150.0                   # where the free camera looks when it is set level again
DOORMAN_AT, DOOR_GATE = (376, 362), 396
APRON = 340                     # how far the floor runs on under a camera behind the front wall
DEEP = 1.35                     # walked about in, the cafe is this much deeper than the plan you arrange


def far(y):
    """Where depth y of the cafe's plan is on the walked floor. Behind the counter nothing moves."""
    return y if y <= COUNTER_Z else COUNTER_Z + (y - COUNTER_Z) * DEEP


def unfar(z):
    """The other way: where on the plan a place on the walked floor is."""
    return z if z <= COUNTER_Z else COUNTER_Z + (z - COUNTER_Z) / DEEP
STAFF_AT = ((250, 68), (390, 68), (320, 62))     # behind the counter's back face
BEHIND, UP = 170, 108           # where the camera follows you from in third person
BACK_OUT = 130                  # how far past a side or back wall it goes rather than lose you off the screen
SHOULDER = 46                   # and how far to your right, so you do not hide what is ahead


def clamp(v, low, high):
    return max(low, min(high, v))


def stick(x, y):
    """A stick past its dead zone, starting gently from nothing instead of jumping."""
    far = math.hypot(x, y)
    if far <= DEAD:
        return 0.0, 0.0
    k = min(1.0, (far - DEAD) / (1 - DEAD)) / far
    return x * k, y * k


def look(x, y):
    """The looking stick: turning does not tilt by mistake, and small pushes are fine aim."""
    if abs(y) < abs(x) * .5:
        y = 0
    elif abs(x) < abs(y) * .5:
        x = 0
    return tuple(math.copysign(abs(v) ** 1.5, v) for v in stick(x, y))


class Room:
    """The parts of the picture that only change when the cafe's look does."""

    def __init__(self, styles, pieces, end=FLOOR_DEEP):
        self.end = end                          # where the front wall stands
        self.middle = (320.0, end / 2)          # the place the floor's picture is centred on
        self.phase, self.season = clock.phase(), clock.season()
        image, offset = daylight.wall(hd, styles["walls"], self.phase, self.season)
        wall = image.copy()
        self.cloth, self.gust, self.still, self.blown = None, None, None, {}
        if styles.get("curtains", "none") != "none":
            cloth, at = hd.layer(f"curtain_{styles['curtains']}")
            wall.blit(cloth, at)
            self.cloth, self.bare = (cloth, at), image
        high = wall.get_height()
        while high > 100 and sum(pygame.transform.average_color(wall, (0, high - 4, wall.get_width(), 4))[:3]) < 75:
            high -= 4                   # leave off the dark foot the counter normally hides
        self.windows = []                       # (left, right, top, bottom) on the back wall, in the room
        for x in daylight.WINDOWS:
            a, b = daylight._pane(hd, x, *daylight.PANES[0]), daylight._pane(hd, x, *daylight.PANES[-1])
            span = [X0 + (px - offset[0]) / wall.get_width() * (X1 - X0) for px in (a.x, b.right)]
            rise = [TALL * (1 - (py - offset[1]) / high) for py in (a.y, b.bottom)]
            self.windows.append((*span, *rise))
        self.cut = high
        wall = pygame.transform.smoothscale(wall.subsurface((0, 0, wall.get_width(), high)), (640, 200))
        self.walls, self.glass = {}, {"back": self.windows}     # the windows on each wall
        glazed = self._glazed(wall)
        for name, shade in (("back", 255), ("left", 180), ("right", 160), ("front", 110)):
            self.walls[name] = (wall if name == "back" else glazed).copy()
            self.walls[name].fill((shade, shade, shade), special_flags=pygame.BLEND_RGB_MULT)
        self.plain = {name: wall.copy() for name, wall in self.walls.items()}     # before anything is put up
        self.styles = styles
        self.floor = self._floor(styles, pieces)
        self.turned = {}

    def _panes(self, name):
        """The stretches of a wall's picture that hold a window and its curtains."""
        spare = 24 if name == "back" else 12            # the doors and calendar hang just clear of these
        out = []
        for left, right, *_ in self.glass[name]:
            a = max(0, int((left - X0) / (X1 - X0) * 640) - spare)
            b = min(640, int((right - X0) / (X1 - X0) * 640) + spare)
            out.append(pygame.Rect(a, 0, b - a, 200))
        return out

    def _windy(self, step):
        """The window stretches of all four walls, with the curtains as they are at one step of a gust."""
        cloth, at = self.cloth
        moved, spare = wind.blown(cloth, step)
        wall = self.bare.copy()
        wall.blit(moved, (at[0] - spare, at[1]))
        wall = pygame.transform.smoothscale(wall.subsurface((0, 0, wall.get_width(), self.cut)), (640, 200))
        glazed = self._glazed(wall)
        out = []
        for name, shade in (("back", 255), ("left", 180), ("right", 160), ("front", 110)):
            for pane in self._panes(name):
                patch = (wall if name == "back" else glazed).subsurface(pane).copy()
                patch.fill((shade, shade, shade), special_flags=pygame.BLEND_RGB_MULT)
                out.append((name, pane, patch))
        return out

    def _hung(self, name, pane):
        """What has been put up on that stretch since it was painted (a sign, the calendar), and nothing else."""
        now = self.walls[name].subsurface(pane)
        same = pygame.mask.from_threshold(now, (0, 0, 0, 0), (1, 1, 1, 255), self.plain[name].subsurface(pane))
        hung = pygame.Surface(pane.size, pygame.SRCALPHA)
        hung.blit(now, (0, 0))
        hung.blit(same.to_surface(setcolor=(255, 255, 255, 0), unsetcolor=(255, 255, 255, 255)), (0, 0),
                  special_flags=pygame.BLEND_RGBA_MIN)
        return hung

    def blow(self, step):
        """Stir the curtains to this step of a gust, or let them hang (None)."""
        if not self.cloth or step == self.gust:
            return
        if self.still is None:      # the walls as they hang, with everything that was put up on them
            self.still = [(name, pane, self.walls[name].subsurface(pane).copy())
                          for name in self.walls for pane in self._panes(name)]
            self.hung = {(name, pane.x): self._hung(name, pane) for name, pane, _ in self.still}
        self.gust = step
        if step is not None and step not in self.blown:
            self.blown[step] = self._windy(step)
        for name, pane, patch in self.still if step is None else self.blown[step]:
            self.walls[name].fill((0, 0, 0, 0), pane)       # replace what was there, do not lay over it
            self.walls[name].blit(patch, pane)
            if step is not None:
                self.walls[name].blit(self.hung[name, pane.x], pane)

    middle = (320.0, FLOOR_DEEP / 2)        # the place the floor's picture is centred on
    kept = 60                               # turned copies of it held at once

    def _glazed(self, wall):
        """The other three walls: plain panelling with a couple of windows, to match the back one."""
        high = wall.get_height()
        plain = wall.subsurface((388, 0, 16, high))     # between a window and the shelves
        turned = pygame.transform.flip(plain, True, False)
        out = pygame.Surface((640, high))
        for n in range(40):
            out.blit(turned if n % 2 else plain, (n * 16, 0))
        left, right = ((v - X0) / (X1 - X0) * 640 for v in self.windows[2][:2])
        a, b = max(0, int(left) - 16), min(640, int(right) + 16)
        panel = wall.subsurface((a, 0, b - a, high))
        places = []
        for at in SIDE_WINDOWS:
            out.blit(panel, (at, 0))
            start = X0 + (at + left - a) / 640 * (X1 - X0)
            places.append((start, start + (right - left) / 640 * (X1 - X0), *self.windows[2][2:]))
        for name in ("left", "right", "front"):
            self.glass[name] = places
        return out

    def _floor(self, styles, pieces):
        """A plan of the floor, unrolled from the painted one so the boards or tiles match."""
        painted, offset = hd.layer(f"floor_{styles['floors']}")
        plan = pygame.Surface((640, self.end), pygame.SRCALPHA)
        left, right = hd.across(X0, hd.WIDE), hd.across(X1, hd.WIDE)
        cut = pygame.Rect(max(0, int(left)), 0, 0, 1)
        cut.width = min(painted.get_width(), int(right)) - cut.x
        for z in range(Z0, self.end):
            flat = z if self.end == FLOOR_DEEP else unfar(z)
            cut.y = clamp(int(hd.project(0, 0, hd.depth_of(flat))[1]) - offset[1], 0, painted.get_height() - 1)
            plan.blit(pygame.transform.scale(painted.subsurface(cut), (X1 - X0, 1)), (X0, z))
        mat = hd.made(*hd.mat())
        for p in pieces:
            if p["kind"] in state.RUGS:
                image = hd.made(*hd.decor(p["kind"], p["paint"], styles["lights"]))
                if p.get("turn"):
                    image = pygame.transform.rotate(image, -90 * p["turn"])
                plan.blit(pygame.transform.scale(image, (100, 62)), (p["x"] - 50, p["y"] - 31))
            elif state.ITEMS[p["kind"]][6] == "tables":
                plan.blit(pygame.transform.scale(mat, (112, 64)), (p["x"] - 56, p["y"] - 30))
        glow = pygame.Surface((640, self.end))
        for p in pieces:
            if state.ITEMS[p["kind"]][6] == "tables":
                for i in range(12, 0, -1):
                    pygame.draw.ellipse(glow, [int(c * (13 - i) / 16) for c in (70, 40, 14)],
                                        (p["x"] - i * 6, p["y"] - i * 4, i * 12, i * 8))
        if self.phase != "night" and "sun" not in clock.off:        # where the sun lands
            sun, lean = daylight.SKIES[self.phase][3], daylight.SKIES[self.phase][4]
            for left, right, _, _ in self.windows:
                pygame.draw.polygon(glow, [c * 3 // 5 for c in sun],
                                    [(left + lean * 60, Z0 + 70), (right + lean * 60, Z0 + 70),
                                     (right + lean * 110, Z0 + 190), (left + lean * 110, Z0 + 190)])
        plan.blit(glow, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        mat = pygame.Rect(0, 0, 64, 28)                             # shows the way out from any angle
        mat.midbottom = int(door.AT[0]), self.end - 2
        plan.fill((46, 30, 26), mat)
        plan.fill((60, 140, 104), mat.inflate(-6, -6))
        plan.fill((150, 102, 62), mat.inflate(-18, -14))
        return plan

    apron = None                            # the floor carried on past the front wall
    styles = None                           # how this floor was painted (the kitchen paints its own)

    def under(self, outside):
        """The floor plan. With the camera behind the front wall, which is not drawn from there,
        the boards carry on under it, or you would see through where they stop."""
        if not outside:
            return self.floor, self.middle
        if self.apron is None:
            end = self.floor.get_height()
            self.apron = pygame.Surface((self.floor.get_width(), end + APRON), pygame.SRCALPHA)
            self.apron.blit(self.floor, (0, 0))
            bare = self._floor(self.styles, []) if self.styles else self.floor     # no mats or rugs on it
            mirrored = pygame.transform.flip(bare, False, True)     # reflected, short of the doormat
            self.apron.blit(mirrored, (0, end - 38), (0, 37, bare.get_width(), end - 37))
        return self.apron, (self.middle[0], self.apron.get_height() / 2)

    def turn(self, yaw, outside=False):
        step = round(yaw / TURN) % round(math.tau / TURN)
        if (step, outside) not in self.turned:
            if len(self.turned) > (min(24, self.kept) if outside else self.kept):
                self.turned.clear()
            self.turned[step, outside] = pygame.transform.rotate(self.under(outside)[0], math.degrees(step * TURN))
        return self.turned[step, outside], step * TURN


class RoamScreen(View):
    lens = LENS
    deep = True                                         # the rooms indoors; the patio is roomy already
    end = FLOOR_DEEP

    def depth(self, y):
        return far(max(y, Z0 + 14)) if self.deep else y     # this room is shallower at the back: it stands at the wall

    @property
    def lost(self):
        return "THE WAY HOME IS OUT ON THE PATIO" if not self.guest else "TO LEAVE, USE THE DOOR"
    walk = (X0 + 14, X1 - 14, Z0 + 14, Z1 + 20)         # where you can be: x from and to, z from and to
    lens_room = (X0 + 6, X1 - 6, Z0 + 6, Z1 + 190)      # and where the third person camera can

    place_name = "cafe"         # what this room is remembered as
    seen_place = None           # where you were the frame before
    resuming = False            # being put back where you left off, which is not a fresh visit

    def __init__(self, app, back, guest=None, customer=False):
        """guest: whose cafe you are visiting, or None for your own. customer: come in as a guest does."""
        super().__init__()
        self.app, self.back, self.guest = app, back, guest
        if guest:
            self.way = "FRONT DOOR: LEAVE"
        self.shown = state.unpack(guest.get("cafe")) if guest else None
        self.mode = "third"
        if self.deep:
            self.end = round(far(FLOOR_DEEP))
            self.walk = (X0 + 14, X1 - 14, Z0 + 14, far(Z1 + 20))
            self.lens_room = (X0 + 6, X1 - 6, Z0 + 6, far(Z1 + 190))
        self.x, self.z, self.yaw, self.horizon = 320.0, self.depth(340.0), 0.0, 112.0
        self.height = 110.0                     # of the free camera
        self.customer = customer and not guest
        self.since = 0                          # frames since you walked in
        self.leaving, self.parting = 0, ""      # frames into the goodbye, and what she says
        self.paid, self.eaten = True, None      # your order settled, and what you finished
        self.left, self.chew, self.meal = eat.MOUTHFULS, 0, None    # mouthfuls to go, reaction showing
        self.card = True                        # a customer's menu card is in your hands, not on the table
        app.floor.visiting = self.customer
        self.walked, self.moving, self.toward = 0, False, False
        self.drag = self.pressed = None
        self.folk = {}                          # who can be reached, from the last frame
        self.free_chairs = []                   # [(seat number, x, z, side)]
        self.seat = None                        # (x, z, side) of the chair you are in
        self.offer = ()
        self.held_for = 0                       # ticks the punch button has been down
        self.armed = False                      # only a press made in here starts the fists going
        self.mmm = 0                            # ticks left of enjoying your order
        self.ringing = 0                        # frames your bell is still swinging
        self.faced = False
        self.brawl = app.brawl
        self.brawl.clear()
        self.thud = None
        self.hopper = hop.Hopper()
        self.boings = {}
        self.mayhem = smash.Mayhem()            # what you have picked up, thrown and broken
        self.asking = False                     # the door is open and wants an answer
        self.picking = False                    # you have D-padded to a button, so A presses it
        self.context = ()                       # what is on offer just now, besides leaving
        self.lit, self.lit_was, self.lit_at = None, None, -SETTLE  # what X does, what it did, since when
        self.swapped_at = -SETTLE               # when the choices at your table were last changed
        self.hush = 0                           # frames after coming through a door that X waits
        self.drawn_at = 0                       # when you last saw the buttons
        self.acted = False                      # you pressed something since then
        self.glide, self.glided_at = [0.0] * 5, 0       # how fast the free camera is going
        self.petting = None                     # [frames so far, her answer] while you pat her
        self.petted = None                      # her last answer, so she does not repeat it
        self.bonked = {}                        # key -> [frames ago, times in a row, what they say]
        self.room, self.room_of = None, None
        self.picture = pygame.Surface((W, H))
        self.glows = {}
        self.seen = {}                          # who was where, to tell who is walking away
        if self.customer:                       # just inside the door, at a person's height
            self.mode, self.x, self.z, self.height, self.horizon = "free", 320.0, self.depth(345.0), 70.0, 175.0

    # ---- what is in the cafe ----------------------------------------------
    def cafe(self):
        """(pieces, styles, counter level, gear), the pieces where they stand on the walked floor"""
        spread = lambda pieces: [dict(p, y=self.depth(p["y"])) for p in pieces]
        if self.shown:
            return spread(self.shown["pieces"]), self.shown["styles"], self.shown["counter"], self.shown["gear"]
        cafe = self.app.cafe
        styles = cafe.data["styles"]
        if cafe.cheat("disco"):
            lamps = list(art.LIGHTS)
            styles = dict(styles, lights=lamps[self.app.tick // 15 % len(lamps)])
        return spread(cafe.pieces), styles, cafe.data["counter"], cafe.data["gear"]

    def me(self):
        mine = looks.clean(self.app.me.data["avatar"])
        return mine or avatar.from_id(self.app.card_id)

    def away(self, who, x, z):
        """Whether this walker is heading away from the camera, so their back shows."""
        yaw = self.view[3]
        was_x, was_z, back = self.seen.get(who, (x, z, False))
        ahead = (x - was_x) * math.sin(yaw) - (z - was_z) * math.cos(yaw)
        if abs(ahead) > .5:
            back = ahead > 0
        self.seen[who] = (x, z, back)
        return back

    # ---- controls ---------------------------------------------------------
    def controls(self):
        """(forward, sideways, turn, look up or down, rise), each from -1 to 1."""
        keys = pygame.key.get_pressed()
        forward = (keys[pygame.K_w] or keys[pygame.K_UP]) - (keys[pygame.K_s] or keys[pygame.K_DOWN])
        side = keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]     # the arrows walk you about,
        turn = keys[pygame.K_d] - keys[pygame.K_a]              # and A and D turn your head
        tilt = keys[pygame.K_f] - keys[pygame.K_r]
        rise = keys[pygame.K_e] - keys[pygame.K_q]
        for pad in self.app.pads.values():
            axis = lambda which: pad.get_axis(which) / 32767
            x, y = stick(axis(pygame.CONTROLLER_AXIS_LEFTX), axis(pygame.CONTROLLER_AXIS_LEFTY))
            side, forward = side + x, forward - y
            x, y = look(axis(pygame.CONTROLLER_AXIS_RIGHTX), axis(pygame.CONTROLLER_AXIS_RIGHTY))
            turn, tilt = turn + x, tilt + y
        rise += self.app.held("r") - self.app.held("l")
        return tuple(clamp(v, -1, 1) for v in (forward, side, turn, tilt, rise))

    def eased(self, wanted):
        """The free camera picks up speed and slows down softly."""
        if self.app.tick - self.glided_at > 1:          # back from another screen: stood still
            self.glide = [0.0] * 5
        self.glided_at = self.app.tick
        for n, (want, share) in enumerate(zip(wanted, FLY)):
            self.glide[n] += (want * share - self.glide[n]) * EASE
            if not want and abs(self.glide[n]) < .06:
                self.glide[n] = 0.0
        return self.glide

    def level(self):
        """Free camera: look straight again, from the usual height. You stay where you are."""
        self.horizon, self.height = LEVEL, 110.0

    def note_place(self):
        """Keep the room and spot you are stood in, and save it once you stop there."""
        if (not self.place_name or self.guest or self.customer or self.seat or self.leaving or self.hopper.up
                or getattr(self, "arranging", None)):      # CUSTOM's camera is not you
            return
        data = self.app.cafe.data
        here = {"room": self.place_name, "x": round(self.x, 1), "z": round(self.z, 1)}
        data["last_place"] = here
        if here == self.seen_place and here != self.app.cafe.written_place:
            self.app.save()
        self.seen_place = here

    def resume(self):
        """Walk in where you left off: the same room and spot, or the nearest free one."""
        place = self.app.cafe.data["last_place"]
        room = place.get("room")
        if not room:
            return
        if room == "kitchen":
            self.x, self.z = kitchen.DOOR_AT[0], kitchen.DOOR_AT[1] + 20     # so you come back out by its door
            self.enter_kitchen()
        elif room == "patio":
            self.x, self.z = door.AT[0], self.depth(door.AT[1]) - 30
            self.resuming = True
            self.step_out()
            self.resuming = False
        self.app.screen.stand_at(place["x"], place["z"])

    def hold(self, x, z, was):
        """Indoors the walls are all there is to it. The patio has more."""
        return x, z

    def stand_at(self, x, z):
        """There, unless something stands there now: then the nearest clear floor."""
        def clear(px, pz):
            return (self.walk[0] <= px <= self.walk[1] and self.walk[2] <= pz <= self.walk[3]
                    and self.hold(px, pz, (px, pz)) == (px, pz)
                    and not any(over(px, pz) for _, over in self.ledges()))

        x, z = clamp(x, *self.walk[:2]), clamp(z, *self.walk[2:])
        for far in range(0, 640, 8):
            for n in range(16 if far else 1):
                px, pz = x + math.cos(n * math.tau / 16) * far, z + math.sin(n * math.tau / 16) * far
                if clear(px, pz):
                    self.x, self.z = px, pz
                    return

    def step(self):
        self.note_place()
        if self.shelving:                       # stood still, looking at the shelf
            self.moving = False
            return
        forward, side, turn, tilt, rise = self.controls()
        if self.asking:                         # stood in the doorway: the stick picks, it does not walk
            forward = side = turn = tilt = rise = 0
        if forward or side or turn or tilt:     # off you go: A is for jumping again
            self.picking = False
        if self.seat:                           # you can look around, not wander off
            forward = side = rise = 0
        self.since += 1
        self.hush = max(0, self.hush - 1)
        if self.leaving:                        # stood at the door, being waved off
            self.leaving += 1
            forward = side = turn = tilt = rise = 0
            if self.leaving > GOODBYE:
                self.depart()
                return
        if self.seat and not self.paid and floor.YOU in self.app.floor.served:
            self.settle()
        if self.mode == "free" and not (self.asking or self.leaving):
            forward, side, turn, tilt, rise = self.eased((forward, side, turn, tilt, rise))
        else:
            self.glide = [0.0] * 5
        self.chew = max(0, self.chew - 1)
        self.mmm = max(0, self.mmm - 1)
        self.yaw = (self.yaw + turn * SWING) % math.tau
        self.horizon = clamp(self.horizon - tilt * 7, 20, 320)
        fx, fz = math.sin(self.yaw), -math.cos(self.yaw)
        dx, dz = fx * forward - fz * side, fz * forward + fx * side
        self.moving = bool(dx or dz)
        self.walked += self.moving
        self.ringing = max(0, self.ringing - 1)
        if self.seat and (self.app.floor.waiting_on_you() or self.app.floor.asking()):
            if not self.faced:
                self.focus = 2
            if not self.faced and self.mode != "third":         # turn to her as she arrives
                wx, wz = self.app.floor.waitress
                wz = self.depth(wz)
                self.yaw = math.atan2(wx - self.x, self.z - wz) % math.tau
            self.faced = True
        elif self.faced:
            self.faced = False
            if self.seat:                   # you may have stood up in the meantime
                self.yaw = self.face()
        if forward:
            self.toward = forward < 0
        x, z = self.x + dx * PACE, self.z + dz * PACE
        if self.seat:
            x, z = self.x, self.z
        elif self.mode == "free":
            self.height = clamp(self.height + rise * 3.5, 24, TALL - 8)
        else:
            x, z = self.jump_about(dx, dz)
        if not self.seat:
            self.x, self.z = clamp(x, *self.walk[:2]), clamp(z, *self.walk[2:])
        self.armed = self.armed and bool(self.holding())
        self.held_for = self.held_for + 1 if self.armed else 0
        if self.held_for > punch.REPEAT:
            self.throw()                        # hold it down and keep swinging
        if self.petting:
            self.petting[0] += 1
            if self.petting[0] >= pat.LASTS or "waitress" in self.brawl.hurt:
                self.petting = None
        for key, state_ in list(self.bonked.items()):
            state_[0] += 1
            if state_[0] >= bonk.LASTS:
                del self.bonked[key]
        self.breakages()
        hit = self.brawl.step(self.folk, self.floor(), {} if self.guest else self.app.chairs())
        if hit:
            self.smack(hit)

    # ---- jumping ----------------------------------------------------------
    def ledges(self):
        """[(height, test)] for everything you can stand on: test(x, z) says whether you are over it."""
        out = [(hop.COUNTER_TOP, lambda x, z: COUNTER_X[0] - 10 < x < COUNTER_X[1] + 10 and COUNTER_BACK <= z <= COUNTER_FRONT)]
        for p in self.cafe()[0]:
            if state.ITEMS[p["kind"]][6] == "tables":
                out.append((hop.TABLE_TOP, solid.over_top(p["kind"], p["x"], p["y"])))
            elif solid.obstacle(dict(p, plan_y=unfar(p["y"]))):
                out.append(solid.obstacle(dict(p, plan_y=unfar(p["y"]))))
        if not (self.shown or self.guest):              # never in the way round the counter, or the kitchen could be shut off
            out += wallshelf.obstacles(self, lambda x, z: state.keep_way("oak", x, unfar(z)) != (x, unfar(z)))
        return out

    def jump_about(self, dx, dz):
        """A frame of moving on your feet: momentum, ledges and gravity. Gives the new place."""
        body, ledges = self.hopper, self.ledges()
        if (dx or dz) and self.holding():       # hold the attack button to run, as the classics do
            body.run = max(body.run, hop.RUNNING)
        body.steer(dx, dz)
        here = [high for high, over in ledges if over(self.x, self.z)]

        def open_to(x, z):
            # a ledge stops you unless your feet are above it, or you are already over one as tall
            return all(body.up >= high - hop.STEP or any(h >= high for h in here)
                       for high, over in ledges if over(x, z))

        x = clamp(self.x + body.vx, *self.walk[:2])
        if not open_to(x, self.z):
            x, body.vx = self.x, 0.0
        z = clamp(self.z + body.vz, *self.walk[2:])
        if not open_to(x, z):
            z, body.vz = self.z, 0.0
        ground = max([high for high, over in ledges if over(x, z) and body.up >= high - hop.STEP], default=0)
        was = body.up
        if body.step(ground, self.jumping()) == "jump":
            self.bounce()
        if body.air and body.rise < 0 and self.app.punching_allowed():
            self.stomp(x, z, was)
        self.moving = math.hypot(body.vx, body.vz) > .5
        return x, z

    def stomp(self, x, z, was):
        """Did your feet just come down on somebody's head?"""
        body = self.hopper
        for key, who in self.folk.items():
            top = who.get("top")
            if not top or key in self.brawl.hurt or math.hypot(who["x"] - x, who["z"] - z) > bonk.REACH:
                continue
            ago, times, _ = self.bonked.get(key, (bonk.LASTS, 0, None))
            if ago < bonk.AGAIN or not was >= top - 3 >= body.up - 3:
                continue
            times = times + 1 if ago < bonk.LASTS else 1
            self.bonked[key] = [0, times, bonk.reaction(key, times)]
            body.up = top
            body.bounce(self.jumping())
            self.app.cafe.count("bounces")
            # tip off to the side you came down on, so nobody is a pogo stick unless you steer back
            ax, az = x - who["x"], z - who["z"]
            far = math.hypot(ax, az)
            ax, az = (ax / far, az / far) if far > 1 else (0.0, 1.0)
            body.vx, body.vz = ax * 7, az * 7
            self.squeak()
            return

    def squeak(self):
        app = self.app
        if app.sound_ok and awards.sound_on(app.root):
            if "squeak" not in self.boings:
                freq, _, channels = pygame.mixer.get_init()
                self.boings["squeak"] = pygame.mixer.Sound(buffer=hop.squeak(freq, channels).tobytes())
            self.boings["squeak"].play()

    def jumping(self):
        """Is the jump button being held down?"""
        keys = pygame.key.get_pressed()
        return keys[pygame.K_SPACE] or keys[pygame.K_RETURN] or self.app.held("a")

    def bounce(self):
        app, count = self.app, self.hopper.count
        if app.sound_ok and awards.sound_on(app.root):
            if count not in self.boings:
                freq, _, channels = pygame.mixer.get_init()
                self.boings[count] = pygame.mixer.Sound(buffer=hop.boing(count, freq, channels).tobytes())
            self.boings[count].play()

    def land(self):
        """Feet back on the floor, clear of the furniture: for leaving third person."""
        self.hopper.reset()
        self.x, self.z = self.around(self.x, self.z)

    def floor(self):
        """The cafe's service, when this is your own cafe."""
        return None if self.guest or not self.app.hd_on() else self.app.floor

    # ---- punching ---------------------------------------------------------
    def may_punch(self):
        return self.mode != "free" and not self.seat and self.app.punching_allowed()

    def holding(self):
        """Is a punch button being held down? A jumps, so X is the fist."""
        return pygame.key.get_pressed()[pygame.K_x] or self.app.held("x")

    def throw(self, hand=None):
        if self.mayhem.held:                    # your hands are full: a click or punch throws it
            if not isinstance(self.mayhem.held, dict):      # never a pot: only its THROW button
                self.fling()
            return
        if not self.may_punch():
            return
        yaw = self.camera()[3]
        way = -1 if self.mode == "third" and self.toward else 1
        ahead = math.sin(yaw) * way, -math.cos(yaw) * way
        busy = self.brawl.swing is not None
        self.brawl.throw(self.folk, self.x, self.z, ahead, hand)
        if not busy and not self.glass_due and self.may_smash() and not self.someone_ahead():
            target = self.glass_ahead(*ahead)
            if target:
                self.glass_due = [5, target]            # it lands a moment into the swing

    glass_due = None

    def glass_ahead(self, fx, fz):
        """The unbroken window, or the case, that a punch this way would reach."""
        if (not self.mayhem.case and fz < -.5 and 0 < self.z - COUNTER_Z <= 55
                and COUNTER_X[1] - bakecase.WIDE - 8 <= self.x <= COUNTER_X[1] + 8):
            at = self.x, COUNTER_FRONT, COUNTER_HIGH * .6
            return "case", at, (0, 1), bakecase.WIDE, None, None
        best = None
        for name, away, far in (("back", (0, 1), (Z0 - self.z) / fz if fz < -.3 else None),
                                ("front", (0, -1), (self.end - self.z) / fz if fz > .3 else None),
                                ("left", (1, 0), (X0 - self.x) / fx if fx < -.3 else None),
                                ("right", (-1, 0), (X1 - self.x) / fx if fx > .3 else None)):
            if far is None or not 0 <= far <= 110 or best and far >= best[0]:
                continue
            x, z = self.x + fx * far, self.z + fz * far
            along = (x - X0 if name in ("back", "front") else z - Z0) % (X1 - X0)
            for n, (left, right, top, bottom) in enumerate(self.room.glass[name] if self.room else ()):
                if (name, n) not in self.mayhem.windows and left - X0 - 8 <= along <= right - X0 + 8:
                    up = (top + bottom) / 2
                    at = min(X1 - 6, max(X0 + 6, x)), min(self.end - 6, max(Z0 + 6, z)), up
                    best = far, ("window", at, away, right - left, (name, n), (along, up))
        return best and best[1]

    def smack(self, key):
        """A punch landed: the sound, and a mark on the activity page."""
        app = self.app
        app.cafe.antic("punched", key)
        app.cafe.antic("left" if self.brawl.hand < 0 else "right", key)
        app.cafe.save()
        if app.sound_ok and awards.sound_on(app.root):
            if self.thud is None:
                freq, _, channels = pygame.mixer.get_init()
                self.thud = pygame.mixer.Sound(buffer=punch.thwack(freq, channels).tobytes())
            self.thud.play()

    # ---- head pats ----------------------------------------------------------
    def ring(self):
        """Lift the bell off your table and give it a shake."""
        app, self.ringing = self.app, 40
        if app.sound_ok and awards.sound_on(app.root):
            if "bell" not in self.boings:
                freq, _, channels = pygame.mixer.get_init()
                self.boings["bell"] = pygame.mixer.Sound(buffer=hop.ring(freq, channels).tobytes())
            self.boings["bell"].play()

    def swung(self, mine, dx):
        """(across, up) for a table's bell: lifted and shaking if it is the one being rung."""
        if not (mine and self.ringing):
            return dx, 31
        return dx + (3 if self.ringing // 4 % 2 else -3), 46

    def near_waitress(self):
        """Are you by the waitress: on your own two feet, or with the camera up close?"""
        if self.seat or self.hopper.up or not self.floor() or "waitress" in self.brawl.hurt:
            return False
        who = self.folk.get("waitress")
        # without your own figure in view you stand off a little, or she would be behind the lens
        reach = pat.REACH if self.mode == "third" else pat.REACH * 2
        return bool(who) and math.hypot(who["x"] - self.x, who["z"] - self.z) <= reach

    def pet(self):
        if not self.near_waitress() or self.petting and self.petting[0] < pat.AGAIN:
            return
        self.petted = pat.pick(self.petted)
        self.petting = [0, self.petted]
        self.app.cafe.count("pats")
        self.app.purr()
        if self.mode != "third":                # turn to look at her
            who = self.folk["waitress"]
            dx, dz = who["x"] - self.x, who["z"] - self.z
            self.yaw = math.atan2(dx, -dz) % math.tau
            high = self.camera()[2]
            self.horizon = clamp(230 - LENS * (high - who.get("top", 60)) / max(50, math.hypot(dx, dz)), 20, 320)

    def patting_hand(self, s):
        """Your hand, stroking the top of her head."""
        who = self.folk.get("waitress")
        if not self.petting or not who or "top" not in who:
            return
        t = self.petting[0]
        at = self.project(who["x"], who["z"], who["top"] - 4)
        if not at or at[2] < 40:
            return
        pat.hand(s, at[0], at[1], LENS / at[2], avatar.SKINS[self.me()["skin"]], t, INK)

    # ---- sitting down and ordering --------------------------------------------
    def near_chair(self):
        """The free chair you are standing by, or None."""
        if isinstance(self.mayhem.held, dict):          # not with a pot in your hands
            return None
        if self.seat or self.hopper.up or not self.floor():
            return None
        best = min(self.free_chairs, key=lambda c: math.dist(c[1:3], (self.x, self.z)), default=None)
        reach = SIT_REACH * (1.5 if self.mode == "free" else 1)     # from up there, chairs are harder to judge
        return best if best and math.dist(best[1:3], (self.x, self.z)) <= reach else None

    def face(self):
        """Which way you look from your chair: up the room, turned a little to your table."""
        return (-self.seat[2] * .55) % math.tau

    def sit(self):
        chair = self.near_chair()
        if not chair:
            return
        n, x, z, side = chair
        self.brawl.release(self.floor(), self.app.chairs())
        self.app.my_seat = n
        self.hopper.reset()
        self.mayhem.held = None                 # you put it down to sit
        self.card, self.left, self.chew = True, eat.MOUTHFULS, 0
        self.seat = x, z, side
        self.x, self.z, self.moving, self.focus = x, z + 3, False, 2
        self.yaw, self.horizon = self.face(), 62.0 if self.mode == "third" else 170.0

    def stand(self):
        x, z, side = self.seat
        self.seat, self.mmm = None, 0
        self.horizon = {"third": 112.0, "first": 180.0, "free": 150.0}[self.mode]
        self.app.stand_up()
        self.x, self.z = self.around(x + side * 16, z + 30)

    def mouthful(self):
        """One sip or bite of what is in front of you."""
        if self.chew > eat.CHEW - 12:           # finish the last one first
            return
        item = self.meal = self.app.floor.served[floor.YOU]
        self.left -= 1
        self.chew, self.focus = eat.CHEW, 2
        app, sip = self.app, eat.drink(item)
        if app.sound_ok and awards.sound_on(app.root):
            if ("eat", sip) not in self.boings:
                freq, _, channels = pygame.mixer.get_init()
                self.boings["eat", sip] = pygame.mixer.Sound(buffer=eat.sound(sip, freq, channels).tobytes())
            self.boings["eat", sip].play()
        if self.left <= 0:                      # all gone
            del app.floor.served[floor.YOU]
            self.mmm, self.card, self.eaten = 90, False, item

    def settle(self):
        """Your order has arrived: pay for it from your own wallet."""
        app = self.app
        item = app.floor.served[floor.YOU]
        self.paid = True
        cost = payroll.price(item, menucard.special())
        if app.cafe.cheat("free") or app.cafe.cheat("infinite"):
            return
        got = payroll.spend(app.cafe.data, cost)
        app.say(f"YOU PAID {got} COINS" if got else "THIS ONE IS ON THE HOUSE")
        app.cafe.save()

    # ---- throwing things --------------------------------------------------------
    def may_smash(self):
        return not self.seat and not self.leaving and self.app.punching_allowed()

    def tables(self):
        return [(p["x"], p["y"]) for p in self.cafe()[0] if state.ITEMS[p["kind"]][6] == "tables"]

    def reach(self):
        return smash.REACH if self.mode == "third" else smash.REACH * 1.6

    def cup_near(self):
        """The number of a table in reach that still has its cup, or None."""
        near = [(math.hypot(x - self.x, z - self.z), n) for n, (x, z) in enumerate(self.tables())
                if n not in self.mayhem.taken]
        return min(near)[1] if near and min(near)[0] <= self.reach() else None

    def grab(self):
        if not self.may_smash() or self.mayhem.held or self.mayhem.flying:
            return
        table = self.cup_near()
        if table is not None:
            self.mayhem.take_cup(table)
        else:
            self.mayhem.take_glass(self.x, self.z, self.reach())

    def fling(self):
        """Throw what you hold, the way you are facing."""
        if not self.mayhem.held or not self.may_smash():
            return
        yaw = self.camera()[3]
        if self.mode == "third" and self.toward:            # walking at the camera, you face it
            yaw += math.pi
        up = self.hopper.up + 40 if self.mode == "third" else self.camera()[2] - 8
        start = self.x + math.sin(yaw) * 10, self.z - math.cos(yaw) * 10, up
        targets = []
        for name in ("back", "front", "left", "right"):
            for n, (left, right, top, bottom) in enumerate(self.room.glass[name] if self.room else ()):
                if (name, n) in self.mayhem.windows:
                    continue
                along, high = (left + right) / 2 - X0, (top + bottom) / 2
                spot = {"back": (X0 + along, Z0), "front": (X0 + along, self.end),
                        "left": (X0, Z0 + along), "right": (X1, Z0 + along)}[name]
                targets.append((*spot, high))
        if not self.mayhem.case and self.z > COUNTER_Z:
            targets.append((COUNTER_X[1] - bakecase.WIDE / 2, COUNTER_FRONT, COUNTER_HIGH * .5))
        targets += [(x, z, board + 10, smash.POT_AIM) for x, z, board, _ in self.on_display()]
        what = self.mayhem.held
        self.mayhem.throw(start, yaw, targets)
        self.flung(what)
        self.mayhem.react(smash.GASP, self.folk)

    def flung(self, what):
        """Count the throw. A pot that leaves your hand is gone for good."""
        if isinstance(what, dict):
            pottery.remove(self.app.cafe.data["pottery"], what["id"])
            self.app.cafe.count("pots_smashed")
        else:
            self.app.cafe.count("cups_thrown")

    def hang_door(self):
        wall = self.room.walls["back"]
        way = kitchen.doorway("KITCHEN")
        big = pygame.transform.scale(way, (int(way.get_width() * 1.55 * 640 / (X1 - X0)), 128))
        wall.blit(big, big.get_rect(midbottom=((kitchen.DOOR_AT[0] - X0) / (X1 - X0) * 640, 200)))

    def hang_front(self):
        """The front door, set into the front wall. That wall is seen mirrored, like the calendar's."""
        picture = door.picture(clock.phase())
        px, py = 640 / (X1 - X0), 200 / TALL
        tall = door.TALL
        wide = tall * picture.get_width() / picture.get_height()
        big = pygame.transform.flip(pygame.transform.scale(picture, (round(wide * px), round(tall * py))), True, False)
        big.fill((190, 180, 172), special_flags=pygame.BLEND_RGB_MULT)
        wall, middle = self.room.walls["front"], round((door.AT[0] - X0) * px)
        wall.blit(big, big.get_rect(midbottom=(middle, 200)))
        plate = pygame.transform.flip(door.sign("EXIT" if self.guest else "PATIO"), True, False)
        frame_top = 200 - big.get_height() * 64 // 72                   # the picture's top 8 rows are clear
        plate.fill((190, 180, 172), special_flags=pygame.BLEND_RGB_MULT)     # lit like the door
        wall.blit(plate, plate.get_rect(midbottom=(middle, frame_top + 2)))

    def hang_calendar(self):
        """Today, on the left wall. That wall is seen from its far side, so it is painted back to front."""
        today = clock.now()
        page = pygame.Surface((64, 76))
        page.fill(INK)
        page.fill((244, 236, 220), (3, 3, 58, 70))
        page.fill((176, 66, 74), (3, 3, 58, 18))
        month = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()[today.tm_mon - 1]
        art.center(page, 32, 7, month, CREAM, 2)
        art.center(page, 32, 26, str(today.tm_mday), INK, 4)
        for row in range(3):
            for col in range(7):
                mark = (176, 66, 74) if row * 7 + col == today.tm_mday % 21 else (150, 134, 120)
                page.fill(mark, (8 + col * 7, 52 + row * 6, 4, 3))
        for x in (16, 46):
            pygame.draw.circle(page, GOLD, (x, 3), 3)
        self.room.walls["left"].blit(pygame.transform.flip(page, True, False), (CALENDAR_AT - 32, 62))

    def near_calendar(self):
        if self.seat or self.leaving or self.guest or self.shown or self.customer:     # the keeper's, not a customer's
            return False
        z = Z0 + CALENDAR_AT / 640 * (X1 - X0)
        far = self.mode != "third"
        return self.x - X0 <= (130 if far else 80) and abs(self.z - z) <= (90 if far else 55)

    def crack(self, which, hit):
        """Paint a broken window onto its wall."""
        wall, n = which
        image = self.room.walls[wall]
        left, right, top, bottom = self.room.glass[wall][n]
        wide, high = image.get_size()
        px, py = wide / (X1 - X0), high / TALL
        box = (int((left - X0) * px), int((TALL - top) * py), int((right - left) * px), int((top - bottom) * py))
        self.room.blow(None)            # curtains down first, so it is painted on the wall as it hangs
        smash.break_window(image, box, (hit[0] * px, (TALL - hit[1]) * py), n)
        self.room.still = None          # and the breeze takes its copy again, broken glass and all

    def breakages(self):
        """A frame of what is in the air."""
        room = (X0, X1, Z0, self.end, TALL, self.room.glass if self.room else {}, COUNTER_Z, COUNTER_X,
                COUNTER_HIGH, bakecase.WIDE, hop.TABLE_TOP)
        self.mayhem.displayed = self.on_display() if self.mayhem.flying else []
        broke = self.mayhem.step(room, self.folk, self.tables())
        self.count_broken(broke, "cup")
        if self.mayhem.broken_pot:                  # it was on a shelf: gone for good, as a thrown one is
            pottery.remove(self.app.cafe.data["pottery"], self.mayhem.broken_pot["id"])
            self.mayhem.broken_pot = None
            self.app.cafe.count("pots_smashed")
            self.app.save()
        if self.glass_due:
            self.glass_due[0] -= 1
            if self.glass_due[0] <= 0:
                what, at, away, wide, which, hit = self.glass_due[1]
                self.glass_due, broke = None, self.mayhem.punched(what, at, away, wide, which, hit)
                self.count_broken(broke, "punched")
        if not broke:
            return
        sound, what, hit = broke
        if what == "window" and self.room:
            which = list(self.mayhem.windows)[-1]
            self.crack(which, self.mayhem.windows[which])
        self.mayhem.react(smash.CRY[what], self.folk, hit)
        self.crash(sound)

    def count_broken(self, broke, how):
        if broke and broke[1] in ("window", "case"):
            self.app.cafe.count(f"{'windows' if broke[1] == 'window' else 'case'}_{how}")

    def crash(self, sound):
        app = self.app
        if app.sound_ok and awards.sound_on(app.root):
            if sound not in self.boings:
                freq, _, channels = pygame.mixer.get_init()
                self.boings[sound] = pygame.mixer.Sound(buffer=smash.crash(sound == "glass", freq, channels).tobytes())
            self.boings[sound].play()

    def shards(self, s, resting):
        cz = self.view[1]
        for x, z, up, _, _, _, size, angle, _, colour, _ in self.mayhem.bits:
            if (not up) != resting:
                continue
            if resting and z < COUNTER_Z < cz and COUNTER_X[0] < x < COUNTER_X[1]:
                continue                        # behind the counter
            at = self.project(x, z, up)
            if at and at[2] > 36 and -20 < at[0] < W + 20:
                smash.draw_bit(s, at, max(1.0, size * LENS / at[2]), angle, colour, resting)

    def thrown(self, s):
        """What is in the air, and what is in your hand."""
        fly = self.mayhem.flying
        if fly:
            at = self.project(fly[0], fly[1], fly[2])
            if at and at[2] > 20:
                self.drawn(s, fly[6], at[:2], min(46, max(5, LENS * 14 / at[2])), fly[7] * 23)
        held = self.mayhem.held
        if held and not self.seat:
            if self.mode != "third":
                self.drawn(s, held, (W * .72, H - 78), 62, 0)
            else:
                at = self.project(self.x, self.z, self.hopper.up + 30)
                if at:
                    x, y, size = at[0] + LENS * 15 / at[2], at[1], max(8, LENS * 12 / at[2])
                    if isinstance(held, dict):              # one of your pots goes up over your head
                        over = self.project(self.x, self.z, self.hopper.up + 74)
                        x, y, size = over[0], max(70, over[1]), max(14, LENS * 20 / over[2])
                    self.drawn(s, held, (x, y), size, 0)

    def drawn(self, s, what, at, size, turn):
        if what == "glass":
            smash.draw_bit(s, at, size * .5, math.radians(turn) - 1.2, (196, 232, 244), False)
            return
        if isinstance(what, dict):              # one of your own pots
            from pottery_screen import draw_pot
            image = pygame.Surface((64, 64), pygame.SRCALPHA)
            draw_pot(image, what, 32, 60, 56)
            size *= 1.4
        else:
            image = hd.made(*hd.cup())
        high = int(size)
        image = pygame.transform.scale(image, (image.get_width() * high // image.get_height(), high))
        if turn:
            image = pygame.transform.rotate(image, turn % 360)
        s.blit(image, image.get_rect(center=(int(at[0]), int(at[1]))))

    # ---- the kitchen -------------------------------------------------------------
    def near_kitchen(self):
        """By the doorway behind the counter, in your own cafe. Staff only."""
        airborne = self.hopper.up and self.mode != "free"     # a flying camera has no feet to be off the ground
        if self.seat or self.leaving or airborne or not self.floor():
            return False
        third = self.mode == "third"
        if third and self.z >= COUNTER_Z:
            return False                        # you have to get round behind the counter
        x, z = kitchen.DOOR_AT
        if not third and self.z > COUNTER_Z + 50:
            return False
        return math.hypot(x - self.x, z - self.z) <= (kitchen.DOOR_REACH if third else kitchen.DOOR_FAR)

    def carried(self):
        """The pot you take through a door. Cups and glass stay behind."""
        held, self.mayhem.held = self.mayhem.held, None
        return held if isinstance(held, dict) else None

    def enter_kitchen(self):
        if self.customer:
            return self.app.say("STAFF ONLY IN THE KITCHEN")
        pot = self.carried()
        self.brawl.release(self.floor(), self.app.chairs())
        self.brawl.clear()
        self.drag = self.pressed = None
        self.app.screen = kitchen.KitchenScreen(self.app, self)
        self.app.screen.hush = SETTLE
        self.app.screen.mayhem.held = pot

    peered = False
    way = "FRONT DOOR: PATIO"               # how the hint says where to go

    def step_out(self):
        """Through the front door, onto the patio."""
        import porch
        pot = self.carried()
        self.brawl.release(self.floor(), self.app.chairs())
        self.brawl.clear()
        self.drag = self.pressed = None
        self.picking = False
        self.app.screen = porch.PorchScreen(self.app, self)
        self.app.screen.mayhem.held = pot
        self.app.screen.hush = SETTLE

    # ---- the door out ----------------------------------------------------------
    def arrive(self, yaw):
        """Back through a door into this room: facing on into it, not back at the door you used."""
        self.yaw, self.toward, self.moving = yaw % math.tau, False, False
        self.z = min(self.z, self.end - 60)                 # a step inside, so the view is not against the wall
        if self.z < COUNTER_Z + 70:                         # from the kitchen: out round the counter, onto the floor
            self.z = COUNTER_Z + 70
        self.x, self.z = self.around(self.x, self.z)
        self.glide = [0.0] * 5

    def near_door(self):
        if self.seat or self.leaving or self.hopper.up:
            return False
        reach = door.REACH if self.mode == "third" else door.FAR_REACH
        return math.hypot(door.AT[0] - self.x, self.depth(door.AT[1]) - self.z) <= reach

    def leave(self):
        """You said so at the door. A customer is waved off first."""
        self.asking = False
        self.act("back")

    def ask_at_door(self, s):
        """The only two answers, so nothing else can be pressed by mistake."""
        self.buttons = []
        rect(s, 170, 130, 300, 132, CREAM, INK)
        pygame.draw.rect(s, GOLD, (173, 133, 294, 126), 2)
        center(s, 320, 146, "HEADING OUT?", INK)
        center(s, 320, 164, "BACK OUT OF THEIR CAFE?" if self.guest else "BACK TO THE MAIN SCREEN?", WOOD)
        self.button(186, 196, 120, "STAY", TEAL, "stay", h=30)
        self.button(334, 196, 120, "LEAVE" if self.guest else "MAIN SCREEN", ROSE, "leave", h=30)
        center(s, 320, 240, f"PICK ONE AND PRESS {self.app.button_name('a')}, OR CLICK", WOOD)
        self.outline()

    # ---- the goodbye ---------------------------------------------------------
    def head_out(self):
        """Get up and go: from the door, she waves you off."""
        if self.seat:
            self.stand()
        self.brawl.release(self.floor(), self.app.chairs())
        self.petting, self.picking, self.leaving = None, False, 1
        self.mode, self.x, self.z, self.yaw, self.horizon, self.height = "free", 320.0, self.depth(345.0), 0.0, 175.0, 70.0
        lines = ["BYE-BYE! COME AGAIN SOON!", "SEE YOU! SAFE TRAVELS!", "COME BACK SOON, OKAY?",
                 "THANKS FOR VISITING! NYA~"]
        if self.eaten:
            lines = [f"HOPE YOU LIKED THE {self.eaten}!", f"THE {self.eaten} SUITS YOU. BYE!"] + lines[:2]
        self.parting = random.choice(lines)

    def depart(self):
        self.app.floor.visiting = False
        self.app.screen = self.back

    def called(self):
        return self.app.floor.called()

    def holding_card(self):
        """Is the menu card up? Only a customer, sat down, with nothing on the way."""
        return bool(self.customer and self.card and self.seat and not self.mmm and not self.ordered()
                    and self.app.floor.asking() and floor.YOU not in self.app.floor.served)

    def ordered(self):
        """What you are waiting for, or None."""
        service = self.app.floor
        if floor.YOU in service.busy():
            job = service.job
            return service.wants.get(floor.YOU) or (job["item"] if job and job["person"] == floor.YOU else None)
        return None

    def tally(self, what):
        self.app.cafe.antic(what, "waitress")
        self.app.cafe.save()

    def thank(self):
        if self.app.floor.waiting_on_you():
            self.tally("thanked")
            self.app.floor.delivered(thanked=True)

    def clout(self):
        """Punch the waitress at your table. Your order stays where she put it."""
        if self.app.is_child() or not self.app.punching_allowed() or "waitress" not in self.folk:
            return
        who = self.folk["waitress"]
        dx, dz = who["x"] - self.x, who["z"] - self.z
        far = math.hypot(dx, dz) or 1
        if self.brawl.hit(self.folk, "waitress", (dx / far, dz / far)):
            self.app.floor.delivered()

    def offers(self):
        """What can be done from where you are standing, first one on the left button."""
        out = self.offers_here()
        if isinstance(self.mayhem.held, dict):      # a pot goes with you: at a door, X is the door
            out.sort(key=lambda offer: offer[2] not in ("door", "kitchen", "cafe"))
        return out

    def offers_here(self):
        out = []
        if self.seat or self.leaving:
            return out
        shelf = wallshelf.offers(self)
        out += [offer for offer in shelf if offer[2] == "shelf_grid"]       # you looked up on purpose
        if self.mayhem.held and self.may_smash():
            if isinstance(self.mayhem.held, dict):
                out += [offer for offer in shelf if offer[2] in ("pot_down", "pot_away")]
            out.append(("THROW", ROSE, "fling"))
        if self.near_waitress():
            out.append(("PAT HER", ROSE, "pat"))
        if self.near_door():
            out.append(("OPEN DOOR", WOOD, "door"))
        chair = self.near_chair()
        if chair:
            out.append(("SIT DOWN", TEAL, "sit"))
        if self.near_calendar():            # it shares its corner with a chair: the nearer one gets X
            wall = not chair or self.x - X0 < math.dist(chair[1:3], (self.x, self.z))
            out.insert(len(out) - bool(chair and wall), ("CALENDAR", GOLD, "wall_calendar"))
        if self.may_smash() and not self.mayhem.held and not self.mayhem.flying:
            if self.cup_near() is not None:
                out.append(("TAKE CUP", WOOD, "grab"))
            elif self.mayhem.glass_near(self.x, self.z, self.reach()):
                out.append(("TAKE GLASS", WOOD, "grab"))
        if self.near_kitchen():
            # behind the counter it is what you came for; from the front it waits its turn
            out.insert(0 if self.z < COUNTER_Z else len(out), ("KITCHEN", TEAL, "kitchen"))
        out += [offer for offer in shelf if offer[2] != "shelf_grid" and offer not in out]
        if self.near_door():                    # by the door, the way out is offered first
            out.sort(key=lambda offer: offer[2] != "door")
        return out

    def seat_buttons(self):
        """(label, colour, action, argument, x, y, width) for where you are just now."""
        if self.leaving or self.asking:
            return []
        if not self.seat:
            key = self.app.button_name("x")
            offers = self.offers()
            names = [f"{key}: {label}" if n == 0 else label for n, (label, _, _) in enumerate(offers)]
            wide = [max(150, art.width(name) + 14) for name in names]      # a long button name gets room
            if sum(wide) + 10 * len(wide) > 636:
                wide = [art.width(name) + 10 for name in names]
            left = 320 - (sum(wide) + 10 * (len(wide) - 1)) // 2
            return [(name, colour, act, None, left + sum(wide[:n]) + 10 * n, H - 52, wide[n])
                    for n, (name, (_, colour, act)) in enumerate(zip(names, offers))]
        out = [("STAND UP", BTN, "stand", None, 8, 38, 108)]
        service = self.app.floor
        if service.waiting_on_you():
            pair = [("THANK HER", TEAL, "thank")] + ([("PUNCH HER", ROSE, "clout")] if self.app.punching_allowed() and not self.app.is_child() else [])
            for n, (label, colour, name) in enumerate(pair):
                out.append((label, colour, name, None, 320 - len(pair) * 66 + n * 132 + 4, H - 52, 124))
        elif self.ordered():
            pass
        elif floor.YOU in service.served:
            label = "ENJOY IT"
            if self.customer:
                label = "TAKE A SIP" if eat.drink(service.served[floor.YOU]) else "TAKE A BITE"
            out.append((label, GOLD, "enjoy", None, 245, H - 52, 150))
        elif not self.mmm and not service.asking():
            if not service.called():
                out.append(("RING BELL", GOLD, "bell", None, 245, H - 52, 150))
        elif not self.mmm and self.customer:
            if not self.card:
                out.append(("MENU", GOLD, "card", None, 245, H - 52, 150))
        elif not self.mmm:
            for n, item in enumerate(MENU):
                out.append((item, WOOD, "order", item, 12 + n % 5 * 124, H - 78 + n // 5 * 27, 120))
        return out

    def around(self, x, z):
        """Where you end up: tables and the counter are walked round, not through."""
        for p in self.cafe()[0]:
            if state.ITEMS[p["kind"]][6] == "tables":
                nx, nz = (x - p["x"]) / 44, (z - p["y"]) / 22
                far = math.hypot(nx, nz)
                if far < 1:
                    nx, nz = (nx / far, nz / far) if far else (0, 1)
                    x, z = p["x"] + nx * 44, p["y"] + nz * 22
        for _ in range(3):                  # solid furniture too: one push can land you in the next piece
            for p in self.cafe()[0]:
                feet = solid.footing(p["kind"], p.get("turn"))
                if not feet or not solid.obstacle(dict(p, plan_y=unfar(p["y"]) if self.deep else p["y"])):
                    continue
                rx, rz = feet[0] + 5, feet[1] + 4
                nx, nz = (x - p["x"]) / rx, (z - p["y"]) / rz
                far = math.hypot(nx, nz)
                if far < 1:
                    nx, nz = (nx / far, nz / far) if far else (0, 1)
                    x, z = p["x"] + nx * rx * 1.03, p["y"] + nz * rz * 1.03
        back, front = COUNTER_BACK - 4, COUNTER_FRONT + 4        # you have some thickness too
        if COUNTER_X[0] - 10 < x < COUNTER_X[1] + 10 and back < z < front:
            z = front if z >= COUNTER_Z else back                   # whichever side you are on
        return x, z

    def cycle(self):
        order = [key for key, _ in MODES]
        was, self.mode = self.mode, order[(order.index(self.mode) + 1) % len(order)]
        self.horizon = {"third": 112.0, "first": 180.0, "free": 150.0}[self.mode]
        if self.seat:                           # you keep your chair whichever way you look
            self.horizon = 62.0 if self.mode == "third" else 170.0
        self.picking = False
        if not self.seat:                       # back on your feet, clear of the furniture
            self.land()

    def move(self, dx, dy):
        if self.shelving:
            wallshelf.move(self, dx, dy)
        elif self.asking:
            View.move(self, dx, dy)
        elif self.seat:                         # the d-pad picks from the menu
            View.move(self, dx, dy)
        elif any(self.controls()[:3]):
            return                              # that was a stick or an arrow key, walking
        else:
            self.pick(dx, dy)

    def pick(self, dx, dy):
        """D-pad on foot. Left, right and down only choose among what is on offer by your feet, so a
        bumped pad never leaves A sitting on the camera or CUSTOM; it takes UP to reach those."""
        offers = [i for i, (box, _, _) in enumerate(self.buttons) if box.y == H - 52]
        top = [i for i, (box, _, _) in enumerate(self.buttons) if box.y < 40]
        row = next((r for r in (offers, top) if self.picking and self.focus in r), None)
        if dy < 0 and row is not top and top:
            self.picking, self.focus = True, top[0]
        elif row is top and dy > 0:
            self.picking, self.focus = bool(offers), offers[0] if offers else 0
        elif row:
            way = 1 if dx + dy > 0 else -1
            self.focus = row[(row.index(self.focus) + way) % len(row)]
        elif offers:
            self.picking, self.focus = True, offers[0]

    def act(self, name, arg=None):
        self.acted = True
        if name == "door" and self.near_door() and not self.guest:
            self.step_out()
        elif name == "door" and self.near_door():
            self.asking, self.picking, self.drag, self.focus = True, False, None, 0
        elif name == "stay":
            self.asking = False
        elif name == "leave" and self.asking:
            self.leave()
        elif name == "wall_calendar" and self.near_calendar():
            import calendar_screen
            self.drag = self.pressed = None
            self.app.screen = calendar_screen.CalendarScreen(self.app, self)
        elif name == "card":
            self.card, self.focus = not self.card, 2
        elif name == "kitchen" and self.near_kitchen():
            self.enter_kitchen()
        elif name == "shelf_a" and self.shelving:
            wallshelf.put_or_take(self)
        elif name == "shelf_done" and self.shelving:
            wallshelf.leave(self)
        elif name in ("shelf_prev", "shelf_next") and self.shelving:
            wallshelf.press(self, "l" if name == "shelf_prev" else "r")
        elif wallshelf.act(self, name):
            pass
        elif name == "grab":
            self.grab()
        elif name == "fling":
            self.fling()
        elif name == "pat":
            self.pet()
        elif name == "sit":
            self.sit()
        elif name == "stand" and self.seat:
            self.stand()
        elif name == "bell" and self.seat and self.app.hd_on():
            self.ring()
            self.app.floor.call(self.app.floor_clock)
            self.focus = 2
        elif name == "order" and self.seat:
            self.left, self.chew = eat.MOUTHFULS, 0
            self.paid = not self.customer
            self.app.floor.order(floor.YOU, arg, self.app.floor_clock)
            self.tally("ordered")
            self.focus = 2
        elif name == "thank":
            self.thank()
        elif name == "clout":
            self.clout()
        elif name == "enjoy" and floor.YOU in self.app.floor.served and self.customer:
            self.mouthful()
        elif name == "enjoy" and floor.YOU in self.app.floor.served:
            del self.app.floor.served[floor.YOU]
            self.mmm, self.focus = 60, 2
        elif name == "back" and self.leaving:
            self.depart()
        elif name == "back" and self.customer and self.floor():
            self.head_out()
        elif name == "back":
            if self.seat:
                self.stand()
            self.brawl.release(self.floor(), {} if self.guest else self.app.chairs())
            self.app.save()
            self.app.screen = self.back
        elif name == "view":
            self.cycle()

    def corner_buttons(self):
        """A room's own extra buttons, drawn with the rest so the outline finds them."""

    def may_custom(self):
        """Your own room, on your feet, as its keeper."""
        return not (self.seat or self.guest or self.customer or self.shown or self.leaving)

    def custom(self):
        from cafe_screens import ArrangeScreen
        screen = ArrangeScreen(self.app)
        screen.back, self.drag, self.pressed, self.picking = self, None, None, False
        self.app.screen = screen

    def press(self, button):
        self.acted = True
        if self.shelving:
            wallshelf.press(self, button)
        elif self.leaving:
            if button in ("a", "b", "start"):
                self.depart()
        elif self.asking:
            if button == "a":
                View.press(self, "a")
            elif button in ("b", "start"):
                self.asking = False
        elif button == "b" and self.seat:
            self.stand()
        elif button == "b" and self.picking:
            self.picking = False
        elif button == "start" and self.may_custom():     # START is CUSTOM, in every room
            self.custom()
        elif button == "start" and self.seat:
            pass                                # nothing to customize from a chair, as the map says
        elif button in ("b", "start"):          # never a way out by accident: that is what the door is for
            self.app.say(self.lost)
        elif button == "a" and self.seat:
            if len(self.buttons) > 2 and self.since - self.swapped_at >= SETTLE:
                View.press(self, "a")
        elif button == "a" and self.picking:
            View.press(self, "a")
        elif button == "x" and self.changed_under_you():
            pass                                # it meant something else a moment ago: press again
        elif button == "x" and self.offers():
            self.act(self.offers()[0][2])
        elif button == "rs" and self.mode == "free" and not self.seat:
            if not any(self.controls()[2:4]):   # not a click made by leaning on the looking stick
                self.level()
        elif button == "y":                     # the one button for the camera
            self.act("view")
        elif button == "a":                     # and A is only ever the jump (the free camera has no feet)
            if self.mode != "free":
                self.hopper.press()
        elif button in ("a", "x"):
            self.armed = button == "x"
            self.throw()
        elif button in ("l", "r") and self.mode != "free":      # that hand; up there they are the lift
            self.throw(-1 if button == "l" else 1)

    def first_offer(self):
        offers = self.offers()
        return offers[0][2] if offers else None

    def changed_under_you(self):
        """Has X only just taken on a new job? Then this press was meant for the old one."""
        if self.hush:
            return True
        now = self.first_offer()
        if now == self.lit and self.since - self.lit_at >= SETTLE:
            return False
        was = self.lit if now != self.lit else self.lit_was
        if was is None:                         # something just came into reach: fine, unless mid-punch
            return now is not None and self.brawl.swing is not None
        return was != now

    def tap(self, pos):
        self.acted = True
        if self.shelving and self.at(pos) is None:
            wallshelf.tap(self, pos)
        elif self.at(pos) is None:
            self.drag = self.pressed = pos
        else:
            View.tap(self, pos)

    def hover(self, pos):
        if self.drag:
            if math.dist(pos, self.pressed) < 5:
                return
            self.pressed = (-999, -999)         # it is a drag now
            self.yaw = (self.yaw - (pos[0] - self.drag[0]) * .008) % math.tau
            self.horizon = clamp(self.horizon + (pos[1] - self.drag[1]), 20, 320)
            self.drag = pos

    def release(self):
        if not self.asking and self.drag and self.pressed and math.dist(self.drag, self.pressed) < 5:
            self.throw()                        # a click that did not drag
        self.drag = self.pressed = None

    # ---- the camera -------------------------------------------------------
    def cut_away(self):
        """Third person with the camera behind the counter and you out front: take the counter out of the way."""
        return self.mode == "third" and not self.seat and self.view[1] < COUNTER_FRONT < self.z

    def camera(self):
        """(x, z, height, yaw), with yaw the same steps the floor turns in."""
        yaw = round(self.yaw / TURN) * TURN
        fx, fz = math.sin(yaw), -math.cos(yaw)
        if self.mode == "third":                   # sat down, the camera stands further off
            back, up = (SEATED_BEHIND, SEATED_UP) if self.seat else (BEHIND, UP)
            left, right, deep_end, near = self.lens_room
            return (clamp(self.x - fx * back - fz * SHOULDER, left - BACK_OUT, right + BACK_OUT),
                    clamp(self.z - fz * back + fx * SHOULDER, deep_end - BACK_OUT, near),
                    up + self.hopper.up * .6, yaw)
        if self.seat:
            return self.x, self.z, float(SEATED_EYES), yaw
        return self.x, self.z, EYES + self.hopper.up if self.mode == "first" else self.height, yaw

    def project(self, x, z, up=0.0):
        """(screen x, screen y, how far) for a place in the room."""
        cx, cz, h, yaw = self.view
        fx, fz = math.sin(yaw), -math.cos(yaw)
        far = (x - cx) * fx + (z - cz) * fz
        side = (x - cx) * -fz + (z - cz) * fx
        if far < 1:
            return None
        return W / 2 + LENS * side / far, self.horizon + LENS * (h - up) / far, far

    # ---- drawing the room -------------------------------------------------
    def walls(self, s):
        cx, cz, h, yaw = self.view
        fx, fz = math.sin(yaw), -math.cos(yaw)
        for u in range(0, W, 2):
            off = (u + 1 - W / 2) / LENS
            dx, dz = fx - fz * off, fz + fx * off
            hits = []
            if dz < 0:
                hits.append(((Z0 - cz) / dz, "back"))
            elif dz > 0:
                hits.append(((self.end - cz) / dz, "front"))
            if dx < 0:
                hits.append(((X0 - cx) / dx, "left"))
            elif dx > 0:
                hits.append(((X1 - cx) / dx, "right"))
            hits = [hit for hit in hits if hit[0] > 1]
            if not hits:
                continue
            t, name = min(hits)
            image = self.room.walls[name]
            along = cx + t * dx - X0 if name in ("back", "front") else cz + t * dz - Z0
            tu = int(along / (X1 - X0) * image.get_width()) % image.get_width()
            top, foot = self.horizon - LENS * (TALL - h) / t, self.horizon + LENS * h / t
            tall = foot - top
            y0, y1 = max(0.0, top), min(float(H), foot)
            if y1 - y0 < 1 or tall <= 0:
                continue
            v0 = int((y0 - top) / tall * image.get_height())
            v1 = max(v0 + 1, int(math.ceil((y1 - top) / tall * image.get_height())))
            v1 = min(v1, image.get_height())
            v0 = min(v0, v1 - 1)
            column = image.subsurface((tu, v0, 1, v1 - v0))
            s.blit(pygame.transform.scale(column, (2, int(y1 - y0) + 1)), (u, int(y0)))

    def ground(self, s):
        cx, cz, h, yaw = self.view
        outside = self.deep and cz > self.end - 8       # the patio has deck all round
        plan, turned = self.room.turn(yaw, outside)
        middle = self.room.under(outside)[1]
        ox, oz = cx - middle[0], cz - middle[1]
        px = plan.get_width() / 2 + ox * math.cos(turned) + oz * math.sin(turned)
        pz = plan.get_height() / 2 - ox * math.sin(turned) + oz * math.cos(turned)
        for y in range(max(0, int(self.horizon) + 2), H, 2):
            far = h * LENS / (y + 1 - self.horizon)
            if far > 900:
                continue
            wide = max(2, round(W * far / LENS))
            strip = pygame.Surface((wide, 1), pygame.SRCALPHA)
            strip.blit(plan, (-round(px - wide / 2), -round(pz - far)))
            s.blit(pygame.transform.scale(strip, (W, 2)), (0, y))

    def counter(self, s):
        """A solid block you walk round: a top, two long sides and two ends, a column of the view at a time."""
        cx, cz, h, yaw = self.view
        fx, fz = math.sin(yaw), -math.cos(yaw)
        z0, z1 = COUNTER_BACK, COUNTER_FRONT
        seen = None                                     # which side the last column showed, to ink the corners
        for u in range(0, W, 2):
            off = (u + 1 - W / 2) / LENS
            dx, dz = fx - fz * off, fz + fx * off
            near, away, face = -1e9, 1e9, None          # where this ray goes into the block and comes out
            for o, d, low, high, name in ((cx, dx, *COUNTER_X, "end"), (cz, dz, z0, z1, "long")):
                if abs(d) < 1e-9:
                    if not low <= o <= high:
                        away = -1e9
                    continue
                a, b = sorted(((low - o) / d, (high - o) / d))
                if a > near:
                    near, face = a, name
                away = min(away, b)
            if near > away or away <= 4:
                seen = None
                continue
            if h > COUNTER_HIGH:                        # its top, from the far edge to the near one
                back = self.horizon + LENS * (h - COUNTER_HIGH) / away
                front = self.horizon + LENS * (h - COUNTER_HIGH) / max(near, 4)
                y0, y1 = int(min(H, max(0, back))), int(min(H, max(0, front)))
                x = cx + (max(near, 4) + away) / 2 * dx
                s.fill((202, 148, 88) if x // 34 % 2 else (214, 162, 98), (u, y0, 2, y1 - y0))
                s.fill(INK, (u, int(max(-2, min(H, back))), 2, 2))
            if near <= 4:                               # the camera is right in it
                continue
            foot = self.horizon + LENS * h / near
            top = self.horizon + LENS * (h - COUNTER_HIGH) / near
            x, z = cx + near * dx, cz + near * dz
            along = int(x - (COUNTER_X[1] - bakecase.WIDE))
            if face == "long" and 0 <= along < bakecase.WIDE and cz > z1:   # the bakery case, seen from the front
                goods = bakecase.picture(bakecase.FULL if self.shown else self.app.chef.stock)
                case = smash.broken_case(goods) if self.mayhem.case else goods
                column = case.subsurface((along, 0, 1, bakecase.HIGH))
                s.blit(pygame.transform.scale(column, (2, max(1, int(foot) - int(top)))), (u, int(top)))
            else:
                if face == "long":
                    board = (104, 62, 40) if x // 22 % 2 else (90, 52, 34)
                else:                                   # the ends catch less light
                    board = (78, 46, 32) if z // 9 % 2 else (68, 40, 28)
                for high, deep, colour in ((COUNTER_HIGH, COUNTER_HIGH, board), (COUNTER_HIGH, 8, (176, 122, 72)),
                                           (COUNTER_HIGH, 3, (222, 170, 104)), (5, 5, (50, 30, 24))):
                    edge = self.horizon + LENS * (h - high) / near
                    bottom = foot if deep == COUNTER_HIGH or high == 5 else edge + LENS * deep / near
                    s.fill(colour, (u, int(edge), 2, max(1, int(bottom) - int(edge))))
            if face != seen:                            # a corner
                s.fill(INK, (u, int(top), 2, max(1, int(foot) - int(top))))
            seen = face

    def glow(self, s, x, z, up, size, colour):
        at = self.project(x, z, up)
        if not at or at[2] < 30:
            return
        radius = min(160, max(4, int(LENS * size / at[2]) // 4 * 4))
        if (radius, colour) not in self.glows:
            if len(self.glows) > 200:
                self.glows.clear()
            g = pygame.Surface((radius * 2, radius * 2))
            for i in range(radius, 0, -max(1, radius // 14)):
                pygame.draw.circle(g, [int(c * (1 - i / radius) ** 1.6) for c in colour], (radius, radius), i)
            self.glows[radius, colour] = g
        s.blit(self.glows[radius, colour], (int(at[0]) - radius, int(at[1]) - radius), special_flags=pygame.BLEND_RGB_ADD)

    # ---- the things in it -------------------------------------------------
    def things(self):
        """[(x, z, [(dx, up, image, height)])], and [(x, z, up, emote, words)] to say over heads."""
        app, tick = self.app, self.app.tick
        pieces, styles, _, _ = self.cafe()
        out, says = [], []

        def part(sprite, per, dx=0, up=0):
            image = hd.made(*sprite) if isinstance(sprite, tuple) else sprite
            return dx, up, image, image.get_height() / per * UNIT

        folk = self.folk = {}
        self.mine = None
        hurt = self.brawl.hurt
        startled = []

        real = {}           # key -> True for those met by passing
        self.marked = []

        def marker(x, z, body):
            """The handheld just over what is really drawn of someone, whatever the empty space above."""
            _, up, image, height = body
            top = up + height * (1 - image.get_bounding_rect().top / image.get_height())
            mark = part(hd.made(*hd.handheld_mark()), 34, up=top + 1 + tick // 8 % 2 * 2)
            self.marked.append((x, z, mark[1] + mark[3] + 3))         # words go above this
            return mark

        def person(x, z, look, up=0, key=None, who=None, **how):
            if key and app.met(who or key):
                real[key] = True
            if key:
                keep = {k: v for k, v in how.items() if k in ("apron", "cap", "cat")}
                folk[key] = {"x": x, "z": z, "look": look, "how": keep}
                if key in hurt:
                    return                      # drawn where the punch left them
                if self.brawl.shock and not self.brawl.shock % 40 < 8:
                    startled.append((key, x, z))
                    how = dict(how, mood="wow")
                if self.mayhem.alarm:
                    how = dict(how, mood="wow")
                if key in self.bonked:
                    ago, _, (_, _, mood) = self.bonked[key]
                    how = dict(how, mood="wow" if ago < 10 else mood)
            if key == "waitress" and self.petting:
                how = dict(how, mood=pat.face(self.petting[1], self.petting[0]), step=0, back=False)
            if key == "waitress" and self.leaving:          # waving you off
                how = dict(how, arm=self.app.tick // 6 % 2, mood="happy", step=0, back=False)
            if key == chef.KEY:
                image = kitchen_hat(hd.made(*hd.figure(look, **how)))
                body = part(image, 27, up=up)
            else:
                body = part(hd.figure(look, **how), 27, up=up)
            if key:
                folk[key]["top"] = up + body[3]             # where the top of their head is
                if key in self.bonked:
                    ago = self.bonked[key][0]
                    image = bonk.squish(body[2], ago)
                    body = body[0], up, image, body[3] * image.get_height() / body[2].get_height()
                elif key == "waitress" and self.petting:
                    body = body[0], up, pat.nuzzle(body[2], self.petting[0]), body[3]
                elif key == "waitress" and self.floor() and self.app.floor.bowing() is not None:
                    body = body[0], up, pat.bow(body[2], round(self.app.floor.bowing() * 6) / 6), body[3]
            parts = [body]
            if key in real:                     # someone real: the handheld over their head
                parts.append(marker(x, z, body))
            out.append((x, z, parts))

        own = not self.shown
        service = app.floor if own and app.hd_on() else None
        said = service.words() if service else {}
        near = (self.x, self.z) if self.mode != "free" else (-999, -999)
        seats = app.cafe.seats() if own else []
        sitting = app.sitting(len(seats)) if own else {}
        occupants = {seats[n]: g for n, g in sitting.items()}
        busy = service.busy() if service else set()

        self.free_chairs = []
        number = {seat: n for n, seat in enumerate(seats)}
        table = -1
        for i, p in enumerate(pieces):
            kind = p["kind"]
            if kind in state.RUGS:
                continue
            if state.ITEMS[kind][6] != "tables":
                size = {"jukebox": 15, "shelf": 19, "palm": 18, "arcade": 15, "aquarium": 16, "fireplace": 15,
                        "telescope": 16, "pine": 15, "parasol": 16, "scarecrow": 15, "surfboard": 17,
                        "gelato": 16}.get(kind, 17)
                back = p["y"] + state.layer(kind) * .5 if p["y"] < COUNTER_Z else p["y"]     # plants in front
                out.append(self.stood(kind, p["x"], back, part(hd.decor(kind, p["paint"], styles["lights"]), size),
                                      turn=p.get("turn")))
                continue
            top = hd.made(*hd.table(kind, p["paint"]))
            parts = [part(hd.candle(), 30, up=33), part(hd.treat(i % 3), 28, 14, 31)]
            mine = bool(self.seat) and abs(self.seat[0] - p["x"]) < 60 and abs(self.seat[1] - p["y"]) < 30
            parts.append(part(hd.bell(), 29, *self.swung(mine, 6)))
            table += 1
            if table not in self.mayhem.taken:
                parts.append(part(hd.cup(), 28, -13, 32))
            for n, side in enumerate((-1, 1)):
                sx = p["x"] + side * hd.SEAT * UNIT * .72
                out.append((sx, p["y"] - 4, solid.Chair(self, sx, p["y"] - 4, art.CHAIRS[styles["chairs"]], (-side, 0))))
                g = occupants.get((i, side))
                if not g:
                    if (i, side) in number and number[i, side] != app.my_seat:
                        self.free_chairs.append((number[i, side], sx, p["y"] - 4, side))
                    mine = self.seat and number.get((i, side)) == app.my_seat and service.served.get(floor.YOU)
                    if mine:
                        sprite = hd.served(mine)
                        parts.append(part(sprite, 28, side * 14, 33))
                    continue
                up = service and (service.outside(g["id"]) or service.guest_at(g["id"]) or service.errand_at(g["id"]))
                if up and g["id"] not in hurt:
                    continue
                person(sx, p["y"] - 1, avatar.of(g), up=8, key=g["id"], sit=True, device=int(g["id"][-1], 16) % 4 != 3,
                       mood="happy" if g["id"] in busy else "")
                if g["id"] in said:
                    says.append((sx, p["y"], 68) + said[g["id"]])
                served = service and g["id"] not in busy and service.served.get(g["id"])
                if served:
                    sprite = hd.served(served)
                    parts.append(part(sprite, 28, side * 14, 33))
            out.append((p["x"], p["y"], solid.Table(self, p["x"], p["y"], top, kind, parts)))

        # behind the counter
        if self.shown:
            person(*STAFF_AT[0], avatar.of(self.guest), key="barista", who=self.guest["id"], apron=hd.APRON, mood="happy")
        elif app.cafe.data["staff"] == "npc":
            person(*STAFF_AT[0], hd.BARISTA, key="barista", apron=hd.APRON, arm=1 if tick % 120 < 50 else 0)
        else:
            for n, (at, g) in enumerate(zip(STAFF_AT, app.staff())):
                person(*at, avatar.of(g), key=f"staff{n}" if n else "barista", who=g["id"], apron=hd.APRON)
        cook = app.chef
        if own and app.hd_on() and cook.room == "cafe":         # out front with a tray
            cz = self.depth(cook.z)
            person(cook.x, cz, kitchen.CHEF, key=chef.KEY, apron=kitchen.WHITES, mood="happy",
                   step=1 + tick // 5 % 2 if cook.walking else 0, arm=1 if cook.carrying else tick // 16 % 2,
                   back=cook.walking and self.away(chef.KEY, cook.x, cz))
            for n, item in enumerate(cook.tray if chef.KEY not in hurt else []):
                out.append((cook.x + 16, cz + 1, [part(menucard.icon(item), 34, up=24 + n * 7)]))
            if cook.words() and chef.KEY not in hurt:
                says.append((cook.x, cz, 78, None, cook.words()))
        if "barista" in said and "barista" not in hurt:
            says.append(STAFF_AT[0] + (58,) + said["barista"])

        if service:
            x, z = service.waitress
            z = self.depth(z)
            if self.leaving:                    # she comes down the aisle to see you off
                x, z = 320.0, self.depth(215.0)
            person(x, z, hd.WAITRESS, key="waitress", apron=hd.WAITRESS_APRON, cat=hd.CAT, step=1 + tick // 4 % 2 if service.walking() else 0,
                   arm=1 if service.carrying() else 0, mood="closed" if tick % 130 < 4 else "sweet",
                   back=self.away("waitress", x, z) and service.walking())
            item = service.carrying()
            if item and "waitress" not in hurt:
                sprite = hd.served(item)
                out.append((x + 14, z + 1, [part(sprite, 26, up=26)]))
            if "waitress" in hurt:
                pass
            elif "waitress" in said:
                says.append((x, z, 68) + said["waitress"])
            elif not service.job and math.dist(near, (x, z)) < 90:
                says.append((x, z, 68, None, floor.CHEER[tick // 150 % len(floor.CHEER)]))
            for g in sitting.values():
                at = service.guest_at(g["id"])
                errand = service.errand_at(g["id"])
                at = at and (at[0], self.depth(at[1]), *at[2:])
                errand = errand and (errand[0], self.depth(errand[1]), *errand[2:])
                if at:
                    person(at[0], at[1], avatar.of(g), key=g["id"], step=1 + tick // 5 % 2, mood="happy",
                           back=self.away(g["id"], at[0], at[1]))
                    if g["id"] in said:
                        says.append((at[0], at[1], 68) + said[g["id"]])
                elif errand:
                    person(errand[0], errand[1], avatar.of(g), key=g["id"], step=1 + tick // 5 % 2 if errand[2] else 0,
                           back=self.away(g["id"], errand[0], errand[1]) and errand[2])
                    if errand[3] or errand[4]:
                        says.append((errand[0], errand[1], 68, errand[3], errand[4]))

        if own:                             # the door, the doorman and whoever is waiting
            greeting = bool(service and set(service.entering) - service.returning)
            doorman = DOORMAN_AT[0], self.depth(DOORMAN_AT[1])
            shift = app.shift
            if shift.at is None:
                look, cap = hd.DOORMEN[shift.on]
                person(*doorman, look, key="doorman", cap=cap, mood="fierce", crossed=True,
                       nod=2 if greeting and tick // 7 % 2 else 0)
            else:                           # the handover: one walks in, one walks out
                spots = shift.where(doorman, (door.AT[0] - 30, self.depth(door.AT[1]) - 16))
                said_now = shift.says()
                for who, n, key in (("tired", shift.on, "doorman"), ("relief", 1 - shift.on, None)):
                    wx, wz, walking = spots[who]
                    look, cap = hd.DOORMEN[n]
                    laughing = said_now and said_now[1].startswith("HA")
                    person(wx, wz, look, key=key, cap=cap, step=1 + tick // 5 % 2 if walking else 0,
                           mood="happy" if who == "relief" and laughing else "")
                    if said_now and said_now[0] == who:
                        says.insert(0, (wx, wz, 68, None, said_now[1]))
            if "doorman" not in hurt and not greeting and shift.at is None and math.dist(near, doorman) < 80:
                says.append(doorman + (68, None, "WHAT? KEEP MOVING."))
            for n, g in enumerate(app.guests.at_gate()[:6]):
                person(420 + n * 34, self.depth(DOOR_GATE + 14), avatar.of(g), key=g["id"])
        for key, (ago, _, (emote, words, _)) in self.bonked.items():
            who = folk.get(key)
            if who and key not in hurt:
                says[:] = [line for line in says if (line[0], line[1]) != (who["x"], who["z"])]
                if ago < 14:                            # seeing stars first, then the complaint
                    says.insert(0, (who["x"], who["z"], who["top"] + 6, "spark", None))
                else:
                    says.insert(0, (who["x"], who["z"], who["top"] + 6, emote, words))
        if self.petting and "top" in folk.get("waitress", {}):      # not if she was just knocked over
            who, (t, (words, _, emote)) = folk["waitress"], self.petting
            says[:] = [line for line in says if (line[0], line[1]) != (who["x"], who["z"])]
            says.insert(0, (who["x"], who["z"], who["top"] + 8, None, "PURRRR~" if t < pat.PURR_FOR else words))
            if t >= pat.PURR_FOR:
                says.insert(1, (who["x"], who["z"], who["top"] + 34, emote, None))
        for key, state_ in hurt.items():
            image, up = self.pose(state_)
            parts = [part(image, 27, up=up)]
            if key in real:
                parts.append(marker(state_["x"], state_["z"], parts[0]))
            out.append((state_["x"], state_["z"], parts))
            phase = state_["phase"]
            words = state_["cry"] if phase == "reel" else self.brawl.line(key, state_) if phase == "upset" else None
            if words:
                says.insert(0, (state_["x"], state_["z"], 70, None, words))
        if self.brawl.shock:            # someone nearby has something to say about it
            for key, x, z in startled:
                if key in punch.STOP and self.brawl.shock < 30:
                    says.append((x, z, 70, None, punch.STOP[key]))
                else:
                    says.append((x, z, 66, "bang", None))
        if self.seat:
            if self.customer and self.chew and self.left > 0:
                says.insert(0, (self.x, self.z, 66, None, eat.words(self.meal, self.left)))
            elif self.mmm:
                says.insert(0, (self.x, self.z, 66, "heart", "MMM, DELICIOUS!"))
            elif floor.YOU in said:
                says.insert(0, (self.x, self.z, 66) + said[floor.YOU])
        if self.mode == "third" and self.seat:
            person(self.x, self.z, self.me(), up=8, sit=True, back=True)
        elif self.mode == "third":
            # the camera follows from behind, unless you are walking back towards it
            body = self.hopper
            step = 1 if body.air else 1 + self.walked // 4 % 2 if self.moving else 0
            person(self.x, self.z, self.me(), up=body.up, step=step,
                   arm=1 if body.air or self.brawl.swing is not None else 0, back=not self.toward)
            # tall while rising, squat for a moment on landing
            tall = 1.08 if body.air and body.rise > 0 else 1 - body.squash * .035
            dx, up, image, high = out[-1][2][0]
            out[-1][2][0] = dx, up, image, high * tall
            self.mine = out[-1]
        return out, says

    def pose(self, s):
        """(sprite, height off the floor) for someone who has been hit."""
        who, t, phase = s["who"], s["t"], s["phase"]
        look, how = who["look"], who["how"]
        if phase == "reel":             # head snapped back, arms up
            image = hd.made(*hd.figure(look, mood="wow", arm=1, **how))
            return pygame.transform.rotate(image, (1 - t / punch.REEL) * 24 * (1 if s["push"][0] <= 0 else -1)), 0
        if phase == "down":             # over, flat for a while, then pushing back up
            image = hd.made(*hd.figure(look, sad=True, **how))
            lean = min(1.0, t / 8, (punch.DOWN - t) / 10)
            return pygame.transform.rotate(image, 90 * max(0.0, lean)), 0
        if phase == "upset":            # a hand to the face, then squaring up or shrinking away
            angry = who["how"].get("cap") or (who["how"].get("apron") and not who["how"].get("cat"))
            image = hd.made(*hd.figure(look, arm=1 if t < 22 else 0, sad=t < 22 or not angry,
                                       mood="fierce" if angry and t >= 22 else "", **how))
            return image, 0
        away = self.away(("hurt", id(who)), s["x"], s["z"])
        return hd.made(*hd.figure(look, step=1 + self.app.tick // 5 % 2, back=away, **how)), 0

    def fist(self, s):
        """Your punch, and the flash where it lands."""
        swing, hit = self.brawl.swing, self.brawl.impact
        if swing is not None and self.mode != "free":
            out = math.sin(math.pi * min(1.0, swing / punch.SWING))
            skin = avatar.SKINS[self.me()["skin"]]
            top = avatar.CLOTHES[self.me()["top"]]
            side = self.brawl.hand              # which fist
            if self.mode == "first":            # your own arm, up from the bottom of the view
                hand = (W / 2 + side * (W * .24 - out * W * .22), H + 40 - out * H * .5)
                shoulder = (W / 2 + side * W * .38, H + 70)
                pygame.draw.line(s, INK, shoulder, hand, 42)
                pygame.draw.line(s, top, shoulder, hand, 34)
                size = 26 + out * 8
            else:
                at = self.project(self.x, self.z, 34)
                if not at:
                    return
                way = -1 if self.toward else 1
                hand = (at[0] + side * way * (26 - out * 14), at[1] - way * out * 46)
                size = 9 + out * 4
            box = pygame.Rect(0, 0, size * 1.5, size * 1.2)
            box.center = hand
            pygame.draw.rect(s, INK, box.inflate(6, 6), border_radius=int(size * .4))
            pygame.draw.rect(s, skin, box, border_radius=int(size * .35))
            for n in range(1, 4):
                x = box.x + box.w * n / 4
                pygame.draw.line(s, avatar.mul(skin, .7), (x, box.y + 2), (x, box.y + box.h * .5), 3)
        eating = self.seat and self.mode != "third" and not self.app.floor.waiting_on_you()
        if eating:                          # the edge of your own table
            pygame.draw.ellipse(s, INK, (W // 2 - 190, H - 92, 380, 150))
            pygame.draw.ellipse(s, (122, 72, 46), (W // 2 - 186, H - 89, 372, 144))
            pygame.draw.ellipse(s, (150, 92, 56), (W // 2 - 164, H - 82, 328, 120))
            sprite = hd.made(*hd.bell())    # your bell, at your right hand; up in the air as you ring it
            big = pygame.transform.scale(sprite, (sprite.get_width() * 36 // sprite.get_height(), 36))
            shake = (7 if self.ringing // 4 % 2 else -7) if self.ringing else 0
            if self.ringing:
                big = pygame.transform.rotate(big, -shake * 3)
            s.blit(big, big.get_rect(midbottom=(W // 2 + 128 + shake, H - (130 if self.ringing else 66))))
        dish = eating and self.app.floor.served.get(floor.YOU)
        if self.customer and eating and (dish or self.mmm):      # your own, going down as you go
            close = eat.dish(dish or self.meal, self.left if dish else 0)
            s.blit(close, close.get_rect(midbottom=(W // 2, H - 56)))
        elif dish:
            sprite = hd.made(*(hd.served(dish)))
            big = pygame.transform.scale(sprite, (sprite.get_width() * 62 // sprite.get_height(), 62))
            s.blit(big, big.get_rect(midbottom=(W // 2, H - 62)))
        if hit:
            at = self.project(hit[0], hit[1], 46)
            if at:
                size = min(90, LENS * 24 / max(40, at[2])) * (1 - hit[2] / 10)
                for colour, k in ((INK, 1.2), ((255, 232, 110), 1.0), ((255, 255, 255), .5)):
                    pygame.draw.polygon(s, colour, [(at[0] + math.cos(i * math.pi / 8) * size * k * (1 if i % 2 else .45),
                                                     at[1] + math.sin(i * math.pi / 8) * size * k * (1 if i % 2 else .45))
                                                    for i in range(16)])

    def raise_up(self, things, mine):
        """Up on something: draw yourself after the table and chairs under your feet, not behind them."""
        under = [n for n, t in enumerate(things)
                 if t is not mine and math.hypot((t[0] - self.x) / 62, (t[1] - self.z) / 30) < 1]
        at = things.index(mine)
        if under and max(under) > at:
            things.insert(max(under) + 1, mine)
            del things[at]

    def stood(self, kind, x, z, part, left=80, right=560, turn=None):
        """A piece of decor as a thing to draw: boxy ones stand one way, the rest face you."""
        dx, up, image, tall = part
        if kind in state.ITEMS and state.ITEMS[kind][6] == "plants":
            return x, z, solid.Potted(self, x, z, image, tall, kind)
        if kind == "gifts":
            face = solid.facing(x, left, right) if turn is None else solid.FACES[turn]
            return x, z, solid.Parcels(self, x, z, face)
        if kind in solid.SOFAS:
            colour = image.get_at((image.get_width() // 2, int(image.get_height() * .66)))[:3]
            face = solid.facing(x, left, right) if turn is None else solid.FACES[turn]
            return x, z, solid.Sofa(self, x, z, colour, face, solid.SOFAS[kind][0])
        if kind not in solid.DEPTH:
            if turn and turn % 2:                       # flat or round: turning it mirrors it
                image = hd.made(("flipped", image), lambda: pygame.transform.flip(image, True, False))
            return x, z, [(dx, up, image, tall)]
        face = solid.facing(x, left, right) if turn is None else solid.FACES[turn]
        return x, z, solid.Box(self, x, z, image, tall, solid.DEPTH[kind], face)

    def put_things(self, s, x, z, parts):
        """What lies on a table, drawn once the table is."""
        RoamScreen.put(self, s, x, z, parts)

    def put(self, s, x, z, parts):
        if callable(parts):
            parts(s)
            return
        at = self.project(x, z)
        # whatever is right against the lens would hide the whole room, so it is left out
        near = 46 if self.mode != "third" else 30 if (x, z) == (self.x, self.z) else self.clear_to()
        if not at or at[2] < near or not -300 < at[0] < W + 300:
            return
        sx, foot, far = at
        mine = self.mode == "third" and (x, z) == (self.x, self.z)
        clear = 110 if mine and not self.seat and not self.hopper.up and self.someone_ahead() else 0     # see through yourself to who is there
        scale = LENS / far
        shade = int(255 * clamp(1.22 - far / 620, .5, 1))
        width = parts[0][2].get_width() * parts[0][3] / parts[0][2].get_height() * scale
        if mine and not self.seat:              # your shadow stays on whatever is under you
            under = max([high for high, over in self.ledges() if over(x, z) and self.hopper.up >= high - hop.STEP],
                        default=0)
            shade_at = foot - under * scale
            pygame.draw.ellipse(s, (26, 14, 20), (sx - width * .34, shade_at - width * .08, width * .68, width * .16))
        elif parts[0][1] == 0 and width > 4:
            pygame.draw.ellipse(s, (26, 14, 20), (sx - width * .38, foot - width * .09, width * .76, width * .18))
        for dx, up, image, tall in parts:
            h = int(tall * scale)
            w = int(image.get_width() * h / image.get_height())
            left, top = sx + dx * scale - w / 2, foot - up * scale - h
            if h < 2 or h > 1100 or left > W or left + w < 0 or top > H or top + h < 0:
                continue
            big = pygame.transform.scale(image, (w, h))
            big.fill((shade, int(shade * .95), int(shade * .9)), special_flags=pygame.BLEND_RGB_MULT)
            if clear:
                big.set_alpha(clear)
            s.blit(big, (int(left), int(top)))

    def weather(self, s):
        """Snow, petals or leaves going past the back windows."""
        season, rng = self.room.season, random.Random(5)
        holiday = clock.decorations()
        if holiday:
            for n, (left, right, top, bottom) in enumerate(self.room.windows):
                a, b = self.project(left, Z0 + 1, top), self.project(right, Z0 + 1, bottom)
                if a and b and a[2] > 40:
                    daylight.occasion(s, (a[0], a[1], b[0] - a[0], b[1] - a[1]), self.app.tick, holiday, self.room.phase, n)
            line = [self.project(X0 + (X1 - X0) * i / 6, Z0 + 3, TALL - 14) for i in range(7)]
            if all(line):
                daylight.garland(s, [p[:2] for p in line], self.app.tick, holiday)
        if season not in daylight.FALLING or season == "summer" and self.room.phase not in ("night", "sunset"):
            return
        for left, right, top, bottom in self.room.windows:
            for x, down, colour in daylight.falls(rng, self.app.tick, left + 2, 0, right - left - 6, top - bottom,
                                                  14 if season == "winter" else 6, season):
                at = self.project(x, Z0 + 1, top - down)
                if at and at[2] > 40:
                    daylight.flake(s, at[0], at[1], colour, season, self.app.tick)

    def sunbeams(self, s):
        """Shafts from the windows down to the floor, when the sun is up."""
        if self.room.phase == "night" or "sun" in clock.off:
            return
        sun, lean = daylight.SKIES[self.room.phase][3], daylight.SKIES[self.room.phase][4]
        light = pygame.Surface((W // 4, H // 4))
        for left, right, top, _ in self.room.windows:
            ends = [self.project(left, Z0 + 2, top), self.project(right, Z0 + 2, top),
                    self.project(right + lean * 110, Z0 + 190), self.project(left + lean * 110, Z0 + 190)]
            if not all(ends):
                continue
            shaft = pygame.Surface(light.get_size())
            pygame.draw.polygon(shaft, [c // 3 for c in sun], [(x / 4, y / 4) for x, y, _ in ends])
            light.blit(shaft, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        s.blit(pygame.transform.smoothscale(light, (W, H)), (0, 0), special_flags=pygame.BLEND_RGB_ADD)

    def someone_ahead(self):
        """Is there somebody just in front of you, near enough to reach?"""
        yaw = self.camera()[3]
        way = -1 if self.toward else 1
        fx, fz = math.sin(yaw) * way, -math.cos(yaw) * way
        for who in self.folk.values():
            far = math.hypot(who["x"] - self.x, who["z"] - self.z)
            if far <= punch.REACH and ((who["x"] - self.x) * fx + (who["z"] - self.z) * fz) > far * .35:
                return True
        return False

    def clear_to(self):
        """How far from the third-person camera things start to show: most of the way to you."""
        cx, cz = self.view[:2]
        return max(30, math.dist((cx, cz), (self.x, self.z)) * .62)

    def render(self):
        pieces, styles, _, _ = self.cafe()
        key = (clock.phase(), clock.season(), "sun" in clock.off, styles["walls"], styles.get("curtains"), styles["floors"], styles["lights"],
               tuple((p["kind"], p["x"], p["y"], p["paint"], p.get("turn")) for p in pieces))
        if key != self.room_of:
            self.room, self.room_of = Room(styles, pieces, self.end), key
            self.hang_front()
            if not self.shown:
                self.hang_door()
            if not self.guest and not self.shown:
                self.hang_calendar()
            for which, hit in self.mayhem.windows.items():
                self.crack(which, hit)
        hd.BIG_HEADS = self.app.cafe.cheat("bigheads")
        self.view = self.camera()
        s = self.picture
        s.fill((18, 10, 18))
        if self.deep:                   # floor colour under everything, so no crack shows the dark through
            boards = pygame.transform.average_color(self.room.floor, (X0 + 2, Z0 + 20, 40, 200))[:3]
            s.fill(tuple(c * 3 // 5 for c in boards), (0, max(0, int(self.horizon) + 2), W, H))
        self.room.blow(wind.step())
        self.walls(s)
        self.weather(s)
        self.ground(s)
        self.shards(s, True)
        self.shelves(s)
        dim = 0 if self.shown or self.lit else dimmer.level(self.app.cafe.data)
        things, says = self.things()
        things += wallshelf.floor_things(self)
        fx, fz = math.sin(self.view[3]), -math.cos(self.view[3])
        things.sort(key=lambda t: -((t[0] - self.view[0]) * fx + (t[1] - self.view[1]) * fz))
        cut = self.cut_away()
        if cut:                                   # whoever and whatever stands behind the counter goes with it
            hidden = lambda x, z: z < COUNTER_FRONT and COUNTER_X[0] - 20 < x < COUNTER_X[1] + 20
            things = [t for t in things if not hidden(t[0], t[1])]
            says = [t for t in says if not hidden(t[0], t[1])]
        front = self.view[1] > COUNTER_Z          # which side of the counter the camera is on
        high = self.mine if self.hopper.up >= hop.TABLE_TOP - hop.STEP else None
        if high:
            self.raise_up(things, high)
        behind = [t for t in things if (t[1] < COUNTER_Z) == front]
        ahead = [t for t in things if (t[1] < COUNTER_Z) != front]
        if high and high in behind and COUNTER_X[0] - 10 < self.x < COUNTER_X[1] + 10 and COUNTER_BACK - 2 <= self.z <= COUNTER_FRONT + 2:
            behind.remove(high)                 # stood on the counter, so drawn over it
            ahead.insert(0, high)
        for thing in behind:
            self.put(s, *thing)
        if not cut:
            self.counter(s)
        for thing in ahead:
            self.put(s, *thing)
        lamp = hd.LAMPS[styles["lights"]]
        for p in pieces:
            if state.ITEMS[p["kind"]][6] == "tables":
                self.glow(s, p["x"], p["y"], 38, 26, (110, 66, 22))
        for x, z in ((180, self.depth(170)), (460, self.depth(170)), (320, self.depth(300))):
            self.glow(s, x, z, TALL - 20, 50, tuple(int(c * .4 * dimmer.LAMP[dim]) for c in lamp))
        self.sunbeams(s)
        if dim:                         # turned down: only the table candles stay warm
            s.fill(dimmer.tint(dim), special_flags=pygame.BLEND_RGB_MULT)
            k = dimmer.CANDLE[dim]
            for n, p in enumerate(p for p in pieces if state.ITEMS[p["kind"]][6] == "tables"):
                flicker = k * (.85 + .15 * ((self.app.tick // 3 + n * 5) % 7) / 6)
                self.glow(s, p["x"], p["y"], 40, 46, tuple(int(c * flicker) for c in (150, 84, 30)))
                self.glow(s, p["x"], p["y"], 40, 11, tuple(int(c * flicker) for c in (255, 196, 100)))
        self.shards(s, False)
        self.patting_hand(s)
        self.fist(s)
        self.thrown(s)
        if self.mayhem.flash:                                       # the crack of it
            s.scroll(4 if self.mayhem.flash % 2 else -4, 0)
        if self.brawl.impact and self.brawl.impact[2] < 4:          # a jolt
            s.scroll(5 if self.brawl.impact[2] % 2 else -5, 2)
        for band in (pygame.Rect(0, 0, W, 46), pygame.Rect(0, H - 34, W, 34)):     # soft edges, as a lens would
            piece = s.subsurface(band)
            small = pygame.transform.smoothscale(piece, (band.width // 3, band.height // 3))
            piece.blit(pygame.transform.smoothscale(small, band.size), (0, 0))
        return says

    shelf_room = "cafe"
    wall_shelves = True         # are there display shelves here to look up at?
    shelving = None             # a shelf's grid is open: which shelf, which place, which pot

    def shelves(self, s):
        if not (self.shown or self.guest):              # someone else's cafe has its own
            wallshelf.draw(self, s)

    def on_display(self):
        """(x, z, board height, pot) of each pot on this room's shelves, for things that fly."""
        if self.shown or self.guest or self.customer:
            return []
        return [(*wallshelf.spot(self, unit, cell), wallshelf.BOARD[self.shelf_room], pot)
                for (unit, cell), pot in wallshelf.placed(self.app.cafe.data, self.shelf_room).items()] + \
               [(p["floor"][1], p["floor"][2], 0, p) for p in wallshelf.on_floor(self.app.cafe.data, self.shelf_room)]

    lit = False         # BUILD keeps the lamps up, so the grid can be seen

    def unseen(self, x, z):
        """Is that place behind something solid enough to hide what is said there?"""
        return False

    def backdrop(self, scene):
        """Whatever lies beyond the room. Indoors, nothing does."""

    def draw(self, s):
        from cafe_screens import bubble
        self.s, self.buttons = s, []
        self.marked = []                        # (x, z, height) of each handheld drawn
        if self.shelving:
            return wallshelf.draw_grid(self, s)
        says = self.render()
        scene = self.app.scene_surface()
        self.backdrop(scene)
        if self.picture.get_flags() & pygame.SRCALPHA:      # something shows from behind it
            scene.blit(pygame.transform.scale(self.picture, scene.get_size()), (0, 0))
        else:
            pygame.transform.scale(self.picture, scene.get_size(), scene)
        scene.blit(*hd.layer("vignette"))
        s.fill((0, 0, 0, 0))
        art.behind = scene
        if self.leaving:                        # only the goodbyes now
            at = self.project(320.0, self.depth(215.0), 68)
            x, y = (at[0], at[1]) if at else (320, 160)
            bubble(s, int(clamp(x, 120, W - 120)), int(clamp(y, 80, H - 110)), None, self.parting)
            bubble(s, 470, H - 40, None, "DOORMAN: MIND THE STEP.")
            says = []
        if self.mayhem.alarm and not self.leaving:          # everyone has something to say
            cries = []
            for key, words in self.mayhem.cries.items():
                who = self.folk.get(key)
                if who and "top" in who:
                    cries.append((who["x"], who["z"], who["top"] + 8, None, words))
            says = sorted(cries, key=lambda c: c[1] != self.folk.get("waitress", {}).get("z")) or says
        placed = []                             # so that nobody's words cover anybody else's
        for x, z, up, emote, words in says[:4]:
            if self.unseen(x, z):               # no words through a wall
                continue
            up = max([up] + [high for mx, mz, high in self.marked if abs(mx - x) < 2 and abs(mz - z) < 2])
            at = self.project(x, z, up)
            if at and 24 < at[2] < 520 and -20 < at[0] < W + 20:
                wide = art.width(words or "") + 24
                bx, by = int(clamp(at[0], wide // 2, W - wide // 2)), int(clamp(at[1], 40, H - 60))
                crowded = lambda y: any(abs(bx - px) * 2 < wide + pw and abs(y - py) < 20 for px, py, pw in placed)
                # up first, then down; never a hunt that can go back and forth for ever
                tries = [by - 21 * n for n in range(8) if by - 21 * n >= 40] + [by + 21 * n for n in range(1, 9)]
                by = next((y for y in tries if not crowded(y)), by)
                placed.append((bx, by, wide))
                bubble(s, bx, by, emote, words)
        name = dict(MODES)[self.mode]
        self.button(8, 8, 172, name, TEAL, "view")
        if self.customer and self.seat and self.mode != "third" and (self.mmm or self.chew and self.left > 0):
            # your own thoughts would be behind the lens in these views, so they go just over the table
            bubble(s, 320, 244, None, "MMM, DELICIOUS!" if self.mmm else eat.words(self.meal, self.left))
        if self.customer:
            rect(s, W - 8 - art.width("CUSTOMER") - 16, 38, art.width("CUSTOMER") + 16, 20, INK, GOLD)
            center(s, W - 16 - art.width("CUSTOMER") // 2, 43, "CUSTOMER", GOLD)
            if self.since < 150 and not self.seat and self.floor():
                wx, wz = self.app.floor.waitress
                at = self.project(wx, self.depth(wz), 68)
                if at and 24 < at[2] < 520 and -20 < at[0] < W + 20:
                    bubble(s, int(at[0]), int(clamp(at[1], 80, H - 90)), None, "WELCOME IN! SIT ANYWHERE!")
        if self.guest:
            who = "A VISITOR" if self.app.me.rule("hide_names") else self.guest["name"][:16]
            label = "".join(c if c in art.FONT else "?" for c in f"{who}'S CAFE")
            rect(s, 320 - art.width(label) // 2 - 8, 8, art.width(label) + 16, 20, INK, GOLD)
            center(s, 320, 13, label, GOLD)
        from cafe_screens import wall_clock
        wall_clock(self.app, s, 320, 32 if self.guest else 8)
        hint = f"MOVE: STICK OR ARROWS   JUMP: {self.app.button_name('a')}   " + self.way
        if self.may_punch():
            a, x, l, r = (self.app.button_name(n) for n in "axlr")
            hint = f"MOVE: STICK OR ARROWS   JUMP: {a}   PUNCH: {x}, {l}, {r}   " + self.way
        if isinstance(self.mayhem.held, dict) and self.offers():     # one of your pots: X is its first offer
            a, x = (self.app.button_name(n) for n in "ax")
            hint = f"MOVE: STICK OR ARROWS   JUMP: {a}   {x}: {self.offers()[0][0]}   " + self.way
        if wallshelf.wants_look(self):
            how = "R" if self.app.pad_kind() == "keyboard" else "RIGHT STICK UP"
            hint = f"MOVE: STICK OR ARROWS   LOOK UP AT THE SHELF TO PLACE A POT: {how}"
        if self.mode == "free":
            up, down = self.app.button_name("r"), self.app.button_name("l")
            keys = self.app.pad_kind() == "keyboard"
            moves = "MOVE: ARROWS  TURN: A D" if keys else "MOVE: STICK  LOOK: R STICK"
            level = "M" if keys else buttonmap.names(self.app.pad_kind())["rs"].replace(" CLICK", "")
            hint = f"{moves}  UP: {up}  DOWN: {down}  LEVEL: {level}"
            if art.width(f"{hint}  {self.way}") < 624:          # long button names leave no room
                hint += f"  {self.way}"
        if self.leaving:
            hint = f"SEE YOU SOON!   {self.app.button_name('b')}: GO NOW"
        if self.picking:
            hint = f"{'ARROWS' if self.app.pad_kind() == 'keyboard' else 'D-PAD'}: CHOOSE   {self.app.button_name('a')}: PRESS IT   MOVE TO CARRY ON"
        if self.seat:
            waiting = self.ordered()
            if self.app.floor.waiting_on_you():
                hint = f"HOW DO YOU THANK HER?   {self.app.button_name('b')}: STAND UP"
            elif waiting:
                hint = f"{waiting} IS ON ITS WAY   {self.app.button_name('b')}: STAND UP"
            elif self.called():
                hint = f"SHE HEARD YOUR BELL   {self.app.button_name('b')}: STAND UP"
            else:
                hint = f"PICK AND PRESS {self.app.button_name('a')}, OR CLICK   {self.app.button_name('b')}: STAND UP"
        # long button names (PlayStation's) can run off both ends: say it in fewer words
        for long, short in (("STICK OR ARROWS", "STICK"), ("   ", "  "), ("MOVE: STICK  ", "")):
            if art.width(hint) <= 624:
                break
            hint = hint.replace(long, short)
        for label, colour, name, arg, x, y, w in self.seat_buttons():
            self.button(x, y, w, label, colour, name, arg, ink=INK if colour == GOLD else WHITE)
        if self.holding_card():
            menucard.draw(self, s, self.app.me.cafe_name(), self.app.cafe.data["wallet"])
            self.button(245, 340, 150, "PUT IT DOWN", BTN, "card", h=22)
        self.corner_buttons()
        offer = tuple(b[1:] for b in self.buttons[2:]) if self.seat else ()
        if offer != self.offer:                         # new choices: start on the first of them
            if offer and self.offer and not self.acted and self.since - self.drawn_at <= 2:   # not by you
                self.swapped_at = self.since
            self.offer, self.focus = offer, 2
        lit = None if self.seat else self.first_offer()
        if lit != self.lit:
            self.lit_was, self.lit, self.lit_at = self.lit, lit, self.since
        self.drawn_at, self.acted = self.since, False
        context = () if self.seat else tuple(b[1] for b in self.buttons[1:])
        if context != self.context:                     # what you had picked may be gone
            self.context, self.picking = context, False
        if offer or self.picking:
            self.outline()
        rect(s, 320 - art.width(hint) // 2 - 8, H - 22, art.width(hint) + 16, 18, INK, BTN)
        center(s, 320, H - 17, hint, CREAM if art.width(hint) < 620 else WHITE)
        if self.asking:
            self.ask_at_door(s)
        if self.drag:
            pygame.draw.circle(s, ROSE, (int(self.drag[0]), int(self.drag[1])), 3)


# the kitchen builds on this module, so it is brought in last
import kitchen  # noqa: E402
from kitchen import hat as kitchen_hat  # noqa: E402
