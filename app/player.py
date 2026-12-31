"""What is playing: a lofi track on a loop, or your songs in order."""
import random
import sys
from pathlib import Path

import pygame

import clock

HERE = Path(__file__).resolve().parent
MUSIC = [p for p in (HERE / "music", HERE.parent / "assets" / "music") if p.is_dir()]
# the first three keep their places: a saved choice is a number in this list
TRACKS = ["rainy-window", "morning-pour", "last-table", "first-snow", "petal-walk", "sunny-iced", "leaf-fall",
          "sleigh-lights", "pumpkin-hour", "new-year-sparks", "sweet-on-you",
          "floating-isles", "lantern-village", "mirror-lake"]
SEASONAL = {"winter": "first-snow", "spring": "petal-walk", "summer": "sunny-iced", "autumn": "leaf-fall",
            "holidays": "sleigh-lights", "halloween": "pumpkin-hour", "new year": "new-year-sparks",
            "valentine": "sweet-on-you"}


def of_the_day():
    """The number of the track for the holiday, or else the season."""
    return TRACKS.index(SEASONAL[clock.holiday() or clock.true_season()])

REPEATS = ("all", "one", "off")


class Player:
    def __init__(self, data, library, sound_ok):
        self.data, self.library, self.ok = data, library, sound_ok
        self.queue, self.current = [], None     # your songs; None means lofi
        self.paused, self.offset = False, 0.0
        self.quiet = False                      # hushed from the tray, whatever the player chose

    def _start(self, path, loops=0, at=0.0):
        self.paused, self.offset = False, at
        if not self.ok:
            return True
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.play(loops=loops, start=at)
            if self.quiet:
                pygame.mixer.music.pause()
            return True
        except (pygame.error, OSError) as e:
            print("music:", e, file=sys.stderr)
            return False

    def lofi(self, n=None):
        if n is not None:
            self.data["track"] = n
        elif self.data.get("seasonal"):
            self.data["track"] = of_the_day()
        self.current = None
        if MUSIC:
            self._start(MUSIC[0] / (TRACKS[self.data["track"] % len(TRACKS)] + ".mp3"), loops=-1)

    def play(self, path, queue=None):
        """Play one of your songs; the queue is what follows it."""
        if queue is not None:
            self.queue = list(queue)
        if not Path(path).is_file() or not self._start(path):
            return False
        self.current = path
        return True

    def skip(self, step=1, finished=False):
        if self.current is None:
            self.data["seasonal"] = False       # picking by hand turns the calendar off
            return self.lofi((self.data["track"] + step) % len(TRACKS))
        if finished and self.data["repeat"] == "one" and self.play(self.current):
            return
        rest = [p for p in self.queue if Path(p).is_file()]
        while rest:
            here = rest.index(self.current) if self.current in rest else -1
            if self.data["shuffle"]:
                choice = random.choice([p for p in rest if p != self.current] or rest)
            elif finished and self.data["repeat"] == "off" and here + 1 >= len(rest):
                break
            else:
                choice = rest[(here + step) % len(rest)]
            if self.play(choice):
                return
            rest.remove(choice)         # it will not play: move on, don't retry it forever
            self.queue = [p for p in self.queue if p != choice]
        self.lofi()

    def pause(self):
        self.paused = not self.paused
        self._play_or_not()

    def hush(self, quiet):
        self.quiet = quiet
        self._play_or_not()

    def _play_or_not(self):
        if self.ok:
            pygame.mixer.music.pause() if self.paused or self.quiet else pygame.mixer.music.unpause()

    def position(self):
        if not self.ok:
            return self.offset
        return self.offset + max(0, pygame.mixer.music.get_pos()) / 1000

    def seek(self, at):
        if self.current and not self.current.lower().endswith(".wav"):
            self._start(self.current, at=at)

    def follow(self, on):
        """Let the season and the holidays pick the track, or stop doing so."""
        self.data["seasonal"] = on
        if on:
            self.lofi()

    def update(self):
        if self.current is None and not self.paused and self.data.get("seasonal") and self.data["track"] != of_the_day():
            self.lofi()                             # the date moved on while the cafe was open
        if self.ok and self.current and not self.paused and not self.quiet and not pygame.mixer.music.get_busy():
            self.skip(finished=True)
