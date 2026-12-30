"""Everyone on their feet: newcomers walking to their chairs, the waitress taking each order to
the counter and bringing it back, and now and then a guest getting up to order another.

People keep to lanes and wait for whoever is in front of them, so nobody walks through anybody.
Times are in game ticks (30 a second). No drawing in this file, and nothing here is saved.
"""
import random

FPS = 30
GUEST_SPEED, WAITRESS_SPEED, ERRAND_SPEED = 130, 190, 90       # game pixels a second
DOOR, HOME = (304, 352), (320, 108)         # where guests come in, and where she greets the room
PASS = (232, 96)                             # her side of the counter
UP, DOWN = 304, 336                          # the two sides of the aisle
OUT, BACK = 50, 70                           # clear of the tables, in front of a row: leaving the aisle, returning to it
LANE, SIDE = 114, 128                       # the walk in front of the counter, and how far out its ends are
# something in front of a chair: they stop and complain, she comes over, says sorry and bows
GRIPE, SORRY_FOR, BOW_FOR = 2.0, 2.4, 2.8
SORRY = ["SORRY! WE'RE PLANNING NEW LOOKS FOR THE CAFE.", "I'M SO SORRY FOR YOUR INCONVENIENCE!"]
ROOM_X, ROOM_Y = 30, 18                      # side by side: closer than this and two people are touching
GAP_X, GAP_Y = 40, 76                        # one behind the other: the space they leave
PATIENCE = FPS * 6                           # nobody is stuck for ever
ERRAND_EVERY, ERRAND_WAIT = FPS * 30, FPS * 4
DRINKS = ["COCOA", "COFFEE", "LATTE", "MINT TEA"]
PASTRIES = ["CAKE", "SCONE", "BROWNIE", "COOKIE", "SANDWICH"]
# (phase, seconds) for the parts of an order that are not walking
# she is the friendly one
HELLOS = ["WELCOME IN! WHAT SOUNDS GOOD?", "HI HI! WHAT CAN I GET YOU?", "SO GLAD YOU CAME! HUNGRY?"]
THANKS = ["THANK YOU SO MUCH!", "YOU'RE THE BEST!", "AW, THANKS A BUNCH!"]
SERVES = ["HERE YOU GO! ENJOY!", "MADE WITH CARE!", "CAREFUL, IT'S WARM!"]
CHEER = ["HAVE A LOVELY STAY!", "SO HAPPY YOU'RE HERE!", "NEED ANYTHING? JUST ASK!", "WHAT A COZY DAY!",
         "DON'T MIND THOSE TWO!"]
YOU = "you"                 # the player, when they take a chair
EXTRA = "town-"             # how the townsfolk's ids start: they wait behind everyone real
BOSS = {"ask": ["WHAT CAN I GET YOU, BOSS?", "HI BOSS! HUNGRY?"], "serve": ["HERE YOU GO, BOSS!", "MADE WITH CARE, BOSS!"], "thanked": ["THANKS, BOSS! YOU MADE MY DAY!"]}
PATIENT = FPS * 10          # how long she waits to hear how you liked it
SWEET = ["AW, YOU'RE SO SWEET!", "YOU MADE MY DAY!", "ANY TIME! I MEAN IT!"]
STILL = {"thanked": 1.8, "ask": 1.6, "order": 1.8, "tell": 1.4, "grumble": 1.6, "make": 2.6, "hand": 1.0, "serve": 1.6}
NEXT = {"go": "ask", "ask": "order", "order": "back", "back": "tell", "tell": "grumble", "grumble": "make",
        "make": "hand", "hand": "bring", "bring": "serve"}
WALKING = ("go", "back", "bring")


def choice(person, visit):
    return random.Random(f"order {person} {visit}").choice(DRINKS + PASTRIES)


def near(a, b, along_x=False, along_y=False):
    """Too close? The gap asked for is longer in the direction someone is walking."""
    return abs(a[0] - b[0]) < (GAP_X if along_x else ROOM_X) and abs(a[1] - b[1]) < (GAP_Y if along_y else ROOM_Y)


def way_in(chair):
    x, y = chair
    row = max(y + OUT, LANE)                # a table by the back wall is reached from in front, not through the counter
    return [DOOR, (UP, row), (x, row), (x, y)]


