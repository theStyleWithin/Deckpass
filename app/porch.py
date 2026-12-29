"""The porch, out of the front door: an outdoor lounge over a painted valley.

Sit down and the cat girl brings your order out. There is nowhere further to walk; the view is
for looking at. The steps at one end are the way home to the main screen.
"""
import math
import time

import pygame

import art
import chesstable
import clock
import floor
import hd
import hop
import journal_screen
import looks
import smash
import roam
import state
import vista
from art import CREAM, GOLD, INK, ROSE, TEAL, WHITE, WOOD, center, rect
from ui import View

W, H = roam.W, roam.H
RAIL = 190                                  # the porch's far edge
TABLES = ((200.0, 262.0), (440.0, 262.0))
CHAIR = 41
FACADE = 446.0                              # the cafe's front, at your back as you look out
CAFE_DOOR = (320.0, 420.0)
STEPS = (552.0, 300.0)
START = (320.0, 372.0)
CHESS = 1                                   # which table has the board
JOURNAL = 0                                 # and which has your journal, by the right hand chair
PANES = ((52, 44, 190, 118), (398, 44, 190, 118))       # the two windows, on the front's 640x200
PEER_FROM = (200.0, 440.0)                  # where each window looks in from, across the cafe
COMING, NOTICING = 120, 90                  # frames: her walk out, and her spotting you first
REACH, FAR_REACH = 66, 130
STEEP = {"third": 165.0, "first": 235.0, "free": 222.0}       # a level look, out over the valley
SEATED = {"third": 150.0, "first": 225.0, "free": 225.0}
_made = {}


def _art(key, wide, high, draw):
    if key not in _made:
        s = pygame.Surface((wide, high), pygame.SRCALPHA)
        draw(s)
        _made[key] = s
    return _made[key]


def rail():
    def draw(s):
        for x in (6, 18, 30, 42):
            s.fill(INK, (x - 1, 6, 6, 24)); s.fill((214, 170, 112), (x, 7, 4, 22))
        s.fill(INK, (0, 1, 58, 8)); s.fill((232, 190, 128), (0, 2, 58, 4)); s.fill((160, 108, 66), (0, 6, 58, 2))
        s.fill(INK, (48, 0, 10, 34)); s.fill((188, 138, 86), (49, 1, 8, 32))
    return _art("rail", 58, 34, draw)


def signpost():
    def draw(s):
        s.fill(INK, (18, 14, 8, 36)); s.fill((140, 96, 62), (19, 15, 6, 34))
        s.fill(INK, (0, 0, 45, 18)); s.fill((232, 190, 128), (1, 1, 43, 16))
        art.center(s, 23, 2, "WAY", INK); art.center(s, 23, 10, "HOME", INK)
    return _art("sign", 45, 50, draw)


def chessboard():
    def draw(s):
        for r in range(4):
            top, lean = 4 + r * 4, (3 - r) * 2
            for c in range(8):
                x = 4 + lean + c * (40 - lean * 2) / 8
                s.fill((238, 208, 164) if (r + c) % 2 == 0 else (120, 74, 56), (int(x), top, 6, 4))
        for x, y, colour in ((12, 6, (106, 62, 100)), (22, 5, (106, 62, 100)), (32, 6, (106, 62, 100)),
                             (10, 15, (250, 240, 222)), (21, 16, (250, 240, 222)), (33, 14, (250, 240, 222))):
            s.fill(INK, (x - 1, y - 5, 5, 8)); s.fill(colour, (x, y - 4, 3, 6))
    return _art("chessboard", 48, 22, draw)


def diary():
    """A fat red journal with a ribbon and a pencil: hard to miss."""
    def draw(s):
        s.fill(INK, (4, 6, 32, 18)); s.fill((188, 52, 62), (6, 8, 28, 12)); s.fill((244, 236, 214), (6, 20, 28, 3))
        s.fill((140, 30, 46), (10, 8, 3, 12)); s.fill(GOLD, (17, 11, 13, 6)); s.fill((188, 52, 62), (19, 13, 9, 2))
        s.fill(GOLD, (28, 20, 3, 8))
        pygame.draw.line(s, INK, (37, 24), (45, 6), 5); pygame.draw.line(s, (255, 206, 90), (37, 23), (44, 7), 3)
        pygame.draw.line(s, (240, 180, 160), (43, 9), (45, 5), 3)
    return _art("diary", 48, 30, draw)


