"""Simulated passing: pretend visitors a parent may switch on for one account.

Nothing is received or sent. The visitors are the cafe's own cast (townsfolk.py), so there
is nothing a stranger wrote. They are always labelled SIMULATED.
"""
import random

import hardware
import recipes
import state
import townsfolk

# family friendly games only. Add to it with care: this is what children will read
GAMES = ["Stardew Valley", "Minecraft", "Slime Rancher", "Untitled Goose Game", "A Short Hike", "Unpacking",
         "PowerWash Simulator", "Rocket League", "Overcooked! 2", "Portal 2", "Ooblets", "Cozy Grove"]
DAILY = 3               # visitors in one day
REGULARS = len(townsfolk.PEOPLE)     # the whole cast; after that the same ones come back
EVERY = 300             # seconds between them, while the game is open
FIRST_AFTER = 20


def visitor(number):
    """One of the cafe's own cast, and only them. The same number is always the same one."""
    number %= REGULARS
    person = list(townsfolk.PEOPLE.values())[number]
    rng = random.Random(f"simulated {number}")
    games = rng.sample(GAMES, 3)
    return {"id": f"51ca57{number:010x}", "name": person["name"], "look": dict(person["look"]),
            "status": person["lines"][0][:40], "picture": b"", "last": games[0], "fav": games[1:2], "most": games,
            "device": rng.choice(hardware.DEVICES), "os": rng.choice(["SteamOS", "Bazzite"]),
            "bring": rng.choice(recipes.INGREDIENTS), "cafe": state.made_up(rng),
            "record": [rng.randrange(n) for n in (30, 60, 25, 9, 80)]}


def townsperson(guest_id):
    """Which of the cast this pretend visitor is, or None."""
    return next((key for n, key in enumerate(townsfolk.PEOPLE) if visitor(n)["id"] == guest_id), None)


def next_visitor(guests, today, blocked, rng=random):
    """Who comes next, or None when enough have come today. guests: the whole guest book."""
    pretend = {g["id"]: g for g in guests if g.get("simulated")}
    if sum(g.get("last_day") == today for g in pretend.values()) >= DAILY:
        return None
    back = [n for n in range(REGULARS) if visitor(n)["id"] in pretend
            and pretend[visitor(n)["id"]].get("last_day") != today]
    new = [n for n in range(REGULARS) if visitor(n)["id"] not in pretend and visitor(n)["id"] not in blocked]
    if back and (not new or rng.random() < .35):
        return visitor(rng.choice(back))
    return visitor(rng.choice(new)) if new else None
