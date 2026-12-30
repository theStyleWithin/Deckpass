"""The cafe itself, arranging it, a visitor's card, the guest book and saved layouts."""
import debuglog
import time

import pygame

import functools
import math

import random

import art
import dimmer
import avatar
import awards
import backup
import clock
import family
import floor
import frames
import hd
import life
import looks
import pat
import payroll
import passport
import porch_cat
import pottery
import recipes
import steam
import report
import solid
import shifts
import state
import roam
import wallshelf
import journal_screen
import pads
import buttonmap
from art import (BTN, CREAM, DARK, GOLD, GUIDE, INK, ROSE, TEAL, WHITE, WOOD, WOOD_L, W, H,
                 center, rect, text)
from state import CATEGORIES, COUNTER, GEAR, GRID, ITEMS, RUGS, SLOTS, STYLES, layer, tucked
from me import game_key
from ui import View


def shown(value, limit=40):
    return "".join(c if c in art.FONT else "?" for c in value)[:limit]


def dim_behind(app, s):
    """A menu that fills the screen: the dimmed cafe behind it in HD, a plain colour if not."""
    if art.HD:
        s.fill((0, 0, 0, 0))
        art.behind = hd.dim(app.data["styles"])
    else:
        s.fill(DARK)


def bubble(s, x, y, emote=None, words=None):
    """What someone feels or says, over their head (x, y) on the menu canvas."""
    if words:
        w = art.width(words) + 14
        # clear of the button tags at the right, unless whoever speaks is over there: the tail must reach
        right = 528 if x <= 522 else min(x + 8, 634)
        left = int(min(max(x - w // 2, 82), right - w))
        left = min(left, max(x - 8, 6))
        y = max(32, y)
        pygame.draw.polygon(s, CREAM, [(x - 4, y - 3), (x + 4, y - 3), (x, y + 3)])
        rect(s, left, y - 22, w, 20, CREAM, INK)
        text(s, left + 7, y - 16, words, INK)
        return
    y = max(11, y - 10)
    pygame.draw.circle(s, CREAM, (x, y), 10)
    pygame.draw.circle(s, INK, (x, y), 10, 1)
    pygame.draw.polygon(s, CREAM, [(x - 3, y + 9), (x + 3, y + 9), (x, y + 13)])
    P = functools.partial(pygame.draw.polygon, s)
    if emote == "heart":
        P(ROSE, [(x - 4, y - 2), (x - 2, y - 4), (x, y - 2), (x + 2, y - 4), (x + 4, y - 2), (x, y + 4)])
    elif emote == "note":
        s.fill(TEAL, (x + 1, y - 5, 2, 8)); s.fill(TEAL, (x + 3, y - 4, 2, 2)); pygame.draw.circle(s, TEAL, (x - 1, y + 3), 2)
    elif emote == "spark":
        P(GOLD, [(x, y - 5), (x + 2, y - 1), (x + 5, y), (x + 2, y + 1), (x, y + 5), (x - 2, y + 1), (x - 5, y), (x - 2, y - 1)])
    elif emote in ("bang", "ask", "zzz"):
        mark = {"bang": "!", "ask": "?", "zzz": "Z"}[emote]
        center(s, x, y - 4, mark, ROSE if emote == "bang" else TEAL)
    elif emote == "sweat":
        P((90, 150, 220), [(x, y - 4), (x + 3, y + 1), (x + 2, y + 3), (x - 2, y + 3), (x - 3, y + 1)])
    else:
        for dx in (-4, 0, 4):
            s.fill(INK, (x + dx - 1, y - 1, 2, 2))


def mark_rise(app, key, per):
    """How far a bubble moves up, on the menu canvas, to clear a real guest's handheld."""
    return int(5 * max(2.0, per / 26) + 3) if key and app.met(key) else 0


def classic_mark(app, s, g, x, y):
    """The little handheld over a real guest's picture box, centred on x with its foot at y."""
    if app.met(g["id"]):
        image = hd.made(*hd.handheld_mark())
        s.blit(image, (x - image.get_width() // 2, y - image.get_height() - app.tick // 8 % 2))


def draw_room_hd(app, s, spread, show=None):
    """The same cafe, painted: the room on its own surface, the game's words and menus on s.

    show: (their layout, their guest entry), to look round someone else's cafe.
    """
    cafe, data, tick = app.cafe, app.cafe.data, app.tick
    if show:
        data, pieces = show[0], show[0]["pieces"]
    else:
        pieces = cafe.pieces
    styles = data["styles"]
    mine = not show
    if mine and app.cafe.cheat("disco"):
        lamps = list(art.LIGHTS)
        styles = dict(styles, lights=lamps[app.tick // 15 % len(lamps)])
    hd.BIG_HEADS = app.cafe.cheat("bigheads")
    scene = app.scene_surface()
    s.fill((0, 0, 0, 0))
    art.behind = scene
    hd.room(scene, tick, styles)
    goof = app.antics if not show and spread == hd.WIDE else None
    if goof:
        goof.people = {k: v for k, v in goof.people.items() if goof.out(k)}

    def lifted(key, kind, look, how, x, y, z, per_px):
        """Record someone standing at a room point. True if they are not there just now."""
        if not goof:
            return False
        sx, foot = hd.project(x, y, z)
        return goof.note(key, kind, look, how, sx, foot, hd.per_unit(y, z) / per_px)

    if not show:                    # the way through to the kitchen, behind the counter
        from kitchen import doorway
        hd.place(scene, (("doorway",), lambda: doorway("KITCHEN")), -3.3, .2, hd.ZB - .12, 29)
    heads = []                      # (x, y, emote, words) on the menu canvas, drawn last
    candles = []                    # (x, y, flicker) of each table's flame
    job = app.floor.job if not show else None
    sour = {}                       # the face the one at the counter pulls when handed an order
    if job and job["phase"] == "grumble":
        sour = {"mood": "talk" if app.floor_clock // 5 % 2 else "closed", "arm": 0}
    lively = not show and spread == hd.WIDE         # not while arranging
    if show:
        hd.place(scene, hd.figure(avatar.of(show[1]), apron=hd.APRON, mood="happy", arm=1), -1.5, .45, 10.45, 24)
    elif data["staff"] == "npc":
        d = life.doing("barista", tick)
        drift = math.sin(tick / 140)
        pose = dict({"arm": 1 if tick % 120 < 50 else 0}, **d["pose"])
        pose.update(sour)
        if not lifted("barista", "staff", hd.BARISTA, {"apron": hd.APRON}, -1.5 + .45 * drift, .45, 10.45, 24):
            hd.place(scene, hd.figure(hd.BARISTA, apron=hd.APRON, **pose), -1.5 + .45 * drift, .45, 10.45, 24)
    else:
        for n, (x, g) in enumerate(zip(hd.STAFF_X, app.staff()[:3])):
            d = life.doing(g["id"], tick)
            pose = dict(d["pose"], **(sour if n == 0 else {}))
            if not lifted("barista" if n == 0 else f"staff{n}", "staff", avatar.of(g), {"apron": hd.APRON},
                          x, .45, 10.45, 24):
                hd.place(scene, hd.figure(avatar.of(g), apron=hd.APRON, **pose), x, .45, 10.45, 24)
    behind = {}                     # who is behind the counter, by the name the room knows them by
    if show:
        behind = {"host": (-1.5, show[1]["id"])}
    elif data["staff"] != "npc":
        behind = {f"staff{n}" if n else "barista": (x, g["id"])
                  for n, (x, g) in enumerate(zip(hd.STAFF_X, app.staff()[:3]))}
    if not show and app.chef.room == "cafe":            # out with a tray, behind the counter
        from kitchen import chef_figure
        hdx = -3.3 + (app.chef.x - 254) / (368 - 254) * 6.4
        hd.place(scene, (("chef", app.chef.walking and tick // 5 % 2), lambda: chef_figure(
            step=1 + tick // 5 % 2 if app.chef.walking else 0, mood="happy")), hdx, .45, 10.4, 24)
    def stand_up(p, sx, z, per):
        """A plant or ornament, with its shadow."""
        kind, away = p["kind"], (sx - 640) / 640          # shadows fall away from the chandelier
        hd.shadow(scene, sx + away * 20, z, ITEMS[kind][2] / 8 + .5, 140)
        size = {"jukebox": 15, "shelf": 19, "palm": 18, "arcade": 15, "aquarium": 16, "fireplace": 15,
                "telescope": 16}.get(kind, 17)
        sprite = solid.turned(hd.decor(kind, p["paint"], styles["lights"]), kind, p.get("turn"))
        hd.stand(scene, *sprite, sx, hd.project(0, 0, z)[1], per / size)
        if kind in ("lamp", "jukebox"):
            hd.glow(scene, sx, hd.project(0, 1.9, z)[1], 70, hd.LAMPS[styles["lights"]], .7)

    for p in sorted((p for p in pieces if tucked(p["kind"], p["x"], p["y"])), key=lambda p: (layer(p["kind"]), p["y"])):
        z = hd.depth_of(p["y"])                     # behind the counter: drawn first, so it hides their feet
        stand_up(p, hd.across(p["x"], spread), z, hd.per_unit(0, z))
    hd.counter_things(scene, styles, data["counter"], "THEIR CAFE" if show else app.me.cafe_name(), data.get("gear", ()),
                      None if show else app.chef.stock)
    for key, (x, gid) in behind.items():
        if app.met(gid) and not (goof and goof.out(key)):
            hd.mark_over(scene, *hd.project(x, .45 + 1.9, 10.45), hd.per_unit(.45, 10.45) / 26, tick)
    seats = [] if show else cafe.seats()
    sitting = app.sitting(len(seats)) if not show else {}
    occupants = {seats[n]: g for n, g in sitting.items()}
    service = app.floor if lively else None
    busy = service.busy() if service else set()
    said = service.words() if service else {}
    served = service.served if service else {}
    app.walking = {}                # person -> where to select them while they are up
    talk_heads = []                 # the waitress, the counter and whoever is ordering come first

    def stroll(x, y, look, key, emote=None, words=None, step=0, carry=None, shout=None, **pose):
        """Someone on their feet at a floor spot; returns what draws them in depth order."""
        def draw():
            z, sx = hd.depth_of(y), hd.across(x, spread)
            per = hd.per_unit(0, z)
            foot = hd.project(0, 0, z)[1] - (3 if step == 1 else 0)
            who = key or "waitress"
            if goof and goof.note(who, "walker", look, {k: v for k, v in pose.items() if k in ("apron", "cat")},
                                  sx, foot, per / 27):
                return
            hd.shadow(scene, sx, z, .9)
            petting = app.patting if who == "waitress" and goof else None
            t = app.tick - petting[0] if petting else pat.LASTS
            if t < pat.LASTS:                       # eyes shut, head pressing up under your hand
                sprite, make = hd.figure(look, **dict(pose, mood=pat.face(petting[1], t)))
                hd.stand(scene, ("nuzzle", sprite, t), lambda: pat.nuzzle(hd.made(sprite, make), t), sx, foot, per / 27)
                skin = avatar.SKINS[(looks.clean(app.me.data["avatar"]) or avatar.from_id(app.card_id))["skin"]]
                pat.hand(scene, sx, foot - 1.72 * per, per / 36 * 1.3, skin, t, INK)
                answer, _, mark = petting[1]
                talk_heads.append((int(sx / 2), int((foot - 2.0 * per) / 2), None,
                                   "PURRRR~" if t < pat.PURR_FOR else answer))
                if t >= pat.PURR_FOR:
                    talk_heads.append((int(sx / 2), int((foot - 2.0 * per) / 2) - 24, mark, None))
            elif who == "waitress" and service and service.bowing() is not None:
                k = round(service.bowing() * 6) / 6
                sprite, make = hd.figure(look, **dict(pose, mood="closed"))
                hd.stand(scene, ("bow", sprite, k), lambda: pat.bow(hd.made(sprite, make), k), sx, foot, per / 27)
            else:
                hd.stand(scene, *hd.figure(look, step=step, **pose), sx, foot, per / 27)
            if key and app.met(key):
                hd.mark_over(scene, sx, foot - 1.85 * per, per / 26, tick)
            if carry:               # on a tray, held out
                scene.fill((180, 190, 200), (round(sx + .25 * per), round(foot - .72 * per), round(.62 * per), 4))
                item = hd.served(carry)
                hd.stand(scene, *item, sx + .56 * per, foot - .72 * per, per / 26)
            if key:
                app.walking[key] = hd.canvas_box(sx - .6 * per, foot - 1.8 * per, sx + .6 * per, foot)
            if shout and t >= pat.LASTS:
                talk_heads.append((int(sx / 2), int((foot - 1.9 * per) / 2) - mark_rise(app, key, per)) + shout)
            elif (emote or words) and t >= pat.LASTS:
                heads.append((int(sx / 2), int((foot - 1.8 * per) / 2) - mark_rise(app, key, per), emote, words))
        return y, draw

    movers, up = [], set()
    if goof:                        # in the air or flat on the floor: not in their chair
        up |= {g["id"] for g in sitting.values() if goof.out(g["id"])}
    if service:
        for g in sitting.values():
            at = service.guest_at(g["id"])
            if goof and goof.out(g["id"]):
                continue
            if service.outside(g["id"]):
                up.add(g["id"])                 # not through the door yet
            elif at:
                up.add(g["id"])
                movers.append(stroll(at[0], at[1], avatar.of(g), g["id"], shout=said.get(g["id"]),
                                     step=1 + app.floor_clock // 5 % 2 if at[2] else 0,
                                     mood="fierce" if g["id"] in service.cross else "happy"))
    if lively:
        x, y = service.waitress
        moving = service.walking()
        shout, arm, hop = said.get("waitress"), 1 if service.carrying() else 0, 0
        hail = app.hail.saying(app.tick)
        if hail and hail[0] == "waitress" and not shout:
            shout, arm = (None, hail[1]), app.tick // 8 % 2       # with a wave
        if not service.job and not moving and not service.entering:     # nothing to do: cheer the room up
            beat = tick % 300
            if 120 <= beat < 210:
                shout = (None, floor.CHEER[tick // 300 % len(floor.CHEER)])
                arm = beat // 8 % 2                     # a wave
                hop = (0, 2, 3, 2)[beat // 3 % 4] if beat < 144 else 0
        blink = tick % 130 < 4
        movers.append(stroll(x, y - hop, hd.WAITRESS, None, step=1 + tick // 4 % 2 if moving else 0,
                             carry=service.carrying(), shout=shout, apron=hd.WAITRESS_APRON, cat=hd.CAT, arm=arm,
                             mood="closed" if blink else "sweet"))
    for g in sitting.values() if lively else ():
        out = service.errand_at(g["id"])
        if out:
            x, y, moving, emote, words = out
            movers.append(stroll(x, y, avatar.of(g), g["id"], emote, words, 1 + tick // 5 % 2 if moving else 0,
                                 mood="happy" if emote else ""))
            up.add(g["id"])
    if not show:                                # pots set down on the floor are part of the decor
        def stand_pot(pot, sx, z):
            def draw():
                hd.shadow(scene, sx, z, .9, 130)
                key = ("floorpot", str({k: v for k, v in pot.items() if k not in ("floor", "where")}))
                hd.stand(scene, key, lambda: wallshelf.picture(pot), sx, hd.project(0, 0, z)[1],
                         hd.per_unit(0, z) / 66)
            return draw
        for pot in wallshelf.on_floor(data, "cafe"):
            _, x, deep = pot["floor"]
            y = roam.unfar(deep)
            movers.append((y, stand_pot(pot, hd.across(x, spread), hd.depth_of(y))))
    movers.sort(key=lambda m: m[0])

    order = sorted(range(len(pieces)), key=lambda n: (pieces[n]["kind"] not in RUGS, pieces[n]["y"],
                                                     layer(pieces[n]["kind"]) if pieces[n]["kind"] in ITEMS else 0))
    for i in order:
        p = pieces[i]
        while movers and p["kind"] not in RUGS and p["y"] > movers[0][0]:
            movers.pop(0)[1]()
        z, sx = hd.depth_of(p["y"]), hd.across(p["x"], spread)
        per = hd.per_unit(0, z)
        kind = p["kind"]
        if kind in RUGS:
            rug = hd.decor(kind, p["paint"], styles["lights"])
            if p.get("turn"):
                rug = ("turned", rug[0], p["turn"]), lambda make=rug[1], by=p["turn"]: pygame.transform.rotate(make(), -90 * by)
            hd.lie(scene, *rug, sx, z, 3.4, 2.0)
            continue
        away = (sx - 640) / 640          # shadows fall away from the chandelier
        if ITEMS[kind][6] != "tables":
            if not tucked(kind, p["x"], p["y"]):
                stand_up(p, sx, z, per)
            continue
        hd.lie(scene, *hd.mat(), sx, z, 3.4, 2.1)
        hd.shadow(scene, sx + away * 60, z - .25, 2.8, 90)
        hd.shadow(scene, sx, z - .1, 2.1, 170)
        hd.glow(scene, sx, hd.project(0, 0, z)[1], round(2.3 * per), (130, 66, 30), 1.0, flat=True)
        pair = [occupants.get((i, side)) for side in (-1, 1)]
        talk = life.chat(pair[0]["id"], pair[1]["id"], i, tick) if lively and all(pair) else None
        for side in (-1, 1):
            cx = sx + side * hd.SEAT * per
            hd.shadow(scene, cx, z + .15, .9, 140)
            hd.stand(scene, *hd.chair(art.CHAIRS[styles["chairs"]]), cx, hd.project(0, 0, z + .28)[1], per / 21)
            g = occupants.get((i, side))
            if g and g["id"] not in up:
                holding = int(g["id"][-1], 16) % 4 != 3
                d = life.doing(g["id"], tick, g.get("bring") or "") if lively else {"pose": {}, "lift": 0,
                                                                                    "emote": None, "say": None}
                if g["id"] in busy:             # waiting to be served: paying attention
                    d.update(emote=None, say=None, pose={"mood": "happy"}, lift=0)
                if talk:
                    speaking = talk[0] == g["id"]
                    d.update(say=talk[1] if speaking else None, emote=None if speaking else talk[2],
                             pose={"mood": ("talk" if tick // 5 % 2 else "") if speaking else "happy"})
                seat = hd.project(0, .46, z + .1)[1] - d["lift"] * 2
                if goof:
                    goof.note(g["id"], "seat", avatar.of(g), {}, cx, seat, hd.per_unit(.46, z) / 27)
                hd.stand(scene, *hd.figure(avatar.of(g), sit=True, device=holding and not d["pose"].get("arm"),
                                           **d["pose"]), cx, seat, hd.per_unit(.46, z) / 27)
                if app.met(g["id"]):
                    hd.mark_over(scene, cx, seat - 1.8 * per, per / 26, tick)
                if g["id"] in said:
                    talk_heads.append((int(cx / 2), int((seat - 1.75 * per) / 2) - mark_rise(app, g["id"], per))
                                      + said[g["id"]])
                elif d["emote"] or d["say"]:
                    heads.append((int(cx / 2), int((seat - 1.75 * per) / 2) - mark_rise(app, g["id"], per),
                                  d["emote"], d["say"]))
                if holding:
                    hd.glow(scene, cx, hd.project(0, 1.2, z)[1], 34, (90, 180, 255), .55)
        foot = hd.project(0, 0, z - .2)[1]
        hd.stand(scene, *hd.table(kind, p["paint"]), sx, foot, per / 31)
        top = foot - 33 * per / 31         # the middle of the table top
        hd.stand(scene, *hd.candle(), sx + 3, top + 2, per / 30)
        flicker = .85 + .15 * ((tick // 3 + i * 5) % 7) / 6
        candle_y = top - 9 * per / 30
        hd.glow(scene, sx + 3, candle_y, 54, (255, 150, 60), flicker)
        candles.append((sx + 3, candle_y, flicker))
        scene.fill((150, 110, 60), (round(sx - 8), round(candle_y), 22, 1), special_flags=pygame.BLEND_RGB_ADD)
        hd.stand(scene, *hd.treat(i % 3), sx + (.4 if i % 2 else -.45) * per, top + .34 * per, per / 28)
        there = [side for side in (-1, 1) if (i, side) in occupants
                 and occupants[(i, side)]["id"] not in up | busy]     # nothing on the table until it is brought
        for side in there:
            item = served.get(occupants[(i, side)]["id"])
            sprite = hd.served(item)
            hd.stand(scene, *sprite, sx + side * .48 * per, top + .16 * per, per / 26)
        if there:
            hd.steam(scene, sx + there[0] * .48 * per, top - .1 * per, tick, i * 3)
    while movers:
        movers.pop(0)[1]()
    hail = app.hail.saying(app.tick) if lively else None
    if hail and hail[0] == "barista" and data["staff"] == "npc" and "barista" not in said:
        said["barista"] = (None, hail[1])
    if "barista" in said and not (goof and goof.out("barista")):     # hard at work behind the counter
        staff = [] if data["staff"] == "npc" else app.staff()
        bx, by = hd.project(hd.STAFF_X[0] if staff else -1.5, 2.1, 10.45)
        if service.job and service.job["phase"] == "make":
            hd.steam(scene, bx + 30, by + 30, tick, 1)
        talk_heads.append((int(bx / 2), int(by / 2) - 6) + said["barista"])
    scene.blit(*hd.layer("gate"))
    for x in (-1.64, 1.66):
        lx, ly = hd.project(x, 1.75, -.48)
        hd.glow(scene, lx, ly, 56, (255, 170, 70), .9)
    waiting = [] if show else app.guests.at_gate()
    for n, g in reversed(list(enumerate(waiting[:hd.QUEUE]))):
        x, y, z = hd.WAITING[n]
        hop = .12 if (tick + n * 23) % 150 < 8 else 0              # keen to come in
        if lifted(g["id"], "gate", avatar.of(g), {}, x, y, z, 27):
            continue
        hd.shadow(scene, hd.project(x, y, z)[0], z, .9)
        hd.place(scene, hd.figure(avatar.of(g), device=n % 3 == 1, mood="happy" if hop else ""), x, y + hop, z, 27)
        if app.met(g["id"]):
            mx, my = hd.project(x, y + hop + 1.85, z)
            hd.mark_over(scene, mx, my, hd.per_unit(y, z) / 26, tick)
    if show:
        pass
    elif app.scene:
        see_off_hd(app, scene)
    else:
        hd.shadow(scene, hd.project(1.05, 0, .05)[0], .05, 1.1)
        beat = tick % 420               # arms folded, glaring; now and then he leans in
        greeting = bool(service and set(service.entering) - service.returning)   # welcomed in: a silent nod
        lean = .1 if beat < 24 and not greeting else 0
        nod = 2 if greeting and app.floor_clock // 7 % 2 else 0
        shift = app.shift
        look, cap = hd.DOORMEN[shift.on]
        away = lifted("doorman", "staff", look, {"cap": cap}, 1.05, 0, .05, 24)
        if shift.at is not None:                    # the handover: one walks in, one walks out
            spots = shift.where((1.05, .05), (3.4, .05))
            said_now = shift.says()
            for who, n in (("tired", shift.on), ("relief", 1 - shift.on)):
                wx, wz, walking = spots[who]
                wz = min(.3, max(.05, wz))
                man, hat = hd.DOORMEN[n]
                hd.place(scene, hd.figure(man, cap=hat, step=1 + tick // 5 % 2 if walking else 0), wx, 0, wz, 24)
                if said_now and said_now[0] == who:
                    gx, gy = hd.project(wx, 2.0, wz)
                    half = art.width(said_now[1]) // 2 + 12
                    talk_heads.append((max(half, min(640 - half, int(gx / 2))), int(gy / 2) - 34, None, said_now[1]))
            away = True                             # no glaring while they talk
        elif not away:
            hd.place(scene, hd.figure(look, cap=cap, mood="fierce", crossed=True, nod=nod),
                     1.05, lean if beat // 6 % 2 else 0, .05, 24)
        hail = app.hail.saying(app.tick) if lively else None
        if hail and hail[0] == "doorman" and not away:
            gx, gy = hd.project(1.05, 2.0, .05)
            talk_heads.append((int(gx / 2), int(gy / 2) - 34, None, hail[1]))
        elif lively and not away and not greeting and not app.guests.at_gate() and 210 <= beat < 290:
            gx, gy = hd.project(1.05, 2.0, .05)
            line = GLARES[tick // 420 % len(GLARES)]
            talk_heads.append((int(gx / 2), int(gy / 2) - 34, None, line) if len(said) == 0 else
                              (int(gx / 2), int(gy / 2) - 34, "bang", None))
    if goof:
        shouts = goof.draw(scene, tick)
        ids = {key: gid for key, (_, gid) in behind.items()}
        away = {key: (state["x"], state["y"]) for key, state in goof.loose.items()}
        if goof.held:
            away[goof.held["key"]] = goof.hang(tick)[:2]
        for key, (x, foot) in away.items():
            gid = ids.get(key, key)
            if app.met(gid):
                factor = goof.people[key]["factor"]
                top = max(30, foot - goof.tall(goof.people[key]) - 2)       # never off the screen
                hd.mark_over(scene, x, top, factor, tick)
                if goof.held and goof.held["key"] == key:      # no room above them: their cry goes beside
                    shouts = [(h[0] + art.width(h[3]) // 2 + 24, h[1] + 8) + h[2:] if h[0] == int(x / 2) else h
                              for h in shouts]
                else:
                    shouts = [(h[0], h[1] - mark_rise(app, gid, factor * 27)) + h[2:] if h[0] == int(x / 2) else h
                              for h in shouts]
        talk_heads += shouts
    dim = 0 if show else dimmer.level(app.cafe.data)
    hd.finish(scene, tick, styles, dimmer.LAMP[dim])
    if dim:                         # turn the room down, then let the candles have their say
        scene.fill(dimmer.tint(dim), special_flags=pygame.BLEND_RGB_MULT)
        k = dimmer.CANDLE[dim]
        for x, y, flicker in candles:
            hd.glow(scene, x, y, 92, (255, 148, 56), flicker * k)
            hd.glow(scene, x, y, 30, (255, 190, 96), flicker * k)
            scene.fill((255, 214, 130), (round(x) - 3, round(y) - 4, 6, 9))
            scene.fill((255, 250, 214), (round(x) - 1, round(y) - 1, 3, 5))
    if app.screen is app.home and not app.screens:       # nothing peeking round a menu
        sign = hd.sign_box()
        speaking = [h for h in heads if h[3] and not sign.colliderect(
            pygame.Rect(h[0] - art.width(h[3]) // 2 - 7, max(32, h[1]) - 22, art.width(h[3]) + 14, 20))]
        ambient = [h for h in heads if not h[3]][:3] + ([] if talk_heads else speaking[:1])     # never a crowd
        for x, y, emote, words in ambient + talk_heads:
            bubble(s, x, y, emote, words)
    if app.scene and not show:
        see_off_words(app, s)
    return sitting


GLARES = ["NO FUNNY BUSINESS.", "I'M WATCHING.", "WHAT? KEEP MOVING.", "DON'T TRY ME.", "HMPH."]


def see_off_at(app):
    gone = 120 - app.scene
    return gone, 1.6 + max(0, gone - 35) * .09


def see_off_hd(app, scene):
    gone, x = see_off_at(app)
    stomp = .14 if gone < 40 and gone // 5 % 2 else 0
    hd.place(scene, hd.figure(hd.DOORMAN, cap=hd.DOORMAN_CAP, mood="fierce", arm=1 if gone < 75 else 0,
                              crossed=gone >= 75), -.1, stomp, .2, 24)
    if x < 9.6:
        hd.place(scene, hd.figure(hd.STRANGER, sad=gone > 20), x, -.35, -1.3, 27)
        if gone > 20:
            sx, sy = hd.project(x, 1.0, -1.3)
            for side in (-34, 34):
                pygame.draw.circle(scene, (130, 190, 250), (round(sx + side), round(sy + (app.tick * 4) % 22)), 5)


def says(s, x, y, words, tail, tab=None, color=INK):
    """A paper speech box on the menu canvas, with the speaker's name on a tab."""
    w = art.width(words) + 20
    foot = int(min(max(tail[0] - 8, x + 6), x + w - 22))     # the tail leaves from the near end
    pygame.draw.polygon(s, CREAM, [(foot, y + 24), (foot + 16, y + 24), tail])
    rect(s, x, y, w, 26, CREAM, INK)
    text(s, x + 10, y + 8, words, color)
    if tab:
        rect(s, x + 8, y - 13, art.width(tab) + 14, 16, WOOD, INK)
        text(s, x + 15, y - 10, tab, CREAM)


def see_off_words(app, s):
    gone, x = see_off_at(app)
    sx, sy = hd.project(-.1, 2.3, .2)
    line = "YOU SHALL NOT PASS!" if gone < 75 else "YEAH, BEAT IT!"
    says(s, int(sx / 2) - 140, int(sy / 2) - 36, line, (sx / 2 - 6, sy / 2), "DOORMAN", ROSE)
    if 35 < gone and x < 8:
        sx, sy = hd.project(x, 1.9, -1.3)
        says(s, int(sx / 2) - 4, int(sy / 2) - 34, "...AW.", (sx / 2 + 2, sy / 2 - 2), color=(90, 120, 170))


def draw_room(app, s, arranging=False, show=None):
    """The cafe with its furniture and whoever is seated. Returns {seat: guest}."""
    if art.HD:
        return draw_room_hd(app, s, hd.TIGHT if arranging else hd.WIDE, show)
    app.walking = {}
    if show:
        data = show[0]
        art.room(s, app.tick, data["styles"], data["counter"], "THEIR CAFE")
        art.barista(s)
        art.counter_gear(s, data.get("gear", ()))
        for p in sorted(data["pieces"], key=lambda p: (p["kind"] not in RUGS, p["y"])):
            if ITEMS[p["kind"]][6] == "tables":
                art.table(s, p["kind"], p["x"], p["y"], data["styles"]["chairs"], p["paint"])
            else:
                art.decor(s, p["kind"], p["x"], p["y"], p["paint"], data["styles"]["lights"])
        return {}
    cafe, data = app.cafe, app.cafe.data
    art.room(s, app.tick, data["styles"], data["counter"], app.me.cafe_name())
    if data["staff"] == "npc":
        art.barista(s)
        art.counter_gear(s, data.get("gear", ()))
    else:
        for n, g in enumerate(app.staff()[:3]):
            x = 214 + n * 24 + (150 if n else 0)
            rect(s, x - 2, 28, 22, 22, CREAM, INK)
            s.blit(app.picture(g), (x, 30))
            classic_mark(app, s, g, x + 9, 27)
    seats = cafe.seats()
    sitting = app.sitting(len(seats))
    occupants = {seats[n]: g for n, g in sitting.items()}
    order = sorted(range(len(cafe.pieces)),
                   key=lambda n: (cafe.pieces[n]["kind"] not in RUGS, cafe.pieces[n]["y"]))
    for i in order:
        p = cafe.pieces[i]
        if ITEMS[p["kind"]][6] != "tables":
            art.decor(s, p["kind"], p["x"], p["y"], p["paint"], data["styles"]["lights"])
            continue
        art.table(s, p["kind"], p["x"], p["y"], data["styles"]["chairs"], p["paint"])
        for side in (-1, 1):
            g = occupants.get((i, side))
            if g:
                x = p["x"] + side * 38 - 9
                rect(s, x - 2, p["y"] - 18, 22, 22, GOLD if g["count"] > 1 else CREAM, INK)
                s.blit(app.picture(g), (x, p["y"] - 16))
                classic_mark(app, s, g, x + 9, p["y"] - 20)
                pygame.draw.polygon(s, CREAM, [(x + 7, p["y"] + 4), (x + 11, p["y"] + 4), (x + 9, p["y"] + 7)])
                art.handheld(s, p["x"] + (-22 if side < 0 else 2), p["y"] + 15, TEAL if side < 0 else GOLD)
                if not arranging and app.screen is app.home:
                    d = life.doing(g["id"], app.tick, g.get("bring") or "")
                    if d["emote"]:
                        bubble(s, x + 9, p["y"] - 22 - (12 if app.met(g["id"]) else 0), d["emote"])
    art.gate(s)
    waiting = app.guests.at_gate()
    for n, g in reversed(list(enumerate(waiting[:8]))):
        art.person(s, 262 - n * 26, 359, app.picture(g), (TEAL, ROSE, art.GREEN, GOLD)[n % 4])
        classic_mark(app, s, g, 271 - n * 26, 357)
    if app.scene:
        see_off(app, s)
    else:
        art.doorman(s, 356, 330)
    hail = app.hail.saying(app.tick) if app.screen is app.home and not show else None
    if hail and hail[0] == "doorman":
        bubble(s, 366, 326, words=hail[1])
    elif hail and hail[0] == "barista" and data["staff"] == "npc":
        bubble(s, 320, 66, words=hail[1])
    return sitting


def see_off(app, s):
    """The doorman stops someone, who wanders off sad. No name, no picture."""
    gone = 120 - app.scene
    art.doorman(s, 300, 318, arm=True)
    x = 356 + max(0, gone - 35) * 2
    if x < 560:
        art.person(s, x, 357, art.picture("pet", True), (110, 110, 130), sad=gone > 20)
        if gone > 20:
            art.tear(s, x - 7, 374); art.tear(s, x + 23, 368)
    art.bubble(s, 214, 282, "YOU SHALL NOT PASS!", 312, ROSE)
    if 35 < gone and x < 500:
        art.bubble(s, x + 20, 326, "...AW.", x + 28, (90, 120, 170))


def sparkle(s, tick):
    """A freshly polished cafe: little glints that come and go."""
    for n in range(9):
        age = (tick + n * 11) % 48
        if age < 16:
            rng = random.Random((tick + n * 11) // 48 * 13 + n)
            x, y, reach = rng.randint(90, 550), rng.randint(70, 320), 1 + min(age, 16 - age) // 2
            s.fill((255, 246, 200), (x - reach, y, reach * 2 + 1, 1))
            s.fill((255, 246, 200), (x, y - reach, 1, reach * 2 + 1))


def coins(app, s, x, y):
    pygame.draw.ellipse(s, GOLD, (x, y, 10, 10))
    cafe = app.cafe
    words = "FREE" if cafe.cheat("free") else "LOTS" if cafe.cheat("infinite") else str(cafe.data["coins"])
    text(s, x + 14, y, words[:7], GOLD)


def wall_clock(app, s, x, y, right=False):
    """The computer's time. x is its middle, or its right edge. Returns the box it took."""
    label = clock.text(clock.long_form(app.data["clock"]))
    wide = art.width(label) + 14
    left = x - wide if right else x - wide // 2
    rect(s, left, y, wide, 19, (36, 20, 30), GOLD)
    text(s, left + 7, y + 5, label, CREAM)
    return pygame.Rect(left, y, wide, 19)


class CafeScreen(View):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.pressed = None         # where a press on a person began

    steam_sent = False
    hidden = False          # the menu put away to see the cafe; every launch starts with it showing

    def add_to_steam(self):
        """Steam cannot tell us it worked, so a second press warns about a second copy."""
        if self.steam_sent is True:
            self.steam_sent = "warned"
            self.app.say("ALREADY SENT. PRESS AGAIN FOR ANOTHER COPY")
            return
        result = steam.add()
        self.steam_sent = result == "sent"
        self.app.say({"sent": "SENT TO STEAM. LOOK IN YOUR LIBRARY", "no steam": "STEAM WAS NOT FOUND",
                      "failed": "COULD NOT ADD IT"}[result])

    # a press on a person waits: let go at once for their card, hold to lift them off the floor
    def tap(self, pos):
        app, i = self.app, self.at(pos)
        name = self.buttons[i][1] if i is not None else None
        if art.HD and name in (None, "card", "greet") and app.antics.down(pos, app.tick):
            self.pressed = pos
            return
        View.tap(self, pos)

    def hover(self, pos):
        if not self.app.antics.motion(pos, self.app.floor, self.app.tick):
            View.hover(self, pos)

    def release(self):
        press = self.app.antics.press
        if self.app.antics.up(self.app.tick) == "click":
            if press and press[0] == "waitress":        # hers alone: a click is a head pat
                self.app.pat_her()
            else:
                View.tap(self, self.pressed)

    def act(self, name, arg=None):
        if name == "menu":
            # the outline stays on this button: what it was on may be going, and QUIT must not take its place
            self.focus = next((i for i, b in enumerate(self.buttons) if b[1] == "menu"), self.focus)
            self.hidden = not self.hidden
            return
        if name == "customer":
            from roam import RoamScreen     # here, as it draws with this file's speech bubbles
            self.app.screen = RoamScreen(self.app, self, customer=True)
            return
        if name == "backup":
            self.app.open_backup()
            return
        if name == "display":
            self.app.screen = DisplayScreen(self.app, self)
            return
        if name == "pottery":               # straight to the wheel, no walking needed
            from pottery_screen import PotteryScreen
            self.app.screen = PotteryScreen(self.app, self)
            return
        if name == "journal":
            self.app.screen = journal_screen.JournalScreen(self.app, self)
            return
        if name == "cheats":
            self.app.screen = CheatsScreen(self.app, self)
            return
        if name in ("plugins", "mods"):
            self.app.screen = PluginsScreen(self.app, self, name)
            return
        self.app.action(name, arg)

    # picking people up without a mouse: the left stick's click lifts, the D-pad carries, A sets down
    def grab_someone(self):
        antics = self.app.antics
        people = [k for k in antics.people if not antics.out(k)]
        if not people:
            return
        here = self.focused()
        key = here and antics.who(here[0].center)         # whoever is outlined, else each in turn
        if not key:
            self.grabbed = getattr(self, "grabbed", -1) + 1
            key = people[self.grabbed % len(people)]
        person = antics.people[key]
        antics.press = key, antics.box(person, person["home"]).center, self.app.tick
        antics.lift(self.app.floor, self.app.tick)
        antics.press = None

    def move(self, dx, dy):
        antics = self.app.antics
        if not antics.held:
            here = self.focused()
            if here and dy > 0 and here[1] in ("polish", "calendar"):     # down from the top row is the cafe sign
                self.focus = next((i for i, b in enumerate(self.buttons) if b[1] == "me"), self.focus)
                return
            return super().move(dx, dy)
        x, y = antics.held["at"]
        antics.motion((min(630, max(10, x + dx * 24)), min(390, max(10, y + dy * 24))), self.app.floor, self.app.tick)

    def press(self, button):
        if self.app.antics.held:
            if button in ("a", "b", "ls"):
                self.app.antics.up(self.app.tick)
            return
        if button == "ls" and art.HD:
            self.grab_someone()
        elif button == "a":
            super().press(button)
        elif button == "start":
            self.act("arrange")
        elif button == "y":                     # the camera button, here as everywhere
            if art.HD:
                self.act("roam")
        elif button == "x":
            self.act("book")
        elif button == "back":
            self.act("menu")

    def draw(self, s):
        app = self.app
        self.s = s
        was = self.focused()[1:] if self.buttons else None
        self.buttons = []
        sitting = draw_room(app, s)
        seats = app.cafe.seats()
        for n in sorted(sitting):
            i, side = seats[n]
            p = app.cafe.pieces[i]
            box = hd.seat_box(p, side) if art.HD else (p["x"] + side * 38 - 12, p["y"] - 19, 24, 48)
            box = app.walking.get(sitting[n]["id"], box)      # up and about: select them where they are
            self.spot(box, "card", sitting[n]["id"])
        if art.HD and app.data["staff"] == "guests":        # those behind the counter have cards too
            for n, g in enumerate(app.staff()[:3]):
                self.spot(hd.staff_box(n), "card", g["id"])
        waiting = app.guests.at_gate()
        if waiting:
            here = min(10, len(waiting))
            shown = hd.QUEUE if art.HD else 8
            for n, g in enumerate(waiting[:shown]):
                box = hd.waiting_box(n) if art.HD else (262 - n * 26, 358, 22, 40)
                if box[0] >= 0:         # never outline somebody standing off the screen
                    self.spot(box, "greet", n)
            if not self.hidden:
                label = f"{here} WAITING" + (f" +{len(waiting) - here} BEHIND" if len(waiting) > here else "")
                rect(s, 556 - art.width(label) - 12, 379, art.width(label) + 12, 19, INK, GOLD)
                text(s, 556 - art.width(label) - 6, 384, label, GOLD)
            if (not app.scene and app.screen is app.home and not app.floor.entering     # not behind a menu, mid-nod
                    and not app.antics.out("doorman") and not app.hail.saying(app.tick)):                             # or in mid-air
                if art.HD:          # beside the doorman, clear of the people waiting
                    sx, sy = hd.project(1.05, 2.0, .05)
                    says(s, int(sx / 2) + 22, int(sy / 2) - 30, "HEY. WE GOT COMPANY.", (sx / 2 + 10, sy / 2 + 2), "DOORMAN")
                else:
                    art.bubble(s, 200, 326, "SOMEONE'S HERE!", 270)
        if not self.hidden:
            self.spot(wall_clock(app, s, 508, 3, right=True), "calendar")
        if app.cafe.polished():
            sparkle(s, app.tick)
        self.button(565, 370, 72, "QUIT", BTN, "quit")
        self.button(82, 24, 76, "SHOW MENU" if self.hidden else "HIDE MENU", BTN, "menu", h=20)
        if not self.hidden:
            self.menu(s, sitting, waiting)
        self.spot(hd.sign_box() if art.HD else (232, 4, 176, 21), "me", "sign")   # select the sign to rename the cafe
        if not self.hidden and app.cafe.gift_waiting():     # these two come and go, so they are listed last
            self.button(82, 4, 58, "GIFT", ROSE, "gift", h=16)
        if not self.hidden and not app.cafe.polished():
            self.button(146, 4, 78, f"POLISH {state.POLISH}", WOOD, "polish", h=16)
        if was:                                      # keep the outline on the same thing
            for i, b in enumerate(self.buttons):
                if b[1:] == was:
                    self.focus = i
        self.outline(WHITE)

    def menu(self, s, sitting, waiting):
        """Everything HIDE MENU puts away."""
        app = self.app
        if waiting:
            # under GUESTS; the classic look has its key guide there, so they stay on the left
            x, y, w = (565, 188, 72) if art.HD else (4, 258, 70)
            self.button(x, y, w, "GREET", TEAL, "greet", "all")
            self.button(x, y + 30, w, "LET ALL", WOOD, "letall")
            if not art.HD:
                center(s, 39, 316, "IN", CREAM)
        if art.HD:
            rect(s, 4, 3, 70, 22, (36, 20, 30), INK)
            rect(s, 4, 345, 70, 34, (36, 20, 30), INK)
        coins(app, s, 9 if art.HD else 8, 9 if art.HD else 8)
        self.button(4, 58, 72, "DISPLAY", BTN, "display")
        stack = []                          # under HD, closing up over anything not offered
        if app.plugins.allowed():
            stack += [("MODS", "mods", BTN), ("PLUGINS", "plugins", BTN)]
        if app.cheats_allowed():
            stack.append(("CHEATS", "cheats", BTN))
        if art.HD:                          # the classic look has no DATES or JOURNAL; its clock still opens dates
            stack += [("DATES", "calendar", BTN), ("JOURNAL", "journal", BTN)]
        if app.me.data["role"] == "parent":
            stack.append(("FAMILY", "family", ROSE))
        for n, (label, name, color) in enumerate(stack):
            self.button(4, 118 + n * 30, 72, label, color, name)
        if art.HD:                      # down the right, clear of the family buttons
            self.button(4, 318, 72, "CAMERA", BTN, "roam", h=22)          # just above the passing label
            self.button(565, 8, 72, "CLOSET", BTN, "wardrobe")
            self.button(565, 340, 72, "CUSTOMER", TEAL, "customer", h=22)   # come in as a guest would
        else:
            self.button(4, 232, 70, "CLOSET", BTN, "wardrobe", h=22)
        self.button(4, 28, 72, "SETTINGS", BTN, "settings")     # parent and controller live in there
        if hd.available():                  # under DISPLAY
            self.button(4, 88, 72, "HD: ON" if art.HD else "HD: OFF", BTN, "look")
        top = under = 30 if art.HD else 0   # CLOSET over CUSTOM, the lights under it
        if art.HD:                          # the chandelier's dimmer
            self.button(565, 38 + top, 72, "LIGHTS", GOLD, "dim", ink=INK)
        for n, (label, name) in enumerate((("CUSTOM", "arrange"), ("MUSIC", "music"), ("POTTERY", "pottery"), ("GUESTS", "book"))):
            self.button(565, 8 + top + n * 30 + (under if n else 0), 72, label, BTN, name)
        a, x, y, menu = (app.button_name(n) for n in ("a", "x", "y", "start"))
        if art.HD:      # small key tags on the buttons, so nothing covers the guests
            rect(s, 80, 322, art.width(y) + 8, 14, (36, 20, 30), INK)       # beside CAMERA
            text(s, 84, 324, y, GOLD)
            for n, label in enumerate((menu, None, None, x)):
                if not label:
                    continue
                w = art.width(label) + 8
                y = 13 + top + n * 30 + (under if n else 0)
                rect(s, 561 - w, y, w, 14, (36, 20, 30), INK)
                text(s, 565 - w, y + 2, label, GOLD)
        else:
            for n, (label, what) in enumerate(((a, "SELECT"), (x, "GUESTS"), (menu, "CUSTOM"))):
                center(s, 601, 142 + n * 30, label, GOLD)
                center(s, 601, 154 + n * 30, what, CREAM)
        for n, line in enumerate(("PASSING", app.passing_state())):
            center(s, 39, 350 + n * 14, line, WOOD_L if n == 0 else CREAM)
        if not sitting and not waiting and time.monotonic() >= app.message_until:
            center(s, 320, 385, "NO VISITORS YET. THEY COME WHEN YOU PASS PEOPLE.", CREAM)

class ArrangeScreen(View):
    def __init__(self, app):
        super().__init__()
        self.app, self.cafe = app, app.cafe
        self.category = 0
        self.page = 0
        self.held = None            # (piece, partner, start position)
        self.grip = None            # pointer offset while dragging
        self.want = None            # ("piece", i) to outline after the next draw
        self.tool = None            # "store" or "paint": the next piece chosen gets it
        self.bought = False         # the held piece has just been bought
        self.back = None            # where DONE returns to, if not the main screen

    # ---- holding ------------------------------------------------------------
    def grab(self, i, bought=False):
        self.bought = bought
        if not bought:                      # a purchase can already be undone
            self.cafe.remember()
        partner = self.cafe.partner(i) if self.cafe.data["mirror"] else None
        p = self.cafe.pieces[i]
        self.held = (i, partner, (p["x"], p["y"]))

    def drop(self, cancel=False):
        if not self.held:
            return
        i, _, start = self.held
        moved = (self.cafe.pieces[i]["x"], self.cafe.pieces[i]["y"]) != start
        self.held, self.grip = None, None
        if cancel and (moved or self.bought):
            self.cafe.undo()                # also hands back a purchase
        elif not moved and not self.bought:
            self.cafe.forget_step()
        self.want = ("piece", min(i, len(self.cafe.pieces) - 1))
        self.app.save()

    def apply(self, tool, i):
        """Store or paint piece i."""
        if not 0 <= i < len(self.cafe.pieces):
            return
        if tool == "turn":
            if not self.cafe.turn(i):
                self.app.say("ROUND TABLES LOOK THE SAME FROM EVERY SIDE")
        else:
            self.cafe.put_away(i) if tool == "store" else self.cafe.paint(i)
        if self.cafe.pieces:
            self.want = ("piece", min(i, len(self.cafe.pieces) - 1))
        self.app.save()

    # ---- actions ------------------------------------------------------------
    def act(self, name, arg=None):
        app, cafe = self.app, self.cafe
        if name not in ("piece", "store", "paint", "turn"):
            self.tool = None
        if name == "piece" and not 0 <= arg < len(self.cafe.pieces):
            return                              # it was stored a moment ago, and not yet redrawn
        if name == "piece":
            if self.tool:
                return self.apply(self.tool, arg)
            if self.held:
                self.drop()
            else:
                self.grab(arg)
        elif name == "category":
            self.drop()
            if CATEGORIES[arg] == "music":
                return app.action("music")
            self.category, self.page = arg, 0
        elif name == "page":
            self.drop()
            self.page += 1
        elif name == "gear":
            self.drop()
            if not cafe.gear(arg):
                app.say("NOT ENOUGH COINS")
        elif name == "item":
            self.drop()
            first = cafe.add(arg)
            if first is None:
                return app.say("NOT ENOUGH COINS")
            self.grab(first, bought=True)
            self.want = ("piece", first)
        elif name == "style":
            self.drop()
            if not cafe.style(*arg):
                app.say("NOT ENOUGH COINS")
        elif name == "counter":
            self.drop()
            if cafe.upgrade():
                app.say("COUNTER UPGRADED")
            else:
                app.say("FULLY UPGRADED" if cafe.data["counter"] >= len(COUNTER) else "NOT ENOUGH COINS")
        elif name == "staff":
            cafe.data["staff"] = "guests" if cafe.data["staff"] == "npc" else "npc"
            if cafe.data["staff"] == "guests":
                app.say("HIRE VISITORS FROM THEIR CARDS")
        elif name in ("grid", "mirror"):
            self.drop()
            cafe.data[name] = not cafe.data[name]
        elif name == "undo":
            self.held = self.grip = None
            if not cafe.undo():
                app.say("NOTHING TO UNDO")
        elif name in ("store", "paint", "turn"):
            if name == "turn" and self.held:        # turns in your hands
                return self.spin(1)
            if self.held:
                i = self.held[0]
                self.drop()
                return self.apply(name, i)
            self.tool = None if self.tool == name else name
            if self.tool:
                app.say(f"NOW PICK A PIECE TO {name.upper()}")
        elif name == "look3d":
            self.drop()
            import lookaround
            app.screen = lookaround.CafeLook(app, self)
        elif name == "layouts":
            self.drop()
            return app.action("layouts")
        elif name == "done":
            self.drop()
            if self.back:
                self.back.x, self.back.z = self.back.around(self.back.x, self.back.z)    # clear of what moved
                app.screen = self.back
                return app.save()
            return app.action("cafe")
        app.save()

    def spin(self, by):
        """Turn the piece you are carrying, and keep hold of it."""
        i, partner, _ = self.held
        if ITEMS[self.cafe.pieces[i]["kind"]][6] == "tables":
            return self.app.say("ROUND TABLES LOOK THE SAME FROM EVERY SIDE")
        value = (solid.turn_of(self.cafe.pieces[i]) + by) % 4
        self.cafe.pieces[i]["turn"] = value
        if partner is not None:
            self.cafe.pieces[partner]["turn"] = -value % 4
        self.bought = True                      # something changed, so dropping it keeps the undo step
        self.app.save()

    def alt_tap(self, pos):
        i = self.at(pos)
        if i is not None and self.buttons[i][1] == "piece":
            if self.held:
                self.spin(1)
            else:
                self.apply("turn", self.buttons[i][2])

    def press(self, button):
        if button in ("l", "r") and self.held:
            return self.spin(1 if button == "r" else -1)
        if button == "a":
            if self.held:
                self.drop()
            else:
                View.press(self, button)
        elif button == "b":
            if self.held:
                self.drop(cancel=True)
            elif self.tool:
                self.tool = None
            else:
                self.act("done")
        elif button == "start":
            self.act("done")
        elif button in ("x", "y"):          # straight onto what is outlined
            here = self.focused()
            tool = "store" if button == "x" else "paint"
            if not self.held and here and here[1] == "piece":
                self.apply(tool, here[2])
            else:
                self.act(tool)
        elif button in ("l", "r"):
            step = 1 if button == "r" else -1
            self.category, self.page = (self.category + step) % (len(CATEGORIES) - 1), 0
        elif button == "back" and not self.held:     # every piece in turn, however they overlap
            pieces = [i for i, b in enumerate(self.buttons) if b[1] == "piece"]
            if pieces:
                self.focus = next((i for i in pieces if i > self.focus % len(self.buttons)), pieces[0])
        elif button in ("ls", "rs"):
            self.act({"ls": "undo", "rs": "mirror"}[button])

    def move(self, dx, dy):
        if self.held:
            i, partner, _ = self.held
            step = GRID if self.cafe.data["grid"] else 2
            p = self.cafe.pieces[i]
            self.cafe.move(i, p["x"] + dx * step, p["y"] + dy * step, partner)
        else:
            View.move(self, dx, dy)

    def box(self, p):
        """Where a piece is on screen."""
        if art.HD:
            return hd.piece_box(p)
        half, height = ITEMS[p["kind"]][2:4]
        return pygame.Rect(p["x"] - half, p["y"], half * 2, height)

    def under(self, pos):
        """The point of the room's floor being pointed at."""
        return hd.floor_point(pos) if art.HD else pos

    # ---- pointer ------------------------------------------------------------
    def tap(self, pos):
        i = self.at(pos)
        if i is None:
            return
        _, name, arg = self.buttons[i]
        self.focus = i
        if name == "piece" and not self.tool:
            self.drop()
            if not 0 <= arg < len(self.cafe.pieces):
                return                          # stored a moment ago, and not yet redrawn
            self.grab(arg)
            p = self.cafe.pieces[arg]
            x, y = self.under(pos)
            self.grip = (x - p["x"], y - p["y"])
        else:
            self.act(name, arg)

    def hover(self, pos):
        if self.grip and self.held:
            i, partner, _ = self.held
            x, y = self.under(pos)
            self.cafe.move(i, int(round(x - self.grip[0])), int(round(y - self.grip[1])), partner)
        elif not self.held:
            View.hover(self, pos)

    def release(self):
        if self.grip:
            self.drop()

    # ---- drawing ------------------------------------------------------------
    def draw(self, s):
        app, cafe, data = self.app, self.cafe, self.cafe.data
        self.s = s
        was = self.focused()[1:] if self.buttons else None
        self.buttons = []
        draw_room(app, s, arranging=True)
        # rugs first, so whatever stands on one is picked before it
        for i, p in sorted(enumerate(cafe.pieces), key=lambda e: e[1]["kind"] not in RUGS):
            self.spot(self.box(p), "piece", i)
        for x in (0, 562):
            if art.HD:
                rect(s, x, 0, 78, H, (44, 26, 34), INK)
            else:
                rect(s, x, 0, 78, H, DARK)
        coins(app, s, 8, 6)
        for n, name in enumerate(CATEGORIES):
            picked = n == self.category
            self.button(2, 21 + n * 23, 74, name.upper(), GOLD if picked else BTN, "category", n,
                        h=22, ink=INK if picked else CREAM)
        a, x, y, l, r = (app.button_name(n) for n in "axylr")
        lines = []
        for button, what in ((a, "PICK"), (x, "STORE"), (y, "PAINT"), (f"{l}/{r}", "TABS")):
            one = f"{button} {what}"
            lines += [one] if len(one) <= 9 else [button, what]     # long button names get two lines
        for n, line in enumerate(lines):
            center(s, 39, 281 + n * 15, line, WOOD_L)
        self.draw_panel(CATEGORIES[self.category])
        rect(s, 80, 368, 480, 32, DARK); rect(s, 80, 368, 480, 2, GOLD)
        bar = [("GRID" if data["grid"] else "FREE", TEAL, "grid"),
               ("MIRROR", TEAL if data["mirror"] else BTN, "mirror"), ("UNDO", BTN, "undo"),
               ("TURN", TEAL if self.tool == "turn" else BTN, "turn"),
               ("PAINT", TEAL if self.tool == "paint" else BTN, "paint"),
               ("STORE", GOLD if self.tool == "store" else ROSE, "store"), ("LAYOUTS", BTN, "layouts"),
               ("3D", BTN, "look3d"), ("DONE", WOOD, "done")]
        left = 84
        for label, color, name in bar:
            width = art.width(label) + 12
            self.button(left, 374, width, label, color, name, h=22)
            left += width + 4
        self.settle(was)
        self.draw_selection()

    def settle(self, was):
        """Keep the outline where it was, or where an action asked for it."""
        want, self.want = self.want, None
        target = want or was
        for i, (_, name, arg) in enumerate(self.buttons):
            if target and (name, arg) == tuple(target):
                self.focus = i

    def draw_selection(self):
        s, cafe = self.s, self.cafe
        if self.held:
            chosen = [self.held[0], self.held[1]]
        else:
            here = self.focused()
            if not here or here[1] != "piece":
                return self.outline(WHITE)
            chosen = [here[2], cafe.partner(here[2]) if cafe.data["mirror"] else None]
        for n, i in enumerate(chosen):
            if i is None:
                continue
            p = cafe.pieces[i]
            pygame.draw.rect(s, GUIDE if self.held else WHITE, self.box(p).inflate(6, 6), 2 if n == 0 else 1)
        if self.held:
            p = cafe.pieces[self.held[0]]
            row = int(hd.project(0, 0, hd.depth_of(p["y"]))[1] / 2) if art.HD else p["y"] - 3
            for gx in range(82, 558, 8):
                s.fill(GUIDE, (gx, row, 4, 1))

    def draw_panel(self, category):
        s, data, cafe = self.s, self.cafe.data, self.cafe
        free = cafe.cheat("free")

        def price(value):
            return "FREE" if free else str(value)

        entries = []                # (title, note, note color, name, arg, picture)
        if category in STYLES:
            for key, title, cost in STYLES[category]:
                owned = not cost or f"{category}:{key}" in data["owned"]
                using = data["styles"][category] == key
                swatch = {"chairs": art.CHAIRS, "walls": art.WALLS, "floors": art.FLOORS, "lights": art.LIGHTS,
                          "curtains": art.CURTAINS}[category][key]
                if category in ("walls", "floors"):
                    swatch = swatch[0]
                entries.append((title, "IN USE" if using else "OWNED" if owned else price(cost),
                                GUIDE if owned else GOLD, "style", (category, key), swatch or "none"))
        elif category == "counter":
            level = data["counter"]
            full = level >= len(COUNTER)
            entries.append(("UPGRADE", "MAX" if full else price(COUNTER[level][1]), GUIDE if full else GOLD,
                            "counter", None, None))
            entries.append(("STAFF", "NPC" if data["staff"] == "npc" else "GUESTS", GUIDE, "staff", None, None))
            for key, title, cost in GEAR:
                owned = f"gear:{key}" in data["owned"]
                note = "OUT" if key in data["gear"] else "AWAY" if owned else price(cost)
                entries.append((title, note, GUIDE if owned else GOLD, "gear", key, key))
        else:
            for kind, item in ITEMS.items():
                if item[6] == category:
                    have = data["stored"].get(kind, 0)
                    entries.append((item[0], f"X{have}" if have else price(item[1]),
                                    GUIDE if have else GOLD, "item", kind, kind))
        pages = max(1, (len(entries) + 4) // 5)
        self.page %= pages
        for n, (title, note, color, name, arg, picture) in enumerate(entries[self.page * 5:][:5]):
            y = 4 + n * 66
            rect(s, 566, y, 70, 62, BTN, GUIDE if note in ("IN USE", "OUT") else WOOD_L)
            if picture == "none":
                center(s, 601, y + 14, "BARE", WOOD_L)
            elif isinstance(picture, tuple):
                rect(s, 583, y + 6, 36, 26, picture, INK)
            elif picture:
                clip = s.get_clip()
                s.set_clip((567, y + 1, 68, 33))
                (hd.icon if art.HD else art.icon)(s, picture, 601, y + 1)
                s.set_clip(clip)
            elif name == "counter":
                center(s, 601, y + 14, "LV " + str(data["counter"] + 1), CREAM)
            elif art.HD:
                face = avatar.figure(hd.BARISTA, apron=hd.APRON)
                s.blit(face, (584, y + 1), (0, 0, 34, 36))
            else:
                face = pygame.Surface((24, 30), pygame.SRCALPHA)
                art.barista(face, -227, -23)
                s.blit(face, (589, y + 5))
            center(s, 601, y + 36, title, CREAM)
            center(s, 601, y + 50, note, color)
            self.spot((566, y, 70, 62), name, arg)
        if pages > 1:
            self.button(566, 336, 70, f"MORE {self.page + 1}/{pages}", WOOD, "page", h=28)


class CheatsScreen(View):
    """Built in, and kept to this device: nothing here changes what anyone else gets."""
    SWITCHES = (("free", "FREE MODE"), ("infinite", "INFINITE COINS"), ("sales", "10X SALES"),
                ("turbo", "TURBO SERVICE"), ("bigheads", "BIG HEADS"), ("disco", "DISCO LIGHTS"))
    ONCE = (("coins", "+1000 COINS"), ("unlock", "UNLOCK ALL LOOKS"), ("menu", "FULL MENU"),
            ("stamps", "ALL STAMPS"), ("awards", "ALL AWARDS"), ("summon", "SUMMON VISITOR"))

    def __init__(self, app, back):
        super().__init__()
        self.app, self.back = app, back

    def act(self, name, arg=None):
        app, cafe, data = self.app, self.app.cafe, self.app.cafe.data
        if name == "back" or not app.cheats_allowed():
            app.screen = self.back
            return
        if name == "switch":
            data["cheats"][arg] = not data["cheats"].get(arg)
        elif name == "coins":
            data["coins"] = min(data["coins"] + 1000, 9999999)
            app.say("+1000 COINS")
        elif name == "unlock":
            cafe.unlock_everything()
            app.say("EVERY LOOK IS YOURS")
        elif name == "menu":
            data["pantry"], data["recipes"] = list(recipes.INGREDIENTS), list(recipes.NAMES)
            app.say("THE WHOLE MENU")
        elif name == "stamps":
            data["stamps"] = [s[0] for s in recipes.STAMPS]
            app.say("PASSPORT FULL")
        elif name == "awards":
            data["awards"] = list(awards.KEYS)
            app.say("EVERY AWARD. NO SHAME.")
        elif name == "summon":
            app.say("SOMEONE DROPPED BY" if app.pretend_visitor() else "NOBODY LEFT TO SUMMON")
        app.save()

    def press(self, button):
        if button in ("b", "start"):
            self.act("back")
        else:
            View.press(self, button)

    def draw(self, s):
        app, cafe = self.app, self.app.cafe
        self.s = s
        self.buttons = []
        dim_behind(app, s)
        rect(s, 100, 20, 440, 360, CREAM, INK)
        text(s, 116, 34, "CHEATS", WOOD)
        rect(s, 116, 54, 408, 2, GOLD)
        center(s, 320, 62, "FOR PEOPLE WHO DON'T CARE ABOUT", ROSE)
        center(s, 320, 76, "GAMING ETHICALLY.", ROSE)
        for n, (key, label) in enumerate(self.SWITCHES):
            y = 100 + n * 34
            on = cafe.cheat(key)
            text(s, 116, y + 8, label)
            self.button(264, y, 46, "ON" if on else "OFF", TEAL if on else BTN, "switch", key, h=26)
        for n, (name, label) in enumerate(self.ONCE):
            self.button(340, 100 + n * 34, 184, label, WOOD, name, h=26)
        center(s, 320, 308, "UNLOCKS STAY, EVEN IF YOU STOP CHEATING.", WOOD)
        coins(app, s, 116, 340)
        self.button(442, 336, 82, "DONE", TEAL, "back")
        self.outline(WHITE)


class CardScreen(View):
    def __init__(self, app, guest_id, back):
        super().__init__()
        self.app, self.id, self.back = app, guest_id, back
        self.fresh = True           # outline the main button when first drawn
        self.over, self.game = None, ""     # "pick" or "report", over the card
        self.shown_games = []

    def guest(self):
        return self.app.guest(self.id)

    def turn(self, step):
        self.sure = False                   # another person: ask about them afresh
        g = self.guest()
        people = self.app.guests.at_gate() if g and g.get("waiting") else self.app.everyone()
        ids = [p["id"] for p in people]
        if self.id in ids:
            self.id = ids[(ids.index(self.id) + step) % len(ids)]

    def waiting(self):
        return self.app.me.rule("approve") and not self.guest()["approved"]

    sure, armed_at = False, -1e9    # BLOCK was pressed once; pressing it again does it
    ARMED = 3.0                     # seconds, as long as the message asking for it

    def act(self, name, arg=None):
        app, g = self.app, self.guest()
        if name != "block":
            self.sure = False
        elif not self.sure or time.monotonic() - self.armed_at > self.ARMED:
            self.sure, self.armed_at = True, time.monotonic()
            return app.say("PRESS AGAIN TO BLOCK")
        if name == "games":
            self.over, self.focus = "pick", 0
        elif name == "cancel":
            self.over, self.focus = None, 0
        elif name == "record":
            self.over, self.focus = "record", 0
        elif name == "ban":
            def blocked():
                self.game, self.over, self.focus = arg, "report", 1      # "no thanks" first
            self.over = None
            app.block_game(arg, blocked)
        elif name == "report":
            try:
                report.save(app.folder, report.lines(app.me, self.game))
                app.say("REPORT SAVED")
            except OSError:
                app.say("COULD NOT SAVE")
            self.over, self.focus = None, 0
        elif name == "close":
            app.screen = self.back
        elif name == "visit":
            if app.visible(g) and state.unpack(g.get("cafe")):
                app.screen = VisitScreen(app, g, self)
        elif name == "reveal":
            if not app.me.rule("blurred") and not self.waiting():
                g["revealed"] = not g["revealed"]
                app.save_guests()
        elif name == "approve":
            app.approve(self.id)
        elif name == "block":
            app.block(self.id)
            app.screen = app.home if g.get("waiting") else self.back    # watch them leave
        elif name == "welcome":
            if app.welcome(self.id):
                waiting = app.guests.at_gate()
                if waiting:
                    self.id, self.fresh = waiting[0]["id"], True
                else:
                    app.screen = self.back
        elif name == "hire":
            g["staff"] = not g["staff"]
            app.save_guests()
        elif name == "turn":
            self.turn(arg)

    def press(self, button):
        if button == "a":
            View.press(self, button)
        elif self.over:
            if button in ("b", "start"):
                self.act("cancel")
        elif button in ("b", "start"):
            self.act("close")
        elif button == "x":
            self.act("block")
        elif button in ("l", "r"):
            self.turn(1 if button == "r" else -1)

    def draw(self, s):
        app = self.app
        self.back.draw(s)
        self.s, self.buttons = s, []
        g = self.guest()
        if g is None:
            app.screen = self.back
            return
        locked, waiting = app.me.rule("blurred"), self.waiting()
        visible = app.visible(g)
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((20, 12, 20, 175))
        s.blit(shade, (0, 0))
        rect(s, 170, 24, 300, 352, CREAM, INK)
        pygame.draw.rect(s, GOLD, (173, 27, 294, 346), 1)
        rect(s, 187, 43, 70, 70, WOOD_L, INK)
        s.blit(app.picture(g, visible, 64), (190, 46))
        frames.draw(s, (190, 46, 64, 64), avatar.of(g)["frame"])
        if app.me.rule("hide_names"):
            name = f"VISITOR {[x['id'] for x in app.everyone()].index(g['id']) + 1}"
        else:
            name = shown(g["name"], 16) if visible else "HIDDEN"
        text(s, 266, 50, name, k=2)
        if g.get("simulated"):
            text(s, 266, 70, "SIMULATED", ROSE)
        elif g.get("demo"):
            text(s, 266, 70, "DEMO GUEST", ROSE)
        elif g["count"] > 1:
            back = "BACK AGAIN" if g.get("waiting") else "REGULAR"
            text(s, 266, 70, f"{back} X{g['count']}", ROSE)
        else:
            text(s, 266, 70, "FIRST VISIT", ROSE)
        if visible and g["status"] and not app.me.rule("hide_status"):
            status = g["status"]            # quotes only when they fit inside the card
            text(s, 266, 90, art.fit(f"'{status}'" if len(status) <= 22 else status, 24), TEAL)
        if visible:
            machine = ", ".join(x for x in (g.get("device"), g.get("os")) if x)
            text(s, 266, 106, art.fit(machine, 24), WOOD)
        rect(s, 186, 122, 268, 2, GOLD)
        # games a parent has blocked are left out, with nothing to show they were there
        allowed = [[x for x in names if not app.me.game_blocked(x)]
                   for names in ([g["last"]] if g["last"] else [], g["fav"], g["most"])]
        has_games = any(allowed)
        # one entry a game, however it is spelled
        found = [x for names in allowed for x in names]
        self.shown_games = list({game_key(x): x for x in reversed(found)}.values())[::-1]     # first spelling
        bring = g.get("bring") if g.get("waiting") else ""
        if bring:       # what they bring you, beside their name
            art.jar(s, 423, 44, bring)
            center(s, 432, 70, bring, WOOD)
        if waiting:
            center(s, 320, 200, "A PARENT NEEDS TO OKAY", WOOD)
            center(s, 320, 218, "THIS CARD FIRST.", WOOD)
        elif not has_games:
            center(s, 320, 190, "PLAYING SOMETHING.")
            center(s, 320, 214, "IT'S NONE OF YOUR", ROSE)
            center(s, 320, 230, "BUSINESS, MOVE ALONG.", ROSE)
        elif not visible:
            center(s, 320, 205, "BLUR IS LOCKED ON" if locked else "REVEAL TO SEE MORE", WOOD)
        else:
            y = 132
            for title, entries, numbered in zip(("LAST PLAYED", "FAVORITES", "PLAYED MOST LATELY"),
                                                allowed, (False, False, True)):
                if entries:
                    text(s, 188, y, title, ROSE)
                    y += 15
                    for n, game in enumerate(entries):
                        text(s, 188, y, art.fit(f"{n + 1}. {game}" if numbered else game, 33))
                        y += 14
                    y += 6
        dishes = app.would_unlock(g) if bring and not waiting else []
        if dishes and not (visible and has_games):
            rect(s, 200, 250, 240, 42, (250, 210, 130), INK)
            center(s, 320, 256, "COMPLETES A RECIPE!", ROSE)
            center(s, 320, 274, dishes[0])
        at_gate = bool(g.get("waiting"))
        if len(app.guests.at_gate() if at_gate else app.everyone()) > 1:
            self.button(188, 300, 60, "PREV", WOOD, "turn", -1)
            self.button(392, 300, 60, "NEXT", WOOD, "turn", 1)
        theirs = visible and not waiting and not self.over and state.unpack(g.get("cafe"))
        hiring = app.cafe.data["staff"] == "guests" and visible and not at_gate
        if at_gate and not waiting:
            self.button(260, 300, 120, "WELCOME IN", GOLD, "welcome", ink=INK)
        elif hiring:
            left, wide = (254, 68) if theirs else (270, 100)
            self.button(left, 300, wide, "LET GO" if g["staff"] else "HIRE", BTN, "hire")
        shows = visible and not waiting and bool(g.get("record") or pottery.packed(g.get("pots")))
        spots = ((182, 66), (251, 66), (320, 66), (389, 66)) if shows else ((186, 84), None, (278, 84), (370, 84))
        first, extra, third, last = spots
        if waiting:
            self.button(first[0], 340, first[1], "OK IT", GOLD, "approve", ink=INK)
        elif not locked:
            self.button(first[0], 340, first[1], "BLUR" if g["revealed"] else "REVEAL", TEAL, "reveal")
        if shows:
            self.button(extra[0], 340, extra[1], "RECORD" if g.get("record") else "POTS", GOLD, "record", ink=INK)
        self.button(third[0], 340, third[1], "SURE?" if self.sure and time.monotonic() - self.armed_at <= self.ARMED else "BLOCK", ROSE, "block")
        self.button(last[0], 340, last[1], "LATER" if at_gate else "CLOSE", WOOD, "close")
        if visible and has_games and not waiting:
            self.button(362, 128, 92, "BLOCK GAME", ROSE, "games", h=18)
        if theirs:      # never from a blurred stranger, and at the gate only once they are in
            if hiring:          # share the middle of the row
                self.button(328, 300, 58, "CAFE", TEAL, "visit")
            elif not at_gate:
                self.button(258, 300, 124, "THEIR CAFE", TEAL, "visit")
        if self.fresh:
            self.fresh = False
            for n, (_, name, _) in enumerate(self.buttons):
                if name in ("welcome", "approve"):
                    self.focus = n
        if self.over:
            self.buttons = []           # only the box on top can be pressed
            getattr(self, "draw_" + self.over)(s)
        self.outline()

    def box(self, s, x, y, w, h):
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((20, 12, 20, 160))
        s.blit(shade, (0, 0))
        rect(s, x, y, w, h, CREAM, INK)
        pygame.draw.rect(s, GOLD, (x + 3, y + 3, w - 6, h - 6), 1)

    def draw_pick(self, s):
        self.box(s, 160, 30, 320, 340)
        text(s, 178, 46, "BLOCK WHICH GAME?")
        rect(s, 176, 66, 288, 2, GOLD)
        for n, game in enumerate(self.shown_games[:7]):
            self.button(176, 76 + n * 32, 288, art.fit(game, 35), WHITE, "ban", game, h=26, ink=INK)
        if self.app.me.data["pin"]:
            center(s, 320, 308, "THE PARENT PIN IS ASKED NEXT.", WOOD)
        center(s, 320, 324, "IT WILL BE HIDDEN ON EVERY CARD.", WOOD)
        self.button(270, 342, 100, "CANCEL", WOOD, "cancel")

    def draw_record(self, s):
        record, pots = self.guest().get("record") or (), pottery.unpack(self.guest().get("pots"))
        top = 80 if not pots else 40 if record else 110
        high = 70 + len(record) * 26 + (84 if pots else 0) + 40
        self.box(s, 170, top, 300, high)
        text(s, 188, top + 16, "THEIR CAFE RECORD" if record else "THEIR POTS")
        rect(s, 186, top + 36, 268, 2, GOLD)
        for n, (name, value) in enumerate(zip(awards.RECORD, record)):
            rect(s, 186, top + 46 + n * 26, 268, 22, WHITE, INK)
            text(s, 194, top + 52 + n * 26, name, INK)
            text(s, 446 - art.width(str(value)), top + 52 + n * 26, str(value), TEAL)
        if pots:
            from pottery_screen import draw_pot
            foot = top + 46 + len(record) * 26 + 72
            rect(s, 186, foot, 268, 4, WOOD, INK)
            for n, pot in enumerate(pots):
                draw_pot(s, pot, 320 + (n * 2 - len(pots) + 1) * 40, foot, 64)
        self.button(270, top + high - 34, 100, "BACK", WOOD, "cancel")

    def draw_report(self, s):
        self.box(s, 120, 34, 400, 332)
        text(s, 138, 50, f"{art.fit(self.game, 30)} IS BLOCKED.", ROSE)
        text(s, 138, 70, "SAVE A REPORT THAT IT GOT THROUGH?")
        rect(s, 136, 90, 368, 130, WHITE, INK)
        for n, line in enumerate(report.lines(self.app.me, self.game)):
            text(s, 148, 100 + n * 19, art.fit(line, 43))
        for n, line in enumerate(("THIS IS THE WHOLE REPORT. NOTHING ABOUT", "YOU, YOUR CHILD OR THE VISITOR.",
                                  "NOTHING IS SENT. YOU CAN ATTACH THE FILE", "IN ISSUES ON GITHUB.")):
            text(s, 138, 232 + n * 17, line, WOOD)
        self.button(200, 326, 120, "SAVE REPORT", TEAL, "report")
        self.button(336, 326, 100, "NO THANKS", WOOD, "cancel")


class BookScreen(View):
    ROWS = 7
    TABS = (("guests", "GUESTS"), ("recipes", "RECIPES"), ("passport", "PASSPORT"), ("awards", "AWARDS"),
            ("activity", "ACTIVITY"), ("profit", "PROFIT"),
            ("album", "ALBUM"))

    def __init__(self, app, back):
        super().__init__()
        self.app, self.back, self.page = app, back, 0
        self.tab = "guests"
        self.passport = passport.Passport(self)

    def holding(self):
        """A sticker is in your hand."""
        return self.tab == "passport" and bool(self.passport.held)

    def move(self, dx, dy):
        if self.holding():
            self.passport.move(dx, dy)
        else:
            View.move(self, dx, dy)

    def hover(self, pos):
        if self.holding():
            self.passport.hover(pos)
        else:
            View.hover(self, pos)

    def tap(self, pos):
        if self.holding():
            return self.passport.tap(pos)
        hit = self.at(pos)
        middle = self.buttons[hit][0].center if hit is not None else None
        View.tap(self, pos)
        if self.holding():
            self.passport.grab(pos, middle)

    def release(self):
        if self.holding():
            self.passport.release()

    def pages(self):
        return max(1, (len(self.app.everyone()) + self.ROWS - 1) // self.ROWS)

    def act(self, name, arg=None):
        if name == "close":
            self.app.screen = self.back
        elif name == "page":
            self.page = (self.page + arg) % self.pages()
        elif name == "tab":
            self.tab = arg
        elif name == "card":
            self.app.screen = CardScreen(self.app, arg, self)
        elif name == "notify":
            self.app.data["notify"] = not self.app.data["notify"]
            self.app.save()
            if self.app.data["notify"]:         # so you hear and see what you turned on
                self.app.play_chime()
                awards.pop_up("Pop-ups are on")
        elif name in ("leaf", "shelf", "peel", "put_back"):
            self.passport.act(name, arg)
        elif name == "album_page":
            self.album_page = getattr(self, "album_page", 0) + arg
        elif name == "album_star":
            pottery.toggle_star(self.app.cafe.data["pottery"], arg)
            self.app.save()
        elif name == "album_add":
            for shot in self.app.cafe.data["pottery"]["last_sold"]:
                pottery.keep_photo(self.app.cafe.data["pottery"], shot["id"])
            self.app.save()
        elif name == "award_page":
            self.award_page = getattr(self, "award_page", 0) + 1
        elif name == "moments":
            self.moments = (int(getattr(self, "moments", 0)) + 1) % 3      # people, moments, pottery
        elif name in ("share_record", "share_pots"):
            self.app.me.data[name] = not self.app.me.data[name]
            self.app.me.save()
            self.app.publish()
        elif name == "sound":
            awards.switch_sound(self.app.root)
            self.app.play_chime()           # silent if it was just switched off

    def press(self, button):
        if self.holding() and button != "start":
            return self.passport.press(button)
        if button == "y" and self.buttons:          # every button in turn: stickers can sit anywhere
            self.focus = (self.focus + 1) % len(self.buttons)
        elif button == "a":
            View.press(self, button)
        elif button in ("b", "x", "start"):
            self.act("close")
        elif button in ("l", "r"):
            step = 1 if button == "r" else -1
            if self.tab == "guests" and 0 <= self.page + step < self.pages():
                return self.act("page", step)
            order = [key for key, _ in self.TABS]
            self.act("tab", order[(order.index(self.tab) + step) % len(order)])

    def draw(self, s):
        app = self.app
        self.back.draw(s)
        self.s, self.buttons = s, []
        rect(s, 100, 24, 440, 352, CREAM, INK)
        pygame.draw.rect(s, GOLD, (103, 27, 434, 346), 1)
        people = app.everyone()
        x = 112
        for key, label in self.TABS:
            w = art.width(label) + 4
            self.button(x, 34, w, label, TEAL if self.tab == key else WOOD, "tab", key)
            x += w + 3
        if self.tab != "guests":
            self.button(442, 344, 84, "CLOSE", WOOD, "close")
            getattr(self, "draw_" + self.tab)(s)
            if not self.holding():
                self.outline()
            return
        center(s, 360, 347, f"{len(people)} MET", WOOD)
        if not people:
            center(s, 320, 180, "NOBODY YET.", WOOD)
            center(s, 320, 200, "PASS SOMEONE TO SIGN THE FIRST PAGE.", WOOD)
        self.page = min(self.page, self.pages() - 1)
        for n, g in enumerate(people[self.page * self.ROWS:][:self.ROWS]):
            y = 66 + n * 37
            rect(s, 114, y, 412, 34, WHITE, INK)
            visible = app.visible(g)
            rect(s, 118, y + 4, 26, 26, WOOD_L, INK)
            s.blit(app.picture(g, visible, 24), (119, y + 5))
            frames.draw(s, (119, y + 5, 24, 24), avatar.of(g)["frame"])
            number = self.page * self.ROWS + n + 1
            name = f"VISITOR {number}" if app.me.rule("hide_names") else \
                shown(g["name"], 16) if visible else "HIDDEN"
            text(s, 154, y + 5, name)
            when = "SIMULATED" if g.get("simulated") else "DEMO" if g.get("demo") else time.strftime("%d/%m/%y", time.localtime(g["last_seen"]))
            text(s, 154, y + 20, when, WOOD)
            times = "1 VISIT" if g["count"] == 1 else f"{g['count']} VISITS"
            text(s, 516 - art.width(times), y + 12, times, ROSE)
            self.spot((114, y, 412, 34), "card", g["id"])
        if self.pages() > 1:
            self.button(114, 340, 40, "-", WOOD, "page", -1)
            center(s, 200, 347, f"{self.page + 1}/{self.pages()}")
            self.button(246, 340, 40, "+", WOOD, "page", 1)
        self.button(442, 340, 84, "CLOSE", WOOD, "close")
        self.outline()


    def draw_album(self, s):
        """A scrapbook of pots that went to new homes: four snapshots a page, stuck in by their corners."""
        import auction
        import townsfolk
        from pottery_screen import draw_pot, draw_stars
        data = self.app.cafe.data["pottery"]
        shots = list(reversed(data["album"]))
        rect(s, 112, 58, 416, 278, (150, 112, 80), INK)
        pages = max(1, (len(shots) + 3) // 4)
        self.album_page = getattr(self, "album_page", 0) % pages
        if not shots:
            center(s, 320, 170, "NO PICTURES YET.", CREAM)
            center(s, 320, 192, "SELL A POT AT AUCTION AND SAVE IT HERE.", CREAM)
        for n, shot in enumerate(shots[self.album_page * 4:][:4]):
            x, y = 122 + n % 2 * 204, 64 + n // 2 * 136 + (3 if n in (1, 2) else 0)     # not quite straight
            rect(s, x, y, 192, 128, WHITE, INK)
            s.fill((214, 196, 172), (x + 8, y + 6, 176, 78))
            draw_pot(s, shot, x + 96, y + 80, 54)
            for cx, cy, dx, dy in ((x + 5, y + 3, 1, 1), (x + 186, y + 3, -1, 1),
                                   (x + 5, y + 86, 1, -1), (x + 186, y + 86, -1, -1)):
                pygame.draw.polygon(s, INK, [(cx, cy), (cx + 14 * dx, cy), (cx, cy + 14 * dy)])
            person = townsfolk.PEOPLE.get(shot["winner"])
            center(s, x + 96, y + 90, auction.nickname(shot), INK)
            center(s, x + 96, y + 102, f"{shot['price']} COINS" + (f" - {person['name']}" if person else ""), WOOD)
            draw_stars(s, x + 96, y + 16, shot["stars"])
            if shot.get("star"):
                draw_stars(s, x + 164, y + 36, 1)
            self.spot((x, y, 192, 128), "album_star", shot["id"])
            day = shot["day"]
            center(s, x + 96, y + 114, f"{day[8:]}/{day[5:7]}/{day[:4]}" if day else "", ROSE)
        if pages > 1:
            self.button(114, 344, 36, "<", WOOD, "album_page", -1)
            center(s, 178, 351, f"{self.album_page + 1}/{pages}", WOOD)
            self.button(206, 344, 36, ">", WOOD, "album_page", 1)
        waiting = sum(not pottery.in_album(data, p["id"]) for p in data["last_sold"])
        if waiting:
            self.button(256, 344, 176, f"ADD LAST SALE: {waiting}", TEAL, "album_add")

    def draw_recipes(self, s):
        data, own = self.app.data, self.app.jar()
        text(s, 116, 66, "YOUR JAR THIS WEEK:", WOOD)
        art.jar(s, 282, 60, own)
        text(s, 308, 66, own)
        rect(s, 116, 88, 408, 2, GOLD)
        have = set(data["pantry"]) | {own}
        for n, (name, need) in enumerate(recipes.RECIPES):
            y = 96 + n * 34
            done = name in data["recipes"]
            rect(s, 112, y, 416, 30, (250, 210, 130) if done else WHITE, INK)
            text(s, 120, y + 10, name, INK if done else WOOD)
            for i, item in enumerate(need):
                art.jar(s, 270 + i * 24, y + 4, item, done or item in have)
            missing = len(set(need) - have)
            label = "ON MENU" if done else f"NEED {missing or 1}"
            text(s, 520 - art.width(label), y + 10, label, TEAL if done else ROSE)
        text(s, 116, 310, "VISITORS BRING INGREDIENTS.", WOOD)
        text(s, 116, 326, "EACH NEW DISH EARNS MORE COINS.", WOOD)

    def draw_awards(self, s):
        data = self.app.data
        got = [a for a in data["awards"] if a in awards.KEYS]
        text(s, 116, 66, f"{len(got)} OF {len(awards.AWARDS)} UNLOCKED", WOOD)
        rect(s, 116, 80, 408, 2, GOLD)
        ladders = getattr(self, "award_page", 0) % 3
        self.button(424, 60, 100, ("1X TO 100X", "THE SKY", "THE CAFE")[ladders], TEAL, "award_page", h=18)

        def box(x, y, wide, high, label, key):
            done = key in got
            rect(s, x, y, wide, high, (250, 210, 130) if done else (235, 220, 192), INK)
            center(s, x + wide // 2, y + (high - 9) // 2, label, INK if done else (150, 128, 108))
            self.spot((x, y, wide, high), "award", key)

        if ladders == 2:        # the star map
            center(s, 320, 96, f"CONSTELLATIONS FOUND: {len(data['sky'])} OF 88", INK)
            rect(s, 160, 112, 320, 10, (235, 220, 192), INK)
            s.fill(GOLD, (162, 114, 316 * len(data["sky"]) // 88, 6))
            for n, step in enumerate(awards.SKY_STEPS):
                key = f"sky{step}"
                box(112 + n % 2 * 210, 140 + n // 2 * 34, 206, 26, awards.TITLES[key], key)
            center(s, 320, 260, "LOOK THROUGH THE TELESCOPE ON THE PATIO AT NIGHT", WOOD)
        elif ladders:           # one row for each thing you do, four steps along it
            for n, (key, name, _, _) in enumerate(awards.LADDERS):
                y = 84 + n * 17
                text(s, 116, y + 3, name, INK)
                for i, step in enumerate(awards.STEPS):
                    box(236 + i * 73, y, 69, 15, f"{step}X", f"{key}{step}")
        else:
            for n, (key, title, _) in enumerate(awards.AWARDS[:20]):
                box(112 + (n // 10) * 210, 86 + (n % 10) * 23, 206, 21, title, key)
        here = self.focused()           # what the outlined one takes
        how = next((f"{a[2]} PAYS {awards.pays(a[0])}." for a in awards.AWARDS if here and a[0] == here[2]),
                   f"PICK ONE TO SEE HOW. YOUR WALLET: {data['wallet']}")
        center(s, 320, 322, how, ROSE)
        on = data["notify"]
        self.button(116, 344, 166, f"POP-UPS: {'ON' if on else 'OFF'}", TEAL if on else BTN, "notify")
        loud = awards.sound_on(self.app.root)
        self.button(290, 344, 134, f"SOUND: {'ON' if loud else 'OFF'}", TEAL if loud else BTN, "sound")

    def draw_activity(self, s):
        page = int(getattr(self, "moments", 0))
        text(s, 116, 66, ("CAFE SHENANIGANS", "DAYS AT THE CAFE", "AT THE WHEEL")[page], WOOD)
        self.button(424, 60, 100, ("MOMENTS", "POTTERY", "PEOPLE")[page], TEAL, "moments", h=18)
        rect(s, 116, 80, 408, 2, GOLD)
        d = self.app.me.data
        if d["role"] != "child" and not d["child"]:        # a child's record is never on a card
            key = "share_pots" if page == 2 else "share_record"
            on = d[key]
            self.button(352, 320, 172, "ON MY CARD: " + ("YES" if on else "NO"), TEAL if on else BTN, key, h=20)
        if page == 1:
            return moments_table(s, self.app.cafe.data["deeds"], len(self.app.cafe.data["sky"]))
        if page == 2:
            return pottery_table(s, self.app.cafe.data)
        antics_table(s, self.app.cafe.data["antics"], 92)
        text(s, 116, 310, "HOLD TO LIFT. PUNCH FROM THE CAMERA.", WOOD)
        text(s, 116, 340, "SAVED ON THIS DEVICE.", WOOD)

    def draw_profit(self, s):
        data = self.app.cafe.data

        def sheet(y, rows):
            for n, (name, value) in enumerate(rows):
                rect(s, 116, y + n * 22, 408, 20, WHITE, INK)
                text(s, 124, y + 5 + n * 22, name, INK)
                text(s, 516 - art.width(str(value)), y + 5 + n * 22, str(value), TEAL)

        text(s, 116, 66, "CAFE PROFITS", WOOD)
        rect(s, 116, 80, 408, 2, GOLD)
        sheet(86, (("CAFE MONEY, FOR DECORATING", data["coins"]), ("TAKINGS SINCE PAYDAY", data["takings"]),
                   ("YOUR WALLET", data["wallet"])))
        text(s, 116, 155, "EVERY WEEK", WOOD)
        sheet(167, [("BARISTA, WAITRESS, DOORMAN, CHEF", f"{payroll.WAGE} EACH"),
                    ("ALL WAGES", payroll.WAGE * len(payroll.STAFF)), ("YOU", "HALF THE PROFIT")])
        text(s, 116, 258, "LAST PAYDAY", WOOD)
        last = data["books"]
        if last:
            sheet(270, (("MADE", last["takings"]), ("STAFF PAID", last["wages"]), ("YOUR SALARY", last["salary"])))
        else:
            text(s, 124, 276, "NONE YET. SEE YOU NEXT WEEK.", INK)
        text(s, 116, 354, "PLAY MONEY ONLY.", WOOD)

    def draw_passport(self, s):
        self.passport.draw(s)


def pottery_table(s, data):
    deeds, pots = data["deeds"], data["pottery"]["pots"]
    kept = data["pottery"]
    fans = kept["fans"].values()
    for n, (name, value) in enumerate((("POTS MADE", deeds.get("pots_made", 0)), ("POTS YOU HAVE", len(pots)),
                                       ("FAVOURITES", sum(bool(p.get("star")) for p in pots)),
                                       ("ON DISPLAY INDOORS", sum("wall" in p or "floor" in p for p in pots)),
                                       ("IN YOUR ALBUM", len(kept["album"])),
                                       ("FIVE STAR OWNERS", sum(f.get("stars") == 5 for f in fans)),
                                       ("WAITING FOR AUCTION", sum(p["where"] == "crate" for p in pots)),
                                       ("POTS SOLD", deeds.get("pots_sold", 0)), ("COINS FROM POTS", deeds.get("pot_coins", 0)),
                                       ("POTS SMASHED", deeds.get("pots_smashed", 0)))):
        rect(s, 116, 90 + n * 23, 408, 19, WHITE, INK)
        text(s, 124, 95 + n * 23, name, INK)
        text(s, 516 - art.width(str(value)), 95 + n * 23, str(value), TEAL)


def moments_table(s, deeds, mapped):
    """The patio, the chess board, the mischief and the quiet things."""
    n = deeds.get
    groups = (((116, 88), "ON THE PATIO", (("VISITS", n("porch_visits", 0)), ("MINUTES OUT", n("porch_seconds", 0) // 60),
                                           ("VIEWS ENJOYED", n("views", 0)),
                                           ("STARGAZING", n("stargazes", 0)), ("CONSTELLATIONS", mapped))),
              ((324, 88), "CHESS", (("GAMES", n("chess_games", 0)), ("YOU WON", n("chess_won", 0)),
                                    ("SHE WON", n("chess_lost", 0)), ("DRAWS", n("chess_drawn", 0)))),
              ((116, 204), "BROKEN GLASS", (("WINDOWS, BY FIST", n("windows_punched", 0)),
                                            ("WINDOWS, BY CUP", n("windows_cup", 0)),
                                            ("CASE, BY FIST", n("case_punched", 0)), ("CASE, BY CUP", n("case_cup", 0)),
                                            ("CUPS THROWN", n("cups_thrown", 0)))),
              ((324, 204), "AND ALSO", (("HEAD PATS", n("pats", 0)), ("HEAD BOUNCES", n("bounces", 0)),
                                        ("BAKED OR COOKED", n("cooked", 0)),
                                        ("CAT PETTED", n("cat_pets", 0)), ("CATNIP GIVEN", n("catnip", 0)))))
    for (x, y), title, rows in groups:
        text(s, x, y, title, TEAL)
        for i, (name, value) in enumerate(rows):
            top = y + 14 + i * 20
            rect(s, x, top, 200, 18, WHITE, INK)
            text(s, x + 6, top + 4, name, INK)
            shown = str(min(value, 99999))
            text(s, x + 194 - art.width(shown), top + 4, shown, TEAL)
    top = 182                                   # the spare line under the chess
    rect(s, 324, top, 200, 18, WHITE, INK)
    text(s, 330, top + 4, "THE CAT LIKES YOU", INK)
    liked = porch_cat.hearts(deeds)
    for i in range(5):
        x, y = 466 + i * 11, top + 5
        colour = ROSE if i < liked else (205, 190, 170)
        rect(s, x, y + 1, 4, 3, colour); rect(s, x + 5, y + 1, 4, 3, colour)
        pygame.draw.polygon(s, colour, ((x, y + 3), (x + 8, y + 3), (x + 4, y + 8)))
    text(s, 116, 340, "SAVED ON THIS DEVICE.", WOOD)


ANTIC_NAMES = (("doorman", "THE DOORMAN"), ("waitress", "THE CAT GIRL"), ("barista", "THE BARISTA"),
               ("staff", "OTHER STAFF"), ("guest", "GUESTS"))


def antics_table(s, counts, y):
    """Who has been picked up, dropped and punched, with which hand, and what you ordered."""
    picked, dropped, punched, left, right, ordered, thanked = (counts.get(deed, {}) for deed in state.DEEDS)

    def row(at, name, one, two, three, ink):
        text(s, 128, at, name, ink)
        for x, value in ((300, one), (398, two), (484, three)):
            center(s, x, at, str(value) if isinstance(value, str) or value < 100000 else "LOTS", ink)

    row(y, "", "PICKED UP", "DROPPED", "PUNCHED", TEAL)
    for n, (who, name) in enumerate(ANTIC_NAMES):
        rect(s, 116, y + 16 + n * 24, 408, 21, WHITE, INK)
        row(y + 22 + n * 24, name, picked.get(who, 0), dropped.get(who, 0), punched.get(who, 0), INK)
    rect(s, 116, y + 138, 408, 23, (250, 210, 130), INK)
    row(y + 145, "ALL TOGETHER", sum(picked.values()), sum(dropped.values()), sum(punched.values()), INK)
    for x, label, deed, down in ((128, "LEFT HAND", left, 172), (340, "RIGHT HAND", right, 172),
                                 (128, "ORDERS", ordered, 188), (340, "THANKED HER", thanked, 188)):
        text(s, x, y + down, f"{label} {min(sum(deed.values()), 99999)}", TEAL)


class BackupScreen(View):
    """Export to one file, or bring a file back. Children's profiles are never in it."""

    def __init__(self, app, back):
        super().__init__()
        self.app, self.back = app, back
        self.step, self.note, self.files, self.incoming = "menu", "", [], None

    def go(self, step):
        self.step, self.focus, self.sure = step, 0, False

    def export(self, everyone):
        app = self.app
        app.save()
        app.save_guests()
        pids, locked = backup.exportable(app.root, app.profile, everyone)
        try:
            path = backup.export(app.root, pids, backup.folder_for_files())
        except (OSError, ValueError):
            self.note = "COULD NOT SAVE THE FILE"
            return
        self.saved, self.locked = path, locked
        self.go("saved")

    def act(self, name, arg=None):
        app = self.app
        self.note = ""
        if name == "close":
            app.screen = self.back
        elif name == "back":
            self.go("menu")
        elif name == "export":
            self.export(arg)
        elif name == "import":
            try:
                self.files = backup.found()[:5]
            except OSError:
                self.files = []
            self.go("files")
        elif name == "file":
            try:
                self.incoming = backup.read(arg)
                self.go("confirm")
            except ValueError:
                self.note = "THAT IS NOT A DECKPASS BACKUP"
        elif name == "restore":
            replaces = any(what == "replace" for _, _, what in backup.plan(app.root, app.profile, self.incoming))
            if replaces and not self.sure:
                self.sure = True
            else:
                app.import_backup(self.incoming)

    def press(self, button):
        if button == "a":
            View.press(self, button)
        elif button in ("b", "start"):
            self.act("close" if self.step == "menu" else "back")

    def draw(self, s):
        self.back.draw(s)
        self.s, self.buttons = s, []
        dim_behind(self.app, s)
        rect(s, 100, 24, 440, 352, CREAM, INK)
        text(s, 116, 40, "BACKUP", WOOD)
        rect(s, 116, 54, 408, 2, GOLD)
        getattr(self, "draw_" + self.step)(s)
        if self.note:
            center(s, 320, 318, self.note, ROSE)
        self.outline()

    def draw_menu(self, s):
        self.button(150, 72, 340, "EXPORT THIS PROFILE", TEAL, "export", False, h=30)
        self.button(150, 110, 340, "EXPORT ALL ADULT PROFILES", WOOD, "export", True, h=30)
        self.button(150, 148, 340, "IMPORT A BACKUP", BTN, "import", h=30)
        for n, line in enumerate(("CAFE, GUEST BOOK AND SETTINGS GO IN THE FILE.",
                                  "CHILD PROFILES ARE NEVER INCLUDED.", "",
                                  "THE FILE IS YOU: ANYONE WITH IT CAN PASS",
                                  "AS YOU. KEEP IT PRIVATE.")):
            center(s, 320, 200 + n * 16, line, ROSE if n > 2 else WOOD)
        self.button(278, 340, 84, "CLOSE", WOOD, "close")

    def draw_saved(self, s):
        center(s, 320, 110, "SAVED.", TEAL)
        center(s, 320, 140, "THE FILE IS IN " + ("DOWNLOADS:" if self.saved.parent.name == "Downloads"
                                                 else "YOUR HOME FOLDER:"), INK)
        center(s, 320, 160, shown(self.saved.name, 50), WOOD)
        if self.locked:
            center(s, 320, 200, f"{self.locked} PROFILE WITH ITS OWN PIN WAS LEFT OUT." if self.locked == 1
                   else f"{self.locked} PROFILES WITH THEIR OWN PIN LEFT OUT.", ROSE)
            center(s, 320, 216, "EXPORT EACH FROM INSIDE IT.", ROSE)
        center(s, 320, 250, "KEEP IT PRIVATE.", ROSE)
        self.button(278, 340, 84, "BACK", WOOD, "back")

    def draw_files(self, s):
        if not self.files:
            center(s, 320, 130, "NO BACKUP FOUND.", INK)
            center(s, 320, 160, "PUT THE .DECKPASS FILE IN DOWNLOADS.", WOOD)
        for n, path in enumerate(self.files):
            self.button(130, 70 + n * 38, 380, shown(path.name, 45), BTN, "file", path, h=30)
        self.button(278, 340, 84, "BACK", WOOD, "back")

    def draw_confirm(self, s):
        steps = backup.plan(self.app.root, self.app.profile, self.incoming)
        words = {"add": "WILL BE ADDED", "replace": "REPLACES WHAT IS HERE",
                 "locked": "LEFT: OPEN IT FIRST", "full": "LEFT: NO ROOM"}
        for n, (source, _, what) in enumerate(steps[:6]):
            y = 70 + n * 32
            rect(s, 130, y, 380, 28, (250, 240, 214), INK)
            text(s, 138, y + 10, shown(self.incoming[source]["name"] or "SOMEONE", 16), INK)
            text(s, 502 - art.width(words[what]), y + 10, words[what], ROSE if what != "add" else TEAL)
        if any(what in ("add", "replace") for _, _, what in steps):
            self.button(330, 340, 190, "PRESS AGAIN TO DO IT" if self.sure else "IMPORT", ROSE, "restore")
        center(s, 320, 278, "THE GAME RESTARTS AFTERWARDS.", WOOD)
        self.button(120, 340, 84, "BACK", WOOD, "back")


class SettingsMenu(View):
    """Behind SETTINGS on the main screen: you, somebody else, or how the game behaves."""

    def __init__(self, app, back):
        super().__init__()
        self.app, self.back = app, back

    def act(self, name, arg=None):
        self.app.screen = self.back
        if name == "profile":
            self.app.open_setup()
        elif name == "switch":
            self.app.switch()
        elif name == "options":
            self.app.screen = OptionsScreen(self.app, self)

    def press(self, button):
        if button == "a":
            View.press(self, button)
        elif button in ("b", "start"):
            self.act("close")

    def draw(self, s):
        self.back.draw(s)
        self.s, self.buttons = s, []
        rect(s, 200, 90, 240, 220, CREAM, INK)
        pygame.draw.rect(s, GOLD, (203, 93, 234, 214), 1)
        center(s, 320, 106, "SETTINGS", WOOD)
        for n, (label, name) in enumerate((("PROFILE", "profile"), ("SWITCH PROFILE", "switch"), ("SETTINGS", "options"))):
            self.button(230, 130 + n * 40, 180, label, BTN, name, h=30)
        self.button(278, 266, 84, "CLOSE", ROSE, "close")
        self.outline()


class OptionsScreen(View):
    """The game's own switches."""
    SOUNDS = (("nature", "NATURE SOUNDS", "BIRDS, CRICKETS, WEATHER AND ICE"),
              ("falls", "WATERFALL", "THE FALLS YOU HEAR ON THE PATIO"),
              ("game", "GAME SOUNDS", "EVERY EFFECT, THESE TWO INCLUDED"))

    def __init__(self, app, back):
        super().__init__()
        self.app, self.back = app, back
        self.tab = "sound"

    def on(self, name):
        return awards.sound_on(self.app.root) if name == "game" else self.app.data[name]

    def act(self, name, arg=None):
        if name == "close":
            self.app.screen = self.back
        elif name == "tab":
            self.tab = arg
        elif name == "rough":
            if not self.app.rough_permitted():
                return self.app.say("A PARENT HAS TO ALLOW IT")
            self.app.me.data["rough"] = not self.app.me.data["rough"]
            self.app.me.save()
        elif name == "fast":
            data = self.app.cafe.data
            data["fast_time"] = not data["fast_time"]
            self.app.save()
            self.app.effects()
            self.app.shift = shifts.Shifts()        # by the new clock, with no handover for the jump
        elif name == "debug":
            debuglog.switch(not debuglog.on())
        elif name == "record":
            debuglog.choose(arg, not debuglog.records(arg))
        elif name == "steam" and steam.offered() and not backup.is_child(self.app.me):
            self.back.back.add_to_steam()                # it keeps count, so as not to add two copies
        elif name == "demo" and self.app.demo:
            self.app.action("demo")
        elif name == "sound" and arg == "game":
            awards.switch_sound(self.app.root)
        elif name == "sound":
            self.app.data[arg] = not self.app.data[arg]
            self.app.save()
        elif name == "music":
            self.app.action("music")                    # the player opens over this, and closes back to it
        elif name == "backup" and not backup.is_child(self.app.me):
            self.app.open_backup(self)
        elif name == "parents" and self.parent_tab():
            self.app.action("parents")
            self.app.screen = self                      # its own screens open over this, and close back to it
        elif name == "padtype":
            self.app.action("padtype")

    def parent_tab(self):
        """An adult with no child to look after may put it away (in setup)."""
        d = self.app.me.data
        return not (d["hide_parent"] and d["role"] == "adult" and not d["child"])

    def press(self, button):
        if button == "a":
            View.press(self, button)
        elif button in ("b", "start"):
            self.act("close")

    def draw(self, s):
        self.back.back.draw(s)          # over the cafe, not over the little menu
        self.s, self.buttons = s, []
        rect(s, 82, 70, 476, 260, CREAM, INK)
        pygame.draw.rect(s, GOLD, (85, 73, 470, 254), 1)
        tabs = [("SOUND", "tab", "sound", 52), ("MUSIC", "music", None, 52)]
        if not backup.is_child(self.app.me):            # never from a child's cafe
            tabs.append(("BACKUP", "backup", None, 60))
        if self.parent_tab():
            tabs.append(("PARENT", "parents", None, 60))
        tabs += [("CONTROLLER", "padtype", None, 80), ("TIME", "tab", "time", 44), ("DEBUG", "tab", "debug", 52)]
        if self.app.demo:                              # only in a demo run
            tabs.append(("DEMO", "tab", "demo", 44))
        x = 320 - (sum(t[3] for t in tabs) + 4 * (len(tabs) - 1)) // 2
        for label, name, arg, wide in tabs:
            self.button(x, 80, wide, label, TEAL if arg == self.tab else BTN, name, arg, h=20)
            x += wide + 4
        if steam.offered() and not backup.is_child(self.app.me):      # bottom left, on every tab
            self.button(108, 298, 112, "ADD TO STEAM", BTN, "steam", h=24)
        calm = not (self.app.me.data["rough"] and self.app.rough_permitted())
        self.button(420, 298, 112, "ROUGH PLAY OFF" if calm else "ROUGH PLAY ON", BTN if calm else TEAL, "rough", h=24)
        if self.tab == "time":
            return self.draw_time(s)
        if self.tab == "debug":
            return self.draw_debug(s)
        if self.tab == "demo":
            return self.draw_demo(s)
        for n, (key, label, what) in enumerate(self.SOUNDS):
            y = 108 + n * 56
            text(s, 150, y + 6, label, INK)
            text(s, 150, y + 26, what, WOOD)
            on = self.on(key)
            self.button(430, y, 60, "ON" if on else "OFF", TEAL if on else BTN, "sound", key, h=26)
        self.button(278, 288, 84, "BACK", WOOD, "close")
        self.outline()


    def draw_time(self, s):
        fast = self.app.cafe.data["fast_time"]
        text(s, 136, 116, "DAY CYCLE", INK)
        self.button(400, 110, 90, "FAST" if fast else "REAL", TEAL if fast else BTN, "fast", h=26)
        for n, line in enumerate(("REAL: DAY AND NIGHT FOLLOW YOUR COMPUTER.",
                                  "FAST: AN HOUR PASSES EVERY MINUTE, FROM",
                                  "1 PM, SO THE DOORMEN CHANGE AFTER ONE",
                                  "MINUTE. THE CLOCK ON SCREEN, CALENDAR AND",
                                  "JOURNAL ALWAYS SHOW YOUR REAL TIME.")):
            text(s, 136, 150 + n * 18, line, WOOD)
        self.button(278, 288, 84, "BACK", WOOD, "close")
        self.outline()

    def draw_debug(self, s):
        on = debuglog.on()
        text(s, 136, 116, "DEBUG MODE", INK)
        self.button(430, 110, 60, "ON" if on else "OFF", TEAL if on else BTN, "debug", h=26)
        for n, line in enumerate(("FOR TESTERS: A LOG OF PASSING THAT STOPS",
                                  "BY ITSELF AFTER 10 MINUTES. NO NAMES OR",
                                  "GAMES ARE IN IT, AND NOTHING IS SENT.")):
            text(s, 136, 140 + n * 16, line, WOOD)
        for n, (what, label) in enumerate((("hardware", "RECORD DEVICE TYPE"), ("os", "RECORD SYSTEM AND VERSIONS"))):
            kept = debuglog.records(what)
            text(s, 136, 198 + n * 24, label, INK)
            self.button(430, 192 + n * 24, 60, "YES" if kept else "NO", TEAL if kept else BTN, "record", what, h=20)
        text(s, 136, 246, "SAYING NO STARTS THE LOG OVER.", WOOD)
        text(s, 136, 266, debuglog.path().name, TEAL)
        self.button(278, 288, 84, "BACK", WOOD, "close")
        self.outline()


    def draw_demo(self, s):
        text(s, 136, 116, "DEMO", INK)
        text(s, 136, 150, "ADDS A PRETEND VISITOR, TO SEE THE CAFE", WOOD)
        text(s, 136, 168, "WITH PEOPLE IN IT. NOBODY IS REAL.", WOOD)
        self.button(240, 204, 160, "ADD A VISITOR", TEAL, "demo", h=30)
        self.button(278, 288, 84, "BACK", WOOD, "close")
        self.outline()


class LightsScreen(View):
    """A slider for the lamps, kept low on the screen so the room can be seen changing."""
    LEFT, STEP, WIDE, TOP = 210, 45, 39, 336        # the bar: one block for each step of light

    def __init__(self, app, back):
        super().__init__()
        self.app, self.back, self.dragging = app, back, False

    def set(self, bright):
        """bright: 0 for candles alone, up to full light."""
        most = len(dimmer.NAMES) - 1
        dim = most - min(most, max(0, bright))
        if dim != dimmer.level(self.app.cafe.data):
            self.app.cafe.data["dim"] = dim
            self.app.save()

    def bright(self):
        return len(dimmer.NAMES) - 1 - dimmer.level(self.app.cafe.data)

    def act(self, name, arg=None):
        if name == "close":
            self.app.screen = self.back
        elif name == "step":
            self.set(self.bright() + arg)

    def tap(self, pos):
        if pygame.Rect(self.LEFT - 4, self.TOP - 4, self.STEP * len(dimmer.NAMES), 26).collidepoint(pos):
            self.dragging = True
            return self.hover(pos)
        super().tap(pos)

    def hover(self, pos):
        if self.dragging:
            self.set(int((pos[0] - self.LEFT) // self.STEP))
        else:
            super().hover(pos)

    def release(self):
        self.dragging = False

    def move(self, dx, dy):
        if dx:                          # left and right slide it, wherever the outline is
            self.set(self.bright() + dx)
        else:
            super().move(dx, dy)

    def press(self, button):
        if button == "a":
            View.press(self, button)
        elif button in ("b", "start"):
            self.act("close")
        elif button in ("l", "r"):
            self.act("step", 1 if button == "r" else -1)

    def draw(self, s):
        self.back.draw(s)
        self.s, self.buttons = s, []
        rect(s, 150, 308, 340, 86, CREAM, INK)
        pygame.draw.rect(s, GOLD, (153, 311, 334, 80), 1)
        center(s, 320, 318, f"LIGHTS: {dimmer.NAMES[dimmer.level(self.app.cafe.data)]}", WOOD)
        self.button(166, self.TOP - 2, 34, "-", WOOD, "step", -1, h=22)
        for i in range(len(dimmer.NAMES)):
            rect(s, self.LEFT + i * self.STEP, self.TOP, self.WIDE, 18, GOLD if i <= self.bright() else WHITE, INK)
        self.button(440, self.TOP - 2, 34, "+", WOOD, "step", 1, h=22)
        self.button(278, 364, 84, "DONE", ROSE, "close", h=22)
        self.outline()


class DisplayScreen(View):
    """Full screen, a window, or a window without a frame."""
    MODES = (("fullscreen", "FULLSCREEN", "THE GAME FILLS THE SCREEN"),
             ("windowed", "WINDOWED", "A WINDOW YOU CAN MOVE AND RESIZE"),
             ("borderless", "BORDERLESS", "SCREEN-SIZED WINDOW, NO FRAME"))

    def __init__(self, app, back):
        super().__init__()
        self.app, self.back = app, back

    def act(self, name, arg=None):
        if name == "close":
            self.app.screen = self.back
        elif name == "mode":
            self.app.set_display(arg)
        elif name == "minimize":
            self.app.screen = self.back
            self.app.to_tray()

    def press(self, button):
        if button == "a":
            View.press(self, button)
        elif button in ("b", "start"):
            self.act("close")

    def draw(self, s):
        self.back.draw(s)
        self.s, self.buttons = s, []
        dim_behind(self.app, s)
        rect(s, 140, 40, 360, 334, CREAM, INK)
        text(s, 156, 56, "DISPLAY", WOOD)
        rect(s, 156, 70, 328, 2, GOLD)
        for n, (mode, label, about) in enumerate(self.MODES):
            y = 82 + n * 52
            on = self.app.display_mode == mode
            self.button(156, y, 328, label, TEAL if on else BTN, "mode", mode)
            center(s, 320, y + 28, about, WOOD)
        center(s, 320, 246, "IN STEAM'S GAME MODE,", ROSE)
        center(s, 320, 260, "STEAM DECIDES THE SCREEN.", ROSE)
        if self.app.can_minimize():
            self.button(156, 278, 328, "MINIMIZE TO TRAY", WOOD, "minimize")
            center(s, 320, 307, "STILL RUNNING. OPEN IT FROM THE TRAY ICON.", WOOD)
        self.button(278, 334, 84, "CLOSE", WOOD, "close")
        self.outline()


class ControllerScreen(View):
    """What you hold, how its buttons act, and which button does what."""

    def __init__(self, app, back):
        super().__init__()
        self.app, self.back = app, back
        self.waiting, self.since = None, 0.0      # the action listening for its new button

    def act(self, name, arg=None):
        app, data = self.app, self.app.data
        if name != "map":
            self.waiting = None
        if name == "close":
            app.screen = self.back
        elif name == "kind":
            kinds = list(pads.TITLES)
            data["pad"] = kinds[(kinds.index(data["pad"]) + 1) % len(kinds)]
            app.save()
        elif name == "layout":
            data["layout"] = arg
            app.save()
        elif name == "map":
            self.waiting, self.since = arg, time.monotonic()
        elif name == "buttonmap":
            app.screen = buttonmap.ButtonMapScreen(app, self)
        elif name == "reset":
            data["pad"], data["layout"], data["binds"] = "auto", "auto", {}
            app.save()

    def captured(self, button):
        self.app.data["binds"] = pads.rebind(self.app.data["binds"], self.waiting, button, self.app.behaves_nintendo())
        self.waiting = None
        self.app.save()

    def press(self, button):
        if self.waiting:                    # only the keyboard gets here: it calls it off
            self.waiting = None
        elif button == "a":
            View.press(self, button)
        elif button in ("b", "start"):
            self.act("close")

    def draw(self, s):
        self.back.draw(s)
        self.s, self.buttons = s, []
        app, data = self.app, self.app.data
        if self.waiting and time.monotonic() - self.since > 8:
            self.waiting = None
        dim_behind(app, s)
        rect(s, 76, 8, 488, 384, CREAM, INK)
        text(s, 92, 20, "CONTROLLER", WOOD)
        rect(s, 92, 34, 456, 2, GOLD)
        pad = next((p.name for p in app.pads.values()), "NONE PLUGGED IN")
        text(s, 92, 44, "DETECTED: " + "".join(c if c in art.FONT else " " for c in pad.upper())[:38], INK)
        text(s, 92, 66, "I AM HOLDING", INK)
        shown = pads.TITLES[data["pad"]]
        if data["pad"] == "auto":
            shown = f"AUTO ({pads.TITLES[app.pad_kind()]})"
        self.button(240, 60, 308, shown, BTN, "kind", h=22)
        text(s, 92, 94, "BUTTONS ACT", INK)
        for n, (key, label) in enumerate(pads.LAYOUTS.items()):
            self.button(240 + n * 104, 88, 100, label, TEAL if data["layout"] == key else BTN, "layout", key, h=22)
        center(s, 320, 118, "CONFIRM IS ON THE " + ("RIGHT" if app.behaves_nintendo() else "BOTTOM"), TEAL)
        rect(s, 92, 132, 456, 2, GOLD)
        for n, (action, label) in enumerate(zip(pads.BUTTONS, pads.ACTIONS)):
            y = 142 + n * 27
            text(s, 92, y + 7, label, INK)
            picked = self.waiting == action
            name = "PRESS A BUTTON" if picked else app.button_name(action)
            self.button(344, y, 204, name, GOLD if picked else BTN, "map", action, h=23, ink=INK if picked else CREAM)
        center(s, 320, 336, "PICK A LINE, THEN PRESS THE BUTTON YOU WANT.", WOOD)
        self.button(92, 354, 150, "RESET", WOOD, "reset")
        self.button(254, 354, 196, "BUTTON MAP", TEAL, "buttonmap")
        self.button(464, 354, 84, "CLOSE", WOOD, "close")
        self.outline(WHITE)


class PluginsScreen(View):
    """A first, simple slot for mods or plugins: see what is in the folder and switch each on."""
    ROWS = 5

    def __init__(self, app, back, kind="plugins"):
        super().__init__()
        self.app, self.back, self.page = app, back, 0
        self.kind = kind
        self.slot = app.mods if kind == "mods" else app.plugins

    def act(self, name, arg=None):
        if name == "close":
            self.app.screen = self.back
        elif name == "switch":
            self.slot.switch(arg)
        elif name == "page":
            self.page += arg or 1

    def press(self, button):
        if button == "a":
            View.press(self, button)
        elif button in ("l", "r"):
            self.act("page", 1 if button == "r" else -1)
        elif button in ("b", "start"):
            self.act("close")

    def draw(self, s):
        plugins = self.slot
        self.back.draw(s)
        self.s, self.buttons = s, []
        dim_behind(self.app, s)
        rect(s, 100, 24, 440, 352, CREAM, INK)
        text(s, 116, 40, self.kind.upper(), WOOD)
        rect(s, 116, 54, 408, 2, GOLD)
        names = list(plugins.found())
        pages = max(1, (len(names) + self.ROWS - 1) // self.ROWS)
        self.page %= pages
        if not names:
            center(s, 320, 130, "NONE YET.", INK)
            center(s, 320, 154, "THIS IS AN OPEN SLOT FOR YOUR OWN.", INK)
            center(s, 320, 178, "THE GUIDE IS IN THE GITHUB PLUGINS FOLDER.", WOOD)
            center(s, 320, 210, "A MOD CHANGES HOW THE GAME PLAYS." if self.kind == "mods"
                   else "A PLUGIN ADDS SOMETHING TO IT.", WOOD)
        for n, name in enumerate(names[self.page * self.ROWS:][:self.ROWS]):
            y = 66 + n * 40
            rect(s, 116, y, 408, 34, (250, 240, 214), INK)
            module = plugins.loaded.get(name, (None,))[0]
            title = shown(str(getattr(module, "NAME", name)), 30)
            about = "STOPPED BY AN ERROR" if name in plugins.broken else str(getattr(module, "ABOUT", ""))
            text(s, 124, y + 6, title, INK)
            text(s, 124, y + 20, shown(about, 38), ROSE if name in plugins.broken else WOOD)
            on = name in plugins.on
            self.button(458, y + 7, 58, "ON" if on else "OFF", TEAL if on else BTN, "switch", name)
        center(s, 320, 276, f"{self.kind.upper()} CAN DO ANYTHING ON THIS DEVICE.", ROSE)
        center(s, 320, 290, "ONLY ADD ONES YOU TRUST.", ROSE)
        center(s, 320, 310, "ADD THEM TO DECKPASS/" + ("DEMO/" if self.app.root.name == "demo" else "")
               + self.kind.upper(), WOOD)
        if pages > 1:
            self.button(116, 344, 84, "MORE", BTN, "page")
        self.button(440, 344, 84, "CLOSE", WOOD, "close")
        self.outline()


class VisitScreen(View):
    """A look round the cafe on someone's card: their furniture and colours."""

    def __init__(self, app, guest, back):
        super().__init__()
        self.app, self.guest, self.back = app, guest, back

    def act(self, name, arg=None):
        if name == "roam":
            from roam import RoamScreen     # here, as it draws with this file's speech bubbles
            self.app.screen = RoamScreen(self.app, self, self.guest)
        elif name == "porch":
            from porch import PorchScreen
            from roam import RoamScreen
            self.app.screen = PorchScreen(self.app, RoamScreen(self.app, self, self.guest))
        else:
            self.app.screen = self.back

    def press(self, button):
        if button == "a" and self.buttons:
            View.press(self, button)
        elif button == "y" and art.HD:
            self.act("roam")
        elif button in ("b", "start"):
            self.act("back")

    def draw(self, s):
        app = self.app
        self.s, self.buttons = s, []
        draw_room(app, s, show=(state.unpack(self.guest.get("cafe")), self.guest))
        name = "A VISITOR" if app.me.rule("hide_names") else shown(self.guest["name"], 16)
        label = f"{name}'S CAFE"
        rect(s, 320 - art.width(label) // 2 - 8, 4, art.width(label) + 16, 20, INK, GOLD)
        center(s, 320, 9, label, GOLD)
        self.button(278, 370, 84, "BACK", WOOD, "back")
        if art.HD:
            self.button(372, 370, 104, "WALK IN", TEAL, "roam")
            self.button(486, 370, 104, "PATIO", TEAL, "porch")
        self.outline()


class LayoutScreen(View):
    def __init__(self, app, back):
        super().__init__()
        self.app, self.back = app, back

    def act(self, name, arg=None):
        cafe = self.app.cafe
        if name == "close":
            self.app.screen = self.back
            self.app.publish()
            return
        if name == "share":
            d = self.app.me.data
            d["share_cafe"] = not d["share_cafe"]
            self.app.me.save()
            self.app.publish()
            return
        if name == "keep":
            cafe.save_layout(arg)
            self.app.say(f"LAYOUT {arg + 1} SAVED")
        elif name == "load" and cafe.load_layout(arg):
            self.app.say(f"LAYOUT {arg + 1} LOADED. UNDO PUTS IT BACK")
            self.app.screen = self.back
        self.app.save()

    def press(self, button):
        if button == "a":
            View.press(self, button)
        elif button in ("b", "start"):
            self.act("close")

    def draw(self, s):
        self.back.draw(s)
        self.s, self.buttons = s, []
        rect(s, 150, 80, 340, 280, CREAM, INK)
        pygame.draw.rect(s, GOLD, (153, 83, 334, 274), 1)
        text(s, 170, 96, "SAVED LAYOUTS")
        for n in range(SLOTS):
            y = 122 + n * 42
            layout = self.app.cafe.data["layouts"][n]
            text(s, 170, y + 4, f"SLOT {n + 1}")
            text(s, 170, y + 18, "EMPTY" if layout is None else f"{len(layout)} PIECES", WOOD)
            self.button(290, y, 84, "SAVE", TEAL, "keep", n, h=28)
            if layout is not None:
                self.button(386, y, 84, "LOAD", WOOD, "load", n, h=28)
        d = self.app.me.data
        if d["role"] != "child" and not d["child"]:
            on = d["share_cafe"]
            self.button(170, 252, 300, "CAFE ON MY CARD: " + ("YES" if on else "NO"),
                        TEAL if on else BTN, "share", h=26)
            center(s, 320, 286, "FURNITURE AND COLOURS. NO NAMES.", WOOD)
        self.button(278, 314, 84, "CLOSE", ROSE, "close")
        self.outline()
