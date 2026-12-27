"""What is playing: a lofi track on a loop, or your songs in order."""
import random
import sys
from pathlib import Path

import pygame

HERE = Path(__file__).resolve().parent
MUSIC = [p for p in (HERE / "music", HERE.parent / "assets" / "music") if p.is_dir()]
TRACKS = ["rainy-window", "morning-pour", "last-table"]
REPEATS = ("all", "one", "off")


class Player:
    def __init__(self, data, library, sound_ok):
        self.data, self.library, self.ok = data, library, sound_ok
        self.queue, self.current = [], None     # your songs; None means lofi
        self.paused, self.offset = False, 0.0

    def _start(self, path, loops=0, at=0.0):
        self.paused, self.offset = False, at
        if not self.ok:
            return True
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.play(loops=loops, start=at)
            return True
        except (pygame.error, OSError) as e:
            print("music:", e, file=sys.stderr)
            return False

    def lofi(self, n=None):
        if n is not None:
            self.data["track"] = n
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
        if self.ok:
            pygame.mixer.music.pause() if self.paused else pygame.mixer.music.unpause()

    def position(self):
        if not self.ok:
            return self.offset
        return self.offset + max(0, pygame.mixer.music.get_pos()) / 1000

    def seek(self, at):
        if self.current and not self.current.lower().endswith(".wav"):
            self._start(self.current, at=at)

    def update(self):
        if self.ok and self.current and not self.paused and not pygame.mixer.music.get_busy():
            self.skip(finished=True)
