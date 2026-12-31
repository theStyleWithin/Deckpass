"""One way to get around every screen: D-pad moves the outline, confirm presses, touch taps."""
import pygame

from art import INK, TEAL, WHITE, center, rect


class View:
    def __init__(self):
        self.buttons, self.focus, self.note = [], 0, ""

    def spot(self, box, name, arg=None):
        self.buttons.append((pygame.Rect(box), name, arg))

    def button(self, x, y, w, label, color, name, arg=None, h=24, ink=WHITE, k=2):
        rect(self.s, x, y, w, h, color, INK)
        center(self.s, x + w // 2, y + (h - 5 * k) // 2, label, ink, k)
        self.spot((x, y, w, h), name, arg)

    def focused(self):
        return self.buttons[self.focus % len(self.buttons)] if self.buttons else None

    def outline(self, color=TEAL):
        if self.buttons:
            pygame.draw.rect(self.s, color, self.focused()[0].inflate(6, 6), 2)

    def move(self, dx, dy):
        """To the nearest thing in that direction; past the edge, wrap to the far side."""
        if not self.buttons:
            return
        here = self.focused()[0]

        def measure(box):
            ahead = (box.centerx - here.centerx) * dx + (box.centery - here.centery) * dy
            aside = abs((box.centerx - here.centerx) * dy) + abs((box.centery - here.centery) * dx)
            return ahead, aside

        best = wrap = None
        for i, (box, _, _) in enumerate(self.buttons):
            if i == self.focus % len(self.buttons):
                continue
            ahead, aside = measure(box)
            if ahead > 0 and (best is None or ahead + 3 * aside < best[0]):
                best = (ahead + 3 * aside, i)
            elif ahead < 0 and aside < 60 and (wrap is None or (ahead, aside) < wrap[0]):
                wrap = ((ahead, aside), i)
        if best or wrap:
            self.focus = (best or wrap)[1]

    def at(self, pos):
        for i in range(len(self.buttons) - 1, -1, -1):
            if self.buttons[i][0].collidepoint(pos):
                return i
        return None

    def hover(self, pos):
        i = self.at(pos)
        if i is not None:
            self.focus = i

    def tap(self, pos):
        i = self.at(pos)
        if i is not None:
            self.focus = i
            self.act(self.buttons[i][1], self.buttons[i][2])

    def release(self):
        pass

    def alt_tap(self, pos):
        """The right mouse button."""

    def wheel(self, dy):
        """The mouse wheel."""

    def act(self, name, arg=None):
        pass

    def press(self, button):
        if button == "a" and self.buttons:
            _, name, arg = self.focused()
            self.act(name, arg)
