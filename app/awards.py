"""Achievements: what you unlock by passing people and by doing things in your cafe.

Nothing here rewards time spent playing. Names of other players are never part of one.
"""
import array
import asyncio
import math
import os
import shutil
import subprocess
import sys
import threading
import time
import wave as wavfile
from pathlib import Path

import recipes
from state import COUNTER, ITEMS, default_state

# (key, title, how to get it)
AWARDS = (
    # passing people by
    ("hello", "HELLO, STRANGER", "WELCOME YOUR FIRST VISITOR."),
    ("regular", "A FAMILIAR FACE", "MEET SOMEONE A SECOND TIME."),
    ("five", "THE USUAL, PLEASE", "MEET THE SAME PERSON 5 TIMES."),
    ("crowd", "SMALL CROWD", "WELCOME 10 PEOPLE."),
    ("town", "TALK OF THE TOWN", "WELCOME 50 PEOPLE."),
    ("legend", "LOCAL LEGEND", "WELCOME 100 PEOPLE."),
    ("busy", "BUSY DAY", "WELCOME 5 PEOPLE IN ONE DAY."),
    ("full", "FULL HOUSE", "FILL EVERY CHAIR."),
    ("crossplay", "CROSSPLAY", "WELCOME A DECK AND A PC PLAYER."),
    # things to do in the cafe
    ("name", "NAME ON THE DOOR", "GIVE YOUR CAFE ITS OWN NAME."),
    ("buy", "NEW FURNITURE", "BUY A PIECE FOR THE CAFE."),
    ("paint", "FRESH PAINT", "PAINT A PIECE."),
    ("style", "REDECORATOR", "BUY A NEW LOOK."),
    ("layout", "CHECKPOINT", "SAVE A CAFE LAYOUT."),
    ("hire", "NOW HIRING", "HIRE A VISITOR TO WORK."),
    ("upgrade", "LEVEL UP", "UPGRADE THE COUNTER."),
    ("maxed", "TOP SHELF", "FULLY UPGRADE THE COUNTER."),
    ("dish", "CHEF'S FIRST", "PUT A DISH ON THE MENU."),
    ("menu", "FULL MENU", "PUT EVERY DISH ON THE MENU."),
    ("tunes", "YOUR OWN TUNES", "PLAY YOUR OWN MUSIC."),
)

STEPS = (1, 10, 50, 100)
# (key, short name, what to do once, what to do many times): each counts what the ACTIVITY page counts
LADDERS = (
    ("glass", "BROKE GLASS", "BREAK A WINDOW OR THE CASE.", "BREAK GLASS {} TIMES."),
    ("cups", "THREW A CUP", "THROW A CUP.", "THROW {} CUPS."),
    ("punch", "PUNCHED", "PUNCH SOMEONE.", "LAND {} PUNCHES."),
    ("lift", "PICKED UP", "PICK SOMEONE UP.", "PICK PEOPLE UP {} TIMES."),
    ("bounce", "HEAD BOUNCE", "BOUNCE OFF SOMEONE'S HEAD.", "BOUNCE OFF HEADS {} TIMES."),
    ("pat", "HEAD PATS", "PAT THE CAT GIRL.", "PAT THE CAT GIRL {} TIMES."),
    ("chess", "CHESS GAMES", "PLAY A GAME OF CHESS.", "PLAY {} GAMES OF CHESS."),
    ("win", "CHESS WINS", "BEAT THE CAT GIRL AT CHESS.", "BEAT HER {} TIMES."),
    ("porch", "PATIO VISITS", "STEP OUT ON THE PATIO.", "GO OUT ON THE PATIO {} TIMES."),
    ("view", "THE VIEW", "SIT BACK ON THE PATIO A WHILE.", "TAKE IN THE VIEW {} TIMES."),
    ("cook", "KITCHEN", "BAKE OR COOK SOMETHING.", "BAKE OR COOK {} TIMES."),
    ("stars", "STARGAZER", "LOOK THROUGH THE TELESCOPE.", "STARGAZE {} TIMES."),
    ("cat", "PATIO CAT", "PET THE PATIO CAT.", "PET THE CAT {} TIMES."),
    ("order", "ORDERS", "ORDER AT YOUR OWN TABLE.", "ORDER {} TIMES."),
)
AWARDS += tuple((f"{key}{n}", f"{name} {n}X", once if n == 1 else many.format(n))
                for key, name, once, many in LADDERS for n in STEPS)