def way_out(chair):
    """Down the other side of the aisle, further from the table, so nobody meets those coming in."""
    x, y = chair
    row = max(y + BACK, LANE + BACK - OUT)
    return [(x, y), (x, row), (DOWN, row), (DOWN, DOOR[1])]


def beside(chair, person=None):
    """Where she stands to talk to someone: just in front of their chair, toward the aisle.

    From you she stands a good step further off, or from your own chair she would fill the screen.
    """
    x, y = chair
    aside = 92 if person == YOU else 20
    return (x + (aside if x < 320 else -aside), y + OUT)


def tucked(p):
    """Back beside the counter, where the only way along is out in front of it first."""
    return p[1] < LANE and abs(p[0] - 320) >= SIDE


def between(a, b):
    """From one spot to another, along the front of a row and up or down the right side of the aisle."""
    if tucked(a):
        return [a] + between((a[0], LANE), b)
    if tucked(b):
        return between(a, (b[0], LANE)) + [b]
    if abs(a[1] - b[1]) < BACK - OUT + 2:
        return [a, b]
    lane = UP if b[1] < a[1] else DOWN
    return [a, (lane, a[1]), (lane, b[1]), b]


class Walker:
    def __init__(self, points, speed):
        self.points, self.speed = list(points), speed
        self.x, self.y = points[0]
        self.next, self.waited, self.moving = 1, 0, True

    @property
    def at(self):
        return self.x, self.y

    @property
    def done(self):
        return self.next >= len(self.points)

    def ahead(self):
        """(x, y) one tick further along, and which corner comes after that."""
        x, y, n, left = self.x, self.y, self.next, self.speed / FPS
        while n < len(self.points) and left > 0:
            tx, ty = self.points[n]
            far = ((tx - x) ** 2 + (ty - y) ** 2) ** .5
            if far <= left:
                x, y, n, left = tx, ty, n + 1, left - far
            else:
                x, y, left = x + (tx - x) * left / far, y + (ty - y) * left / far, 0
        return (x, y), n

    def in_the_way(self, other):
        """Would my next step bring me up against someone in front of me?"""
        spot, _ = self.ahead()
        dx, dy = spot[0] - self.x, spot[1] - self.y
        forward = (other[0] - self.x) * dx + (other[1] - self.y) * dy > 0
        end = self.points[self.next]        # whoever is past where I turn or stop is not in my way
        if (other[0] - end[0]) * dx + (other[1] - end[1]) * dy > 0 and not near(end, other):
            return False
        return forward and near(spot, other, abs(dx) > abs(dy), abs(dy) >= abs(dx))


