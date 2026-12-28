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
import menucard
import roam
from art import BTN, CREAM, GOLD, INK, ROSE, TEAL, WHITE, WOOD

DOOR_AT = (254.0, roam.Z0)              # the doorway on the cafe's back wall, behind the barista
DOOR_REACH, DOOR_FAR = 62, 130          # on your feet, and with the camera
BACK_AT = (545.0, roam.Z0 + 14.0)       # the way back, on the kitchen's back wall
START = (470.0, 230.0)

CHEF_KEY = chef.KEY
CHEF = {"skin": 3, "hair": 0, "colour": 0, "eyes": 0, "top": 0, "legs": 6, "hat": 0}
WHITES = (248, 246, 240)

# what you can make: station: (x, label on the button, what it turns out)
STATIONS = {"oven": (200.0, "BAKE", ["SCONE", "CAKE", "BROWNIE", "COOKIE"]),
            "stove": (330.0, "COOK", ["SANDWICH"])}
STATION_Z = roam.Z0 + 26.0
REACH, FAR_REACH = 66, 130
COOKING = 150                           # frames
ISLAND = (250.0, 450.0, 252.0)          # left, right, z of the prep island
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

    def __init__(self):
        self.windows, self.turned = [], {}
        wall = pygame.Surface((640, 200))
        wall.fill((226, 214, 196))
        for y in range(70, 200, 12):
            for x in range((y // 12 % 2) * 10 - 10, 640, 20):
                pygame.draw.rect(wall, (170, 204, 200), (x + 1, y + 1, 18, 10))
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
        self.floor = pygame.Surface((640, roam.FLOOR_DEEP), pygame.SRCALPHA)
        for z in range(roam.Z0, roam.FLOOR_DEEP, 30):
            for x in range(roam.X0, roam.X1, 30):
                dark = ((x - roam.X0) // 30 + (z - roam.Z0) // 30) % 2
                self.floor.fill((150, 92, 80) if dark else (222, 204, 180),
                                (x, z, min(30, roam.X1 - x), min(30, roam.FLOOR_DEEP - z)))


class KitchenScreen(roam.RoamScreen):
    def __init__(self, app, back):
        visiting = app.floor.visiting
        super().__init__(app, back)
        app.floor.visiting = visiting
        self.mode = back.mode
        self.x, self.z = START
        self.horizon = {"third": 112.0, "first": 180.0, "free": 150.0}[self.mode]
        self.room = KitchenRoom()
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

    def ledges(self):
        left, right, z = ISLAND
        return [(ISLAND_HIGH, lambda x, at: left < x < right and abs(at - z) < 18)]

    def around(self, x, z):
        left, right, at = ISLAND
        if left < x < right and abs(z - at) < 18:
            z = at + (18 if z >= at else -18)
        return x, z

    def near_station(self):
        reach = REACH if self.mode == "third" else FAR_REACH
        near = [(math.hypot(x - self.x, STATION_Z - self.z), name) for name, (x, _, _) in STATIONS.items()]
        return min(near)[1] if not self.hopper.up and min(near)[0] <= reach else None

    def near_way_back(self):
        reach = REACH if self.mode == "third" else FAR_REACH
        return math.hypot(BACK_AT[0] - self.x, BACK_AT[1] - self.z) <= reach

    def offers(self):
        out = []
        if self.near_way_back():
            out.append(("TO THE CAFE", TEAL, "cafe"))
        station = self.near_station()
        if station and not self.cooking:
            out.append((STATIONS[station][1], ROSE, "cook"))
        return out

    def cook(self):
        station = self.near_station()
        if not station or self.cooking:
            return
        things = STATIONS[station][2]
        self.cooking = [station, COOKING, things[self.made % len(things)]]
        self.made += 1

    def act(self, name, arg=None):
        if name == "cook":
            self.cook()
        elif name == "cafe" and self.near_way_back():
            self.brawl.clear()
            self.app.screen = self.back
        elif name == "view":
            super().act(name, arg)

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

        def station(x, image, per=1.55):
            out.append((x, STATION_Z, [part(image, image.get_height() * per)]))

        cook = self.app.chef
        here = cook.room == "kitchen" and CHEF_KEY not in self.brawl.hurt

        def at_work(job):
            return here and cook.job == job and not cook.walking

        station(95.0, fridge())
        station(STATIONS["oven"][0], oven(at_work("bake") or bool(self.cooking and self.cooking[0] == "oven")))
        station(STATIONS["stove"][0], stove(at_work("cook") or bool(self.cooking and self.cooking[0] == "stove")), 1.7)
        station(430.0, sink(), 1.6)
        left, right, z = ISLAND
        top = island()
        parts = [part(top, ISLAND_HIGH * 1.18)]
        wide = top.get_width() * ISLAND_HIGH * 1.18 / top.get_height()
        ready = cook.tray if cook.room == "kitchen" and cook.job == "plate" else []
        for n, item in enumerate((self.dishes + ready)[-MOST:]):
            parts.append(part(menucard.icon(item), 17, (n + .5) / MOST * wide * .9 - wide * .45, ISLAND_HIGH))
        out.append(((left + right) / 2, z, parts))

        if here:
            cx, cz = cook.x, cook.z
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
        if self.mode == "third" and not self.shown:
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
        self.walls(s)
        self.ground(s)
        things, says = self.things()
        fx, fz = math.sin(self.view[3]), -math.cos(self.view[3])
        things.sort(key=lambda t: -((t[0] - self.view[0]) * fx + (t[1] - self.view[1]) * fz))
        if self.mine and self.hopper.up >= ISLAND_HIGH - hop.STEP:
            left, right, z = ISLAND
            if left < self.x < right and abs(self.z - z) < 20:          # stood on the island, so drawn over it
                things.remove(self.mine)
                things.append(self.mine)
        for thing in things:
            self.put(s, *thing)
        for x, z in ((180, 170), (460, 170), (320, 340)):
            self.glow(s, x, z, roam.TALL - 20, 56, (120, 90, 56))
        if self.cooking:
            name = self.cooking[0]
            at = self.project(STATIONS[name][0], STATION_Z, 110)
            if at and 0 < at[0] < roam.W:
                done = 1 - self.cooking[1] / COOKING
                pygame.draw.rect(s, INK, (at[0] - 32, at[1] - 6, 64, 10))
                pygame.draw.rect(s, GOLD, (at[0] - 30, at[1] - 4, int(60 * done), 6))
        self.fist(s)
        return says
