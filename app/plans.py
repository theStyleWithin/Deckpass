"""Game nights and other plans on the calendar, and saying when their time comes.

HARD RULE: the calendar is never shared over Bluetooth. No plan, note, date or played-game history may
go into the card or anything else passing sends.

Kept in the player's own folder on this device; nothing is sent anywhere. Both the cafe and the
background helper look, and whichever gets there first tells you, so a plan is told only once.
"""
import datetime
import fcntl
from contextlib import contextmanager
from pathlib import Path

from store import read_json, write_json

WHEN = "%Y-%m-%d %H:%M"
MOST, LONGEST = 100, 34
LATE = datetime.timedelta(days=1)       # older than this when first seen, and it is not worth saying


def moment(text):
    try:
        return datetime.datetime.strptime(text, WHEN)
    except (TypeError, ValueError):
        return None


def load(folder):
    """Plans in time order. Anything that does not look like one is left out."""
    saved = read_json(Path(folder) / "plans.json", [])
    good = [{"at": p["at"], "text": p["text"][:LONGEST], "told": p.get("told") is True}
            for p in (saved if isinstance(saved, list) else [])
            if isinstance(p, dict) and isinstance(p.get("text"), str) and moment(p.get("at"))]
    return sorted(good, key=lambda p: p["at"])[-MOST:]


@contextmanager
def changing(folder):
    """The plans, to be changed, with the other program kept waiting."""
    Path(folder).mkdir(parents=True, exist_ok=True)
    with open(Path(folder) / "plans.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        plans = load(folder)
        before = [dict(p) for p in plans]
        yield plans
        if plans != before:
            write_json(Path(folder) / "plans.json", sorted(plans, key=lambda p: p["at"])[-MOST:])


def add(folder, at, text):
    """False if the calendar is full of plans still to come. Old ones make room by themselves."""
    with changing(folder) as plans:
        while len(plans) >= MOST and any(p["told"] for p in plans):
            plans.remove(next(p for p in plans if p["told"]))       # the list is in time order
        if len(plans) >= MOST:
            return False
        plans.append({"at": at.strftime(WHEN), "text": text[:LONGEST], "told": False})
    return True


def remove(folder, plan):
    with changing(folder) as plans:
        plans[:] = [p for p in plans if (p["at"], p["text"]) != (plan["at"], plan["text"])]


def due(folder, now=None):
    """Plans whose time has just come. Each is handed out once."""
    now = now or datetime.datetime.now()
    if not any(not p["told"] and moment(p["at"]) <= now for p in load(folder)):
        return []                       # nearly always: nothing to write, no need to wait in line
    out = []
    with changing(folder) as plans:
        for p in plans:
            if not p["told"] and moment(p["at"]) <= now:
                p["told"] = True
                if now - moment(p["at"]) < LATE:
                    out.append(p)
    return out