class Floor:
    visiting = False            # you came in as a customer, so you are not addressed as the boss

    def __init__(self):
        self.clear()

    def clear(self):
        self.pace = 1           # the turbo cheat makes it 3
        self.rang = False       # your bell, not yet answered
        self.entering = {}      # person -> tick they may set off from the door
        self.walkers = {}       # "waitress" or person -> Walker, in order of right of way
        self.queue = []         # (person, visit) still to be served, in order of arrival
        self.job = None         # {"person", "phase", "since", "item", "chair"}
        self.waitress = HOME
        self.trip = None        # someone who got up: {"person", "phase", "since", "chair"}
        self.turn = 0           # which errand slot has been used
        self.served = {}        # person -> what was brought to them
        self.wants = {}         # person -> what they asked for, when they chose it themselves
        self.held = set()       # picked up by the player
        self.going = set()      # on their way out
        self.departed = []      # gone through the door since last asked
        self.byes = {}          # what they call out as they walk
        self.cross = set()      # who is put out about something
        self.fuss = None        # {"person", "spot", "words", "phase", "since"} while that is being smoothed over
        self.returning = set()  # walking back after being put down (not newcomers)

    def upset(self, person, spot, words, reply="", leaves=False):
        """Their chair is blocked: they walk to spot, in front of it, and say so. After the apology they give
        their reply and take the spare chair, or leave."""
        aisle = 46 if spot[0] < 320 else -46            # she stands next to them, on the aisle side
        self.fuss = {"person": person, "spot": spot, "words": words, "reply": reply, "leaves": leaves,
                     "hers": (spot[0] + aisle, spot[1] + 6), "phase": "walk", "since": 0}
        self.cross.add(person)

    def fussing(self, person):
        return bool(self.fuss) and self.fuss["person"] == person

    def bowing(self):
        """How far into her bow she is, 0 to 1 and back, or None."""
        f = self.fuss
        if not f or f["phase"] != "bow":
            return None
        t = (self.now - f["since"]) / (BOW_FOR * FPS / self.pace)
        return max(0.0, min(1.0, t * 3.5, (1 - t) * 3.5))

    def _fuss(self, tick, chairs):
        f = self.fuss
        if not f:
            return
        person, w = f["person"], self.walkers.get(f["person"])
        if person not in chairs or person not in self.entering:
            self.fuss = None
            self.byes.pop(person, None)
            self.cross.discard(person)
            return
        if not w:
            return                              # still waiting at the door
        passed = (tick - f["since"]) * self.pace / FPS

        def on_to(phase):
            f.update(phase=phase, since=tick)

        if f["phase"] == "walk":
            if w.done:
                self.byes[person] = (None, f["words"])
                on_to("gripe")
        elif f["phase"] == "gripe":
            if passed >= GRIPE and not self.job:            # she finishes what is in her hands first
                on_to("come")
            elif passed >= 20:
                self._moved_on(person, chairs)
        elif f["phase"] == "come":
            if self.waitress == f["hers"] or passed >= 12:
                self.byes.pop(person, None)
                on_to("sorry")
        elif f["phase"] == "sorry":
            if passed >= SORRY_FOR:
                on_to("bow")
        elif passed >= BOW_FOR:
            self._moved_on(person, chairs)

    def _moved_on(self, person, chairs):
        """Off to the spare chair, or out of the door."""
        at, f = self.walkers[person].at, self.fuss
        if f["leaves"]:
            self.queue = [(p, v) for p, v in self.queue if p != person]
            self.wants.pop(person, None)
            self.going.add(person)
            self.returning.add(person)
            path = way_out(at)
        else:
            path = between(at, chairs[person])
            self.cross.discard(person)
        self.walkers[person] = Walker(path, GUEST_SPEED * self.pace)
        self.byes[person] = (None, f["reply"])          # said over their shoulder on the way
        self.fuss = None

    def lift(self, key):
        """The player picks someone up: the floor forgets where they were going."""
        self.held.add(key)
        if self.fussing(key):
            self.fuss = None
            self.cross.discard(key)
        self.going.discard(key)
        self.byes.pop(key, None)
        self.walkers.pop(key, None)
        self.entering.pop(key, None)
        self.returning.discard(key)
        if self.trip and self.trip["person"] == key:
            self.trip = None

    def put(self, key, point, chair):
        """Set down at a game point. True if the floor will walk them back from there."""
        self.held.discard(key)
        if key == "waitress":
            self.waitress = point
            job = self.job
            if job:                 # go back to where she was needed and carry on
                again = {"ask": "go", "order": "go", "tell": "back", "grumble": "back", "make": "back",
                         "hand": "back", "serve": "bring"}.get(job["phase"], job["phase"])
                self._begin(again, self.now, job["chair"])
            return True
        if chair is None:
            return False
        self.entering[key] = self.now
        self.returning.add(key)
        self.walkers[key] = Walker(between(point, chair), GUEST_SPEED * self.pace)
        return True

    def leave(self, person, chair, tick, bye=""):
        """Up from their chair and out by the door. False while the waitress or an errand has them."""
        if person in self.entering or person in self.held or self.trip and self.trip["person"] == person \
                or self.job and self.job["person"] == person:
            return False
        self.queue = [(p, v) for p, v in self.queue if p != person]
        self.served.pop(person, None)
        self.entering[person] = tick
        self.going.add(person)
        self.returning.add(person)          # the doorman does not nod on the way out
        self.byes[person] = (None, bye)
        self.walkers[person] = Walker(way_out(chair), GUEST_SPEED * self.pace)
        return True

    def arrive(self, person, visit, tick):
        """The doorman let them in."""
        if person in self.entering or any(p == person for p, _ in self.queue) or \
                (self.job and self.job["person"] == person):
            return
        if self.trip and self.trip["person"] == person:
            self.trip = None
        last = max(self.entering.values(), default=tick - FPS)
        self.entering[person] = max(tick, last + FPS * 2 // 3)      # one after another
        self.returning.discard(person)
        self.served.pop(person, None)
        if person.startswith(EXTRA):
            self.queue.append((person, visit))
            return
        # someone real: in ahead of any townsfolk still waiting, at the door and for the waitress
        first = next((n for n, (p, _) in enumerate(self.queue) if p.startswith(EXTRA)), len(self.queue))
        self.queue.insert(first, (person, visit))
        for p in [p for p in self.entering if p.startswith(EXTRA) and p not in self.walkers]:
            self.entering[p] = self.entering.pop(p)

    def call(self, tick):
        """You rang your bell: she comes over to ask."""
        self.cancel(YOU)
        self.rang = True
        self.first(YOU, tick)

    def called(self):
        """She has heard you and is not yet at your table."""
        job = self.job
        return self.rang and any(p == YOU for p, _ in self.queue) or \
            bool(job and job["person"] == YOU and job["item"] is None and job["phase"] == "go")

    def asking(self):
        """She is at your table, waiting to hear what you would like."""
        job = self.job
        return bool(job and job["person"] == YOU and job["item"] is None and job["phase"] == "ask")

    def order(self, person, item, tick):
        """Someone who chose from the menu goes to the front of the line."""
        job = self.job
        if job and job["person"] == person and job["item"] is None:     # she is there, or on her way
            job["item"] = item
            return
        self.cancel(person)
        self.wants[person] = item
        self.first(person, tick)

    def first(self, person, tick):
        """To the front of the line. For you she also turns back from someone she has not reached yet; they
        keep the next place and what they wanted. An order already taken she sees through first."""
        job = self.job
        if person == YOU and job and job["person"] != YOU and job["phase"] == "go":
            self.queue.insert(0, (job["person"], tick))
            self.wants[job["person"]] = job["item"]
            self.job = None
            self.walkers.pop("waitress", None)
        self.queue.insert(0, (person, tick))

    def cancel(self, person):
        if person == YOU:
            self.rang = False
        self.queue = [(p, v) for p, v in self.queue if p != person]
        self.wants.pop(person, None)
        self.served.pop(person, None)
        if self.job and self.job["person"] == person:
            self.job = None
            self.walkers.pop("waitress", None)

    def waiting_on_you(self):
        """She has set your order down and is waiting to hear from you."""
        return bool(self.job and self.job["person"] == YOU and self.job["phase"] == "serve")

    def delivered(self, thanked=False):
        """Your order is on the table, whatever you say to her next."""
        if not self.waiting_on_you():
            return
        self.served[YOU] = self.job["item"]
        if thanked:
            self.job["phase"], self.job["since"] = "thanked", self.now
        else:
            self.job = None

    def busy(self):
        """Everyone whose order has not reached them yet."""
        waiting = {p for p, _ in self.queue}
        if self.job and self.job["phase"] != "serve":
            waiting.add(self.job["person"])
        return waiting

    def outside(self, person):
        """Welcomed, but still behind the others at the door."""
        return person in self.entering and person not in self.walkers

    def guest_at(self, person):
        """(x, y, moving) for someone on their way in, or None."""
        w = self.walkers.get(person) if person in self.entering else None
        return (w.x, w.y, w.moving) if w else None

    def errand_at(self, person):
        """(x, y, moving, emote, words) for someone who got up to order, or None."""
        t = self.trip
        if not t or t["person"] != person:
            return None
        w = self.walkers[person]
        if t["phase"] != "order":
            return w.x, w.y, w.moving, None, None
        first = self.now - t["since"] <= ERRAND_WAIT // 2
        return w.x, w.y, False, None if first else "note", "ONE COCOA, PLEASE!" if first else None

    def send_errand(self, person, chair, tick):
        x, y = chair
        counter = (random.Random(f"counter {tick}").choice([344, 376]), 96)
        points = [(x, y), (x, y + BACK), (UP, y + BACK), (UP, counter[1]), counter]
        self.trip = {"person": person, "phase": "out", "since": tick, "chair": chair}
        self.walkers[person] = Walker(points, ERRAND_SPEED * self.pace)

    def _begin(self, phase, tick, chair=None):
        job = self.job
        job["phase"], job["since"] = phase, tick
        if phase in ("go", "bring"):
            job["chair"] = chair
            self.walkers["waitress"] = Walker(between(self.waitress, beside(chair, job["person"])), WAITRESS_SPEED * self.pace)
        elif phase == "back":
            self.walkers["waitress"] = Walker(between(self.waitress, PASS), WAITRESS_SPEED * self.pace)

    def _door(self, tick, chairs):
        """Let the next one through once the doorway is clear."""
        for person, start in self.entering.items():
            if person not in self.walkers and tick >= start:
                if not any(near(w.at, DOOR, along_y=True) for w in self.walkers.values()):
                    to = self.fuss["spot"] if self.fussing(person) else chairs[person]
                    self.walkers[person] = Walker(way_in(to), GUEST_SPEED * self.pace)
                break

    def _walk(self):
        bodies = {} if "waitress" in self.held else {"waitress": self.waitress}
        bodies.update({k: w.at for k, w in self.walkers.items()})
        order = sorted(self.walkers, key=lambda k: k != "waitress")      # she has right of way
        for n, key in enumerate(order):
            w = self.walkers[key]
            if w.done:
                w.moving = False
                continue
            blocked = False
            for other, at in bodies.items():
                if other == key or not w.in_the_way(at):
                    continue
                them = self.walkers.get(other)
                if them and not them.done and order.index(other) > n and them.in_the_way(w.at):
                    continue            # each in the other's way: the one with right of way goes
                blocked = True
            if blocked and w.waited < PATIENCE:
                w.waited += 1
                w.moving = False
                continue
            w.waited = w.waited if blocked else 0
            (w.x, w.y), w.next = w.ahead()
            w.moving = True
            bodies[key] = w.at
        if "waitress" in self.walkers:
            self.waitress = self.walkers["waitress"].at

    def step(self, tick, chairs):
        """Move things on. chairs: {person: (x, y)} of everyone who has a seat."""
        self.now = tick
        for person in [p for p in self.entering if p not in chairs]:
            self.returning.discard(person)
            self.going.discard(person)
            self.byes.pop(person, None)
            del self.entering[person]
            self.walkers.pop(person, None)
        for person in [p for p in self.entering if p in self.walkers]:
            w = self.walkers[person]
            if person not in self.going and not self.fussing(person) and w.points[-1] != chairs[person]:    # the chair was moved
                self.walkers[person] = Walker(between(w.at, chairs[person]), GUEST_SPEED * self.pace)
        self._door(tick, chairs)
        self._fuss(tick, chairs)
        calmed = not self.fuss or self.fuss["phase"] in ("walk", "gripe")     # is she free of that?
        self.queue = [(p, v) for p, v in self.queue if p in chairs]
        job = self.job
        if "waitress" in self.held or job and job["person"] in self.held:
            job and job.update(since=job["since"] + 1)         # she waits for them to be put down
            self._walk()
            return self._arrivals(tick, chairs, serving=False)
        if self.job and self.job["person"] not in chairs:
            self.job = None             # they left: nothing to bring
            self.walkers.pop("waitress", None)
        if calmed and not self.job and self.queue and self.queue[0][0] not in self.entering and self.queue[0][0] not in self.held:
            person, visit = self.queue.pop(0)
            asked = person == YOU and self.rang and person not in self.wants
            self.rang = self.rang and person != YOU
            self.job = {"person": person, "item": None if asked else self.wants.pop(person, None) or choice(person, visit),
                        "chair": chairs[person]}
            self._begin("go", tick, chairs[person])
        spot = PASS if self.trip else HOME          # out of the way of whoever is coming up to order
        if not calmed:
            spot = self.fuss["hers"]
        if not self.job and self.waitress != spot:
            w = self.walkers.get("waitress")
            if not w or w.points[-1] != spot:
                self.walkers["waitress"] = Walker(between(self.waitress, spot), WAITRESS_SPEED * self.pace)
        self._errand(tick, chairs)
        self._walk()
        self._arrivals(tick, chairs)

    def _errand(self, tick, chairs):
        t = self.trip
        if t and (t["person"] not in chairs or chairs[t["person"]] != t["chair"]):
            self.walkers.pop(t["person"], None)
            self.trip = None
        if not self.trip and tick // ERRAND_EVERY > self.turn:      # let people settle in first
            self.turn = tick // ERRAND_EVERY
            free = sorted(p for p in chairs if p not in self.busy() and p not in self.entering and p not in self.held and p != YOU)
            if free:
                person = random.Random(f"errand {self.turn}").choice(free)
                self.send_errand(person, chairs[person], tick)

    def _arrivals(self, tick, chairs, serving=True):
        for person in [p for p in self.entering if p in self.walkers and self.walkers[p].done and not self.fussing(p)]:
            del self.entering[person], self.walkers[person]     # sat down, or gone
            self.byes.pop(person, None)
            self.cross.discard(person)
            if person in self.going:
                self.going.discard(person)
                self.departed.append(person)
            self.returning.discard(person)
        t = self.trip
        if t:
            person, w = t["person"], self.walkers[t["person"]]
            if t["phase"] == "out" and w.done:
                t["phase"], t["since"] = "order", tick
            elif t["phase"] == "order" and tick - t["since"] >= ERRAND_WAIT:
                t["phase"] = "home"
                x, y = t["chair"]
                self.walkers[person] = Walker([w.at, (DOWN, w.y), (DOWN, y + OUT), (x, y + OUT), (x, y)], ERRAND_SPEED * self.pace)
            elif t["phase"] == "home" and w.done:
                del self.walkers[person]
                self.trip = None
        w = self.walkers.get("waitress")
        arrived = bool(w and w.done)
        if arrived and serving:         # or she would forget she got there while her guest is in the air
            del self.walkers["waitress"]
        job = self.job
        if not job or not serving:
            return
        phase = job["phase"]
        if phase in ("go", "bring") and chairs[job["person"]] != job["chair"]:
            return self._begin(phase, tick, chairs[job["person"]])      # the chair was moved
        done = arrived if phase in WALKING else tick - job["since"] >= STILL[phase] * FPS / self.pace
        if phase == "serve" and job["person"] == YOU:
            done = tick - job["since"] >= PATIENT
        if phase == "ask" and job["item"] is None:
            if tick - job["since"] >= PATIENT * 3:      # nothing after all: ring again when you like
                self.job = None
            return
        if not done:
            return
        if phase in ("serve", "thanked"):
            self.served[job["person"]] = job["item"]
            self.job = None
        else:
            self._begin(NEXT[phase], tick, chairs[job["person"]])

    def walking(self):
        w = self.walkers.get("waitress")
        return bool(w and w.moving)

    def carrying(self):
        """What is in her hands."""
        return self.job["item"] if self.job and self.job["phase"] == "bring" else None

    def words(self):
        """{"waitress" | "barista" | person: (emote, words)} to show right now."""
        sorry = {}
        if self.fuss and self.fuss["phase"] in ("sorry", "bow"):
            sorry = {"waitress": (None, SORRY[self.fuss["phase"] == "bow"])}
        return {**self._service_words(), **sorry, **self.byes}

    def _service_words(self):
        job = self.job
        if not job:
            return {}
        item, person, phase = job["item"], job["person"], job["phase"]
        kind = random.Random(f"manners {person} {item}")          # the same words all through one order
        boss = BOSS.get(phase) if person == YOU and phase in ("ask", "serve", "thanked") and not self.visiting else None
        if boss:
            return {"waitress": ("heart" if phase == "thanked" else None, kind.choice(boss))}
        if phase == "thanked":
            return {"waitress": ("heart", kind.choice(SWEET))}
        if phase == "hand" and self.now - job["since"] > STILL["hand"] * FPS / self.pace / 2:
            return {"waitress": (None, kind.choice(THANKS))}
        return {"ask": {"waitress": (None, kind.choice(HELLOS))},
                "order": {person: (None, f"{item}, PLEASE!")},
                "tell": {"waitress": (None, f"ONE {item}, PLEASE!")},
                "grumble": {"barista": (None, "YEAH, YEAH. I'M ON IT.")},
                "make": {"barista": ("dots", None)},
                "hand": {"barista": (None, "ORDER UP!")},
                "serve": {"waitress": (None, kind.choice(SERVES)), person: ("heart", None)}}.get(phase, {})
