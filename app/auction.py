"""Auction day on the patio: the cat girl volunteers to call it, and the cast outbid each other for your pots.

What a pot fetches is settled by pottery.price when the auction starts, and paid then. This is the showing of it.
"""
import random

import hd
import pottery
import townsfolk

OPEN = 5                                    # where the bidding starts
INTRO, BID, CALL = 2.6, 1.1, 1.2            # seconds: her pitch, each bid, each "going..."


def bidding(pot, week, price):
    """[(who, coins)], rising to `price`; the last one takes it home. Always the same for that pot and week."""
    rng = random.Random(f"{pot['id']}|{week}")
    room = rng.sample(list(townsfolk.PEOPLE), 4)
    amounts, at = [], OPEN
    while at < price:
        amounts.append(at)
        at += rng.randrange(3, 10)
    amounts.append(price)
    out, last = [], None
    for coins in amounts:
        last = rng.choice([who for who in room if who != last])
        out.append((last, coins))
    return room, out


def length(bids):
    return INTRO + BID * len(bids) + CALL * 2


def moment(bids, seconds):
    """(stage, who, coins): "pitch", "bid", "once", "twice" or "sold"."""
    if seconds < INTRO:
        return "pitch", None, OPEN
    n = int((seconds - INTRO) // BID)
    if n < len(bids):
        return ("bid", *bids[n])
    calls = int((seconds - INTRO - BID * len(bids)) // CALL)
    return (("once", "twice", "sold")[min(2, calls)], *bids[-1])


def nickname(pot):
    """What its new owner calls it: "TALL TEAL POT"."""
    colour = pottery.COLOURS[pottery.used(pot)[0]][0]
    height = pot.get("height", 1.0)
    return ("TALL " if height > .85 else "LITTLE " if height < .45 else "") + colour + " POT"


def described(pot):
    """How she pitches it."""
    colour = pottery.COLOURS[pottery.used(pot)[0]][0]
    height = pot.get("height", 1.0)
    size = "TALL " if height > .85 else "LITTLE " if height < .45 else ""
    extra = {1: " WITH A HANDLE", 2: " WITH TWO HANDLES"}.get(pot.get("handles", 0), "")
    return f"A {size}{colour} POT{extra}"


def words(stage, who, coins, pot, first):
    name = who and townsfolk.PEOPLE[who]["name"]
    if stage == "pitch":
        hello = "I'LL VOLUNTEER, BOSS! " if first else "NEXT UP! "
        return hello + f"{described(pot)}. WHO'LL START AT {coins}?"
    if stage == "bid":
        return f"{coins} FROM {name}! DO I HEAR MORE?"
    if stage == "sold":
        return f"SOLD! TO {name} FOR {coins} COINS!"
    return f"{coins} COINS... GOING {stage.upper()}..."


def figure(look, **how):
    return hd.made(*hd.figure(look, **how))


def host(cheering):
    return figure(hd.WAITRESS, apron=hd.WAITRESS_APRON, cat=hd.CAT, mood="happy" if cheering else "sweet", arm=1)


def bidder(who, cheering):
    return figure(townsfolk.PEOPLE[who]["look"], mood="happy" if cheering else "")
