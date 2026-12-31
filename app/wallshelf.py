"""Display shelves on the walls indoors, for the pots you have kept.

They are real boards on brackets, standing out from the wall, and bare until you put a pot on one.
Walk up to a shelf in third person and look up: its grid appears and you choose what stands where.
A pot can also be taken down and carried about. The cafe has one shelf a wall, the kitchen two.
"""
import math

import pygame

import art
import hd
import pottery
import roam
import solid
from art import INK

# (wall, along it, of its 640): in the cafe one shelf a wall, in the space between its two windows.
# The calendar has that space on the left wall, so its shelf is past the second window. The kitchen
# has no windows, so two side by side on each wall.
PLACES = {"cafe": (("right", 265), ("front", 520), ("left", 540)),
          "kitchen": (("left", 220), ("left", 420), ("right", 220), ("right", 420), ("front", 220), ("front", 420))}
BOARD = {"cafe": 90, "kitchen": 76}     # how high each stands
CELLS = 4                       # places on one board
HALF, OUT = 62, 13              # half a board's length, and how far it stands out from the wall
CELL = HALF * .48               # one place along it
POT, DRAWN = 30, 72             # a pot's room on the shelf, and the size its picture is made at
REACH = 170                     # how near you stand to take a pot down or to look up at a shelf
LOOK_UP = 140                   # how high the horizon goes before it counts as looking up (112 is level)


def stands(name, along, end):
    """(x, z, which way it faces) of a shelf that far along a wall of a room ending at `end`."""
    at = roam.X0 + along / 640 * (roam.X1 - roam.X0)
    if name == "front":
        return at, float(end), (0, -1)
    z = min(end - HALF - 8, roam.Z0 + along / 640 * (roam.X1 - roam.X0))       # never past the end of the wall
    return (float(roam.X0), z, (1, 0)) if name == "left" else (float(roam.X1), z, (-1, 0))


def spot(screen, unit, cell):
    """(x, z) of one place on one of this room's boards."""
    x, z, face = stands(*PLACES[screen.shelf_room][unit], screen.end)
    u = (cell - (CELLS - 1) / 2) * CELL
    return x - face[1] * u + face[0] * OUT * .55, z + face[0] * u + face[1] * OUT * .55


# ---- which pot is where --------------------------------------------------------
def pots(data):
    return data.get("pottery", {}).get("pots", [])


def placed(data, room):
    """{(shelf, place): pot} of what stands on this room's boards."""
    out = {}
    for pot in pots(data):
        wall = pot.get("wall")
        if wall and wall[0] == room and pot.get("where", "shelf") == "shelf" and wall[1] < len(PLACES[room]):
            out.setdefault((wall[1], wall[2]), pot)
    return out


def on_floor(data, room):
    """The pots set down on this room's floor."""
    return [p for p in pots(data) if p.get("where", "shelf") == "shelf" and p.get("floor", [None])[0] == room]


def waiting(data, held=None):
    """Your kept pots that stand nowhere indoors and are not in your hands, newest first."""
    up = {p["id"] for room in PLACES for p in [*placed(data, room).values(), *on_floor(data, room)]}
    if held:
        up.add(held["id"])
    spare = [p for p in reversed(pots(data)) if p.get("where", "shelf") == "shelf" and p["id"] not in up]
    return sorted(spare, key=lambda p: not p.get("star"))           # favourites come to hand first


# ---- the look of them ----------------------------------------------------------
_pictures = {}