# the star map: constellations found through the telescope, up to all of them
SKY_STEPS = (1, 10, 25, 44, 66, 88)
SKY_NAMES = ("FIRST LIGHT", "STAR SPOTTER", "SKY WATCHER", "HALF THE HEAVENS", "STAR CHARTER", "THE WHOLE SKY")
SKY_PAY = (10, 25, 40, 60, 90, 200)
AWARDS += tuple((f"sky{n}", name, "FIND A CONSTELLATION." if n == 1 else
                 "FIND ALL 88 CONSTELLATIONS." if n == 88 else f"FIND {n} CONSTELLATIONS.")
                for n, name in zip(SKY_STEPS, SKY_NAMES))


PAY = {1: 10, 10: 25, 50: 60, 100: 120}     # by step of a ladder; the cafe's own twenty pay 25


def pays(key):
    """Coins for your own wallet when this unlocks. The cafe's takings never see them."""
    if key.startswith("sky"):
        return dict(zip((f"sky{n}" for n in SKY_STEPS), SKY_PAY)).get(key, 25)
    step = next((n for name, *_ in LADDERS for n in STEPS if key == f"{name}{n}"), None)
    return PAY.get(step, 25)


RECORD = ("ACHIEVEMENTS", "GLASS BROKEN", "CHESS GAMES", "CHESS WINS", "PATIO VISITS")     # what a card may show


def record(data):
    """The short summary for your card: five totals, no dates, times or names."""
    at = tallies(data)
    return [min(99999, n) for n in (len([k for k in data.get("awards", []) if k in KEYS]), at["glass"],
                                    at["chess"], at["win"], at["porch"])]


def tallies(data):
    """How far along each ladder is, from the same counts the ACTIVITY page shows."""
    did = data.get("deeds", {}).get
    done = {what: sum(by.values()) for what, by in data.get("antics", {}).items()}
    return {"glass": sum(did(k, 0) for k in ("windows_punched", "windows_cup", "case_punched", "case_cup")),
            "cups": did("cups_thrown", 0), "punch": done.get("punched", 0), "lift": done.get("picked", 0),
            "bounce": did("bounces", 0), "pat": did("pats", 0), "chess": did("chess_games", 0),
            "win": did("chess_won", 0), "porch": did("porch_visits", 0), "view": did("views", 0), "stars": did("stargazes", 0), "cat": did("cat_pets", 0),
            "cook": did("cooked", 0), "order": done.get("ordered", 0)}


KEYS = [a[0] for a in AWARDS]
TITLES = {a[0]: a[1] for a in AWARDS}


def earned(data, guests, cafe_name, own_music, full_house):
    """Every award deserved right now. guests: the whole guest book."""
    came = [g for g in guests if not g.get("waiting")]
    days = [g.get("last_day") for g in came]
    devices = {g.get("device") for g in came}
    start = default_state()
    furniture = len(data["pieces"]) + sum(data["stored"].values())
    checks = {
        "hello": bool(came), "regular": any(g["count"] >= 2 for g in came),
        "five": any(g["count"] >= 5 for g in came), "crowd": len(came) >= 10, "town": len(came) >= 50,
        "legend": len(came) >= 100, "busy": any(days.count(d) >= 5 for d in set(days) if d),
        "full": full_house, "crossplay": {"Steam Deck", "PC"} <= devices,
        "name": cafe_name != "Cafe Deckadia", "buy": furniture > len(start["pieces"]),
        "paint": any(p.get("paint") for p in data["pieces"] if p["kind"] in ITEMS),
        "style": bool(data["owned"]), "layout": any(x is not None for x in data["layouts"]),
        "hire": any(g.get("staff") for g in came), "upgrade": data["counter"] >= 1,
        "maxed": data["counter"] >= len(COUNTER), "dish": bool(data["recipes"]),
        "menu": len(data["recipes"]) == len(recipes.RECIPES), "tunes": own_music,
    }
    for key, n in tallies(data).items():
        checks.update({f"{key}{step}": n >= step for step in STEPS})
    checks.update({f"sky{n}": len(data.get("sky", [])) >= n for n in SKY_STEPS})
    return [key for key in KEYS if checks[key]]


# the chime: an 80s coin reward. Two notes, "ba-ding", then a quick sparkle upward
# (seconds in, note in Hz, how long, how loud, pulse width, how fast it dies away, vibrato)
NOTES = ((0, 988, .08, .8, .25, 1, 0), (.08, 1319, .42, .8, .25, 5, 0),
         *((.42 + i * .045, f, .09, .55, .125, 3, 0) for i, f in enumerate((1319, 1568, 1976, 2637))),
         (.60, 2637, .5, .4, .125, 3, .008))
