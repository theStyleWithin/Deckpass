"""The kitchen, through the doorway behind the counter, and the pastry chef who works in it.

It is walked about like the cafe: same three views, same jumping. Staff only, so a customer
stays out. Cooking here is for the fun of it; it costs nothing and sells nothing.
"""
import math
import random

import pygame

import art
import chef
import hd
import hop
import kitchen_layout as layout
import state
import wallshelf
import menucard
import roam
import solid
from art import BTN, CREAM, GOLD, INK, ROSE, TEAL, WHITE, WOOD, rect
from ui import View

DOOR_AT = (254.0, roam.Z0)              # the doorway on the cafe's back wall, behind the barista
DOOR_REACH, DOOR_FAR = 62, 130          # on your feet, and with the camera
BACK_AT = (545.0, roam.Z0 + 14.0)       # the way back, on the kitchen's back wall
START = (510.0, 140.0)

CHEF_KEY = chef.KEY
CHEF = {"skin": 3, "hair": 0, "colour": 0, "eyes": 0, "top": 0, "legs": 6, "hat": 0}
WHITES = (248, 246, 240)

# what you can make: station: (label on the button, what it turns out)
MAKES = {"oven": ("BAKE", ["SCONE", "CAKE", "BROWNIE", "COOKIE"]), "stove": ("COOK", ["SANDWICH"])}
REACH, FAR_REACH = 66, 130
W, H = roam.W, roam.H
COOKING = 150                           # frames
ISLAND_HALF = 100.0                     # half as wide as the prep island is
ISLAND_HIGH = 34
MOST = 8                                # things set out on the island


# ---- little pictures --------------------------------------------------------
def _made(key, wide, high, draw):
    if key not in _cache:
        s = pygame.Surface((wide, high), pygame.SRCALPHA)
        draw(s)
        _cache[key] = s
    return _cache[key]


_cache = {}


def _box(s, colour, box):
    s.fill(INK, pygame.Rect(box).inflate(2, 2))
    s.fill(colour, box)


def oven(on):
    def draw(s):
        _box(s, (178, 92, 70), (1, 6, 52, 57))
        for y in range(10, 62, 7):
            for x in range(1 + y % 14, 50, 13):
                s.fill((140, 66, 52), (x, y, 1, 7)); s.fill((140, 66, 52), (1, y, 52, 1))
        _box(s, (110, 100, 104), (14, 1, 26, 5))
        pygame.draw.ellipse(s, INK, (9, 18, 36, 30)); s.fill(INK, (9, 33, 36, 15))
        s.fill((255, 150, 60) if on else (92, 40, 30), (13, 34, 28, 11))
        for x in (15, 22, 29, 35):
            pygame.draw.ellipse(s, (255, 214, 110) if on else (160, 70, 40), (x, 37 - x % 3, 5, 8))
        _box(s, (206, 160, 108), (7, 49, 40, 3))
    return _made(("oven", on), 54, 64, draw)


def stove(on):
    def draw(s):
        _box(s, (176, 184, 196), (1, 14, 50, 29))
        s.fill((110, 116, 130), (1, 14, 50, 4))
        for x in (6, 15, 34, 43):
            pygame.draw.circle(s, INK, (x, 23), 3); pygame.draw.circle(s, (220, 224, 232), (x, 23), 2)
        _box(s, (80, 86, 100), (9, 29, 34, 11)); s.fill((150, 156, 170), (12, 30, 28, 2))
        _box(s, (60, 62, 72), (8, 9, 18, 4)); s.fill((60, 62, 72), (26, 10, 8, 2))      # the pan
        pygame.draw.ellipse(s, (250, 248, 236), (11, 6, 11, 6)); pygame.draw.ellipse(s, (255, 190, 50), (14, 7, 5, 4))
        _box(s, (190, 196, 210), (33, 3, 12, 10)); s.fill((230, 232, 240), (33, 3, 12, 2))
        if on:
            for x in (11, 17, 23):
                s.fill((110, 190, 255), (x, 13, 3, 2))
    return _made(("stove", on), 52, 44, draw)


