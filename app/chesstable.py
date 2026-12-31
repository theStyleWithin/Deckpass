"""Chess on the patio, looked down on: the board, the cat girl across it and your coffee beside."""
import math
import random
import threading

import pygame

import art
import chessrules
import hd
from art import CREAM, GOLD, INK, ROSE, TEAL, WHITE, WOOD, center, rect

SIDE = 40                       # a square, on the 640x400 picture (80 on the HD one)
LEFT, TOP = 160, 36
PAUSE = 45                      # she never answers faster than this
SAYS = {"start": "YOU'RE WHITE. YOUR MOVE!", "think": "HMM... LET ME SEE.", "go": "YOUR TURN.",
        "take": "I'LL HAVE THAT ONE. NYA!", "lost": "OH! MY PIECE!", "check": "CHECK!",
        "checked": "EEP, I'M IN CHECK!", "mate": "CHECKMATE! GOOD GAME, NYA.",
        "mated": "YOU WIN! YOU'RE AMAZING!", "stalemate": "STALEMATE. SO CLOSE!",
        "fifty": "FIFTY MOVES, NOTHING DOING. A DRAW.", "again": "ROUND AND ROUND! A DRAW.",
        "thin": "NOT ENOUGH LEFT TO WIN. A DRAW."}
_made = {}


# ---- the pieces, drawn here -------------------------------------------------
def _shape(kind):
    """Outlines of one piece in an 80 by 80 square: (polygons, circles)."""
    base = [(18, 72), (20, 64), (60, 64), (62, 72)]
    collar = [(25, 64), (28, 58), (52, 58), (55, 64)]
    polys, rounds = [base, collar], []
    if kind == "p":
        polys.append([(31, 58), (36, 40), (44, 40), (49, 58)])
        polys.append([(29, 42), (33, 37), (47, 37), (51, 42)])
        rounds.append((40, 29, 11))
    elif kind == "r":
        polys.append([(29, 58), (31, 32), (49, 32), (51, 58)])
        polys.append([(24, 34), (24, 16), (32, 16), (32, 23), (36, 23), (36, 16), (44, 16), (44, 23), (48, 23),
                      (48, 16), (56, 16), (56, 34)])
    elif kind == "n":
        polys.append([(28, 58), (30, 46), (40, 38), (38, 35), (22, 44), (16, 37), (27, 22), (35, 18), (37, 8),
                      (44, 17), (54, 24), (58, 38), (53, 58)])
    elif kind == "b":
        polys.append([(31, 58), (35, 44), (45, 44), (49, 58)])
        polys.append([(40, 14), (49, 24), (52, 35), (46, 45), (34, 45), (28, 35), (31, 24)])
        rounds.append((40, 11, 5))
    elif kind == "q":
        polys.append([(29, 58), (32, 42), (19, 19), (31, 33), (33, 13), (40, 31), (47, 13), (49, 33), (61, 19),
                      (48, 42), (51, 58)])
        rounds += [(19, 17, 4), (33, 11, 4), (47, 11, 4), (61, 17, 4)]
    else:
        polys.append([(29, 58), (33, 40), (23, 32), (26, 22), (36, 22), (40, 28), (44, 22), (54, 22), (57, 32),
                      (47, 40), (51, 58)])
        polys.append([(37, 26), (37, 16), (31, 16), (31, 10), (37, 10), (37, 4), (43, 4), (43, 10), (49, 10),
                      (49, 16), (43, 16), (43, 26)])
    return polys, rounds


def piece(p):
    if p in _made:
        return _made[p]
    fill, shade, light = (((250, 240, 222), (208, 186, 164), (255, 253, 246)) if p.isupper()
                          else ((106, 62, 100), (70, 38, 72), (160, 108, 146)))
    polys, rounds = _shape(p.lower())
    s = pygame.Surface((80, 80), pygame.SRCALPHA)
    for grow, colour in ((3, INK), (0, fill)):                  # the outline first, then the body over it
        for poly in polys:
            pygame.draw.polygon(s, colour, poly)
            if grow:
                pygame.draw.polygon(s, colour, poly, grow * 2)
        for x, y, r in rounds:
            pygame.draw.circle(s, colour, (x, y), r + grow)
    body = pygame.mask.from_threshold(s, (*fill, 255), (1, 1, 1, 255))
    for colour, keep in ((shade, lambda x: x > 44), (light, lambda x: 30 <= x < 35)):
        for x in range(80):
            if keep(x):
                for y in range(80):
                    if body.get_at((x, y)):
                        s.set_at((x, y), colour)
    for y in (58, 64):
        pygame.draw.line(s, INK, (26, y), (54, y), 2)
    if p.lower() == "b":
        pygame.draw.line(s, INK, (44, 21), (36, 33), 3)
    if p.lower() == "n":
        pygame.draw.circle(s, INK, (34, 27), 3)
    _made[p] = s
    return s


