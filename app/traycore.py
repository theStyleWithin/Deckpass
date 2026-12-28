"""What the tray icon shows and does, the same on every system. tray.py and wintray.py draw it."""
import asyncio
import os
import shutil
import subprocess
import sys
from pathlib import Path

from store import read_json
import awards
import traylink

STATUS, VISITORS, OPEN, PAUSE, QUIT, BLUETOOTH, LIGHT, SOUND = 1, 2, 3, 4, 5, 6, 7, 8
WINDOW, HIDE, MUSIC, CLOSE = 9, 10, 11, 12

CUP = ["......................",
       "......s....s..........",
       ".....s....s...........",
       "......s....s..........",
       "......................",
       "...oooooooooooo.......",
       "...ogggggggggoooooo...",
       "...ogggggggggo....o...",
       "...ogggggggggo....o...",
       "...ogggggggggo....o...",
       "...ogggggggggoooooo...",
       "....ogggggggoo........",
       ".....ooooooo..........",
       "......................",
       ".oooooooooooooooo.....",
       "..oooooooooooooo......"]


LIGHTS = {True: (80, 210, 110), False: (232, 76, 76)}       # Bluetooth on, off


def icon(passing=True, bluetooth=True):
    """[[width, height, ARGB bytes]], drawn here so the helper needs no graphics library.

    The cup is gold while passing and grey when not; the dot says whether Bluetooth is on.
    """
    gold = (240, 184, 80) if passing else (150, 140, 135)
    colors = {"o": (244, 226, 190), "g": gold, "s": (170, 170, 190)}
    rows = ["." * 22] * 3 + CUP + ["." * 22] * 3
    data = bytearray()
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            from_light = (x - 17) ** 2 + (y - 17) ** 2
            if from_light <= 14:
                data += bytes((255, *LIGHTS[bluetooth]))
            elif from_light <= 25:
                data += bytes((255, 25, 18, 25))            # dark ring, so it shows on any panel
            elif c == "." or (not passing and c == "s"):
                data += bytes(4)
            else:
                data += bytes((255, *colors[c]))
    return [[22, len(rows), bytes(data)]]


def open_command():
    image = os.environ.get("APPIMAGE") or os.environ.get("DECKPASS_EXE")
    if image:
        return [image]
    return [sys.executable, str(Path(__file__).resolve().parent / "deckpass.py")]


class Core:
    def __init__(self, helper, on_quit):
        self.helper, self.on_quit = helper, on_quit
        self.folder = Path(helper.root)        # pause, status and the switch are device-wide
        self.shown = self.read()

    def read(self):
        """(status line, visitors line, paused by you, may switch Bluetooth on, Bluetooth is on,
        notification sound is on)"""
        paused = (self.folder / "paused").exists()
        saved = read_json(self.folder / "status.json", {})
        state = saved.get("state")
        status = "Passing: paused" if paused else {
            "ON": "Passing: on", "OFF": "Passing: off for now",
            "NO BLUETOOTH": "Passing: no Bluetooth", "BLUETOOTH OFF": "Passing: Bluetooth is off",
            "BLUETOOTH BLOCKED": "Passing: Bluetooth needs permission"}.get(state, "Passing: starting")
        try:
            waiting = len(list((Path(self.helper.folder) / "inbox").glob("*.card")))
        except OSError:
            waiting = 0
        visitors = {0: "No new visitors", 1: "1 visitor waiting"}.get(waiting, f"{waiting} visitors waiting")
        cafe = traylink.cafe(self.folder)
        window = None if cafe is None else (cafe.get("hidden") is True, cafe.get("quiet") is True)
        return status, visitors, paused, (self.folder / "bluetooth-on").exists(), saved.get("bluetooth") is True, \
            awards.sound_on(self.folder), window

    def entries(self):
        status, visitors, paused, _, radio, _, window = self.shown
        hidden, quiet = window or (False, False)
        light = "🟢 Bluetooth is on" if radio else "🔴 Bluetooth is off"
        return {LIGHT: (light, False), STATUS: (status, False), VISITORS: (visitors, False), OPEN: ("Open Deckpass", True),
                WINDOW: ("Open in a window", True),
                HIDE: ("Minimize to tray", window is not None and not hidden),
                MUSIC: ("Play cafe sounds" if quiet else "Pause cafe sounds", window is not None),
                CLOSE: ("Close the cafe", window is not None),
                PAUSE: ("Resume passing" if paused else "Pause passing", True),
                BLUETOOTH: ("Turn Bluetooth on for me", True),
                SOUND: ("Notification sound", True),
                QUIT: ("Quit until next start", True)}

    def clicked(self, number):
        if number == OPEN:
            self.open_cafe()
        elif number == WINDOW:
            self.open_cafe(window=True)
        elif number in (HIDE, MUSIC, CLOSE):
            traylink.ask(self.folder, {HIDE: "tray", MUSIC: "sound", CLOSE: "close"}[number])
        elif number == PAUSE:
            flag = self.folder / "paused"
            flag.unlink() if flag.exists() else flag.touch()
            self.refresh()
        elif number == BLUETOOTH:
            flag = self.folder / "bluetooth-on"
            if flag.exists():
                flag.unlink()
            else:
                flag.touch()
                self.asking = asyncio.ensure_future(self.helper.turn_on())
            self.refresh()
        elif number == SOUND:
            awards.switch_sound(self.folder)
            self.refresh()
        elif number == QUIT:
            window = traylink.cafe(self.folder)
            if window and window.get("hidden"):
                traylink.ask(self.folder, "show")       # without the icon there would be no way back
            self.on_quit()

    def open_cafe(self, window=False):
        if traylink.cafe(self.folder):              # already open: just bring it back
            traylink.ask(self.folder, "window" if window else "show")
            return
        command = open_command() + (["--windowed"] if window else [])
        try:
            # its own unit, so restarting the helper never closes your cafe
            if shutil.which("systemd-run") and subprocess.run(
                    ["systemd-run", "--user", "--collect", "--quiet", "--", *command],
                    capture_output=True, timeout=10).returncode == 0:
                return
            subprocess.Popen(command, start_new_session=True)
        except (OSError, subprocess.SubprocessError) as e:
            print("could not open the cafe:", e, flush=True)

    def should_chime(self):
        """The owner of the cafe that is passing chose whether to hear about it."""
        self.chime = read_json(self.helper.folder / "cafe.json", {}).get("notify") is True
        if self.chime and awards.sound_on(self.folder):
            awards.ring(self.helper.folder)

    @staticmethod
    def arrived(count):
        return f"Deckpass received {count} visitor{'' if count == 1 else 's'}!"