LOUDNESS = 8500         # of 32767: meant to be noticed, not to startle


def _pulse(duty, harmonics, size=1024):
    """One cycle of a softened pulse wave, the voice of 80s arcade machines."""
    return [1.3 * sum(math.sin(math.pi * k * duty) * math.cos(k * (math.tau * i / size - math.pi * duty)) / k
                      for k in range(1, harmonics + 1)) for i in range(size)]


def chime(rate=44100, channels=2):
    """The sound of an achievement, as 16-bit samples. Made in code, so it is ours."""
    wave = [0.0] * int(rate * 1.3)
    tables = {}
    for start, note, length, loud, duty, fade, vibrato in NOTES:
        key = duty, max(1, min(12, int(rate / 2 / note)))     # nothing above what the rate can carry
        table = tables.get(key) or tables.setdefault(key, _pulse(*key))
        first, phase = int(start * rate), 0.0
        for n in range(min(int(length * rate), len(wave) - first)):
            t = n / rate
            level = loud * math.exp(-fade * t) * min(1, t / .003) * min(1, (length - t) / .012)
            phase += note * (1 + vibrato * math.sin(math.tau * 7 * t) * min(1, t * 6)) / rate
            wave[first + n] += round(level * 12) / 12 * table[int(phase * len(table)) % len(table)]
    for delay, share in ((int(rate * .09), .28), (int(rate * .18), .14)):     # a short echo
        for i in range(len(wave) - 1, delay - 1, -1):
            wave[i] += wave[i - delay] * share
    peak = max(map(abs, wave)) or 1.0
    out = array.array("h")
    for i, v in enumerate(wave):
        tail = min(1.0, (len(wave) - i) / (rate * .15))
        out.extend([int(v / peak * tail * LOUDNESS)] * channels)
    return out


def sound_on(root):
    """The chime's own switch. It is for the whole device, like pausing."""
    return not (Path(root) / "chime-off").exists()


def switch_sound(root):
    flag = Path(root) / "chime-off"
    try:
        flag.unlink() if flag.exists() else flag.touch()
    except OSError as e:
        print(f"chime switch: {e}", file=sys.stderr)


PLAYERS = ("pw-play", "paplay", "aplay")    # whichever the system has


def ring(folder, again_after=20):
    """Play the chime without the game open, through the system's own player.

    Quiet if one rang moments ago, so a crowd does not turn into a racket.
    """
    path = Path(folder) / "chime.wav"
    player = "windows" if os.name == "nt" else next((p for p in map(shutil.which, PLAYERS) if p), None)
    last = getattr(ring, "last", -1e9)
    if not player or time.monotonic() - last < again_after:
        return False
    ring.last = time.monotonic()
    try:
        if not path.is_file():
            with wavfile.open(str(path), "wb") as out:
                out.setnchannels(2)
                out.setsampwidth(2)
                out.setframerate(44100)
                out.writeframes(chime().tobytes())
        if player == "windows":
            import winsound
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            return True
        # the system's player needs the system's libraries, not the ones we carry
        env = {k: v for k, v in os.environ.items() if k != "LD_LIBRARY_PATH"}
        subprocess.Popen([player, str(path)], env=env, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except (OSError, wavfile.Error) as e:
        print(f"chime: {type(e).__name__}: {e}", file=sys.stderr)
        return False
    return True


def pop_up(text, title="Achievement unlocked"):
    """A system notification, sent on the side so the cafe never waits for it."""
    if os.environ.get("DECKPASS_NO_SERVICE"):
        return
    if os.name == "nt":
        import winshell
        from traycore import icon
        winshell.toast(title, text, icon()[0])
        return

    async def send():
        from dbus_fast import BusType, Message, Variant
        from dbus_fast.aio import MessageBus

        bus = await MessageBus(bus_type=BusType.SESSION).connect()
        try:
            await bus.call(Message(
                destination="org.freedesktop.Notifications", path="/org/freedesktop/Notifications",
                interface="org.freedesktop.Notifications", member="Notify", signature="susssasa{sv}i",
                body=["Deckpass", 0, "", title, text, [],
                      {"desktop-entry": Variant("s", "deckpass"), "suppress-sound": Variant("b", True)}, -1]))
        finally:
            bus.disconnect()

    def run():
        try:
            asyncio.run(asyncio.wait_for(send(), 10))
        except Exception as e:      # no notification service: the in-game message is enough
            print(f"notification: {type(e).__name__}: {e}", file=sys.stderr)

    threading.Thread(target=run, daemon=True).start()
