"""Deckpass Maintenance: a research tool for passing, run beside the game. Its own program, not part of the game.

START RECORDING, open Deckpass and play; the record stops by itself after ten minutes.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", "0")     # the game has the pad while you play it
if __package__ in (None, "") and (Path(__file__).resolve().parent.parent / "app").is_dir():
    sys.path.append(str(Path(__file__).resolve().parent.parent / "app"))     # run from the source

import pygame

import art
from art import BTN, CREAM, GOLD, INK, TEAL, WOOD, center, rect, text
from recorder import Recorder
from store import data_dir

W, H = 640, 400
BUTTONS = (("record", pygame.Rect(170, 96, 300, 40)), ("hardware", pygame.Rect(470, 156, 90, 24)),
           ("os", pygame.Rect(470, 188, 90, 24)), ("quit", pygame.Rect(270, 360, 100, 30)))


class Tool:
    def __init__(self, folder):
        self.recorder, self.focus, self.running = Recorder(folder), 0, True
        self.asking = None          # a choice waiting for a second press, because NO deletes the log

    def act(self, name):
        r = self.recorder
        asked, self.asking = self.asking, None      # pressing anything else keeps the log
        if name == "record":
            r.stop() if r.on else r.start()
        elif name in ("hardware", "os"):
            if r.keeps[name] and asked != name and r.saved():
                self.asking = name
            else:
                r.choose(name)
        elif name == "quit":
            self.running = False

    def step_focus(self, by):
        self.focus, self.asking = (self.focus + by) % len(BUTTONS), None

    def draw(self, s):
        r = self.recorder
        s.fill((44, 30, 34))
        rect(s, 20, 12, 600, 340, CREAM, INK)
        center(s, 320, 24, "DECKPASS MAINTENANCE", INK, 3)
        center(s, 320, 52, "RECORDS WHAT PASSING DOES WHILE YOU PLAY DECKPASS.", WOOD)
        center(s, 320, 68, "NO NAMES OR GAMES ARE IN IT, AND NOTHING IS SENT.", WOOD)
        left = r.left()
        labels = {"record": f"STOP RECORDING  {left // 60}:{left % 60:02d}" if r.on else "START RECORDING",
                  "hardware": "YES" if r.keeps["hardware"] else "NO", "os": "YES" if r.keeps["os"] else "NO",
                  "quit": "QUIT"}
        if self.asking:
            labels[self.asking] = "DELETE?"
        text(s, 80, 164, "RECORD DEVICE TYPE", INK)
        text(s, 80, 196, "RECORD SYSTEM AND VERSIONS", INK)
        for n, (name, box) in enumerate(BUTTONS):
            lit = name == "record" and r.on or name in r.keeps and r.keeps[name]
            rect(s, box.x, box.y, box.w, box.h, TEAL if lit else BTN, INK)
            center(s, box.centerx, box.centery - 4, labels[name], CREAM)
            if n == self.focus:
                pygame.draw.rect(s, GOLD, box.inflate(8, 8), 2)
        rect(s, 40, 222, 560, 104, INK, GOLD)
        lines = r.latest or ["NOTHING RECORDED YET."]
        if self.asking:
            lines = []
            center(s, 320, 240, "CHOOSING NO DELETES THE SAVED LOG.", GOLD, 2)
            center(s, 320, 272, "IT CANNOT BE BROUGHT BACK.", CREAM, 2)
            center(s, 320, 304, "PRESS DELETE? AGAIN, OR MOVE AWAY TO KEEP IT.", CREAM)
        for n, line in enumerate(lines):
            shown = "".join(c if c in art.FONT else " " for c in line.upper())
            text(s, 48, 228 + n * 12, shown[:68], CREAM)
        text(s, 40, 334, f"SAVED AS {r.path.name.upper()}", TEAL)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    tool = Tool(data_dir())
    pygame.init()
    window = pygame.display.set_mode((W * 2, H * 2), pygame.RESIZABLE)
    pygame.display.set_caption("Deckpass Maintenance")
    pads = []
    try:
        from pygame._sdl2 import controller
        controller.init()
    except (ImportError, pygame.error):
        controller = None
    screen, clock, frames = pygame.Surface((W, H)), pygame.time.Clock(), 0
    try:
        while tool.running:
            for event in pygame.event.get():
                size = window.get_size()
                if event.type == pygame.QUIT:
                    tool.running = False
                elif event.type == pygame.CONTROLLERDEVICEADDED and controller:
                    pads.append(controller.Controller(event.device_index))
                elif event.type == pygame.CONTROLLERBUTTONDOWN:
                    if event.button in (pygame.CONTROLLER_BUTTON_DPAD_DOWN, pygame.CONTROLLER_BUTTON_DPAD_RIGHT):
                        tool.step_focus(1)
                    elif event.button in (pygame.CONTROLLER_BUTTON_DPAD_UP, pygame.CONTROLLER_BUTTON_DPAD_LEFT):
                        tool.step_focus(-1)
                    elif event.button == pygame.CONTROLLER_BUTTON_A:
                        tool.act(BUTTONS[tool.focus][0])
                    elif event.button == pygame.CONTROLLER_BUTTON_B:
                        tool.asking = None
                elif event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_DOWN, pygame.K_RIGHT, pygame.K_TAB):
                        tool.step_focus(1)
                    elif event.key in (pygame.K_UP, pygame.K_LEFT):
                        tool.step_focus(-1)
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        tool.act(BUTTONS[tool.focus][0])
                    elif event.key == pygame.K_ESCAPE:
                        tool.asking = None
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    at = event.pos[0] * W // size[0], event.pos[1] * H // size[1]
                    hit = [name for name, box in BUTTONS if box.collidepoint(at)]
                    if not hit:
                        tool.asking = None
                    for name in hit:
                        tool.act(name)
            tool.recorder.tick()
            tool.draw(screen)
            window.blit(pygame.transform.scale(screen, window.get_size()), (0, 0))
            pygame.display.flip()
            clock.tick(15)
            frames += 1
            if "--smoke" in argv and frames == 5:
                print("smoke ok")
                break
    finally:
        tool.recorder.stop()            # the socket goes with the tool
        pygame.quit()


if __name__ == "__main__":
    main()
