"""Dressing up your visitor and framing your picture, paid for with the coins you earn.

Trying things on is free. What you have not bought comes off again when you leave.
"""
import random

import pygame

import art
import avatar
import frames
import hd
import looks
from art import CREAM, GOLD, INK, ROSE, TEAL, WHITE, WOOD, center, rect, text
from ui import View

TABS = (("body", "BODY", ("skin", "hair", "colour", "eyes", "ears")),
        ("clothes", "CLOTHES", ("outfit", "top", "legs", "shoes")),
        ("extras", "EXTRAS", ("hat", "glasses", "back")),
        ("frame", "FRAME", ("frame",)))
COLOURS = {"skin": avatar.SKINS, "colour": avatar.HAIR_COLOURS, "eyes": avatar.EYES, "top": avatar.CLOTHES,
           "legs": avatar.CLOTHES, "shoes": avatar.SHOES}


class WardrobeScreen(View):
    def __init__(self, app, back):
        super().__init__()
        self.app, self.back, self.tab, self.note = app, back, "body", ""
        self.saved = looks.clean(app.me.data["avatar"]) or avatar.from_id(random.random())
        self.wearing = dict(self.saved)

    def owned(self):
        return set(self.app.cafe.data["owned"])

    def new(self):
        """What is being tried on and not yet bought."""
        owned = self.owned()
        return [(key, v) for key, v in self.wearing.items() if not looks.has(owned, key, v)]

    def cost(self):
        return sum(looks.price(key, v) for key, v in self.new())

    def keep(self):
        """Wear what is owned; anything else goes back to how it was."""
        owned = self.owned()
        self.saved = {key: v if looks.has(owned, key, v) else self.saved[key] for key, v in self.wearing.items()}
        self.app.me.data["avatar"] = dict(self.saved)
        self.app.save_me()

    def act(self, name, arg=None):
        app, cafe = self.app, self.app.cafe
        self.note = ""
        if name == "done":
            self.keep()
            app.publish()
            app.screen = self.back
        elif name == "tab":
            self.tab = arg
        elif name == "change":
            key, by = arg
            self.wearing[key] = (self.wearing[key] + by) % len(looks.PARTS[key][3])
        elif name == "surprise":
            owned = self.owned()
            for key, _, count in looks.CHOICES:
                if key not in ("skin", "frame"):
                    self.wearing[key] = random.choice([v for v in range(count) if looks.has(owned, key, v)])
        elif name == "buy":
            new, cost = self.new(), self.cost()
            if not cafe.affords(cost):
                self.note = "NOT ENOUGH COINS YET"
                return
            cafe.pay(cost)
            cafe.data["owned"] += [looks.tag(key, v) for key, v in new]
            cafe.history.clear()        # undo must not hand the money back twice
            cafe.save()
            self.keep()
            self.note = "IT'S YOURS!"

    def press(self, button):
        if button == "a":
            View.press(self, button)
        elif button in ("b", "start"):
            self.act("done")
        elif button in ("l", "r"):
            order = [key for key, _, _ in TABS]
            self.act("tab", order[(order.index(self.tab) + (1 if button == "r" else -1)) % len(order)])

    def draw(self, s):
        app, look = self.app, self.wearing
        self.back.draw(s)
        self.s, self.buttons = s, []
        if art.HD:
            s.fill((0, 0, 0, 0))
            art.behind = hd.dim(app.cafe.data["styles"])
        rect(s, 44, 8, 552, 372, CREAM, INK)
        pygame.draw.rect(s, GOLD, (47, 11, 546, 366), 1)
        text(s, 62, 20, "CLOSET")
        cafe = app.cafe
        money = "FREE" if cafe.cheat("free") else "LOTS" if cafe.cheat("infinite") else f"{cafe.data['coins']} COINS"
        text(s, 578 - art.width(money), 20, money, ROSE)
        x = 240
        for key, label, _ in TABS:
            w = art.width(label) + 22
            self.button(x, 34, w, label, TEAL if self.tab == key else WOOD, "tab", key)
            x += w + 6
        # the visitor as they look now, and the picture in its frame
        rect(s, 62, 38, 160, 214, (62, 38, 52), INK)
        figure = hd.made(("wardrobe", tuple(look.items())), lambda: avatar.figure(look))
        big = pygame.transform.scale(figure, (figure.get_width() * 4, figure.get_height() * 4))
        pygame.draw.ellipse(s, (34, 20, 30), (92, 226, 100, 18))
        s.blit(big, (142 - big.get_width() // 2, 42))
        box = pygame.Rect(110, 266, 64, 64)
        rect(s, box.x, box.y, box.w, box.h, WHITE)
        s.blit(pygame.transform.scale(app.my_picture(), box.size), box)
        frames.draw(s, box, look["frame"])

        owned = self.owned()
        keys = next(k for key, _, k in TABS if key == self.tab)
        for n, key in enumerate(keys):
            y = 64 + n * 46
            title, _, _, names = looks.PARTS[key]
            value = look[key]
            rect(s, 240, y, 340, 42, (250, 240, 214), INK)
            text(s, 248, y + 5, title, ROSE)
            text(s, 412 - art.width(f"{value + 1}/{len(names)}") // 2, y + 5, f"{value + 1}/{len(names)}", WOOD)
            price = looks.price(key, value)
            tag = "FREE" if not price else "OWNED" if looks.has(owned, key, value) else f"{price} COINS"
            text(s, 572 - art.width(tag), y + 5, tag, TEAL if looks.has(owned, key, value) else ROSE)
            self.button(246, y + 17, 30, "<", WOOD, "change", (key, -1), h=21)
            self.button(544, y + 17, 30, ">", WOOD, "change", (key, 1), h=21)
            label = f"TONE {names[value]}" if key == "skin" else names[value]
            colours = COLOURS.get(key)
            middle = 410
            if colours:
                middle += 12
                rect(s, middle - art.width(label) // 2 - 22, y + 21, 14, 14, colours[value], INK)
            center(s, middle, y + 24, label, INK)
        if self.tab == "frame":
            center(s, 410, 130, "THE BORDER ROUND YOUR PICTURE,", WOOD)
            center(s, 410, 146, "ON YOUR CARD AND IN YOUR CAFE.", WOOD)
        new = self.new()
        if new:
            things = "1 NEW THING" if len(new) == 1 else f"{len(new)} NEW THINGS"
            center(s, 410, 300, f"TRYING ON {things}.", INK)
            center(s, 410, 316, "NOT BOUGHT: IT COMES OFF.", WOOD)
        if self.note:
            center(s, 410, 288, self.note, ROSE)
        self.button(62, 344, 82, "DONE", TEAL, "done")
        self.button(240, 344, 142, "SURPRISE ME", WOOD, "surprise")
        if new:
            self.button(400, 344, 180, f"BUY: {self.cost()}", GOLD, "buy", ink=INK)
        self.outline()