def front(phase):
    """The cafe seen from the porch: boards, trim, the door, and two holes to look in through."""
    def draw(s):
        night = phase in ("night", "sunset")
        for n, y in enumerate(range(0, 200, 14)):
            s.fill(((150, 96, 66), (138, 88, 60), (160, 104, 72))[n % 3], (0, y, 640, 14))
            s.fill((96, 60, 44), (0, y, 640, 2))
        for x in (0, 262, 366, 628):                        # corner and door posts
            s.fill(INK, (x, 0, 12, 200)); s.fill((188, 134, 86), (x + 2, 0, 8, 200))
        s.fill(INK, (0, 0, 640, 20)); s.fill((168, 72, 74), (0, 2, 640, 14))
        for x in range(0, 640, 22):
            pygame.draw.circle(s, (168, 72, 74), (x + 11, 18), 11)
        s.fill(INK, (282, 46, 76, 154)); s.fill((112, 66, 46), (286, 50, 68, 150))
        s.fill(INK, (296, 62, 48, 56)); s.fill((255, 204, 120) if night else (176, 214, 236), (299, 65, 42, 50))
        s.fill(INK, (318, 65, 4, 50)); s.fill(INK, (299, 88, 42, 4))
        pygame.draw.circle(s, GOLD, (343, 136), 4)
        s.fill(INK, (290, 22, 60, 22)); s.fill((60, 140, 104), (292, 24, 56, 18))
        art.center(s, 320, 28, "CAFE", CREAM, 2)
        for x, y, w, h in PANES:
            s.fill(INK, (x - 8, y - 8, w + 16, h + 16)); s.fill((214, 168, 112), (x - 5, y - 5, w + 10, h + 10))
            s.fill((36, 22, 30), (x, y, w, h))
            s.fill(INK, (x - 14, y + h + 8, w + 28, 16)); s.fill((140, 90, 62), (x - 12, y + h + 10, w + 24, 12))
            for i in range(x - 4, x + w, 11):               # a window box of flowers
                pygame.draw.circle(s, (86, 140, 84), (i + 4, y + h + 9), 6)
                pygame.draw.circle(s, ((255, 150, 170), (255, 220, 110), (250, 250, 250))[i % 3], (i + 4, y + h + 6), 3)
    key = "front", phase
    if key not in _made:
        _made[key] = pygame.Surface((640, 200))
        draw(_made[key])
    return _made[key]


def lantern():
    def draw(s):
        s.fill(INK, (6, 16, 4, 44)); s.fill((90, 70, 60), (7, 16, 2, 44))
        s.fill(INK, (1, 2, 14, 16)); s.fill((255, 214, 120), (3, 4, 10, 12)); s.fill(INK, (7, 4, 2, 12))
        s.fill((120, 70, 60), (0, 0, 16, 4))
    return _art("lantern", 16, 60, draw)


VIEW_AFTER = 20                 # seconds sat still that count as taking in the view


class PorchRoom(roam.Room):
    """A deck of warm boards. Everything past its edge is left clear, for the view."""

    def __init__(self):
        self.windows, self.turned, self.walls = [], {}, {}
        s = pygame.Surface((640, roam.FLOOR_DEEP), pygame.SRCALPHA)
        for n, x in enumerate(range(roam.X0, roam.X1, 29)):
            tone = ((190, 134, 84), (176, 122, 76), (198, 144, 92))[n % 3]
            s.fill(tone, (x, RAIL, min(29, roam.X1 - x), roam.FLOOR_DEEP - RAIL))
            s.fill((120, 80, 52), (x, RAIL, 2, roam.FLOOR_DEEP - RAIL))
            for z in range(RAIL + 30 + n % 4 * 23, roam.FLOOR_DEEP, 96):
                s.fill((120, 80, 52), (x, z, 29, 2))
        s.fill((100, 64, 44), (roam.X0, RAIL, roam.X1 - roam.X0, 7))
        pygame.draw.ellipse(s, (176, 72, 78), (232, 300, 176, 92))             # a rug to lounge on
        pygame.draw.ellipse(s, (236, 190, 120), (246, 308, 148, 76), 4)
        self.floor = s


