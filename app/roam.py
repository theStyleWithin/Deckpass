"""Walk or fly around the cafe while it carries on: first person, third person or a free camera.

Still HD-2D: a real room in perspective (your own floor, walls and curtains), with the people and
furniture as flat pixel sprites standing in it. It draws with pygame alone.

Places are game points, as the cafe uses them: x across (0 to 640), z towards the door.
"""
import math

import pygame

import art
import avatar
import floor
import hd
import looks
import state
from art import BTN, CREAM, GOLD, INK, ROSE, TEAL, WHITE, WOOD, center, rect
from ui import View

W, H = 640, 400                 # the picture, before it is doubled
LENS = 430.0
UNIT = 36.0                     # game points in one unit of the painted room
X0, X1, Z0, Z1 = 30, 610, 50, 420
TALL = 180                      # wall height
FLOOR_DEEP = 520                # the floor runs on a little past the door
COUNTER_Z, COUNTER_X, COUNTER_HIGH = 92, (240, 400), 40
TURN = math.radians(1.5)        # the floor is turned in steps this big
MODES = (("third", "THIRD PERSON"), ("first", "FIRST PERSON"), ("free", "FREE CAMERA"))
EYES = 58                       # how high you see from in first person
PACE, SWING = 4.6, 0.065        # walking and turning, a frame
DOORMAN_AT, DOOR_GATE = (376, 362), 396
STAFF_AT = ((250, 76), (390, 76), (320, 70))
BEHIND, UP = 170, 108           # where the camera follows you from in third person


def clamp(v, low, high):
    return max(low, min(high, v))


