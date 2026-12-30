"""The townsfolk: the game's own regulars, who drop in when it has been quiet for a while.

They are made with the avatar maker's parts. They are not people you passed: they carry no card,
never count as a visit and never wear the handheld marker. Real guests always come first for a
chair. No drawing in this file.
"""
import datetime
import random

import life
from state import ITEMS

FPS = 30
QUIET = 45 * FPS            # this long with nobody real arriving, and one of them drops in
BETWEEN = 25 * FPS          # then another, not all at once
STAY = 150 * FPS            # how long they linger indoors
PATIO = 120 * FPS           # and outside afterwards, for those who like the air
INDOORS, OUTDOORS = 3, 2    # never a crowd


def look(skin, hair, colour, eyes, top, legs, hat=0, outfit=0, glasses=0, back=0, shoes=0):
    return {"skin": skin, "hair": hair, "colour": colour, "eyes": eyes, "top": top, "legs": legs, "hat": hat,
            "outfit": outfit, "glasses": glasses, "back": back, "shoes": shoes, "ears": 0, "frame": 0}


def who(n, name, order, outside, figure, lines, bye):
    return f"town-{n:02x}", {"name": name, "order": order, "outside": outside, "look": figure,
                             "lines": [f"{line}" for line in lines], "bye": bye}


PEOPLE = dict((
    who(1, "PIP", "COOKIE", False, look(0, 7, 12, 2, 12, 16, hat=19, outfit=5, shoes=9),
        ["OH OH! GUESS WHAT, PEACHY?", "BEST DAY EVER, PEACHY!", "A COOKIE FIXES EVERYTHING!"], "BYE BYE, PEACHY!"),
    who(2, "OTTO", "COFFEE", True, look(1, 11, 4, 5, 22, 6, hat=15, outfit=8, glasses=1, shoes=1),
        ["HMPH. GOOD COFFEE.", "BACK IN MY DAY, HARRUMPH...", "QUIET. JUST HOW I LIKE IT."], "HMPH. SAME TIME TOMORROW."),
    who(3, "JUNIPER", "MINT TEA", True, look(3, 15, 16, 3, 19, 5, hat=28, outfit=13, shoes=11),
        ["THE CLOUDS LOOK SOFT, MM-HMM...", "I NAMED MY TEACUP.", "DO PLANTS DREAM, MM-HMM?"], "DRIFTING HOME NOW..."),
    who(4, "MARLOW", "SANDWICH", True, look(4, 16, 0, 1, 10, 17, hat=8, outfit=9, shoes=2),
        ["ONE MORE LAP, CHAMP!", "FUEL UP, CHAMP!", "I RAN HERE. TWICE."], "RACE YOU HOME, CHAMP!"),
    who(5, "BEATRIX", "CAKE", False, look(2, 2, 3, 7, 5, 20, hat=22, outfit=4, glasses=6, shoes=6),
        ["SIMPLY DIVINE, DARLING.", "ONE MUST HAVE CAKE, DARLING.", "THAT CHANDELIER! APPROVED."], "TA-TA, DARLING."),
    who(6, "FELIX", "COCOA", False, look(5, 4, 5, 8, 18, 8, hat=3, outfit=2, back=1, shoes=4),
        ["BRO, SAVE POINT VIBES.", "JUST ONE MORE LEVEL, BRO.", "COCOA BUFF: ACTIVE."], "LOGGING OFF. LATER, BRO."),
))
for key, person in PEOPLE.items():
    life.OWN[key] = (person["lines"], ["heart", "note", "dots", "spark"])


# what they call a thing when it is in their way, where the catalogue's short name would sound odd
THINGS = {"plant": "THIS BUSH", "flowers": "THESE FLOWERS", "tulips": "THESE TULIPS", "sunflower": "THIS SUNFLOWER",
          "succulent": "THIS SUCCULENT", "blossom": "THIS TREE", "catbed": "THIS CAT BED", "aquarium": "THIS FISH TANK",
          "fireplace": "THIS FIREPLACE", "telescope": "THIS TELESCOPE", "records": "THIS RECORD PLAYER",
          "bear": "THIS BEAR", "shelf": "THIS BOOKSHELF", "gifts": "THESE GIFTS", "eggs": "THESE EGGS",
          "pumpkins": "THESE PUMPKINS", "birdhouse": "THIS BIRDHOUSE", "scarecrow": "THIS SCARECROW",
          "surfboard": "THIS SURFBOARD", "clock": "THIS CLOCK", "haybale": "THIS HAY"}


def complaint(kind):
    return f"HEY, WHO PUT {THINGS.get(kind, 'THIS ' + ITEMS[kind][0])} IN THE WAY?"


