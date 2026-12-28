"""The pastry chef's day, round and round: gather, knead, bake, cook, plate, then carry it all
out through the doorway and stack the bakery case.

One chef for both rooms, so wherever you look they are partway through the same job. The case
starts each round nearly sold out and fills a shelf-full at a time.
"""
import math

import kitchen_layout

KEY = "staffchef"           # counts as "other staff" on the activity page
FULL = 6                    # steps of stock in the case
SOLD_DOWN = 1               # what is left by the time the next batch is ready
PACE = 2.2                  # walking, a frame

KITCHEN_DOOR = (545.0, 72.0)            # the way out, in the kitchen
CAFE_DOOR = (254.0, 62.0)               # and where that comes out, behind the counter
CASE = (366.0, 70.0)

# (room, where, job, frames spent, what they say about it); where: a station and a step from it
ROUTINE = [
    ("kitchen", ("fridge", 17, 28), "gather", 110, "FLOUR... EGGS... BUTTER."),
    ("kitchen", ("island", -82, -24), "knead", 170, "KNEAD, FOLD, KNEAD."),
    ("kitchen", ("oven", 0, 32), "bake", 220, "INTO THE OVEN YOU GO."),
    ("kitchen", ("stove", 0, 32), "cook", 160, "EGGS SIZZLING!"),
    ("kitchen", ("island", 42, -24), "plate", 110, "LOOKING GOOD."),
    ("kitchen", KITCHEN_DOOR, "out", 1, ""),
    ("cafe", CASE, "stock", 45 * (FULL - SOLD_DOWN) + 30, "FRESH FROM THE OVEN!"),
    ("cafe", CAFE_DOOR, "back", 1, ""),
]
BAKED = ["CAKE", "SCONE", "BROWNIE", "COOKIE", "SANDWICH"]


class Chef:
    def __init__(self):
        self.stop, self.spent = 0, 0
        self.room = "kitchen"
        self.x, self.z = 320.0, 140.0
        self.stock = SOLD_DOWN          # how full the case is
        self.tray = []                  # what is plated or being carried
        self.spots = kitchen_layout.HOME

    def target(self):
        where = ROUTINE[self.stop][1]
        if len(where) == 2:
            return where
        station, dx, dz = where
        x, z = self.spots[station]
        return float(x + dx), float(z + dz)

    @property
    def job(self):
        return ROUTINE[self.stop][2]

    @property
    def walking(self):
        return math.dist((self.x, self.z), self.target()) > 1

    @property
    def carrying(self):
        return bool(self.tray) and self.job in ("out", "stock")

    def words(self):
        return "" if self.walking else ROUTINE[self.stop][4]

    def step(self, pace=1, spots=None):
        self.spots = spots or self.spots
        _, _, job, frames, _ = ROUTINE[self.stop]
        at = self.target()
        far = math.dist((self.x, self.z), at)
        if far > 1:
            move = min(far, PACE * pace)
            self.x += (at[0] - self.x) / far * move
            self.z += (at[1] - self.z) / far * move
            return
        if job == "plate" and not self.spent:
            self.stock = min(self.stock, SOLD_DOWN)     # the last lot has been selling
            self.tray = list(BAKED)
        self.spent += pace
        if job == "stock":
            done = min(FULL, SOLD_DOWN + int(self.spent // 45))
            while self.stock < done:
                self.stock += 1
                if self.tray:
                    self.tray.pop()
        if self.spent < frames:
            return
        self.stop, self.spent = (self.stop + 1) % len(ROUTINE), 0
        room = ROUTINE[self.stop][0]
        if room != self.room:           # through the doorway
            self.room = room
            self.x, self.z = CAFE_DOOR if room == "cafe" else KITCHEN_DOOR