def picture(pot):
    """The very drawing the pottery makes, to be stood on a board."""
    key = str({k: v for k, v in pot.items() if k not in ("wall", "where", "x", "z")})
    if key not in _pictures:
        from pottery_screen import draw_pot
        if len(_pictures) > 60:
            _pictures.clear()
        side = int(DRAWN * 1.3) + 8
        image = pygame.Surface((side, side), pygame.SRCALPHA)
        draw_pot(image, pot, side // 2, side - 4, DRAWN, keep=False)
        _pictures[key] = image
    return _pictures[key]


class Shelf(solid.Piece):
    def __init__(self, screen, x, z, face, here, up):
        super().__init__(screen, x, z, face)
        self.here, self.up = here, up           # here: {place: pot}

    def __call__(self, s):
        screen = self.screen
        cx, cz = screen.view[:2]
        if (cx - self.x) * self.face[0] + (cz - self.z) * self.face[1] <= 0:     # behind its own wall
            return
        up = self.up
        for u in (-HALF + 10, HALF - 14):                                   # brackets
            self.box(u, u + 4, 0, OUT - 4, up - 14, up - 4, (96, 60, 38))
        self.box(-HALF, HALF, 0, OUT, up - 4, up, (168, 112, 70))
        middle = (CELLS - 1) / 2
        for cell, pot in sorted(self.here.items(), key=lambda p: -abs(p[0] - middle)):
            at = screen.project(*self.at((cell - middle) * CELL, OUT * .55), up)
            if not at or at[2] < 24:
                continue
            k = POT * roam.LENS / at[2] / DRAWN
            image = picture(pot)
            wide = int(image.get_width() * k)
            if 2 <= wide <= 500:
                big = pygame.transform.scale(image, (wide, wide))
                s.blit(big, (int(at[0] - wide / 2), int(at[1] - wide + 4 * k)))


def draw(screen, s):
    """Every shelf of the room, the further ones first."""
    cx, cz = screen.view[:2]
    there = placed(screen.app.cafe.data, screen.shelf_room)
    units = []
    for n, (name, along) in enumerate(PLACES[screen.shelf_room]):
        x, z, face = stands(name, along, screen.end)
        here = {cell: pot for (unit, cell), pot in there.items() if unit == n}
        units.append(Shelf(screen, x, z, face, here, BOARD[screen.shelf_room]))
    for unit in sorted(units, key=lambda u: -((u.x - cx) ** 2 + (u.z - cz) ** 2)):
        unit(s)


def floor_things(screen):
    """(x, z, how to draw it) for each pot on the floor, to be sorted in with the furniture."""
    if screen.shown:
        return []

    def stand(x, z, pot):
        def draw(s):
            at = screen.project(x, z, 0)
            if not at or at[2] < 30:
                return
            image = picture(pot)
            wide = int(image.get_width() * POT * 1.15 * roam.LENS / at[2] / DRAWN)
            if 2 <= wide <= 600:
                big = pygame.transform.scale(image, (wide, wide))
                s.blit(big, (int(at[0] - wide / 2), int(at[1] - wide + wide * 4 / image.get_width())))
        return x, z, draw

    return [stand(p["floor"][1], p["floor"][2], p) for p in on_floor(screen.app.cafe.data, screen.shelf_room)]


def obstacles(screen, keep_clear=None):
    """Ledges for walking: a pot on the floor is something to walk round, like the rest of the decor."""
    out = []
    for pot in on_floor(screen.app.cafe.data, screen.shelf_room):
        _, x, z = pot["floor"]
        if not (keep_clear and keep_clear(x, z)):
            out.append((999, lambda px, pz, x=x, z=z: ((px - x) / 17) ** 2 + ((pz - z) / 13) ** 2 < 1))
    return out


def by_your_feet(screen):
    """The pot on the floor close enough to lift, or None."""
    near_ = [p for p in on_floor(screen.app.cafe.data, screen.shelf_room)
             if math.hypot(p["floor"][1] - screen.x, p["floor"][2] - screen.z) <= 50]
    return min(near_, key=lambda p: math.hypot(p["floor"][1] - screen.x, p["floor"][2] - screen.z), default=None)


def set_down(screen):
    """Stand the pot in your hands a step ahead of you."""
    pot = screen.mayhem.held
    yaw = screen.camera()[3] + (math.pi if screen.mode == "third" and screen.toward else 0)
    fx, fz = math.sin(yaw), -math.cos(yaw)
    others = [p["floor"][1:] for p in on_floor(screen.app.cafe.data, screen.shelf_room) if p["id"] != pot["id"]]
    spots = []          # every one of them within lifting reach, the best first
    for ahead, aside in ((34, 0), (34, 30), (34, -30), (4, 40), (4, -40), (-34, 0), (-30, 30), (-30, -30), (0, 0)):
        x = roam.clamp(screen.x + fx * ahead - fz * aside, roam.X0 + 16, roam.X1 - 16)
        z = roam.clamp(screen.z + fz * ahead + fx * aside, roam.Z0 + 16, screen.end - 16)
        if screen.shelf_room == "cafe" and roam.COUNTER_X[0] - 8 < x < roam.COUNTER_X[1] + 8 \
                and roam.COUNTER_BACK - 8 < z < roam.COUNTER_FRONT + 8:
            x, z = screen.x, screen.z               # not inside the counter: at your feet instead
        spots.append((x, z))
    # the first place with no pot on it already; if every one is taken, straight ahead
    x, z = next((at for at in spots if all(math.dist(at, o) >= 26 for o in others)), spots[0])
    pottery.stand_on_floor(screen.app.cafe.data["pottery"], pot["id"], screen.shelf_room, x, z)
    screen.mayhem.held = None
    screen.app.save()


# ---- what you can do by one ----------------------------------------------------
def own(screen):
    """Your own room, on your feet: enough to be rid of a pot you are carrying, in any view."""
    return not (screen.seat or screen.leaving or screen.guest or screen.customer or screen.shown)


def may(screen):
    """Your own room, in third person, on your feet."""
    return screen.mode == "third" and own(screen)


def near(screen):
    """The nearest shelf within reach, or None."""
    best = None
    for n, (name, along) in enumerate(PLACES[screen.shelf_room]):
        x, z, _ = stands(name, along, screen.end)
        far = math.hypot(x - screen.x, z - screen.z)
        if far <= REACH and (best is None or far < best[0]):
            best = far, n
    return best and best[1]


def looked_at(screen):
    """The shelf you are stood by and looking up at, or None."""
    if not may(screen) or screen.horizon < LOOK_UP:
        return None
    fx, fz = math.sin(screen.yaw), -math.cos(screen.yaw)
    best = None
    for n, (name, along) in enumerate(PLACES[screen.shelf_room]):
        x, z, _ = stands(name, along, screen.end)
        far = math.hypot(x - screen.x, z - screen.z)
        if far <= REACH and ((x - screen.x) * fx + (z - screen.z) * fz) / (far or 1) > .7:
            if best is None or far < best[0]:
                best = far, n
    return best and best[1]


def wants_look(screen):
    """By a shelf with a pot to put there, but looking straight ahead: say how."""
    return screen.wall_shelves and may(screen) and near(screen) is not None and looked_at(screen) is None \
        and bool(isinstance(screen.mayhem.held, dict) or waiting(screen.app.cafe.data))


def to_take(screen):
    """The pot TAKE POT would give you: one by your feet, one from the shelf you are by, or one still waiting."""
    down = by_your_feet(screen)
    if down:
        return down
    unit = near(screen)
    if unit is None:
        return None
    here = sorted((cell, pot) for (n, cell), pot in placed(screen.app.cafe.data, screen.shelf_room).items() if n == unit)
    if here:
        x, z = screen.x, screen.z
        return min(here, key=lambda p: math.dist(spot(screen, unit, p[0]), (x, z)))[1]
    spare = waiting(screen.app.cafe.data)
    return spare[0] if spare else None


def offers(screen):
    """(label, colour, action) of what a shelf offers from where you stand."""
    if not own(screen) or not (may(screen) or isinstance(screen.mayhem.held, dict)):
        return []
    out = []
    if looked_at(screen) is not None:
        out.append(("PLACE POT", roam.GOLD, "shelf_grid"))
    if isinstance(screen.mayhem.held, dict):
        out.append(("SET DOWN", roam.TEAL, "pot_down"))
        if near(screen) is not None:
            out.append(("PUT AWAY", roam.WOOD, "pot_away"))
    elif not screen.mayhem.held and to_take(screen):
        out.append(("TAKE POT", roam.WOOD, "pot_take"))
    return out


def act(screen, name):
    """True if the action was a shelf's."""
    data = screen.app.cafe.data["pottery"]
    if name == "pot_take" and may(screen) and not screen.mayhem.held and to_take(screen):
        pot = to_take(screen)
        pottery.take_down(data, pot["id"])
        pottery.pick_up(data, pot["id"])
        screen.mayhem.held = pot
        screen.app.save()
    elif name == "pot_down" and own(screen) and isinstance(screen.mayhem.held, dict):
        set_down(screen)
    elif name == "pot_away" and isinstance(screen.mayhem.held, dict):
        pottery.set_where(data, screen.mayhem.held["id"], "shelf")
        screen.mayhem.held = None
        screen.app.save()
        screen.app.say("PUT AWAY WITH YOUR KEPT POTS")
    elif name == "shelf_grid" and looked_at(screen) is not None:
        screen.shelving = {"unit": looked_at(screen), "cell": 0, "pick": 0, "horizon": screen.horizon}
        screen.drag = screen.pressed = None
        screen.picking, screen.moving = False, False
    else:
        return False
    return True


# ---- the grid ------------------------------------------------------------------
def in_hand(screen):
    """The pot the next empty place would get: what you carry, or the one picked from those waiting."""
    if isinstance(screen.mayhem.held, dict):
        return screen.mayhem.held
    spare = waiting(screen.app.cafe.data)
    return spare[screen.shelving["pick"] % len(spare)] if spare else None


def put_or_take(screen):
    """A: stand the pot in your hand on the empty place, or lift down the one that is there."""
    state = screen.shelving
    data = screen.app.cafe.data["pottery"]
    there = placed(screen.app.cafe.data, screen.shelf_room).get((state["unit"], state["cell"]))
    if there and isinstance(screen.mayhem.held, dict):
        screen.app.say("THAT PLACE IS TAKEN")
        return
    if there:
        pottery.take_down(data, there["id"])
        state["pick"] = next(n for n, p in enumerate(waiting(screen.app.cafe.data)) if p["id"] == there["id"])
    else:
        pot = in_hand(screen)
        if not pot:
            screen.app.say("NO POTS WAITING. MAKE ONE IN POTTERY")
            return
        pottery.stand_on_wall(data, pot["id"], screen.shelf_room, state["unit"], state["cell"])
        if screen.mayhem.held is pot:
            screen.mayhem.held = None
        state["pick"] = 0
    screen.app.save()


def leave(screen):
    screen.horizon = screen.shelving["horizon"]
    screen.shelving = None


def press(screen, button):
    state = screen.shelving
    if button == "a":
        put_or_take(screen)
    elif button in ("l", "r") and not isinstance(screen.mayhem.held, dict):
        state["pick"] += 1 if button == "r" else -1
    elif button in ("b", "x", "start"):
        leave(screen)


def move(screen, dx, dy):
    if dx:
        screen.shelving["cell"] = (screen.shelving["cell"] + dx) % CELLS
    elif dy:
        press(screen, "r" if dy > 0 else "l")


def cell_boxes(screen):
    """Where each place of the open grid is on the canvas."""
    state = screen.shelving
    x, z, face = stands(*PLACES[screen.shelf_room][state["unit"]], screen.end)
    board = solid.Piece(screen, x, z, face)
    up = BOARD[screen.shelf_room]
    out = []
    for cell in range(CELLS):
        u = (cell - (CELLS - 1) / 2) * CELL
        corners = [screen.project(*board.at(a, OUT * .55), b)
                   for a, b in ((u - CELL / 2, up + 34), (u + CELL / 2, up + 34), (u + CELL / 2, up), (u - CELL / 2, up))]
        out.append([(p[0], p[1]) for p in corners])
    return out


def tap(screen, pos):
    """A click on a place picks it and puts or takes."""
    for cell, box in enumerate(screen.cells):
        if pygame.Rect(box[0][0], box[0][1], box[1][0] - box[0][0], box[2][1] - box[1][1]).inflate(2, 8).collidepoint(pos):
            screen.shelving["cell"] = cell
            put_or_take(screen)


def draw_grid(screen, s):
    """The whole screen while a shelf's grid is open: the shelf close to, facing it."""
    from art import CREAM, GOLD, WHITE, center, rect
    state = screen.shelving
    x, z, face = stands(*PLACES[screen.shelf_room][state["unit"]], screen.end)
    screen.horizon = 190.0
    screen.view = (x + face[0] * 150, z + face[1] * 150, BOARD[screen.shelf_room] + 22,
                   math.atan2(-face[0], face[1]))
    picture_ = screen.picture
    picture_.fill((18, 10, 18))
    screen.walls(picture_)
    screen.ground(picture_)
    screen.shelves(picture_)
    scene = screen.app.scene_surface()
    pygame.transform.scale(picture_, scene.get_size(), scene)
    scene.blit(*hd.layer("vignette"))
    s.fill((0, 0, 0, 0))
    art.behind = scene
    screen.cells = cell_boxes(screen)
    there = placed(screen.app.cafe.data, screen.shelf_room)
    for cell, box in enumerate(screen.cells):
        chosen = cell == state["cell"]
        pygame.draw.polygon(s, INK, box, 4 if chosen else 2)
        pygame.draw.polygon(s, GOLD if chosen else CREAM, box, 2 if chosen else 1)
    carrying = isinstance(screen.mayhem.held, dict)
    pot = in_hand(screen)
    rect(s, 250, 262, 140, 84, INK, GOLD)
    center(s, 320, 267, "IN YOUR HANDS" if carrying else "NEXT TO PLACE", GOLD)
    if pot:
        from pottery_screen import draw_pot
        draw_pot(s, pot, 320, 332 if pot.get("name") else 340, 46)
        if pot.get("name"):
            center(s, 320, 336, pot["name"][:16], CREAM, 1)
    else:
        center(s, 320, 306, "NONE LEFT", WHITE)
    app = screen.app
    taken = (state["unit"], state["cell"]) in there
    screen.button(60, H_ROW, 150, "TAKE DOWN" if taken else "PUT IT HERE", roam.TEAL, "shelf_a")
    screen.button(430, H_ROW, 150, "DONE", roam.WOOD, "shelf_done")
    if not carrying:
        screen.button(214, H_ROW - 62, 32, "<", roam.BTN, "shelf_prev")
        screen.button(394, H_ROW - 62, 32, ">", roam.BTN, "shelf_next")
    keys = app.pad_kind() == "keyboard"
    a, b, left, right = (app.button_name(n) for n in "ablr")
    hint = f"{'ARROWS' if keys else 'D-PAD'}: PLACE ON SHELF  {a}: PUT OR TAKE  " + \
           ("" if carrying else f"{left} {right}: WHICH POT  ") + f"{b}: DONE"
    if art.width(hint) > 624:
        hint = f"{a}: PUT OR TAKE  {b}: DONE"
    rect(s, 320 - art.width(hint) // 2 - 8, roam.H - 22, art.width(hint) + 16, 18, INK, roam.BTN)
    center(s, 320, roam.H - 17, hint, CREAM)


H_ROW = 322
