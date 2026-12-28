"""Letting off steam in the camera views: punch anyone, and they take it like a person would.

No blood and no lasting harm. A head snaps back, they stagger, hold their face, say what they
think of you, and after a few in a row go down for a moment. Then they get up and walk back.
Nothing here is saved except a count for the activity page.
"""
import array
import math
import random

REACH = 62                  # game points
SWING = 8                   # ticks a punch takes; the next can start as soon as it has landed
REPEAT = 10                 # ticks a button is held before the fists keep going on their own
REEL, DOWN, UPSET = 10, 46, 54      # ticks: thrown back, on the floor, telling you off
KNOCKDOWN = 3               # hits in a row
PUSH = 26                   # how far a hit throws them
WALK = 3.4

FIRST = ["OW!", "OOF!", "AGH!", "OW! HEY!", "UGH!"]
AFTER = {"doorman": ["OH, YOU WANNA GO?!", "BIG MISTAKE, PAL.", "DO THAT AGAIN. I DARE YOU."],
         "waitress": ["OW... WHY WOULD YOU DO THAT?", "THAT REALLY HURT...", "HEY! THAT'S NOT NICE!"],
         "barista": ["REALLY? REALLY?!", "I DON'T GET PAID FOR THIS.", "SERIOUSLY? AT WORK?"],
         "guest": ["WHAT'S YOUR PROBLEM?!", "WHAT WAS THAT FOR?!", "I JUST CAME FOR COFFEE!", "MY NOSE...",
                   "QUIT IT!", "ARE YOU SERIOUS?!"]}
FLOORED = ["...I'M SEEING STARS.", "...OW. OW. OW.", "...TELL MY LATTE I LOVE IT."]
STOP = {"waitress": "HEY! STOP THAT, PLEASE!", "doorman": "OI! KNOCK IT OFF!"}


def thwack(rate=44100, channels=2):
    """A short dull hit, made in code like the chime."""
    rng = random.Random(5)
    out = array.array("h")
    low = 0.0
    for n in range(int(rate * .16)):
        t = n / rate
        low += (rng.uniform(-1, 1) - low) * .25
        v = (math.sin(math.tau * (150 - 500 * t) * t) * .8 + low * 1.4 * math.exp(-t * 40)) * math.exp(-t * 26)
        out.extend([int(max(-1, min(1, v)) * 9000)] * channels)
    return out


class Brawl:
    def __init__(self):
        self.clear()

    def clear(self):
        self.hurt = {}          # key -> what state they are in
        self.swing = None       # ticks into your own punch
        self.hand = -1          # -1 left, 1 right: which one is out
        self.aim = None         # who it will land on
        self.impact = None      # (x, z, ticks) for the flash
        self.shock = 0          # ticks bystanders stay startled

    def ready(self):
        return self.swing is None or self.swing >= SWING // 2

    def fists(self, hand):
        """Left and right take turns, unless you pick one."""
        self.hand = hand or -self.hand

    def throw(self, folk, x, z, facing, hand=None):
        """Start a punch from (x, z) towards facing. It lands on the nearest person in front."""
        if not self.ready():
            return False
        self.fists(hand)
        fx, fz = facing
        best = None
        for key, who in folk.items():
            at = self.hurt.get(key)
            wx, wz = (at["x"], at["z"]) if at else (who["x"], who["z"])
            far = math.hypot(wx - x, wz - z)
            if far <= REACH and (far < 14 or ((wx - x) * fx + (wz - z) * fz) / far > .35):
                if best is None or far < best[0]:
                    best = far, key
        self.swing, self.aim = 0, (best[1] if best else None, facing)
        return True

    def hit(self, folk, key, facing):
        """Swing at someone in particular, wherever they stand (the waitress at your table)."""
        if not self.ready() or key not in folk:
            return False
        self.fists(None)
        self.swing, self.aim = 0, (key, facing)
        return True

    def land(self, folk, floor):
        """The fist arrives. Returns who was hit, or None."""
        key, (fx, fz) = self.aim
        if key is None:
            return None
        state = self.hurt.get(key)
        if state is None:
            who = folk.get(key)
            if not who:
                return None             # they left while the fist was on its way
            state = self.hurt[key] = {"x": who["x"], "z": who["z"], "home": (who["x"], who["z"]),
                                      "who": who, "hits": 0}
            if floor:
                floor.lift(key)         # whatever they were doing can wait
        if state.get("phase") == "down":
            return None                 # nobody gets kicked while they are down
        state["hits"] += 1
        state.update(phase="reel", t=0, push=(fx, fz), back=False,
                     cry=random.choice(FIRST), say=None)
        self.impact = (state["x"], state["z"], 0)
        self.shock = 40
        return key

    def step(self, folk, floor, chairs):
        """One tick. Returns who was hit this tick, if anyone."""
        hit = None
        if self.swing is not None:
            self.swing += 1
            if self.swing == SWING // 2:
                hit = self.land(folk, floor)
            if self.swing >= SWING:
                self.swing = None
        if self.impact:
            x, z, t = self.impact
            self.impact = (x, z, t + 1) if t < 6 else None
        self.shock = max(0, self.shock - 1)
        for key, s in list(self.hurt.items()):
            s["t"] += 1
            if s["phase"] == "reel":
                slide = PUSH * max(0, 1 - s["t"] / REEL) / 5
                s["x"] = max(44, min(596, s["x"] + s["push"][0] * slide))
                s["z"] = max(64, min(432, s["z"] + s["push"][1] * slide))
                if s["t"] >= REEL:
                    s.update(phase="down" if s["hits"] >= KNOCKDOWN else "upset", t=0)
            elif s["phase"] == "down" and s["t"] >= DOWN:
                s.update(phase="upset", t=0, hits=0, say=random.choice(FLOORED))
            elif s["phase"] == "upset" and s["t"] >= UPSET:
                if floor and floor.put(key, (s["x"], s["z"]), chairs.get(key)):
                    del self.hurt[key]          # the cafe walks them back round everyone else
                else:
                    s.update(phase="back", t=0)
            elif s["phase"] == "back":
                hx, hz = s["home"]
                far = math.hypot(hx - s["x"], hz - s["z"])
                if far <= WALK:
                    del self.hurt[key]
                else:
                    s["x"] += (hx - s["x"]) * WALK / far
                    s["z"] += (hz - s["z"]) * WALK / far
        return hit

    def line(self, key, s):
        """What they say after being hit: each in their own way, the same all through one telling-off."""
        if s["say"] is None:
            s["say"] = random.choice(AFTER.get(key, AFTER["guest"]))
        return s["say"]

    def release(self, floor, chairs):
        """Leaving the view: everyone is put right."""
        if floor:
            for key, s in self.hurt.items():
                floor.put(key, (s["x"], s["z"]), chairs.get(key))
        self.clear()