class PorchScreen(roam.RoamScreen):
    way = "HOME: THE SIGNPOST"

    def __init__(self, app, back):
        super().__init__(app, back, customer=back.customer)
        self.mode = back.mode
        self.x, self.z = START
        self.horizon = STEEP[self.mode]
        self.room = PorchRoom()
        self.clocked, self.out, self.still = None, 0.0, 0.0
        app.cafe.count("porch_visits")
        self.picture = pygame.Surface((W, H), pygame.SRCALPHA)     # see-through wherever the view is
        self.coming = None              # [item, frames] while she is bringing it out
        self.serving = 0                # frames she stays after setting it down
        self.visit, self.declined = None, False     # her coming out to offer chess: [what, frames]
        self.playing = False
        self.peer = [pygame.Surface((w, h)) for _, _, w, h in PANES]
        self.peeked, self.glass = [None, None], None

    def floor(self):
        return None                     # table service out here is her own walk

    def may_smash(self):
        return not self.seat and not self.playing and self.app.punching_allowed()

    # -- glass: the two front windows, numbered ("front", 0) and ("front", 1) --
    def panes(self):
        """(left, right, top, bottom) of each window, out here in the world."""
        wide = roam.X1 - roam.X0
        return [(roam.X0 + (640 - x - w) / 640 * wide, roam.X0 + (640 - x) / 640 * wide,
                 roam.TALL * (1 - y / 200), roam.TALL * (1 - (y + h) / 200)) for x, y, w, h in PANES]

    def glass_ahead(self, fx, fz):
        if fz < .3 or not 0 <= (FACADE - self.z) / fz <= 110:
            return None
        far = (FACADE - self.z) / fz
        x = self.x + fx * far
        for n, (left, right, top, bottom) in enumerate(self.panes()):
            if ("front", n) not in self.mayhem.windows and left - 8 <= x <= right + 8:
                up = (top + bottom) / 2
                return "window", (x, FACADE - 6, up), (0, -1), right - left, ("front", n), (x - roam.X0, up)
        return None

    def fling(self):
        if not self.mayhem.held or not self.may_smash():
            return
        yaw = self.camera()[3]
        if self.mode == "third" and self.toward:
            yaw += math.pi
        up = self.hopper.up + 40 if self.mode == "third" else self.camera()[2] - 8
        start = self.x + math.sin(yaw) * 10, self.z - math.cos(yaw) * 10, up
        targets = [((left + right) / 2, FACADE, (top + bottom) / 2)
                   for n, (left, right, top, bottom) in enumerate(self.panes()) if ("front", n) not in self.mayhem.windows]
        self.mayhem.throw(start, yaw, targets)
        self.app.cafe.count("cups_thrown")

    def breakages(self):
        fly = self.mayhem.flying
        if fly:                             # over the rail or off the sides: gone into the valley
            x, z = fly[0] + fly[3], fly[1] + fly[4]
            if not roam.X0 < x < roam.X1 or z < RAIL - 140:
                self.mayhem.flying = None
        room = (roam.X0, roam.X1, -2000.0, FACADE, roam.TALL, self.panes(), -3000.0, (0, 0), 0, 0, hop.TABLE_TOP)
        broke = self.mayhem.step(room, self.folk, self.tables())
        self.count_broken(broke, "cup")
        if self.glass_due:
            self.glass_due[0] -= 1
            if self.glass_due[0] <= 0:
                what, at, away, wide, which, hit = self.glass_due[1]
                self.glass_due, broke = None, self.mayhem.punched(what, at, away, wide, which, hit)
                self.count_broken(broke, "punched")
        if not broke:
            return
        sound, what, _ = broke
        if what == "window":
            self.glass = None               # paint the front again, broken
        self.mayhem.react(smash.CRY[what], ["waitress", "barista"])     # they heard that inside
        self.crash(sound)

    def near_door(self):
        return False

    def tables(self):
        return list(TABLES)

    def ledges(self):
        return [(hop.TABLE_TOP, lambda x, z, at=at: math.hypot((x - at[0]) / 44, (z - at[1]) / 22) < 1) for at in TABLES]

    def around(self, x, z):
        for tx, tz in TABLES:
            nx, nz = (x - tx) / 44, (z - tz) / 22
            far = math.hypot(nx, nz)
            if far < 1:
                nx, nz = (nx / far, nz / far) if far else (0, 1)
                x, z = tx + nx * 44, tz + nz * 22
        return x, max(RAIL + 16, z)

    # ---- sitting out ------------------------------------------------------
    def chairs_here(self):
        return [(x + side * CHAIR, z - 4, side) for x, z in TABLES for side in (-1, 1)]

    def near_chair(self):
        if self.seat or self.hopper.up:
            return None
        best = min(self.chairs_here(), key=lambda c: math.dist(c[:2], (self.x, self.z)))
        reach = roam.SIT_REACH * (1.5 if self.mode == "free" else 1)
        return best if math.dist(best[:2], (self.x, self.z)) <= reach else None

    def sit(self):
        chair = self.near_chair()
        if not chair:
            return
        self.hopper.reset()
        self.card, self.left, self.chew = True, roam.eat.MOUTHFULS, 0
        self.seat, self.picking, self.focus = chair, False, 2
        self.x, self.z = chair[0], chair[1] + 3
        self.yaw, self.horizon = self.face(), SEATED[self.mode]

    def stand(self):
        x, z, side = self.seat
        self.seat, self.mmm, self.coming = None, 0, None
        self.visit, self.declined, self.playing = None, False, False
        self.app.floor.served.pop(floor.YOU, None)
        self.horizon = STEEP[self.mode]
        self.x, self.z = self.around(x + side * 16, z + 34)

    def ordered(self):
        return self.coming[0] if self.coming else None

    def at_chess(self):
        return bool(self.seat) and abs(self.seat[0] - TABLES[CHESS][0]) < 60

    def at_journal(self):
        return bool(self.seat) and abs(self.seat[0] - TABLES[JOURNAL][0]) < 60

    def holding_card(self):
        return bool(self.customer and self.card and self.seat and not self.mmm and not self.coming and not self.visit
                    and floor.YOU not in self.app.floor.served)

    def waitress_at(self):
        """Where she is between the door and your table, with an order or a game in mind."""
        to = (self.seat[0] - self.seat[2] * 8, self.seat[1] + 34) if self.seat else START
        if self.coming:
            k = 1 - self.coming[1] / 120
        elif self.visit:
            what, n = self.visit
            k = 1 - n / COMING if what == "coming" else n / COMING if what == "going" else 1.0
        else:
            k = self.serving / 60
        k = min(1.0, max(0.0, k))
        return CAFE_DOOR[0] + (to[0] - CAFE_DOOR[0]) * k, CAFE_DOOR[1] + 10 + (to[1] - CAFE_DOOR[1] - 10) * k

    def visiting(self):
        """She sees you take the chess table through the window, and comes out to ask."""
        if self.visit is None:
            if self.at_chess() and not self.declined and not self.coming and not self.serving:
                self.visit = ["notice", NOTICING]
            return
        what, n = self.visit
        if what != "offer":
            self.visit[1] = n - 1
            if n <= 1:
                self.visit = {"notice": ["coming", COMING], "coming": ["offer", 0], "going": None}[what]

    def linger(self):
        """Time out here, and whether you have sat back long enough to take in the view."""
        now = time.monotonic()
        passed = min(1.0, now - self.clocked) if self.clocked else 0.0      # a menu or sleep is not time outside
        self.clocked = now
        self.out += passed
        if self.out >= 10:
            self.app.cafe.count("porch_seconds", 10)
            self.out -= 10
        sat = self.seat and not self.playing
        if not sat:
            self.still = 0.0
        elif self.still < VIEW_AFTER <= self.still + passed:
            self.app.cafe.count("views")
        if sat:
            self.still += passed

    def score(self, table):
        """Count a game once it is under way, and its result once."""
        if table.game.history and not getattr(table, "counted", False):
            table.counted = True
            self.app.cafe.count("chess_games")
        if table.over and not getattr(table, "scored", False):
            table.scored = True
            result = "drawn" if table.over != "mate" else "lost" if table.game.now.white else "won"
            self.app.cafe.count(f"chess_{result}")

    def step(self):
        self.linger()
        if self.playing:
            self.app.chess_table.step()
            self.score(self.app.chess_table)
            return
        self.visiting()
        super().step()
        self.z = max(self.z, RAIL + 14)         # the railing: nothing beyond it to walk on
        if self.seat:
            self.z = self.seat[1] + 3
        if self.coming:
            self.coming[1] -= 1
            if self.coming[1] <= 0:
                self.app.floor.served[floor.YOU] = self.coming[0]
                self.coming, self.serving = None, 90
                self.paid = not self.customer
                if not self.paid:
                    self.settle()
        elif self.serving:
            self.serving -= 1

    # ---- what can be done -------------------------------------------------
    def near(self, at):
        return math.hypot(at[0] - self.x, at[1] - self.z) <= (REACH if self.mode == "third" else FAR_REACH)

    def offers(self):
        if self.seat:
            return []
        out = []
        if self.playing:
            return out
        if self.near_chair():
            out.append(("SIT DOWN", TEAL, "sit"))
        if self.may_smash():
            if self.mayhem.held:
                out.append(("THROW", ROSE, "fling"))
            elif not self.mayhem.flying:
                if self.cup_near() is not None:
                    out.append(("TAKE CUP", WOOD, "grab"))
                elif self.mayhem.glass_near(self.x, self.z, self.reach()):
                    out.append(("TAKE GLASS", WOOD, "grab"))
        if self.near(CAFE_DOOR):
            out.append(("TO THE CAFE", WOOD, "cafe"))
        if self.near(STEPS):
            out.append(("MAIN SCREEN", ROSE, "home"))
        return out

    def seat_buttons(self):
        if self.asking or not self.seat:
            return super().seat_buttons()
        out = [("STAND UP", roam.BTN, "stand", None, 8, 38, 108)]
        if self.visit and self.visit[0] == "offer":
            out += [("PLAY CHESS", GOLD, "play", None, 166, 38, 150), ("NOT NOW", WOOD, "notnow", None, 324, 38, 150)]
            return out
        if self.at_journal():
            out.append(("OPEN JOURNAL", GOLD, "journal", None, 245, 38, 150))
        if self.at_chess() and self.declined and not self.visit:
            out.append(("CHESS", TEAL, "rematch", None, 8, 66, 108))
        served = self.app.floor.served.get(floor.YOU)
        if served:
            label = "ENJOY IT"
            if self.customer:
                label = "TAKE A SIP" if roam.eat.drink(served) else "TAKE A BITE"
            out.append((label, GOLD, "enjoy", None, 245, H - 52, 150))
        elif not self.coming and not self.mmm:
            if self.customer:
                if not self.card:
                    out.append(("MENU", GOLD, "card", None, 245, H - 52, 150))
            else:
                for n, item in enumerate(roam.MENU):
                    out.append((item, WOOD, "order", item, 12 + n % 5 * 124, H - 78 + n // 5 * 27, 120))
        return out

    def act(self, name, arg=None):
        if name == "play" and self.visit and self.visit[0] == "offer":
            if not getattr(self.app, "chess_table", None):
                self.app.chess_table = chesstable.Table()
            self.playing, self.picking, self.drag, self.focus = True, False, None, 0
        elif name == "notnow" and self.visit:
            self.declined, self.visit, self.focus = True, ["going", COMING], 2
        elif name == "rematch" and self.at_chess():
            self.declined = False
        elif name == "journal" and self.at_journal():
            self.drag = self.pressed = None
            self.app.screen = journal_screen.JournalScreen(self.app, self)
        elif name == "board_back":
            self.playing, self.focus = False, 2
        elif name == "undo" and self.playing:
            self.app.chess_table.undo()
        elif name == "new_game" and self.playing:
            self.app.chess_table.stop()
            self.app.chess_table = chesstable.Table(self.app.chess_table.level)
        elif name == "level" and self.playing:
            table = self.app.chess_table
            table.level = "SHARP" if table.level == "GENTLE" else "GENTLE"
        elif name == "crown" and self.playing:
            self.app.chess_table.crown(arg)
        elif name == "order" and self.seat and not self.coming:
            self.left, self.chew, self.focus = roam.eat.MOUTHFULS, 0, 2
            self.coming = [arg, 120]
        elif name == "cafe" and self.near(CAFE_DOOR):
            self.brawl.clear()
            self.app.screen = self.back
        elif name == "home" and self.near(STEPS):
            self.asking, self.picking, self.drag, self.focus = True, False, None, 0
        elif name == "leave" and self.asking:
            self.asking = False
            self.app.screen = self.back
            self.back.act("back")               # a customer gets waved off on the way
        elif name in ("sit", "stand", "enjoy", "card", "view", "stay", "grab", "fling"):
            super().act(name, arg)
            if name == "view":
                self.horizon = (SEATED if self.seat else STEEP)[self.mode]

    # ---- at the board -----------------------------------------------------
    def square_at(self, pos):
        c, r = int((pos[0] - chesstable.LEFT) // chesstable.SIDE), int((pos[1] - chesstable.TOP) // chesstable.SIDE)
        return (c, r) if 0 <= c < 8 and 0 <= r < 8 else None

    def press(self, button):
        if not self.playing:
            return super().press(button)
        table = self.app.chess_table
        if button == "b":
            if table.promote or table.picked is not None:
                table.promote = table.picked = None
            else:
                self.app.say("THE PORCH BUTTON LEAVES THE BOARD; YOUR GAME IS KEPT")
        elif button == "a":
            if table.cursor[0] < 8 and not table.promote:
                table.choose(table.cursor[1] * 8 + table.cursor[0])
            else:
                View.press(self, "a")
        elif button == "x":
            table.undo()

    def move(self, dx, dy):
        if not self.playing:
            return super().move(dx, dy)
        table = self.app.chess_table
        col, row = table.cursor
        if table.promote:
            View.move(self, dx, dy)
        elif col < 8:
            if col + dx < 0:                            # off the left edge, to the buttons
                table.cursor, self.focus = [8, row], 0
            else:
                table.cursor = [min(7, col + dx), min(7, max(0, row + dy))]
        elif dx > 0:
            table.cursor = [0, row]
        else:
            View.move(self, dx, dy)

    def tap(self, pos):
        if not self.playing:
            return super().tap(pos)
        square, table = self.square_at(pos), self.app.chess_table
        if square and not table.promote:
            table.cursor = list(square)
            table.choose(square[1] * 8 + square[0])
        else:
            View.tap(self, pos)

    def hover(self, pos):
        if not self.playing:
            return super().hover(pos)
        square, table = self.square_at(pos), self.app.chess_table
        if square and not table.promote:
            table.cursor = list(square)
        elif self.at(pos) is not None:
            table.cursor = [8, table.cursor[1]]
            View.hover(self, pos)

    def release(self):
        if not self.playing:
            super().release()

    def draw(self, s):
        if not self.playing:
            return super().draw(s)
        table, tick = self.app.chess_table, self.app.tick
        maid = hd.made(*hd.figure(hd.WAITRESS, apron=hd.WAITRESS_APRON, cat=hd.CAT, mood="sweet"))
        cup = hd.made(*hd.served("COFFEE"))
        scene = self.app.scene_surface()
        table.scene(scene, tick, maid, cup)
        s.fill((0, 0, 0, 0))
        art.behind = scene
        self.s, self.buttons = s, []
        words, line = [], ""                            # what she says, above her
        for word in table.says.split():
            if line and art.width(f"{line} {word}") > 132:
                words.append(line)
                line = word
            else:
                line = f"{line} {word}".strip()
        words.append(line)
        rect(s, 6, 8, 144, 14 + 13 * len(words), CREAM, INK)
        for n, line in enumerate(words):
            center(s, 78, 17 + n * 13, line, INK)
        for n, (label, colour, name) in enumerate((("TAKE BACK", WOOD, "undo"), ("NEW GAME", WOOD, "new_game"),
                                                   (f"SHE: {table.level}", TEAL, "level"), ("THE PORCH", roam.BTN, "board_back"))):
            self.button(12, 272 + n * 27, 128, label, colour, name)
        if table.promote:
            rect(s, 208, 150, 224, 80, CREAM, INK)
            center(s, 320, 158, "CROWN IT AS", INK)
            for n, kind in enumerate("qrbn"):
                box = pygame.Rect(216 + n * 53, 174, 48, 48)
                rect(s, *box, WOOD, INK)
                s.blit(pygame.transform.smoothscale(chesstable.piece(kind.upper()), (44, 44)), (box.x + 2, box.y + 2))
                self.spot(box, "crown", kind)
            table.cursor = [8, table.cursor[1]]
            self.focus = max(4, self.focus)
            self.outline()
        elif table.cursor[0] < 8:
            box = (chesstable.LEFT + table.cursor[0] * chesstable.SIDE, chesstable.TOP + table.cursor[1] * chesstable.SIDE)
            pygame.draw.rect(s, TEAL, (*box, chesstable.SIDE, chesstable.SIDE), 3)
        else:
            self.outline()
        a, b, x = (self.app.button_name(n) for n in "abx")
        hint = f"{a}: PICK OR PUT DOWN   {b}: LET GO   {x}: TAKE BACK"
        rect(s, 390 - art.width(hint) // 2 - 8, H - 20, art.width(hint) + 16, 16, INK, roam.BTN)
        center(s, 390, H - 16, hint, CREAM)

    # ---- the windows ------------------------------------------------------
    def peek(self, side):
        """Draw the cafe as it is this moment, seen in through one window."""
        back, floor_ = self.back, self.app.floor
        kept = {k: getattr(back, k) for k in ("mode", "x", "z", "yaw", "horizon", "height", "seat", "mine", "folk", "view", "peered")}
        stood = floor_.waitress
        mark = None
        if self.coming or self.serving or (self.visit and self.visit[0] != "notice"):
            floor_.waitress = (-900.0, -900.0)          # she is out here with you
        elif self.visit:                                # on her way to the door
            k = 1 - self.visit[1] / NOTICING
            floor_.waitress = (stood[0] + (320 - stood[0]) * k * .8, stood[1] + (470 - stood[1]) * k * .8)
            mark = floor_.waitress
        back.peered = True
        back.mode, back.seat, back.yaw, back.horizon, back.height = "free", None, 0.0, 150.0, 92.0
        back.x, back.z = PEER_FROM[side], 500.0
        try:
            back.render()
            if mark:
                at = back.project(mark[0], mark[1], 74)
                if at:
                    from cafe_screens import bubble
                    bubble(back.picture, int(at[0]), int(at[1]), None, "!")
            view = back.picture.subsurface((110, 50, 420, 262))
            pygame.transform.smoothscale(view, self.peer[side].get_size(), self.peer[side])
        finally:
            floor_.waitress = stood
            for k, v in kept.items():
                setattr(back, k, v)

    def facade(self, s):
        cx, cz, h, yaw = self.view
        fx, fz = math.sin(yaw), -math.cos(yaw)
        if fz + abs(fx) * W / 2 / roam.LENS <= 0:       # no part of the view looks that way
            return
        tick = self.app.tick
        for side in (0, 1):
            if self.peeked[side] is None or tick - self.peeked[side] >= 8 and (tick // 4) % 2 == side:
                self.peek(side)
                self.peeked[side], self.glass = tick, None
        phase = clock.phase()
        if self.glass is None or self.glass[0] != phase:
            wall = front(phase).copy()
            for n, (picture, (x, y, w, h_)) in enumerate(zip(self.peer, PANES)):
                wall.blit(picture, (x, y))
                hit = self.mayhem.windows.get(("front", n))
                if hit:                             # no glass left to shine, and no bars
                    at = 640 - hit[0] / (roam.X1 - roam.X0) * 640, (1 - hit[1] / roam.TALL) * 200
                    smash.break_window(wall, (x, y, w, h_), at, n, dark=None)
                    continue
                shine = pygame.Surface((w, h_), pygame.SRCALPHA)
                pygame.draw.polygon(shine, (255, 255, 255, 26), [(w * .12, 0), (w * .34, 0), (w * .1, h_), (0, h_), (0, h_ * .5)])
                wall.blit(shine, (x, y))
                for bar in ((x + w // 2 - 2, y, 4, h_), (x, y + h_ // 2 - 2, w, 4)):
                    wall.fill((112, 74, 52), bar)
            self.glass = phase, wall
        wall = self.glass[1]
        for u in range(0, W, 2):
            off = (u + 1 - W / 2) / roam.LENS
            dx, dz = fx - fz * off, fz + fx * off
            if dz <= 0:
                continue
            t = (FACADE - cz) / dz
            if t <= 8:
                continue
            x = cx + t * dx
            if not roam.X0 <= x < roam.X1:
                continue
            top, foot = self.horizon - roam.LENS * (roam.TALL - h) / t, self.horizon + roam.LENS * h / t
            tall = foot - top
            y0, y1 = max(0.0, top), min(float(H), foot)
            if y1 - y0 < 1:
                continue
            v0 = int((y0 - top) / tall * 200)
            v1 = min(200, max(v0 + 1, int(math.ceil((y1 - top) / tall * 200))))
            v0 = min(v0, v1 - 1)
            # mirrored, since we look at this wall from the far side of the room
            tu = 639 - int((x - roam.X0) / (roam.X1 - roam.X0) * 640)
            s.blit(pygame.transform.scale(wall.subsurface((tu, v0, 1, v1 - v0)), (2, int(y1 - y0) + 1)), (u, int(y0)))

    # ---- drawing ----------------------------------------------------------
    def things(self):
        out, says = [], []
        self.folk, self.mine = {}, None

        def part(image, tall, dx=0, up=0):
            return dx, up, image, tall

        def sprite(made, per, dx=0, up=0):
            image = hd.made(*made)
            return part(image, image.get_height() / per * roam.UNIT, dx, up)

        styles = self.app.cafe.data["styles"]
        for x in range(roam.X0 + 29, roam.X1 - 10, 58):
            out.append((float(x), float(RAIL), [part(rail(), 40)]))
        for x in (roam.X0 + 8, roam.X1 - 8):       # nothing in the middle of the view
            out.append((float(x), RAIL + 6.0, [part(lantern(), 82)]))
        for x, z in ((60, RAIL + 30), (580, RAIL + 30)):
            out.append((float(x), float(z), [sprite(hd.decor("palm", 0, styles["lights"]), 18)]))
        cup = self.app.floor.served.get(floor.YOU)
        for n, (x, z) in enumerate(TABLES):
            parts = [sprite(hd.table("oak", 0), 31)]
            if n == CHESS:
                parts += [part(chessboard(), 21, 0, 27), sprite(hd.served("COFFEE"), 28, 24, 33)]
            else:
                parts.append(sprite(hd.candle(), 30, 0, 33))
                if n == JOURNAL:
                    parts.append(part(diary(), 26, 22, 24))     # by the edge, at the right hand chair
                if n not in self.mayhem.taken:
                    parts.append(sprite(hd.cup(), 28, -22, 33))
            if cup and self.seat and abs(self.seat[0] - x) < 60:
                parts.append(sprite(hd.served(cup), 28, self.seat[2] * 14, 33))
            for side in (-1, 1):
                out.append((x + side * CHAIR, z - 4, [sprite(hd.chair(art.CHAIRS[styles["chairs"]]), 21)]))
            out.append((x, z, parts))
        out.append((STEPS[0], STEPS[1], [part(signpost(), 56)]))

        if self.mayhem.alarm:                           # voices from inside
            for n, words in enumerate(self.mayhem.cries.values()):
                left, right, top, _ = self.panes()[n % 2]
                says.append(((left + right) / 2, FACADE - 4, top - 10, None, words))
        visit = self.visit[0] if self.visit and self.visit[0] != "notice" else None
        if self.coming or self.serving or visit:
            x, z = self.waitress_at()
            walking = bool(self.coming) or visit in ("coming", "going")
            body = hd.made(*hd.figure(hd.WAITRESS, apron=hd.WAITRESS_APRON, cat=hd.CAT, arm=1,
                                      step=1 + self.app.tick // 4 % 2 if walking else 0, mood="sweet"))
            tall = body.get_height() / 27 * roam.UNIT
            out.append((x, z, [part(body, tall)]))
            if visit == "offer":
                says.append((x, z, tall + 6, None, "A GAME OF CHESS WITH ME?"))
            elif visit:
                pass
            elif walking:
                image = hd.made(*hd.served(self.coming[0]))
                out.append((x + 15, z + 1, [part(image, image.get_height() / 26 * roam.UNIT, 0, 26)]))
            else:
                says.append((x, z, tall + 6, None, "HERE YOU GO. ENJOY THE VIEW!"))
        if self.seat:
            x, z, side = self.seat
            if self.mode == "third":
                body = sprite(hd.figure(self.me(), sit=True, back=False), 27, 0, 8)
                out.append((x, z + 3, [body]))
        elif self.mode == "third":
            body = hd.made(*hd.figure(self.me(), back=not self.toward,
                                      step=1 + self.walked // 5 % 2 if self.moving else 0))
            self.mine = (self.x, self.z, [part(body, body.get_height() / 27 * roam.UNIT, 0, self.hopper.up)])
            out.append(self.mine)
        return out, says

    def backdrop(self, scene):
        """The valley goes straight onto the HD picture, sharper than the porch in front of it."""
        vista.draw(scene, self.view[3], self.horizon * scene.get_height() / H, self.app.tick)

    def render(self):
        hd.BIG_HEADS = self.app.cafe.cheat("bigheads")
        self.view = self.camera()
        s, tick = self.picture, self.app.tick
        s.fill((0, 0, 0, 0))
        self.ground(s)
        self.facade(s)
        self.shards(s, True)
        things, says = self.things()
        fx, fz = math.sin(self.view[3]), -math.cos(self.view[3])
        things.sort(key=lambda t: -((t[0] - self.view[0]) * fx + (t[1] - self.view[1]) * fz))
        if self.mine and self.hopper.up >= hop.TABLE_TOP - hop.STEP:
            self.raise_up(things, self.mine)
        for thing in things:
            self.put(s, *thing)
        if not self.seat:                       # a little tag, so it is not mistaken for a menu
            at = self.project(TABLES[JOURNAL][0] + 22, TABLES[JOURNAL][1], 62 + 3 * math.sin(tick / 12))
            if at and 40 < at[2] < 420:
                says = says + [(TABLES[JOURNAL][0] + 22, TABLES[JOURNAL][1], 60 + 3 * math.sin(tick / 12), None, "JOURNAL")]
        dark = {"night": 1.0, "sunset": .55, "sunrise": .4}.get(clock.phase(), .12)
        for x, z in TABLES:
            self.glow(s, x, z, 40, 34, tuple(int(c * (.3 + .7 * dark)) for c in (130, 76, 30)))
        for x in (roam.X0 + 8, roam.X1 - 8):
            self.glow(s, x, RAIL + 6, 72, 34, tuple(int(c * dark) for c in (150, 108, 52)))
        # the eaves overhead, strung with little lights
        s.fill((74, 46, 40), (0, 0, W, 9)); s.fill((150, 104, 66), (0, 9, W, 4)); s.fill(INK, (0, 13, W, 2))
        points = [(x, 17 + 9 * math.sin((x % 160) / 160 * math.pi)) for x in range(0, W + 1, 20)]
        pygame.draw.lines(s, (60, 44, 44), False, points)
        for n, (x, y) in enumerate(points[1::2]):
            colour = ((255, 214, 120), (255, 160, 170), (170, 230, 220))[n % 3]
            pygame.draw.circle(s, colour, (int(x), int(y) + 3), 3 if (tick // 30 + n) % 5 else 2)
        self.shards(s, False)
        self.fist(s)
        self.thrown(s)
        if self.mayhem.flash:
            s.scroll(4 if self.mayhem.flash % 2 else -4, 0)
        return says
