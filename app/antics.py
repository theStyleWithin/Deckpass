"""The player being a goofball: press and hold on anyone to lift them off the floor, carry them
about, and let go. They shout, fall, say OUCH and make their way back. Nobody is hurt and nothing
is saved. HD look only.

Places here are screen points of the painted room (twice the menu canvas).
"""
import math
import random

import pygame

import hd

HOLD = 8                    # ticks of holding still before someone comes off the floor
DRAG = 6                    # or this far moved while pressing, on the menu canvas
HIGH = 245                  # how far off the floor they dangle: well over the tables
RISE = 7                    # ticks to float up there
FALL_PULL = 2.4             # how fast a fall speeds up
OUCH = 52                   # ticks on the floor complaining
BOUNCE = 70                 # how high they bounce on landing
WALK = 7                    # screen pixels a tick, for those the floor does not walk home
SHOUTS = {"doorman": "HEY!", "barista": "WHAT?", "waitress": "HUH?"}
GUEST_SHOUTS = ["WHOA!", "EEK!", "PUT ME DOWN!", "WHEEE!", "HELP!"]


class Antics:
    def __init__(self):
        self.people = {}        # key -> how to draw them and where they belong, from the last frame
        self.did = []           # ("picked" or "dropped", key), until the game has counted them
        self.clear()

    def clear(self):
        self.press = None       # (key, menu point, tick)
        self.held = None        # {"key", "at": menu point, "since"}
        self.loose = {}         # key -> {"state": "fall"|"ouch"|"back", ...}

    def out(self, key):
        """Is this one in the air, on the floor, or walking back here (rather than in their place)?"""
        return bool(self.held and self.held["key"] == key) or key in self.loose

    def note(self, key, kind, look, how, sx, foot, factor):
        """The room says where someone is. True if it should not draw them there."""
        self.people[key] = {"kind": kind, "look": look, "how": how, "home": (sx, foot), "factor": factor}
        return self.out(key)

    def box(self, person, at):
        w, h = 40 * person["factor"] / 2, 52 * person["factor"] / 2
        return pygame.Rect(int(at[0] / 2 - w / 2), int(at[1] / 2 - h), int(w), int(h))

    def who(self, pos):
        """The front-most person under a menu point."""
        best = None
        for key, p in self.people.items():
            if not self.out(key) and self.box(p, p["home"]).collidepoint(pos):
                if best is None or p["home"][1] > self.people[best]["home"][1]:
                    best = key
        return best

    # ---- the pointer ---------------------------------------------------------
    def down(self, pos, tick):
        key = self.who(pos)
        self.press = (key, pos, tick) if key else None
        return bool(key)

    can_lift = None         # asked before anyone leaves the floor; a press that may not lift stays a click

    def lift(self, floor, tick):
        if self.can_lift and not self.can_lift():
            return
        key, pos, _ = self.press
        self.press = None
        self.held = {"key": key, "at": pos, "since": tick}
        floor.lift(key)
        self.did.append(("picked", key))

    def motion(self, pos, floor, tick):
        if self.press and math.dist(pos, self.press[1]) > DRAG:
            self.lift(floor, tick)
        if self.held:
            self.held["at"] = pos
            return True
        return False

    def up(self, tick):
        """"click" for a press that never became a lift, "drop" for letting someone go."""
        if self.press:
            self.press = None
            return "click"
        if not self.held:
            return None
        key = self.held["key"]
        x, foot, floor_y = self.hang(tick)
        self.held = None
        land = max(330, floor_y)        # nobody comes down behind the counter
        self.did.append(("dropped", key))
        self.loose[key] = {"state": "fall", "x": x, "y": min(foot, land), "land": land, "speed": 0, "since": tick}
        return "drop"

    def hang(self, tick):
        """(x, feet, the floor under them) for whoever is held. They float up from where they were."""
        px, py = self.held["at"]
        person = self.people[self.held["key"]]
        rise = min(1.0, (tick - self.held["since"] + 1) / RISE)
        x = min(1240, max(40, px * 2))
        under = min(770, max(300, py * 2 + 40))
        high = max(self.tall(person) + 8, under - HIGH)     # feet; the head stays on screen
        start = person["home"][1]
        return x, start + (high - start) * rise, under

    def tall(self, person):
        return 48 * person["factor"]

    # ---- time -----------------------------------------------------------------
    def step(self, floor, chairs, tick):
        if self.press and tick - self.press[2] >= HOLD:
            self.lift(floor, tick)
        for key, state in list(self.loose.items()):
            person = self.people[key]
            if state["state"] == "fall":
                state["speed"] += FALL_PULL
                state["y"] += state["speed"]
                if state["y"] >= state["land"]:
                    state.update(state="ouch", y=state["land"], since=tick)
            elif state["state"] == "ouch" and tick - state["since"] >= OUCH:
                point = hd.floor_point((state["x"] / 2, state["y"] / 2), hd.WIDE)
                if floor.put(key, point, chairs.get(key)):
                    del self.loose[key]             # the floor walks them back, round everyone else
                else:
                    state["state"] = "back"
            elif state["state"] == "back":
                hx, hy = person["home"]
                far = math.dist((state["x"], state["y"]), (hx, hy))
                if far <= WALK:
                    del self.loose[key]
                else:
                    state["x"] += (hx - state["x"]) * WALK / far
                    state["y"] += (hy - state["y"]) * WALK / far

    # ---- drawing ---------------------------------------------------------------
    def _figure(self, person, **pose):
        how = dict(person["how"], **pose)
        return hd.lit(*hd.figure(person["look"], **how), person["factor"], 640, 420)

    def draw(self, scene, tick):
        """Those out of their places, over everything else. Returns bubbles for the menu canvas."""
        says = []
        for key, state in self.loose.items():
            person, x, y = self.people[key], state["x"], state["y"]
            if state["state"] == "fall":            # tumbling, arms going, stretched by the speed
                t = tick - state["since"]
                image = self._figure(person, mood="wow", arm=t // 2 % 2, step=1 + t // 2 % 2)
                stretch = min(.28, state["speed"] / 90)
                image = pygame.transform.scale(image, (int(image.get_width() * (1 - stretch / 2)),
                                                       int(image.get_height() * (1 + stretch))))
                image = pygame.transform.rotate(image, math.sin(t / 2) * 16)
                for n, dx in enumerate((-22, 0, 22)):          # streaks trailing above them
                    long = min(70, int(state["speed"] * 2.4)) - abs(dx)
                    if long > 6:
                        top = y - image.get_height() - long - (t + n) % 3 * 6
                        scene.fill((255, 236, 200), (round(x + dx * person["factor"] / 3), round(top), 3, long))
            elif state["state"] == "ouch":
                t = tick - state["since"]
                wide, high, up = self.landing(t)
                image = self._figure(person, mood="wow" if t < 14 else "", sad=t >= 14)
                image = pygame.transform.scale(image, (int(image.get_width() * wide), int(image.get_height() * high)))
                self._dust(scene, x, y, t)
                says.append((int(x / 2), int((y - self.tall(person)) / 2) - (6 if t < 14 else 0), None, "OUCH!"))
                self._shadow(scene, x, y, person)
                scene.blit(image, (round(x - image.get_width() / 2), round(y - up - image.get_height())))
                if t >= 6:
                    self._stars(scene, x, y - up - self.tall(person) * .92, t)
                continue
            else:
                image = self._figure(person, mood="", step=1 + tick // 4 % 2)
            self._shadow(scene, x, state.get("land", y) if state["state"] == "fall" else y, person)
            scene.blit(image, (round(x - image.get_width() / 2), round(y - image.get_height())))
        if self.held:
            key = self.held["key"]
            person = self.people[key]
            x, foot, under = self.hang(tick)
            bob = math.sin((tick - self.held["since"]) / 6) * 6
            swing = math.sin((tick - self.held["since"]) / 4) * 10
            image = pygame.transform.rotate(self._figure(person, mood="wow", step=1 + tick // 6 % 2), swing)
            self._shadow(scene, x, under, person)
            scene.blit(image, (round(x - image.get_width() / 2), round(foot + bob - image.get_height())))
            shout = SHOUTS.get(key) or random.Random(f"{key} {self.held['since']}").choice(GUEST_SHOUTS)
            says.append((int(x / 2), int((foot - self.tall(person)) / 2) - 4, None, shout))
        return says

    @staticmethod
    def landing(t):
        """(width, height, lift) as they hit: flat, a bounce, a smaller squash, then still."""
        if t < 4:
            return 1.5 - t * .04, .5 + t * .03, 0
        if t < 14:
            air = math.sin((t - 4) / 10 * math.pi)
            return 1 - air * .12, 1 + air * .16, air * BOUNCE
        if t < 19:
            return 1.25 - (t - 14) * .05, .75 + (t - 14) * .05, 0
        return 1, 1, 0

    def _dust(self, scene, x, y, t):
        if t >= 16:
            return
        cloud = pygame.Surface((240, 90), pygame.SRCALPHA)
        fade = 220 - t * 13
        for side in (-1, 1):
            for n, (far, up, size) in enumerate(((18, 4, 13), (40, 12, 10), (58, 3, 8))):
                spread = far + t * (3 + n)
                pygame.draw.circle(cloud, (226, 204, 178, fade), (120 + side * spread, 72 - up - t), max(2, size + t // 3 - n))
        scene.blit(cloud, (round(x - 120), round(y - 72)))

    def _stars(self, scene, x, y, t):
        for n in range(3):
            turn = t / 5 + n * math.tau / 3
            cx, cy = round(x + math.cos(turn) * 34), round(y + math.sin(turn) * 9)
            for colour, r in (((60, 30, 20), 10), ((255, 214, 90), 7)):
                pygame.draw.polygon(scene, colour, [(cx, cy - r), (cx + r // 3, cy - r // 3), (cx + r, cy),
                                                    (cx + r // 3, cy + r // 3), (cx, cy + r), (cx - r // 3, cy + r // 3),
                                                    (cx - r, cy), (cx - r // 3, cy - r // 3)])

    def _shadow(self, scene, x, y, person):
        w = round(26 * person["factor"])
        pygame.draw.ellipse(shade := pygame.Surface((w, 12), pygame.SRCALPHA), (10, 4, 14, 150), (0, 0, w, 12))
        scene.blit(shade, (round(x - w / 2), round(y - 6)))
