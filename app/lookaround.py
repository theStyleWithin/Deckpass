"""LOOK 3D in CUSTOM: fly about the room you are arranging, then go straight back to arranging it.

Nothing can be touched from here, so no punch, chair or door can get in the way.
"""
import math

import porch
import roam
from art import BTN, TEAL
from roam import W

# name, how far across and back in the room (0 to 1), which way it faces, how high, where the horizon sits
ANGLES = (("FRONT", .5, 1.0, 0.0, 170.0, 100.0), ("LEFT CORNER", .04, .96, .62, 170.0, 95.0),
          ("RIGHT CORNER", .96, .96, -.62, 170.0, 95.0), ("FROM ABOVE", .5, .72, 0.0, 172.0, 20.0),
          ("EYE LEVEL", .5, .82, 0.0, 80.0, 170.0))
# the patio is a U round the cafe, so it has its own: none of them puts the cafe's wall in your face
PATIO = (("THE VIEW", .5, .96, 0.0, 165.0, 100.0), ("LEFT END", .02, .28, math.pi / 2, 150.0, 90.0),
         ("RIGHT END", .98, .28, -math.pi / 2, 150.0, 90.0), ("THE RAIL", .5, .03, math.pi, 170.0, 90.0),
         ("FROM ABOVE", .5, .74, 0.0, 172.0, 20.0), ("EYE LEVEL", .5, .68, 0.0, 80.0, 170.0))


class Looking:
    angles = ANGLES

    def look_from(self, came_from):
        self.came_from = came_from
        self.way = f"BACK: {self.app.button_name('b')}"
        self.mode, self.angle = "free", 0
        self.stand_at()

    def stand_at(self):
        _, across, back, yaw, height, horizon = self.angles[self.angle]
        left, right, far, near = self.walk
        self.x, self.z = left + (right - left) * across, far + (near - far) * back
        self.yaw, self.height, self.horizon = yaw % math.tau, height, horizon

    def act(self, name, arg=None):
        if name == "back":
            self.app.screen = self.came_from
        elif name == "angle":
            self.angle = (self.angle + 1) % len(self.angles)
            self.stand_at()

    def press(self, button):
        if button in ("b", "start", "a"):
            self.act("back")
        elif button in ("x", "y"):
            self.act("angle")
        elif button == "rs" and not any(self.controls()[2:4]):
            self.level()

    def release(self):
        self.drag = self.pressed = None

    def offers(self):
        return ()

    def seat_buttons(self):
        return []

    def may_custom(self):
        return False

    def may_punch(self):
        return False

    def near_door(self):
        return False

    def near_kitchen(self):
        return False

    def near_calendar(self):
        return False

    def draw(self, s):
        super().draw(s)
        self.buttons, self.focus = [], 0
        self.button(8, 8, 172, "BACK TO CUSTOM", TEAL, "back")
        self.button(W - 180, 8, 172, f"{self.app.button_name('y')}: {self.angles[self.angle][0]}", BTN, "angle")


class CafeLook(Looking, roam.RoamScreen):
    def __init__(self, app, came_from):
        super().__init__(app, came_from)
        self.look_from(came_from)


class PatioLook(Looking, porch.PorchScreen):
    angles = PATIO

    def __init__(self, app, came_from):
        super().__init__(app, came_from.back)
        self.look_from(came_from)
