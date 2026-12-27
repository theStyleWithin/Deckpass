"""How long a child has had Deckpass open. Kept on this device, for their parents.

Only Deckpass is counted, never other games. Nothing is sent anywhere: the
developer has no dashboard and cannot see how anyone plays.
"""
import time
from pathlib import Path

from store import read_json, write_json

DAYS = 30


def load(folder):
    saved = read_json(Path(folder) / "playtime.json", [])
    return [s for s in saved if isinstance(s, list) and len(s) == 2
            and all(isinstance(t, (int, float)) for t in s) and s[0] <= s[1]]


def record(folder, start, end):
    """Save one visit, replacing its earlier saves, and drop what is over 30 days old."""
    visits = [s for s in load(folder) if s[0] != start and s[1] > end - DAYS * 86400]
    write_json(Path(folder) / "playtime.json", visits + [[start, end]])


def date(t):
    return time.strftime("%Y-%m-%d", time.localtime(t))


def week(visits, now=None):
    """[(day name, minutes)] for the last seven days, ending today."""
    now = now or time.time()
    noon = time.mktime(time.localtime(now)[:3] + (12, 0, 0, 0, 0, -1))
    out = []
    for back in range(6, -1, -1):
        day = noon - back * 86400
        seconds = sum(end - start for start, end in visits if date(start) == date(day))
        name = "TODAY" if back == 0 else time.strftime("%a", time.localtime(day)).upper()
        out.append((name, int(seconds // 60)))
    return out


def today(visits, now=None):
    now = now or time.time()
    return [(start, end) for start, end in visits if date(start) == date(now)]


def clock(minutes):
    return f"{minutes // 60}:{minutes % 60:02d}"