def board_art():
    if "board" not in _made:
        rng = random.Random(3)
        s = pygame.Surface((1280, 800))
        for y in range(0, 800, 100):                            # the table top it all sits on
            tone = rng.choice(((132, 84, 56), (122, 76, 52), (142, 92, 60)))
            s.fill(tone, (0, y, 1280, 100))
            for _ in range(70):
                x, yy = rng.randrange(1280), y + rng.randrange(4, 96)
                pygame.draw.line(s, [max(0, c - rng.randrange(8, 26)) for c in tone], (x, yy), (x + rng.randrange(30, 190), yy), 2)
            s.fill((78, 46, 36), (0, y, 1280, 4))
        x0, y0, size = LEFT * 2, TOP * 2, SIDE * 16
        shadow = pygame.Surface((size + 80, size + 80), pygame.SRCALPHA)
        pygame.draw.rect(shadow, (0, 0, 0, 90), shadow.get_rect(), border_radius=26)
        s.blit(shadow, (x0 - 26, y0 - 22))
        pygame.draw.rect(s, INK, (x0 - 34, y0 - 34, size + 68, size + 68), border_radius=18)
        pygame.draw.rect(s, (188, 134, 80), (x0 - 30, y0 - 30, size + 60, size + 60), border_radius=16)
        pygame.draw.rect(s, INK, (x0 - 6, y0 - 6, size + 12, size + 12))
        for sq in range(64):
            r, c = divmod(sq, 8)
            tone = (238, 208, 164) if (r + c) % 2 == 0 else (164, 106, 76)
            box = pygame.Rect(x0 + c * 80, y0 + r * 80, 80, 80)
            s.fill(tone, box)
            for _ in range(9):
                yy, xx = box.y + rng.randrange(4, 76), box.x + rng.randrange(0, 40)
                pygame.draw.line(s, [max(0, v - rng.randrange(6, 16)) for v in tone], (xx, yy), (xx + rng.randrange(12, 40), yy), 2)
        _made["board"] = s
    return _made["board"]