# how each takes it: the chance they stay, what they say if they do, and if they don't
TEMPER = {
    "town-01": (.9, "NO PROBLEM, PEACHY!", "AW, NEXT TIME, PEACHY!"),                   # Pip, sunny
    "town-02": (.3, "HMPH. FINE. THIS ONCE.", "HARRUMPH. I'M OFF."),                   # Otto, grumpy
    "town-03": (.75, "THAT CHAIR LOOKS DREAMY TOO.", "MM-HMM... I'LL DRIFT ELSEWHERE."),  # Juniper
    "town-04": (.8, "NO SWEAT, CHAMP!", "NO SWEAT, I'LL JOG ON!"),                     # Marlow, sporty
    "town-05": (.45, "VERY WELL, DARLING.", "HOW TRAGIC. TA-TA, DARLING."),            # Beatrix, grand
    "town-06": (.65, "ALL GOOD, BRO. RESPAWNING.", "NAH, I'M LOGGING OFF, BRO."),      # Felix, easygoing
}


class Town:
    def __init__(self):
        self.clear()

    def clear(self):
        self.inside = {}        # id -> {"since", "seat"}
        self.outside = {}       # id -> tick they head home
        self.quiet = 0          # the tick someone real last turned up, or was waiting
        self.next = 0

    def seated(self, taken, seats, mine, blocked=()):
        """{seat: them}, on chairs no real guest or the player has."""
        out = {}
        free = [n for n in range(seats) if n not in taken and n != mine]
        for key, visit in self.inside.items():
            open_ = [n for n in free if n not in blocked]      # someone already sat there stays put
            seat = visit["seat"] if visit["seat"] in free else open_[0] if open_ else None
            if seat is None:
                continue
            free.remove(seat)
            visit["seat"] = seat
            out[seat] = {"id": key, "town": True, "count": 1, "look": PEOPLE[key]["look"]}
        return out

    def step(self, tick, floor, free, waiting, chairs, in_the_way=None):
        """free: chairs nobody has. waiting: real people at the gate. chairs: a call giving {id: where}."""
        if waiting:
            self.quiet = tick
        for key in [k for k, until in self.outside.items() if tick >= until]:
            del self.outside[key]
        for key in floor.departed:
            visit = self.inside.pop(key, None)         # only one the cat girl has served takes it outside
            if visit and visit.get("had") and PEOPLE[key]["outside"] and len(self.outside) < OUTDOORS:
                self.outside[key] = tick + PATIO
        floor.departed.clear()
        here = chairs()
        for key in [k for k in self.inside if k not in here]:       # a real guest needed the chair
            del self.inside[key]
        busy = floor.entering or floor.going        # one at a time through the door
        for key, visit in self.inside.items():
            stayed = tick - visit["since"]
            if key in floor.served:
                visit["had"] = True
            if not busy and key in here and stayed >= STAY and (visit.get("had") or stayed >= STAY * 8) \
                    and floor.leave(key, here[key], tick, PEOPLE[key]["bye"]):
                return
        # one chair is always left over, for you or for someone real
        if busy or waiting or free < 2 or len(self.inside) >= INDOORS or tick - self.quiet < QUIET or tick < self.next:
            return
        away = [k for k in PEOPLE if k not in self.inside and k not in self.outside]
        if away:
            key = random.choice(away)
            self.inside[key] = {"since": tick, "seat": None}
            self.next = tick + BETWEEN
            floor.arrive(key, 1, tick)
            floor.wants[key] = PEOPLE[key]["order"]
            if in_the_way:                  # (where to stand, what it is): they go there first and notice
                patience, staying, going = TEMPER[key]
                leaves = random.random() >= patience
                floor.upset(key, in_the_way[0], complaint(in_the_way[1]), going if leaves else staying, leaves)


_known = None, None             # (who has which of your pots, today)


def fond(kept, today):
    """What they say about your pots. It starts once the auction is over and grows as the days go by."""
    n, pot = kept["n"], kept["pot"]
    days = (today - datetime.date.fromisoformat(kept["day"])).days
    if days < 1:
        out = [f"THE {pot} IS COMING HOME!", "I CAN'T BELIEVE I WON IT!"]
    elif days < 7:
        out = [f"I FOUND A SPOT FOR THE {pot}.", f"THE {pot} LOOKS LOVELY AT HOME."]
    else:
        out = [f"I FILL THE {pot} WITH FLOWERS.", f"THE {pot} FEELS LIKE PART OF HOME."]
    stars = kept.get("stars", 0)
    if stars:
        out.append({5: f"FIVE STARS FOR THE {pot}!", 4: f"THE {pot} EARNED ITS FOUR STARS."}
                   .get(stars, f"THE {pot} HAS SUCH CHARACTER."))
    if n > 1:
        out += [f"I'M YOUR BIGGEST FAN! {n} POTS!", "YOUR POTS ARE LOVELY!"]
    return out


def lines(key, fans=None, today=None):
    """What they have to say: their own lines, and what your pots mean to them if they have any."""
    fans, today = fans if fans is not None else _known[0] or {}, today or _known[1]
    own = list(PEOPLE[key]["lines"])
    if key not in fans:
        return own
    kept = fans[key]
    often = 3 if kept.get("total", 0) >= 4 * kept["n"] else 2        # the better they rate, the more often
    return own + fond(kept, today) * often


def remember(fans, today):
    """Let everyone know whose pots they have at home."""
    global _known
    if (fans, today) != _known:
        _known = {k: dict(v) for k, v in fans.items()}, today
        for key in PEOPLE:
            life.OWN[key] = (lines(key), life.OWN[key][1])