def fridge():
    def draw(s):
        _box(s, (214, 232, 232), (1, 1, 32, 66))
        s.fill(INK, (1, 24, 32, 1)); s.fill((120, 150, 156), (28, 8, 3, 12)); s.fill((120, 150, 156), (28, 30, 3, 20))
        for x, y, c in ((5, 6, ROSE), (12, 12, GOLD), (7, 32, TEAL)):
            s.fill(c, (x, y, 5, 5))
    return _made("fridge", 34, 68, draw)


def sink():
    def draw(s):
        _box(s, (176, 122, 72), (1, 18, 46, 23)); s.fill(INK, (24, 22, 1, 19))
        _box(s, (222, 228, 236), (1, 13, 46, 5)); s.fill((120, 140, 160), (12, 13, 22, 3))
        s.fill((190, 196, 210), (21, 4, 3, 10)); s.fill((190, 196, 210), (21, 4, 10, 3))
        for x in (4, 7):
            pygame.draw.ellipse(s, (240, 232, 220), (x, 5, 8, 9))
    return _made("sink", 48, 42, draw)


def island():
    def draw(s):
        _box(s, (150, 98, 60), (3, 8, 138, 30))
        for x in (6, 40, 74, 108):
            _box(s, (172, 116, 72), (x + 1, 13, 28, 20)); s.fill(GOLD, (x + 13, 17, 4, 2))
        _box(s, (236, 232, 224), (1, 1, 142, 7))
        pygame.draw.ellipse(s, (240, 214, 160), (8, 0, 20, 7))          # dough, resting
        s.fill((206, 160, 108), (32, 2, 22, 3))                          # and the pin
    return _made("island", 144, 40, draw)