class Table:
    """One game: the board, whose turn it is, and her thinking."""

    def __init__(self, level="GENTLE"):
        self.level, self.game = level, chessrules.Game()
        self.cursor, self.picked, self.promote = [4, 6], None, None
        self.says, self.over, self.wait, self.glide = SAYS["start"], None, 0, None
        self.thinker = self.answer = None

    # -- her turn -------------------------------------------------------------
    def think(self):
        seconds, deepest, slack = chessrules.LEVELS[self.level]
        now = self.game.now
        seen = frozenset(p.key() for p in self.game.positions[:-1])
        thinker, out = chessrules.Thinker(seconds, deepest), []
        worker = threading.Thread(target=lambda: out.append(thinker.best(now, seen, slack)), daemon=True)
        self.thinker, self.answer, self.wait = thinker, (worker, out, now), 0
        worker.start()

    def stop(self):
        if self.thinker:
            self.thinker.stop = True
        self.thinker = self.answer = None

    def step(self):
        if self.glide:
            self.glide[2] += 1
            if self.glide[2] >= 10:
                self.glide = None
        if self.over or self.game.now.white:
            return
        if not self.answer:
            self.think()
        self.wait += 1
        worker, out, asked = self.answer
        if self.wait >= PAUSE and not worker.is_alive() and asked is self.game.now:
            self.thinker = self.answer = None
            move = out[0] if out and out[0] else self.game.now.moves()[0]
            self.make(move)

    def make(self, move):
        white = self.game.now.white
        board = self.game.now.board
        took = board[move[1]] != "." or board[move[0]] in "Pp" and move[1] == self.game.now.passing
        self.game.play(move)
        self.glide = [move[0], move[1], 0]
        self.over = self.game.result()
        check = self.game.now.in_check()
        if self.over == "mate":
            self.says = SAYS["mated" if white else "mate"]
        elif self.over:
            self.says = SAYS[self.over]
        elif white:
            self.says = SAYS["checked" if check else "lost" if took else "think"]
        else:
            self.says = SAYS["check" if check else "take" if took else "go"]

    # -- your turn ------------------------------------------------------------
    def yours(self):
        return self.game.now.white and not self.over and self.promote is None

    def choose(self, sq):
        """A square was chosen: pick a piece up, or put it down."""
        if not self.yours():
            return
        moves = self.game.now.moves()
        if self.picked is not None:
            to = [m for m in moves if m[0] == self.picked and m[1] == sq]
            if to:
                self.picked = None
                if len(to) > 1:
                    self.promote = sq, to
                else:
                    self.make(to[0])
                return
        self.picked = sq if any(m[0] == sq for m in moves) and sq != self.picked else None

    def crown(self, kind):
        if self.promote:
            move = next(m for m in self.promote[1] if m[2] == kind)
            self.promote = None
            self.make(move)

    def undo(self):
        """Take back your last move, and her answer to it."""
        plies = 2 if self.game.now.white else 1
        if len(self.game.history) >= plies:
            self.stop()
            self.game.undo(plies)
            self.picked = self.promote = self.over = self.glide = None
            self.says = "ALL RIGHT, TAKE IT BACK."

    # -- drawing --------------------------------------------------------------
    def scene(self, s, tick, maid, cup):
        """The HD part: table, board, pieces, her, and the cup steaming beside it."""
        s.blit(board_art(), (0, 0))
        x0, y0 = LEFT * 2, TOP * 2

        def box(sq):
            return pygame.Rect(x0 + sq % 8 * 80, y0 + sq // 8 * 80, 80, 80)

        def wash(sq, colour):
            tint = pygame.Surface((80, 80), pygame.SRCALPHA)
            tint.fill(colour)
            s.blit(tint, box(sq))

        now = self.game.now
        if self.game.history:
            for sq in self.game.history[-1][0][:2]:
                wash(sq, (255, 214, 90, 90))
        if now.in_check():
            wash(now.king(now.white), (232, 60, 80, 130))
        if self.picked is not None:
            wash(self.picked, (90, 200, 190, 140))
            for m in now.moves():
                if m[0] == self.picked:
                    at = box(m[1]).center
                    if now.board[m[1]] == ".":
                        pygame.draw.circle(s, (60, 150, 144), at, 11)
                    else:
                        pygame.draw.circle(s, (210, 70, 90), at, 38, 6)
        moving = self.glide[1] if self.glide else None
        for sq, p in enumerate(now.board):
            if p == ".":
                continue
            at = pygame.Vector2(box(sq).topleft)
            if sq == moving:
                k = self.glide[2] / 10
                at = pygame.Vector2(box(self.glide[0]).topleft).lerp(at, k * k * (3 - 2 * k))
            lift = 9 if sq == self.picked else 0
            pygame.draw.ellipse(s, (60, 36, 34), (at.x + 14, at.y + 64, 52, 13))
            s.blit(piece(p), (at.x, at.y - lift))
        for white, y in ((False, 682), (True, 112)):            # what each side has lost
            for n, p in enumerate(self.game.taken(white)):
                small = pygame.transform.smoothscale(piece(p), (40, 40))
                s.blit(small, (1006 + n % 6 * 38, y + (n // 6) * (-36 if not white else 36)))
        if maid:
            big = pygame.transform.scale(maid, (maid.get_width() * 330 // maid.get_height(), 330))
            s.blit(big, (140 - big.get_width() // 2, 190))
        self.coffee(s, tick, cup, (1130, 420))

    def coffee(self, s, tick, cup, at):
        x, y = at
        pygame.draw.ellipse(s, (70, 40, 34), (x - 96, y + 34, 196, 76))
        pygame.draw.ellipse(s, INK, (x - 92, y + 20, 184, 78))
        pygame.draw.ellipse(s, (240, 232, 222), (x - 88, y + 22, 176, 70))
        pygame.draw.ellipse(s, (212, 198, 190), (x - 56, y + 38, 112, 40))
        big = pygame.transform.scale(cup, (cup.get_width() * 130 // cup.get_height(), 130))
        s.blit(big, (x - big.get_width() // 2, y - 62))
        steam = pygame.Surface((160, 150), pygame.SRCALPHA)
        for n in range(3):
            for i in range(24):
                k = ((tick * .7 + i * 6 + n * 31) % 144) / 144
                px = 80 + (n - 1) * 24 + math.sin(k * 7 + tick / 40 + n) * 11 * k
                pygame.draw.circle(steam, (255, 250, 244, int(105 * math.sin(k * math.pi))), (int(px), int(146 - k * 138)), int(3 + k * 7))
        s.blit(steam, (x - 80, y - 200))