class Room:
    """The parts of the picture that only change when the cafe's look does."""

    def __init__(self, styles, pieces):
        wall = hd.layer(f"wall_{styles['walls']}")[0].copy()
        if styles.get("curtains", "none") != "none":
            image, at = hd.layer(f"curtain_{styles['curtains']}")
            wall.blit(image, at)
        high = wall.get_height()
        while high > 100 and sum(pygame.transform.average_color(wall, (0, high - 4, wall.get_width(), 4))[:3]) < 75:
            high -= 4                   # leave off the dark foot the counter normally hides
        wall = pygame.transform.smoothscale(wall.subsurface((0, 0, wall.get_width(), high)), (640, 200))
        self.walls = {}
        for name, shade in (("back", 255), ("left", 180), ("right", 160), ("front", 110)):
            self.walls[name] = wall.copy()
            self.walls[name].fill((shade, shade, shade), special_flags=pygame.BLEND_RGB_MULT)
        self.floor = self._floor(styles, pieces)
        self.turned = {}

    def _floor(self, styles, pieces):
        """A plan of the floor, unrolled from the painted one so the boards or tiles match."""
        painted, offset = hd.layer(f"floor_{styles['floors']}")
        plan = pygame.Surface((640, FLOOR_DEEP), pygame.SRCALPHA)
        left, right = hd.across(X0, hd.WIDE), hd.across(X1, hd.WIDE)
        cut = pygame.Rect(max(0, int(left)), 0, 0, 1)
        cut.width = min(painted.get_width(), int(right)) - cut.x
        for z in range(Z0, FLOOR_DEEP):
            cut.y = clamp(int(hd.project(0, 0, hd.depth_of(z))[1]) - offset[1], 0, painted.get_height() - 1)
            plan.blit(pygame.transform.scale(painted.subsurface(cut), (X1 - X0, 1)), (X0, z))
        mat = hd.made(*hd.mat())
        for p in pieces:
            if p["kind"] in state.RUGS:
                image = hd.made(*hd.decor(p["kind"], p["paint"], styles["lights"]))
                plan.blit(pygame.transform.scale(image, (100, 62)), (p["x"] - 50, p["y"] - 31))
            elif state.ITEMS[p["kind"]][6] == "tables":
                plan.blit(pygame.transform.scale(mat, (112, 64)), (p["x"] - 56, p["y"] - 30))
        glow = pygame.Surface((640, FLOOR_DEEP))
        for p in pieces:
            if state.ITEMS[p["kind"]][6] == "tables":
                for i in range(12, 0, -1):
                    pygame.draw.ellipse(glow, [int(c * (13 - i) / 16) for c in (70, 40, 14)],
                                        (p["x"] - i * 6, p["y"] - i * 4, i * 12, i * 8))
        plan.blit(glow, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        return plan

    def turn(self, yaw):
        step = round(yaw / TURN) % round(math.tau / TURN)
        if step not in self.turned:
            if len(self.turned) > 60:
                self.turned.clear()
            self.turned[step] = pygame.transform.rotate(self.floor, math.degrees(step * TURN))
        return self.turned[step], step * TURN


class RoamScreen(View):
    def __init__(self, app, back, guest=None):
        """guest: whose cafe you are visiting, or None for your own."""
        super().__init__()
        self.app, self.back, self.guest = app, back, guest
        self.shown = state.unpack(guest.get("cafe")) if guest else None
        self.mode = "third"
        self.x, self.z, self.yaw, self.horizon = 320.0, 340.0, 0.0, 112.0
        self.height = 110.0                     # of the free camera
        self.walked, self.moving, self.toward = 0, False, False
        self.drag = None
        self.room, self.room_of = None, None
        self.picture = pygame.Surface((W, H))
        self.glows = {}
        self.seen = {}                          # who was where, to tell who is walking away

    # ---- what is in the cafe ----------------------------------------------
    def cafe(self):
        """(pieces, styles, counter level, gear)"""
        if self.shown:
            return self.shown["pieces"], self.shown["styles"], self.shown["counter"], self.shown["gear"]
        cafe = self.app.cafe
        styles = cafe.data["styles"]
        if cafe.cheat("disco"):
            lamps = list(art.LIGHTS)
            styles = dict(styles, lights=lamps[self.app.tick // 15 % len(lamps)])
        return cafe.pieces, styles, cafe.data["counter"], cafe.data["gear"]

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
    def move(self, dx, dy):
        """The D-pad and arrows walk you about (read in step), so they pick no buttons here."""

    def controls(self):
        """(forward, sideways, turn, look up or down, rise), each from -1 to 1."""
        keys = pygame.key.get_pressed()
        forward = (keys[pygame.K_w] or keys[pygame.K_UP]) - (keys[pygame.K_s] or keys[pygame.K_DOWN])
        side = keys[pygame.K_d] - keys[pygame.K_a]
        turn = keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]
        tilt = keys[pygame.K_f] - keys[pygame.K_r]
        rise = keys[pygame.K_e] - keys[pygame.K_q]
        for pad in self.app.pads.values():
            def axis(which):
                v = pad.get_axis(which) / 32767
                return v if abs(v) > .25 else 0
            forward += pad.get_button(pygame.CONTROLLER_BUTTON_DPAD_UP) - pad.get_button(pygame.CONTROLLER_BUTTON_DPAD_DOWN)
            turn += pad.get_button(pygame.CONTROLLER_BUTTON_DPAD_RIGHT) - pad.get_button(pygame.CONTROLLER_BUTTON_DPAD_LEFT)
            forward -= axis(pygame.CONTROLLER_AXIS_LEFTY)
            side += axis(pygame.CONTROLLER_AXIS_LEFTX)
            turn += axis(pygame.CONTROLLER_AXIS_RIGHTX)
            tilt += axis(pygame.CONTROLLER_AXIS_RIGHTY)
            rise += pad.get_button(pygame.CONTROLLER_BUTTON_RIGHTSHOULDER) - pad.get_button(pygame.CONTROLLER_BUTTON_LEFTSHOULDER)
        return tuple(clamp(v, -1, 1) for v in (forward, side, turn, tilt, rise))

    def step(self):
        forward, side, turn, tilt, rise = self.controls()
        self.yaw = (self.yaw + turn * SWING) % math.tau
        self.horizon = clamp(self.horizon - tilt * 7, 20, 320)
        fx, fz = math.sin(self.yaw), -math.cos(self.yaw)
        dx, dz = fx * forward - fz * side, fz * forward + fx * side
        self.moving = bool(dx or dz)
        self.walked += self.moving
        if forward:
            self.toward = forward < 0
        x, z = self.x + dx * PACE, self.z + dz * PACE
        if self.mode == "free":
            self.height = clamp(self.height + rise * 3.5, 24, TALL - 8)
        else:
            x, z = self.around(x, z)
        self.x, self.z = clamp(x, X0 + 14, X1 - 14), clamp(z, Z0 + 14, Z1 + 20)

    def around(self, x, z):
        """Where you end up: tables and the counter are walked round, not through."""
        for p in self.cafe()[0]:
            if state.ITEMS[p["kind"]][6] == "tables":
                nx, nz = (x - p["x"]) / 44, (z - p["y"]) / 22
                far = math.hypot(nx, nz)
                if far < 1:
                    nx, nz = (nx / far, nz / far) if far else (0, 1)
                    x, z = p["x"] + nx * 44, p["y"] + nz * 22
        if COUNTER_X[0] - 10 < x < COUNTER_X[1] + 10 and COUNTER_Z - 14 < z < COUNTER_Z + 14:
            z = COUNTER_Z + 14
        return x, z

    def cycle(self):
        order = [key for key, _ in MODES]
        was, self.mode = self.mode, order[(order.index(self.mode) + 1) % len(order)]
        self.horizon = {"third": 112.0, "first": 180.0, "free": 150.0}[self.mode]
        if was == "free":                       # back on your feet, clear of the furniture
            self.x, self.z = self.around(self.x, self.z)

    def act(self, name, arg=None):
        if name == "back":
            self.app.screen = self.back
        elif name == "view":
            self.cycle()

    def press(self, button):
        if button in ("b", "start"):
            self.act("back")
        elif button in ("a", "y", "x"):
            self.act("view")

    def tap(self, pos):
        if self.at(pos) is None:
            self.drag = pos
        else:
            View.tap(self, pos)

    def hover(self, pos):
        if self.drag:
            self.yaw = (self.yaw - (pos[0] - self.drag[0]) * .008) % math.tau
            self.horizon = clamp(self.horizon + (pos[1] - self.drag[1]), 20, 320)
            self.drag = pos

    def release(self):
        self.drag = None

    # ---- the camera -------------------------------------------------------
    def camera(self):
        """(x, z, height, yaw), with yaw the same steps the floor turns in."""
        yaw = round(self.yaw / TURN) * TURN
        fx, fz = math.sin(yaw), -math.cos(yaw)
        if self.mode == "third":
            return clamp(self.x - fx * BEHIND, X0 + 6, X1 - 6), clamp(self.z - fz * BEHIND, Z0 + 6, Z1 + 190), float(UP), yaw
        return self.x, self.z, float(EYES) if self.mode == "first" else self.height, yaw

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
                hits.append(((FLOOR_DEEP - cz) / dz, "front"))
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
        plan, turned = self.room.turn(yaw)
        ox, oz = cx - 320, cz - FLOOR_DEEP / 2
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
        cx, cz, h, yaw = self.view
        fx, fz = math.sin(yaw), -math.cos(yaw)
        for u in range(0, W, 2):
            off = (u + 1 - W / 2) / LENS
            dx, dz = fx - fz * off, fz + fx * off
            if not dz:
                continue
            t = (COUNTER_Z - cz) / dz
            x = cx + t * dx
            if t <= 4 or not COUNTER_X[0] <= x <= COUNTER_X[1]:
                continue
            foot = self.horizon + LENS * h / t
            for high, deep, colour in ((COUNTER_HIGH, COUNTER_HIGH, (104, 62, 40) if x // 22 % 2 else (90, 52, 34)),
                                       (COUNTER_HIGH, 8, (176, 122, 72)), (COUNTER_HIGH, 3, (222, 170, 104)),
                                       (5, 5, (50, 30, 24))):
                top = self.horizon + LENS * (h - high) / t
                bottom = foot if deep == COUNTER_HIGH or high == 5 else top + LENS * deep / t
                s.fill(colour, (u, int(top), 2, max(1, int(bottom) - int(top))))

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

        def person(x, z, look, up=0, **how):
            out.append((x, z, [part(hd.figure(look, **how), 27, up=up)]))

        own = not self.shown
        service = app.floor if own and app.hd_on() else None
        said = service.words() if service else {}
        near = (self.x, self.z) if self.mode != "free" else (-999, -999)
        seats = app.cafe.seats() if own else []
        sitting = app.sitting(len(seats)) if own else {}
        occupants = {seats[n]: g for n, g in sitting.items()}
        busy = service.busy() if service else set()

        for i, p in enumerate(pieces):
            kind = p["kind"]
            if kind in state.RUGS:
                continue
            if state.ITEMS[kind][6] != "tables":
                size = {"jukebox": 15, "shelf": 19, "palm": 18, "arcade": 15, "aquarium": 16, "fireplace": 15,
                        "telescope": 16}.get(kind, 17)
                out.append((p["x"], p["y"], [part(hd.decor(kind, p["paint"], styles["lights"]), size)]))
                continue
            parts = [part(hd.table(kind, p["paint"]), 31), part(hd.candle(), 30, up=33), part(hd.treat(i % 3), 28, 14, 31)]
            for n, side in enumerate((-1, 1)):
                sx = p["x"] + side * hd.SEAT * UNIT * .72
                out.append((sx, p["y"] - 4, [part(hd.chair(art.CHAIRS[styles["chairs"]]), 21)]))
                g = occupants.get((i, side))
                if not g:
                    continue
                up = service and (service.outside(g["id"]) or service.guest_at(g["id"]) or service.errand_at(g["id"]))
                if up:
                    continue
                person(sx, p["y"] - 1, avatar.of(g), up=8, sit=True, device=int(g["id"][-1], 16) % 4 != 3,
                       mood="happy" if g["id"] in busy else "")
                if g["id"] in said:
                    says.append((sx, p["y"], 68) + said[g["id"]])
                served = service and g["id"] not in busy and service.served.get(g["id"])
                if served:
                    sprite = hd.treat(floor.PASTRIES.index(served) % 3) if served in floor.PASTRIES else hd.cup()
                    parts.append(part(sprite, 28, side * 14, 33))
            out.append((p["x"], p["y"], parts))

        # behind the counter
        if self.shown:
            person(*STAFF_AT[0], avatar.of(self.guest), apron=hd.APRON, mood="happy")
        elif app.cafe.data["staff"] == "npc":
            person(*STAFF_AT[0], hd.BARISTA, apron=hd.APRON, arm=1 if tick % 120 < 50 else 0)
        else:
            for at, g in zip(STAFF_AT, app.staff()):
                person(*at, avatar.of(g), apron=hd.APRON)
        if "barista" in said:
            says.append(STAFF_AT[0] + (58,) + said["barista"])

        if service:
            x, z = service.waitress
            person(x, z, hd.WAITRESS, apron=hd.WAITRESS_APRON, cat=hd.CAT, step=1 + tick // 4 % 2 if service.walking() else 0,
                   arm=1 if service.carrying() else 0, mood="closed" if tick % 130 < 4 else "sweet",
                   back=self.away("waitress", x, z) and service.walking())
            item = service.carrying()
            if item:
                sprite = hd.treat(floor.PASTRIES.index(item) % 3) if item in floor.PASTRIES else hd.cup()
                out.append((x + 14, z + 1, [part(sprite, 26, up=26)]))
            if "waitress" in said:
                says.append((x, z, 68) + said["waitress"])
            elif not service.job and math.dist(near, (x, z)) < 90:
                says.append((x, z, 68, None, floor.CHEER[tick // 150 % len(floor.CHEER)]))
            for g in sitting.values():
                at = service.guest_at(g["id"])
                errand = service.errand_at(g["id"])
                if at:
                    person(at[0], at[1], avatar.of(g), step=1 + tick // 5 % 2, mood="happy",
                           back=self.away(g["id"], at[0], at[1]))
                elif errand:
                    person(errand[0], errand[1], avatar.of(g), step=1 + tick // 5 % 2 if errand[2] else 0,
                           back=self.away(g["id"], errand[0], errand[1]) and errand[2])
                    if errand[3] or errand[4]:
                        says.append((errand[0], errand[1], 68, errand[3], errand[4]))

        if own:                             # the door, the doorman and whoever is waiting
            greeting = bool(service and set(service.entering) - service.returning)
            person(*DOORMAN_AT, hd.DOORMAN, cap=hd.DOORMAN_CAP, mood="fierce", crossed=True,
                   nod=2 if greeting and tick // 7 % 2 else 0)
            if not greeting and math.dist(near, DOORMAN_AT) < 80:
                says.append(DOORMAN_AT + (68, None, "WHAT? KEEP MOVING."))
            for n, g in enumerate(app.guests.at_gate()[:6]):
                person(262 - n * 34, DOOR_GATE + 14, avatar.of(g))
        if self.mode == "third":
            # the camera follows from behind, unless you are walking back towards it
            person(self.x, self.z, self.me(), step=1 + self.walked // 4 % 2 if self.moving else 0,
                   back=not self.toward)
        return out, says

    def put(self, s, x, z, parts):
        at = self.project(x, z)
        # whatever is right against the lens would hide the whole room, so it is left out
        near = 46 if self.mode != "third" else 30 if (x, z) == (self.x, self.z) else self.clear_to()
        if not at or at[2] < near or not -300 < at[0] < W + 300:
            return
        sx, foot, far = at
        scale = LENS / far
        shade = int(255 * clamp(1.22 - far / 620, .5, 1))
        width = parts[0][2].get_width() * parts[0][3] / parts[0][2].get_height() * scale
        if parts[0][1] == 0 and width > 4:
            pygame.draw.ellipse(s, (26, 14, 20), (sx - width * .38, foot - width * .09, width * .76, width * .18))
        for dx, up, image, tall in parts:
            h = int(tall * scale)
            w = int(image.get_width() * h / image.get_height())
            left, top = sx + dx * scale - w / 2, foot - up * scale - h
            if h < 2 or h > 1100 or left > W or left + w < 0 or top > H or top + h < 0:
                continue
            big = pygame.transform.scale(image, (w, h))
            big.fill((shade, int(shade * .95), int(shade * .9)), special_flags=pygame.BLEND_RGB_MULT)
            s.blit(big, (int(left), int(top)))

    def clear_to(self):
        """How far from the third-person camera things start to show: most of the way to you."""
        cx, cz = self.view[:2]
        return max(30, math.dist((cx, cz), (self.x, self.z)) * .62)

    def render(self):
        pieces, styles, _, _ = self.cafe()
        key = (styles["walls"], styles.get("curtains"), styles["floors"], styles["lights"],
               tuple((p["kind"], p["x"], p["y"], p["paint"]) for p in pieces))
        if key != self.room_of:
            self.room, self.room_of = Room(styles, pieces), key
        hd.BIG_HEADS = self.app.cafe.cheat("bigheads")
        self.view = self.camera()
        s = self.picture
        s.fill((18, 10, 18))
        self.walls(s)
        self.ground(s)
        things, says = self.things()
        fx, fz = math.sin(self.view[3]), -math.cos(self.view[3])
        things.sort(key=lambda t: -((t[0] - self.view[0]) * fx + (t[1] - self.view[1]) * fz))
        front = self.view[1] > COUNTER_Z          # which side of the counter the camera is on
        for thing in things:
            if (thing[1] < COUNTER_Z) == front:
                self.put(s, *thing)
        self.counter(s)
        for thing in things:
            if (thing[1] < COUNTER_Z) != front:
                self.put(s, *thing)
        lamp = hd.LAMPS[styles["lights"]]
        for p in pieces:
            if state.ITEMS[p["kind"]][6] == "tables":
                self.glow(s, p["x"], p["y"], 38, 26, (110, 66, 22))
        for x, z in ((180, 170), (460, 170), (320, 300)):
            self.glow(s, x, z, TALL - 20, 50, tuple(c * 2 // 5 for c in lamp))
        for band in (pygame.Rect(0, 0, W, 46), pygame.Rect(0, H - 34, W, 34)):     # soft edges, as a lens would
            piece = s.subsurface(band)
            small = pygame.transform.smoothscale(piece, (band.width // 3, band.height // 3))
            piece.blit(pygame.transform.smoothscale(small, band.size), (0, 0))
        return says

    def draw(self, s):
        from cafe_screens import bubble
        self.s, self.buttons = s, []
        says = self.render()
        scene = self.app.scene_surface()
        pygame.transform.scale(self.picture, scene.get_size(), scene)
        scene.blit(*hd.layer("vignette"))
        s.fill((0, 0, 0, 0))
        art.behind = scene
        for x, z, up, emote, words in says[:4]:
            at = self.project(x, z, up)
            if at and 24 < at[2] < 520 and -20 < at[0] < W + 20:
                bubble(s, int(at[0]), int(clamp(at[1], 40, H - 60)), emote, words)
        name = dict(MODES)[self.mode]
        self.button(8, 8, 172, name, TEAL, "view")
        self.button(W - 172, 8, 164, "BACK" if self.guest else "BACK TO CAFE", ROSE, "back")
        if self.guest:
            who = "A VISITOR" if self.app.me.rule("hide_names") else self.guest["name"][:16]
            label = "".join(c if c in art.FONT else "?" for c in f"{who}'S CAFE")
            rect(s, 320 - art.width(label) // 2 - 8, 8, art.width(label) + 16, 20, INK, GOLD)
            center(s, 320, 13, label, GOLD)
        hint = "MOVE: STICK OR WASD   TURN: DRAG   B OR ESC: BACK"
        if self.mode == "free":
            hint = "MOVE: WASD   TURN: DRAG   UP: R1 OR E   B OR ESC: BACK"
        rect(s, 320 - art.width(hint) // 2 - 8, H - 22, art.width(hint) + 16, 18, INK, BTN)
        center(s, 320, H - 17, hint, CREAM if art.width(hint) < 620 else WHITE)
        if self.drag:
            pygame.draw.circle(s, ROSE, (int(self.drag[0]), int(self.drag[1])), 3)