def hat(figure):
    """The same person in a tall white chef's hat."""
    wide, high = figure.get_size()
    s = pygame.Surface((wide, high + 9), pygame.SRCALPHA)
    s.blit(figure, (0, 9))
    mid, w = wide // 2, wide // 2
    for dx, r in ((-w // 3, w // 4 + 1), (w // 3, w // 4 + 1), (0, w // 3 + 1)):
        pygame.draw.circle(s, INK, (mid + dx, 6), r + 1)
    for dx, r in ((-w // 3, w // 4 + 1), (w // 3, w // 4 + 1), (0, w // 3 + 1)):
        pygame.draw.circle(s, WHITES, (mid + dx, 6), r)
    s.fill(INK, (mid - w // 2 - 1, 7, w + 2, 8)); s.fill(WHITES, (mid - w // 2, 8, w, 6))
    return s


def chef_figure(**how):
    """The chef, hat and all, as one picture."""
    return hat(hd.made(*hd.figure(CHEF, apron=WHITES, **how)))


def doorway(label):
    """A doorway with warm light behind a swing door, and its sign."""
    def draw(s):
        _box(s, (206, 160, 108), (15, 11, 42, 68))
        s.fill((74, 36, 26), (19, 15, 34, 64))
        for y in range(15, 79):
            k = (y - 15) / 64
            s.fill((int(250 - 70 * k), int(196 - 90 * k), int(120 - 70 * k)), (21, y, 30, 1))
        for x in (22, 37):                                          # two swing leaves, half height
            _box(s, (150, 98, 60), (x, 40, 13, 30)); pygame.draw.circle(s, (210, 240, 250), (x + 6, 47), 3)
        wide = art.width(label) + 6
        _box(s, (44, 24, 22), (36 - wide // 2, 1, wide, 11))
        art.center(s, 36, 3, label, (255, 232, 170))
    return _made(("doorway", label), 72, 80, draw)


# ---- the room ---------------------------------------------------------------
class KitchenRoom(roam.Room):
    """Tiled walls, a chequered floor and the way back."""

    def __init__(self, walls=0, floor_look=0, end=roam.FLOOR_DEEP):
        self.end, self.middle = end, (320.0, end / 2)
        self.windows, self.turned, self.glass = [], {}, {}       # no windows back here
        tile = layout.WALLS[walls][2]
        _, _, light, dark_look = layout.FLOORS[floor_look]
        wall = pygame.Surface((640, 200))
        wall.fill((226, 214, 196))
        for y in range(70, 200, 12):
            for x in range((y // 12 % 2) * 10 - 10, 640, 20):
                pygame.draw.rect(wall, tile, (x + 1, y + 1, 18, 10))
        wall.fill((150, 98, 60), (0, 66, 640, 5)); wall.fill((110, 66, 46), (0, 192, 640, 8))
        for x0 in (40, 250, 390):                                   # shelves of jars and bread
            wall.fill((150, 98, 60), (x0, 46, 100, 5))
            for n in range(5):
                x = x0 + 6 + n * 19
                if n % 2:
                    pygame.draw.ellipse(wall, (208, 138, 68), (x - 2, 34, 17, 12))
                else:
                    wall.fill(INK, (x, 28, 12, 18)); wall.fill(((196, 74, 84), (240, 200, 90), (140, 190, 120))[n % 3], (x + 1, 31, 10, 14))
        self.walls = {}
        for name, shade in (("back", 255), ("left", 190), ("right", 170), ("front", 130)):
            self.walls[name] = wall.copy()
            self.walls[name].fill((shade, shade, shade), special_flags=pygame.BLEND_RGB_MULT)
        way = doorway("CAFE")                                       # on the back wall only
        tall = 130
        big = pygame.transform.scale(way, (int(way.get_width() * tall / way.get_height() * 1.1), tall))
        self.walls["back"].blit(big, big.get_rect(midbottom=((BACK_AT[0] - roam.X0) / (roam.X1 - roam.X0) * 640, 200)))
        self.floor = pygame.Surface((640, end), pygame.SRCALPHA)
        for z in range(roam.Z0, end, 30):
            for x in range(roam.X0, roam.X1, 30):
                dark = ((x - roam.X0) // 30 + (z - roam.Z0) // 30) % 2
                self.floor.fill(dark_look if dark else light,
                                (x, z, min(30, roam.X1 - x), min(30, end - z)))


class KitchenScreen(roam.RoamScreen):
    way = "SWING DOOR: CAFE"
    lost = "THE CAFE DOOR TAKES YOU BACK"

    def __init__(self, app, back):
        visiting = app.floor.visiting
        super().__init__(app, back)
        app.floor.visiting = visiting
        self.mode = back.mode
        self.x, self.z = START[0], self.depth(START[1])
        # in through the doorway on the back wall, so look on into the kitchen, towards its middle
        self.yaw = math.atan2(320.0 - self.x, self.z - self.depth(300.0)) % math.tau
        self.horizon = {"third": 112.0, "first": 180.0, "free": 150.0}[self.mode]
        self.room = None
        self.arranging = None           # {"pick": which thing, "held": bool, "item": catalogue place}
        self.before = None              # the view you had before arranging
        self.dress()
        self.dishes = []                # what has been set out on the island
        self.cooking = None             # [station, frames left, item]
        self.made = 0

    def floor(self):
        return None                     # no table service in here

    def may_smash(self):
        return False

    def near_door(self):
        return False

    def tables(self):
        return []

    def plan(self):
        return layout.of(self.app.cafe.data)

    def dress(self):
        """Paint the walls and floor as chosen."""
        plan = self.plan()
        self.room = KitchenRoom(plan["walls"], plan["floor"], self.end)
        wallshelf.hang(self.room.walls, wallshelf.KITCHEN, wallshelf.kept(self.app.cafe.data)[1], (106, 150))

    def stands(self, what):
        """Where a station or decoration is on the walked floor, which is deeper than the plan."""
        x, y = self.where(what)
        return x, self.depth(y)

    def island_reach(self):
        """(half its width, half its depth) on the floor: swapped when it is turned side on."""
        return (18, ISLAND_HALF) if self.plan().get("turns", {}).get("island", 0) % 2 else (ISLAND_HALF, 18)

    def ledges(self):
        (cx, cz), (wide, deep) = self.stands("island"), self.island_reach()
        return [(ISLAND_HIGH, lambda x, at: abs(x - cx) < wide and abs(at - cz) < deep)]

    def around(self, x, z):
        (cx, cz), (wide, deep) = self.stands("island"), self.island_reach()
        if abs(x - cx) < wide and abs(z - cz) < deep:
            if wide > deep:
                z = cz + (deep if z >= cz else -deep)
            else:
                x = cx + (wide if x >= cx else -wide)
        return x, z

    def near_station(self):
        reach = REACH if self.mode == "third" else FAR_REACH
        near = [(math.dist(self.stands(n), (self.x, self.z)), n) for n in MAKES]
        return min(near)[1] if not self.hopper.up and min(near)[0] <= reach else None

    def near_way_back(self):
        reach = REACH if self.mode == "third" else FAR_REACH
        return math.hypot(BACK_AT[0] - self.x, BACK_AT[1] - self.z) <= reach

    def offers(self):
        out = []
        if self.arranging:
            return out
        if self.near_way_back():
            out.append(("TO THE CAFE", TEAL, "cafe"))
        station = self.near_station()
        if station and not self.cooking:
            out.append((MAKES[station][0], ROSE, "cook"))
        return out

    def cook(self):
        station = self.near_station()
        if not station or self.cooking:
            return
        things = MAKES[station][1]
        self.cooking = [station, COOKING, things[self.made % len(things)]]
        self.made += 1
        self.app.cafe.count("cooked")

    # ---- arranging -------------------------------------------------------
    def movables(self):
        """Everything that can be picked: the stations, then your decorations."""
        return list(layout.STATIONS) + list(range(len(self.plan()["pieces"])))

    def where(self, what):
        plan = self.plan()
        if isinstance(what, str):
            return plan["spots"][what]
        piece = plan["pieces"][what]
        return [piece["x"], piece["y"]]

    def put_at(self, what, x, z):
        x, z = layout.clamp(x, z, not isinstance(what, str))
        if isinstance(what, str):
            self.plan()["spots"][what] = [x, z]
        else:
            self.plan()["pieces"][what].update(x=x, y=z)

    def picked(self):
        all_of_them = self.movables()
        return all_of_them[self.arranging["pick"] % len(all_of_them)]

    def catalogue(self):
        return [k for k, v in state.ITEMS.items() if v[6] != "tables" and k not in state.RUGS]

    def look_cost(self, group, n):
        """What the n-th wall or floor still costs: nothing once it is yours."""
        options = layout.WALLS if group == "walls" else layout.FLOORS
        return 0 if f"kitchen {group}:{n}" in self.app.cafe.data["owned"] else options[n][1]

    def arrange(self, on):
        if on:
            self.before = self.mode, self.x, self.z, self.yaw, self.horizon, self.height
            self.arranging = {"pick": 0, "held": False, "item": 0}
            self.mode, self.x, self.z, self.yaw, self.horizon, self.height = "free", 320.0, self.depth(500.0), 0.0, 48.0, 165.0
            self.hopper.reset()
            self.focus = 1              # on MOVE IT, so L or R then A picks a piece up
        else:
            self.arranging = None
            self.mode, self.x, self.z, self.yaw, self.horizon, self.height = self.before
            self.x, self.z = self.around(self.x, self.z)
            self.app.save()
        self.picking, self.drag, self.glide = False, None, [0.0] * 5

    def custom(self):
        self.arrange(True)

    def arrange_act(self, name):
        if name in ("next", "store", "item", "add", "done"):
            self.drag = None
        cafe, data, plan, a = self.app.cafe, self.app.cafe.data, self.plan(), self.arranging
        if name == "done":
            return self.arrange(False)
        if name == "turn":
            self.spin(1)
        if name == "next":
            a["pick"] = (a["pick"] + 1) % len(self.movables())
            a["held"] = False
        elif name == "hold":
            a["held"] = not a["held"]
            if a["held"]:
                a["from"] = self.where(self.picked())[:2]
        elif name == "paint" and not isinstance(self.picked(), str):
            piece = plan["pieces"][self.picked()]
            piece["paint"] = (piece["paint"] + 1) % state.PAINTS
        elif name == "store" and not isinstance(self.picked(), str):
            kind = plan["pieces"].pop(self.picked())["kind"]
            data["stored"][kind] = data["stored"].get(kind, 0) + 1
            a["pick"], a["held"] = 0, False
        elif name == "item":
            a["item"] = (a["item"] + 1) % len(self.catalogue())
        elif name == "add":
            kind = self.catalogue()[a["item"]]
            have = data["stored"].get(kind, 0)
            cost = 0 if have else state.ITEMS[kind][1]
            if len(plan["pieces"]) >= layout.MOST_PIECES:
                return self.app.say("THE KITCHEN IS FULL")
            if not cafe.affords(cost):
                return self.app.say("NOT ENOUGH COINS")
            cafe.pay(cost)
            if have > 1:
                data["stored"][kind] = have - 1
            else:
                data["stored"].pop(kind, None)
            plan["pieces"].append({"kind": kind, "x": 320, "y": 190, "paint": 0})
            a["pick"], a["held"] = len(self.movables()) - 1, True       # one, ready to be moved into place
            a.pop("from", None)                                         # new: nowhere to go back to
        elif name in ("walls", "floor"):
            options = layout.WALLS if name == "walls" else layout.FLOORS
            n = (plan[name] + 1) % len(options)
            cost = self.look_cost(name, n)
            if not cafe.affords(cost):
                return self.app.say(f"{options[n][0]} IS {cost} COINS")
            if cost:
                cafe.pay(cost)
                data["owned"].append(f"kitchen {name}:{n}")
                cafe.history.clear()
            plan[name] = n
            self.dress()
        self.app.save()

    def spin(self, by):
        """A quarter turn for whatever is picked, station or decoration."""
        what, plan = self.picked(), self.plan()
        if isinstance(what, str):
            turns = plan.setdefault("turns", {})
            turns[what] = (turns.get(what, solid.FACES.index(solid.facing(plan["spots"][what][0]))) + by) % 4
        else:
            piece = plan["pieces"][what]
            piece["turn"] = (solid.turn_of(piece) + by) % 4
        self.app.save()

    def alt_tap(self, pos):
        if self.arranging and self.at(pos) is None and self.floor_point(pos):
            self.tap(pos)
            self.drag = None
            self.spin(1)

    def arrange_buttons(self, s):
        cafe, plan, a = self.app.cafe, self.plan(), self.arranging
        what = self.picked()
        own = isinstance(what, str)
        name = what.upper() if own else state.ITEMS[plan["pieces"][what]["kind"]][0].upper()
        kind = self.catalogue()[a["item"]]
        cost = 0 if cafe.data["stored"].get(kind) else state.ITEMS[kind][1]

        def look(group, options):
            n = (plan[group] + 1) % len(options)
            price = self.look_cost(group, n)
            return f"{group.upper()}: {price}" if price else f"NEXT {group.upper()}"

        rect(s, 0, H - 92, W, 92, INK)
        art.center(s, W // 2, H - 88, f"{name}" + (f"   {'ARROWS MOVE' if self.app.pad_kind() == 'keyboard' else 'D-PAD MOVES'} IT, {self.app.button_name('a')} PUTS IT DOWN" if a["held"] else ""), GOLD)
        rows = ((("NEXT PIECE", BTN, "next"), ("PUT DOWN" if a["held"] else "MOVE IT", TEAL, "hold"), ("TURN", BTN, "turn"),
                 ("COLOUR", BTN if not own else INK, "paint"), ("STORE", ROSE if not own else INK, "store")),
                (("NEXT ITEM", BTN, "item"), (f"ADD {state.ITEMS[kind][0].upper()[:9]} {cost}", GOLD, "add")),
                ((look("walls", layout.WALLS), BTN, "walls"), (look("floor", layout.FLOORS), BTN, "floor"),
                 ("DONE", WOOD, "done")))
        for row, buttons in enumerate(rows):
            wide = (W - 12) // len(buttons)
            for n, (label, colour, action) in enumerate(buttons):
                self.button(8 + n * wide, H - 76 + row * 25, wide - 4, label, colour, action,
                            ink=INK if colour == GOLD else WHITE, h=22)
        art.center(s, W - 70, 40, f"COINS {cafe.data['coins']}", GOLD)

    def move(self, dx, dy):
        if not self.arranging:
            return super().move(dx, dy)
        if self.arranging["held"]:
            what = self.picked()
            x, z = self.where(what)
            self.put_at(what, x + dx * layout.STEP, z + dy * layout.STEP)
        elif dx and self.buttons:                   # left and right stay along the panel's row
            here = self.focused()[0]
            order = [i for _, i in sorted((b[0].x, i) for i, b in enumerate(self.buttons) if b[0].y == here.y)]
            self.focus = order[(order.index(self.focus % len(self.buttons)) + dx) % len(order)]
        else:
            View.move(self, dx, dy)

    def press(self, button):
        if not self.arranging:
            return super().press(button)
        if self.arranging["held"] and button in ("a", "b"):
            if button == "b" and self.arranging.get("from"):        # B cancels, as in every CUSTOM
                self.put_at(self.picked(), *self.arranging["from"])
            self.arranging["held"] = False
            self.app.save()
        elif button in ("l", "r") and self.arranging["held"]:
            self.spin(1 if button == "r" else -1)
        elif button == "a":
            View.press(self, "a")
        elif button in ("b", "start"):
            self.arrange(False)
        elif button in ("l", "r"):
            self.drag = None                        # or the next piece would jump to the pointer
            self.arranging["held"] = False          # put down: B must not move the new pick
            self.arranging["pick"] = (self.arranging["pick"] + (1 if button == "r" else -1)) % len(self.movables())
        elif button in ("x", "y"):          # as in every CUSTOM screen: store, paint
            self.arrange_act("store" if button == "x" else "paint")

    def floor_point(self, pos):
        """Where on the plan the pointer is, or None."""
        if not self.horizon + 4 < pos[1] < H - 94:
            return None
        cx, cz, high, yaw = self.view
        far = high * roam.LENS / (pos[1] - self.horizon)
        side = (pos[0] - W / 2) * far / roam.LENS
        fx, fz = math.sin(yaw), -math.cos(yaw)
        return cx + fx * far - fz * side, roam.unfar(cz + fz * far + fx * side)

    def tap(self, pos):
        if not self.arranging:
            return super().tap(pos)
        if self.at(pos) is not None:
            return View.tap(self, pos)
        point = self.floor_point(pos)
        if not point:
            return
        # pick whatever was pointed at: things stand up from their spot, so look a little behind too
        near = min(self.movables(), key=lambda w: min(math.dist(self.where(w), (point[0], point[1] + d)) for d in (0, 30, 60)))
        self.arranging["pick"] = self.movables().index(near)
        self.drag, self.arranging["held"] = pos, False

    def hover(self, pos):
        if not self.arranging:
            return super().hover(pos)
        point = self.drag and self.floor_point(pos)
        if point:
            self.put_at(self.picked(), *point)
        elif not self.drag:
            View.hover(self, pos)

    def release(self):
        if not self.arranging:
            return super().release()
        if self.drag:
            self.drag = None
            self.app.save()

    def corner_buttons(self):
        if not self.arranging:
            self.button(W - 126, 8, 118, "CUSTOM", BTN, "edit")

    def draw(self, s):
        super().draw(s)
        if not self.arranging:
            return
        self.buttons = []               # only the arranging ones can be pressed now
        self.arrange_buttons(s)
        self.outline()

    def seat_buttons(self):
        return [] if self.arranging else super().seat_buttons()

    def act(self, name, arg=None):
        if self.arranging:
            self.arrange_act(name)
        elif name == "edit":
            self.arrange(True)
        elif name == "cook":
            self.cook()
        elif name == "cafe" and self.near_way_back():
            self.brawl.clear()
            self.back.hush = roam.SETTLE
            self.back.arrive(math.pi)               # out of the back doorway, facing the cafe floor
            self.app.screen = self.back
        elif name == "view":
            super().act(name, arg)

    def controls(self):
        return (0, 0, 0, 0, 0) if self.arranging else super().controls()

    def step(self):
        super().step()
        if self.cooking:
            self.cooking[1] -= 1
            if self.cooking[1] <= 0:
                item = self.cooking[2]
                self.dishes = (self.dishes + [item])[-MOST:]
                self.cooking = None
                self.app.say(f"FRESH {'BREAKFAST SANDWICH' if item == 'SANDWICH' else item}!")

    def things(self):
        out, says = [], []
        self.folk = {}
        self.mine = None

        def part(image, tall, dx=0, up=0):
            return dx, up, image, tall

        cook = self.app.chef
        here = cook.room == "kitchen" and CHEF_KEY not in self.brawl.hurt

        def at_work(job):
            return here and cook.job == job and not cook.walking

        plan = self.plan()
        spots = plan["spots"]

        def station(name, image, per=1.55):
            x, z = self.stands(name)
            out.append(self.stood(name, x, z, part(image, image.get_height() * per), turn=plan.get("turns", {}).get(name)))

        station("fridge", fridge())
        station("oven", oven(at_work("bake") or bool(self.cooking and self.cooking[0] == "oven")))
        station("stove", stove(at_work("cook") or bool(self.cooking and self.cooking[0] == "stove")), 1.7)
        station("sink", sink(), 1.6)
        for p in plan["pieces"]:
            image = hd.made(*hd.decor(p["kind"], p["paint"], self.app.cafe.data["styles"]["lights"]))
            out.append(self.stood(p["kind"], p["x"], self.depth(p["y"]), part(image, image.get_height() / 17 * roam.UNIT),
                                  turn=p.get("turn")))
        x, z = self.stands("island")
        top = island()
        wide = top.get_width() * ISLAND_HIGH * 1.18 / top.get_height()
        ready = cook.tray if cook.room == "kitchen" and cook.job == "plate" else []
        dishes = [(menucard.icon(item), 17, (n + .5) / MOST * wide * .9 - wide * .45, ISLAND_HIGH)
                  for n, item in enumerate((self.dishes + ready)[-MOST:])]
        out.append((x, z, solid.Box(self, x, z, top, ISLAND_HIGH * 1.18, solid.DEPTH["island"],
                                       solid.FACES[plan.get("turns", {}).get("island", 0)], dishes)))

        if here:
            cx, cz = cook.x, self.depth(cook.z)
            how = {"mood": "happy", "arm": 0 if cook.walking else self.app.tick // (6 if cook.job == "knead" else 16) % 2,
                   "step": 1 + self.app.tick // 5 % 2 if cook.walking else 0,
                   "back": bool(cook.job in ("bake", "cook", "gather") and not cook.walking)}      # facing their work
            if CHEF_KEY in self.bonked:
                how.update(mood="wow" if self.bonked[CHEF_KEY][0] < 10 else self.bonked[CHEF_KEY][2][2], back=False)
            image = chef_figure(**how)
            tall = image.get_height() / 27 * roam.UNIT
            if CHEF_KEY in self.bonked:
                squashed = roam.bonk.squish(image, self.bonked[CHEF_KEY][0])
                image, tall = squashed, tall * squashed.get_height() / image.get_height()
            chef_parts = [part(image, tall)]
            if cook.carrying:
                chef_parts += [part(menucard.icon(item), 12, 16, 24 + n * 7) for n, item in enumerate(cook.tray)]
            out.append((cx, cz, chef_parts))
            self.folk[CHEF_KEY] = {"x": cx, "z": cz, "look": CHEF, "how": {"apron": WHITES}, "top": tall}
            if CHEF_KEY in self.bonked:
                emote, words, _ = self.bonked[CHEF_KEY][2]
                says.append((cx, cz, tall + 8, emote, words))
            elif cook.words():
                says.append((cx, cz, tall + 8, None, cook.words()))
        for key, state_ in self.brawl.hurt.items():
            image, up = self.pose(state_)
            out.append((state_["x"], state_["z"], [part(image, image.get_height() / 27 * roam.UNIT, up=up)]))
        if self.mode == "third" and not self.shown and not self.arranging:
            body = hd.made(*hd.figure(self.me(), back=not self.toward,
                                      step=1 + self.walked // 5 % 2 if self.moving else 0))
            self.mine = (self.x, self.z, [part(body, body.get_height() / 27 * roam.UNIT, up=self.hopper.up)])
            out.append(self.mine)
        return out, says

    def render(self):
        hd.BIG_HEADS = self.app.cafe.cheat("bigheads")
        self.view = self.camera()
        s = self.picture
        s.fill((18, 10, 18))
        boards = pygame.transform.average_color(self.room.floor, (roam.X0, roam.Z0, 120, 120))[:3]
        s.fill(boards, (0, max(0, int(self.horizon) + 2), roam.W, roam.H))       # no crack shows the dark through
        self.walls(s)
        self.ground(s)
        things, says = self.things()
        fx, fz = math.sin(self.view[3]), -math.cos(self.view[3])
        things.sort(key=lambda t: -((t[0] - self.view[0]) * fx + (t[1] - self.view[1]) * fz))
        if self.mine and self.hopper.up >= ISLAND_HIGH - hop.STEP:
            (cx, cz), (wide, deep) = self.stands("island"), self.island_reach()
            if abs(self.x - cx) < wide and abs(self.z - cz) < deep + 2:          # stood on the island, so drawn over it
                things.remove(self.mine)
                things.append(self.mine)
        for thing in things:
            self.put(s, *thing)
        for x, z in ((180, 170), (460, 170), (320, 340)):
            self.glow(s, x, z, roam.TALL - 20, 56, (120, 90, 56))
        if self.cooking:
            name = self.cooking[0]
            at = self.project(*self.stands(name), 110)
            if at and 0 < at[0] < roam.W:
                done = 1 - self.cooking[1] / COOKING
                pygame.draw.rect(s, INK, (at[0] - 32, at[1] - 6, 64, 10))
                pygame.draw.rect(s, GOLD, (at[0] - 30, at[1] - 4, int(60 * done), 6))
        self.fist(s)
        if self.arranging:
            what = self.picked()
            at = self.project(*self.stands(what))
            if at:
                x, y = int(at[0]), int(at[1])
                pygame.draw.ellipse(s, GOLD, (x - 30, y - 9, 60, 18), 2)
                if self.arranging["held"]:
                    for dx, dy in ((-40, 0), (40, 0), (0, -17), (0, 17)):
                        pygame.draw.circle(s, GOLD, (x + dx, y + dy), 3)
            says = []
        return says
