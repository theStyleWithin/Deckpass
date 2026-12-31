#!/usr/bin/env python3
"""Paint the HD cafe's room layers into assets/hd. Only needed when the art changes.

Needs numpy, scipy and pygame. The game needs neither numpy nor scipy: it loads the PNGs.
The camera here must match the one in app/hd.py.
"""
import os
import sys
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import numpy as np  # noqa: E402
import pygame  # noqa: E402
from scipy.ndimage import gaussian_filter  # noqa: E402

import art  # noqa: E402
import bakecase  # noqa: E402
import hd  # noqa: E402

OUT = ROOT / "assets" / "hd"
SS = 2
W, H = 1280 * SS, 800 * SS
SW, SH = W, H
rng = np.random.default_rng(7)

# ---- camera ---------------------------------------------------------------
eye = np.array([0.0, 14.6, -14.2])
look = np.array([0.0, 0.6, 5.2])
fwd = look - eye; fwd /= np.linalg.norm(fwd)
right = np.cross([0, 1, 0], fwd); right /= np.linalg.norm(right)
up = np.cross(fwd, right)
F = (W / 2) / np.tan(np.radians(46) / 2)
xs, ys = np.meshgrid(np.arange(W) + .5, np.arange(H) + .5)
ray = fwd[None, None] * F + right[None, None] * (xs - W / 2)[..., None] - up[None, None] * (ys - H / 2)[..., None]
ray /= F


def project(p):
    d = np.asarray(p, float) - eye
    z = d @ fwd
    return (SW / 2 + F * (d @ right) / z, SH / 2 - F * (d @ up) / z)



def quad(origin, u, v, tex, emit=0.0, normal=None):
    """A textured parallelogram: texel (0,0) at origin, u across, v down."""
    o, u, v = (np.array(a, float) for a in (origin, u, v))
    n = np.cross(v, u); n /= np.linalg.norm(n)
    if n @ (eye - o) < 0:
        n = -n
    pts = [project(o + a * u + b * v) for a in (0, 1) for b in (0, 1)]
    x0 = max(0, int(min(p[0] for p in pts)) - 1); x1 = min(W, int(max(p[0] for p in pts)) + 2)
    y0 = max(0, int(min(p[1] for p in pts)) - 1); y1 = min(H, int(max(p[1] for p in pts)) + 2)
    if x0 >= x1 or y0 >= y1:
        return
    r = ray[y0:y1, x0:x1]
    with np.errstate(divide="ignore", invalid="ignore"):
        t = ((o - eye) @ n) / (r @ n)
    hit = eye + r * t[..., None]
    d = hit - o
    uu, uv, vv = u @ u, u @ v, v @ v
    det = uu * vv - uv * uv
    du, dv = d @ u, d @ v
    a = (du * vv - dv * uv) / det
    b = (dv * uu - du * uv) / det
    inside = (t > 0) & (a >= 0) & (a < 1) & (b >= 0) & (b < 1)
    if not inside.any():
        return
    th, tw = tex.shape[:2]
    ti = np.clip((b * th).astype(int), 0, th - 1); tj = np.clip((a * tw).astype(int), 0, tw - 1)
    texel = tex[ti, tj]
    z = t * 1.0
    win = inside & (texel[..., 3] > 127) & (z < depth[y0:y1, x0:x1] + 1e-4)
    sub = (slice(y0, y1), slice(x0, x1))
    col[sub][win] = texel[..., :3][win]
    pos[sub][win] = hit[win]
    nrm[sub][win] = n if normal is None else normal
    emi[sub][win] = emit
    depth[sub][win] = z[win]


def solid(c, w=8, h=8, noise=6):
    t = np.zeros((h, w, 4)); t[..., :3] = c; t[..., 3] = 255
    t[..., :3] += rng.integers(-noise, noise + 1, (h, w, 1))
    return np.clip(t, 0, 255)


def planks(w, h, c, board=10, length=46):
    t = solid(c, w, h, 3)
    for i, y in enumerate(range(0, h, board)):
        row = t[y:y + board]
        row[:, :, :3] += rng.integers(-13, 14)
        for _ in range(w // 14):                        # grain
            gx, gy, gl = rng.integers(0, w), rng.integers(1, max(2, row.shape[0])), rng.integers(8, 30)
            row[min(gy, row.shape[0] - 1), gx:gx + gl, :3] += rng.choice([-16, -10, 12])
        t[y, :, :3] *= .5
        if y + 1 < h:
            t[y + 1, :, :3] *= 1.16
        for x in range((i * 37) % length, w, length):
            t[y:y + board, x, :3] *= .52
            for dx in (-3, 3):
                t[min(y + board // 2, h - 1), (x + dx) % w, :3] = (52, 34, 28)
    return np.clip(t, 0, 255)


def wallpaper(w, h, tones):
    base, stripe, fill, rim, dot = tones
    w, h = w * 2, h * 2
    t = solid(base, w, h, 3)
    for x in range(0, w, 24):
        t[:, x:x + 2, :3] = stripe
    for y in range(0, h, 28):
        for x in range((y // 28 % 2) * 12, w, 24):
            for dy in range(-9, 10):
                half = int(max(0, 6 - abs(dy) * .75) + (2 if abs(dy) in (6, 7) else 0))
                for dx in range(-half, half + 1):
                    t[(y + dy) % h, (x + dx) % w, :3] = rim if abs(dx) == half else fill
            t[y % h, x % w, :3] = dot
    low = 72
    t[-low:] = planks(w, low, (92, 54, 36), 72, 28)
    for x in range(0, w, 56):                           # raised panels
        px = t[-low + 12:-12, x + 8:x + 48]
        px[:, :, :3] *= .8
        px[:3, :, :3] = (150, 100, 62); px[:, :3, :3] = (138, 90, 56); px[-3:, :, :3] = (52, 30, 22)
    t[-low - 6:-low, :, :3] = (206, 156, 80); t[-low - 2:-low, :, :3] = (120, 82, 46)
    t[:12, :, :3] = (62, 36, 28); t[12:16, :, :3] = (206, 156, 80); t[18:20, :, :3] = (150, 106, 60)
    return t


def from_surface(s):
    rgb = pygame.surfarray.array3d(s).swapaxes(0, 1)
    a = pygame.surfarray.array_alpha(s).swapaxes(0, 1)
    return np.dstack([rgb, a]).astype(float)


def surf(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)


INK = (30, 16, 20)


def outlined(s):
    """One dark pixel around a sprite, the way 16-bit sprites are drawn."""
    w, h = s.get_size()
    out = surf(w + 2, h + 2)
    mask = pygame.mask.from_surface(s).to_surface(setcolor=INK, unsetcolor=(0, 0, 0, 0))
    for dx, dy in ((0, 1), (2, 1), (1, 0), (1, 2)):
        out.blit(mask, (dx, dy))
    out.blit(s, (1, 1))
    return from_surface(out)


def R(s, c, *r):
    s.fill(c, r)


def billboard(tex, x, y, z, scale=1 / 17.0, emit=0.0):
    """Stand a sprite upright on (x, y, z), turned a little towards the camera."""
    th, tw = tex.shape[:2]
    w, h = tw * scale, th * scale
    lean = np.array([0, .93, .36])        # leans back so the camera sees it face on
    top = np.array([x - w / 2, y, z]) + lean * h
    quad(top, (w, 0, 0), -lean * h, tex, emit, normal=np.array([0, .6, -.8]))


def disc(c, rim, size=40, grain=True):
    y, x = np.mgrid[0:size, 0:size] - (size - 1) / 2
    r = np.hypot(x, y)
    t = solid(c, size, size, 5)
    if grain:
        t[..., :3] += (np.sin(x * .9 + np.sin(y * .35) * 2) > .75)[..., None] * -14
    t[r > size / 2 - 3, :3] = rim
    t[r > size / 2 - .5, 3] = 0
    return t


def cylinder(cx, cz, y0, y1, radius, side, top, sides=14, emit=0.0):
    a = np.linspace(0, 2 * np.pi, sides + 1)
    for i in range(sides):
        p = np.array([cx + radius * np.cos(a[i]), y1, cz + radius * np.sin(a[i])])
        q = np.array([cx + radius * np.cos(a[i + 1]), y1, cz + radius * np.sin(a[i + 1])])
        quad(p, q - p, (0, y0 - y1, 0), side, emit)
    quad((cx - radius, y1, cz + radius), (radius * 2, 0, 0), (0, 0, -radius * 2), top, emit)


def box(x0, x1, y0, y1, z0, z1, front, top, side, emit=0.0):
    quad((x0, y1, z0), (x1 - x0, 0, 0), (0, y0 - y1, 0), front, emit)
    quad((x0, y1, z1), (x1 - x0, 0, 0), (0, 0, z0 - z1), top, emit)
    quad((x0, y1, z1), (0, 0, z0 - z1), (0, y0 - y1, 0), side, emit)
    quad((x1, y1, z0), (0, 0, z1 - z0), (0, y0 - y1, 0), side, emit)


XL, XR, ZF, ZB, TOP = -10.4, 10.4, -0.6, 12.0, 4.6


WALLS = {"brick": ((74, 44, 68), (86, 52, 76), (102, 60, 80), (124, 74, 86), (222, 170, 96)),
         "navy": ((40, 48, 88), (50, 60, 102), (58, 70, 116), (78, 92, 140), (222, 196, 130)),
         "sage": ((60, 82, 68), (70, 94, 78), (80, 108, 88), (102, 130, 102), (226, 208, 140)),
         "plum": ((62, 40, 82), (74, 48, 96), (90, 58, 112), (118, 80, 138), (222, 180, 120)),
         "teal": ((34, 70, 80), (42, 84, 94), (52, 98, 108), (72, 124, 132), (226, 200, 130)),
         "blush": ((150, 96, 108), (164, 108, 120), (180, 122, 132), (206, 150, 156), (255, 226, 180)),
         "cream": ((160, 140, 112), (174, 154, 124), (190, 170, 138), (210, 192, 158), (150, 100, 70)),
         "clay": ((128, 66, 48), (142, 76, 56), (158, 88, 64), (184, 112, 80), (232, 190, 120)),
         "forest": ((34, 60, 44), (42, 72, 52), (50, 84, 62), (72, 108, 80), (214, 180, 100)),
         "coal": ((40, 38, 48), (50, 48, 60), (62, 58, 72), (86, 82, 98), (210, 170, 90))}
rng = np.random.default_rng(7)


def checker(w, h, a, b, size=16):
    t = solid(a, w, h, 3)
    yy, xx = np.mgrid[0:h, 0:w]
    t[((xx // size + yy // size) % 2).astype(bool), :3] = b
    t[(xx % size == 0) | (yy % size == 0), :3] *= .72
    t[(xx % size == 1) | (yy % size == 1), :3] *= 1.08
    return np.clip(t, 0, 255)


FLOORS = {"oak": lambda: planks(380, 240, (128, 80, 48), 8, 52),
          "walnut": lambda: planks(380, 240, (86, 54, 42), 8, 52),
          "checker": lambda: checker(380, 240, (172, 140, 112), (80, 60, 62)),
          "cherry": lambda: planks(380, 240, (122, 52, 42), 8, 52),
          "ebony": lambda: planks(380, 240, (54, 40, 40), 8, 52),
          "pale": lambda: planks(380, 240, (166, 128, 88), 8, 52),
          "bluetile": lambda: checker(380, 240, (138, 164, 188), (66, 92, 134)),
          "mono": lambda: checker(380, 240, (184, 180, 176), (46, 42, 52)),
          "pinktile": lambda: checker(380, 240, (194, 150, 156), (126, 72, 94)),
          "mint": lambda: checker(380, 240, (142, 172, 148), (70, 104, 90))}


def reset():
    global col, pos, nrm, emi, depth, rng
    rng = np.random.default_rng(7)
    col = np.zeros((H, W, 3)); col[:] = (10, 7, 14)
    pos = np.zeros((H, W, 3)); nrm = np.zeros((H, W, 3))
    emi = np.zeros((H, W)); depth = np.full((H, W), 1e9)


def GLASS():
    g = surf(12, 20)
    pygame.draw.ellipse(g, (255, 214, 130), (1, 0, 10, 13)); pygame.draw.ellipse(g, (255, 244, 200), (4, 3, 4, 6))
    R(g, (206, 156, 80), 3, 12, 6, 3); R(g, (150, 106, 60), 5, 15, 2, 5)
    return from_surface(g)


def lamps():
    out = [((0, 4.2, 5.0), (255, 180, 92), 6.0, 1.05),
           ((-3.2, 2.9, 8.6), (255, 170, 80), 2.6, .8), ((3.2, 2.9, 8.6), (255, 170, 80), 2.6, .8),
           ((1.8, 2.3, 8.7), (255, 200, 120), 1.6, .7), ((0, 3.6, 10.9), (255, 182, 100), 2.4, .7),
           ((-9.0, 2.0, 6.0), (255, 120, 100), 1.6, .7)]
    out += [((x, 2.8, ZB - .9), (255, 168, 76), 1.25, .95) for x in (-7.0, -3.55, 3.55, 7.0)]
    out += [((x, 2.4, 10.7), (80, 130, 255), 2.4, .75) for x in (-8.4, -5.0, 5.2, 8.8)]
    out += [((x + .11, 2.0, ZF - .3), (255, 170, 80), 2.6, .8) for x in (-1.75, 1.55)]
    out += [((x, 1.9, -2.5), (255, 180, 100), 1.7, 1.2) for x in (-8.3, 8.3)]
    # the candles move with the tables, so bake only a soft share of their light where they start
    out += [((x, 1.55, z - .1), (255, 156, 66), 1.5, .2) for z in (6.7, 4.1, 1.5) for x in (-7.2, -3.4, 3.4, 7.2)]
    return out


def finish(shade_fn=None, floor=False):
    """Light, moonlight, bloom, soft focus and grading, as in the approved mockup."""
    geo = depth < 1e8
    light = np.zeros((H, W, 3)); light[:] = (0.34, 0.29, 0.49)
    spec = np.zeros((H, W, 3))
    for p, colour, radius, power in lamps():
        d = np.array(p) - pos
        dist = np.linalg.norm(d, axis=2)
        fall = power / (1 + (dist / radius) ** 2) ** 1.6
        facing = np.clip((d * nrm).sum(2) / (dist + 1e-6), 0, 1)
        light += np.array(colour) / 255 * (fall * (.3 + .9 * facing))[..., None]
        to_eye = eye - pos; to_eye /= np.linalg.norm(to_eye, axis=2)[..., None] + 1e-9
        half = to_eye + d / (dist[..., None] + 1e-6); half /= np.linalg.norm(half, axis=2)[..., None] + 1e-9
        gloss = np.clip((half * nrm).sum(2), 0, 1) ** 60
        spec += np.array(colour) / 255 * (gloss * fall * .55)[..., None]
    floorish = geo & (np.abs(pos[..., 1]) < .05)
    shade = np.ones((H, W))
    shade *= np.where(floorish, 1 - .4 * np.exp(-((ZB - pos[..., 2]) / .8)) - .3 * np.exp(-((pos[..., 0] - XL) / .8))
                      - .3 * np.exp(-((XR - pos[..., 0]) / .8)), 1)
    if floor:
        shade *= np.where(floorish, 1 - .5 * np.exp(-(((pos[..., 0] / 5.2) ** 2 + ((pos[..., 2] - 9.0) / .5) ** 2)) * 1.3), 1)
    lit = col / 255 * light * shade[..., None]
    lit = lit * (1 - emi[..., None]) + col / 255 * np.maximum(emi[..., None] * 1.18, light * emi[..., None])
    lit[~geo] = col[~geo] / 255
    if floor:
        boards = floorish & (pos[..., 2] > ZF)
        wear = gaussian_filter(rng.random((H, W)), 6); wear = (wear - wear.mean()) / wear.std()
        lit += spec * np.where(boards, np.clip(.75 + .22 * wear, 0, 1.4), 0)[..., None]
        for x in (-9.5, -6.0, 4.2, 7.7):          # moonlight from each window
            lean = .32 if x < 0 else -.32
            depth_in = ZB - pos[..., 2]
            cx_ = x + 1.05 + lean * depth_in
            inside = boards & (depth_in > .3) & (depth_in < 5.5) & (np.abs(pos[..., 0] - cx_) < .95)
            bars = ((np.abs(pos[..., 0] - cx_) > .07) & (np.abs(depth_in - 2.6) > .1)).astype(float)
            patch = gaussian_filter(np.where(inside, bars * np.clip(1 - depth_in / 5.5, 0, 1), 0), 3)
            lit += patch[..., None] * np.array((.10, .17, .36))
    else:
        lit += spec * geo[..., None] * .4
    bright = np.clip(lit - .80, 0, None) + (col / 255) * (emi ** 2)[..., None] * .55
    lit = lit + sum(gaussian_filter(bright, (s, s, 0)) * k for s, k in ((4 * SS, .42), (13 * SS, .5), (40 * SS, .55)))
    row = ys / H
    amount = np.clip((.27 - row) / .16, 0, 1) * np.where((np.abs(xs - W / 2) < 130 * SS) & (row < .2), .25, 1) \
        + np.clip((row - .9) / .1, 0, 1)
    soft = gaussian_filter(lit, (2.6 * SS, 2.6 * SS, 0))
    lit = lit * (1 - amount[..., None]) + soft * amount[..., None]
    lit = lit / (1 + np.clip(lit - .7, 0, None) * .7)
    lit = np.clip(lit, 0, 1) ** 1.02
    luma = (lit @ np.array((.3, .59, .11)))[..., None]
    lit += (1 - luma) ** 3 * np.array((-.004, .004, .038)) + luma ** 2 * np.array((.035, .012, -.028))
    return np.clip((lit - .5) * 1.07 + .51, 0, 1), geo


def save(name, rgb, alpha=None, cut=None):
    """Shrink to the game's 1280x800 and write it."""
    a = np.ones((H, W)) if alpha is None else alpha.astype(float)
    pre = np.dstack([rgb * a[..., None], a])
    small = pre.reshape(H // SS, SS, W // SS, SS, 4).mean((1, 3))
    out_a = small[..., 3]
    out_c = small[..., :3] / np.maximum(out_a[..., None], 1e-6)
    s = pygame.Surface((W // SS, H // SS), pygame.SRCALPHA if alpha is not None else 0, 32)
    pygame.surfarray.pixels3d(s)[:] = (np.clip(out_c, 0, 1) * 255).astype(np.uint8).swapaxes(0, 1)
    if alpha is not None:
        pygame.surfarray.pixels_alpha(s)[:] = (np.clip(out_a, 0, 1) * 255).astype(np.uint8).swapaxes(0, 1)
    pygame.image.save(s.subsurface(cut) if cut else s, str(OUT / f"{name}.png"))
    print(name)


def paint_floor(name):
    reset()
    # street outside, then the floor
    street = solid((46, 40, 56), 300, 110, 5)
    for y in range(0, 110, 9):
        street[y, :, :3] *= .6
        for x in range((y // 9 % 2) * 7, 300, 14):
            street[y:y + 9, x, :3] *= .6
    quad((-15, -.35, ZF), (30, 0, 0), (0, 0, -8), street)
    floor = FLOORS[name]()
    quad((XL, 0, ZB), (XR - XL, 0, 0), (0, 0, ZF - ZB), floor, normal=(0, 1, 0))
    # front edge of the diorama
    quad((XL, 0, ZF), (XR - XL, 0, 0), (0, -.35, 0), planks(300, 6, (70, 42, 30), 6, 24))

    # aisle runner
    rug = solid((128, 36, 48), 60, 220, 5)
    for k, c in ((0, (208, 156, 72)), (3, (86, 22, 34)), (6, (208, 156, 72))):
        rug[k:k + 2, :, :3] = c; rug[-k - 2:len(rug) - k, :, :3] = c; rug[:, k:k + 2, :3] = c; rug[:, 60 - k - 2:60 - k, :3] = c
    for y in range(18, 210, 16):
        for d in range(-6, 7):
            rug[y + d, 30 - (6 - abs(d)):30 + (6 - abs(d)) + 1, :3] = (166, 66, 60)
        rug[y - 1:y + 2, 29:32, :3] = (232, 184, 80)
    quad((-1.25, .012, 8.3), (2.5, 0, 0), (0, 0, -8.7), rug, normal=(0, 1, 0))


    rgb, _ = finish(floor=True)
    save(f"floor_{name}", rgb)


def paint_wall(name):
    reset()
    tones = WALLS[name]
    # walls
    paper = wallpaper(400, 100, tones)
    quad((XL, TOP, ZB), (XR - XL, 0, 0), (0, -TOP, 0), paper, normal=(0, 0, -1))
    quad((XL, TOP, ZF + 1.6), (0, 0, ZB - ZF - 1.6), (0, -TOP, 0), wallpaper(260, 100, tones), normal=(1, 0, 0))
    quad((XR, TOP, ZB), (0, 0, ZF + 1.6 - ZB), (0, -TOP, 0), wallpaper(260, 100, tones), normal=(-1, 0, 0))
    beam = planks(300, 10, (74, 44, 30), 10, 60)
    quad((XL, TOP + .3, ZB - .02), (XR - XL, 0, 0), (0, -.3, 0), beam)
    for x in (XL + .02, -6.9, -3.3, 3.3, 6.9, XR - .4):
        quad((x, TOP, ZB - .05), (.38, 0, 0), (0, -TOP, 0), planks(8, 90, (72, 42, 30), 90, 90))


    def window(seed):
        r = np.random.default_rng(seed)
        t = solid((28, 44, 88), 52, 40, 3)
        t[22:, :, :3] = (20, 26, 52)
        for x in range(2, 50, 9):
            h = r.integers(8, 20)
            t[36 - h:36, x:x + 7, :3] = (16, 20, 40)
            for y in range(38 - h, 34, 4):
                if r.random() < .6:
                    t[y:y + 2, x + 2:x + 4, :3] = (250, 196, 96)
        for _ in range(46):
            x, y = r.integers(1, 50), r.integers(1, 34)
            for k in range(4):
                t[y + k, x - k // 2, :3] = (130, 170, 224)
        for a, b in ((0, 3), (49, 52), (25, 27)):
            t[:, a:b, :3] = (122, 76, 46)
        t[:3, :, :3] = t[-3:, :, :3] = t[19:21, :, :3] = (122, 76, 46)
        return t


    for x, seed in ((-9.5, 3), (-6.0, 4), (4.2, 5), (7.7, 6)):
        quad((x, 3.75, ZB - .08), (2.1, 0, 0), (0, -2.0, 0), window(seed), emit=.55)
        box(x - .15, x + 2.25, 1.6, 1.75, ZB - .35, ZB - .09, solid((150, 100, 60)), solid((176, 122, 74)), solid((100, 64, 40)))

    # side pictures on the walls
    for z in (8.6, 5.2):
        for x, n in ((XL + .03, 1), (XR - .03, -1)):
            p = surf(20, 16); p.fill((196, 146, 70)); R(p, (60, 80, 120), 2, 2, 16, 12)
            pygame.draw.polygon(p, (84, 130, 90), [(2, 13), (8, 6), (13, 13)]); R(p, (250, 210, 120), 13, 4, 3, 3)
            quad((x, 3.1, z + .6 * n), (0, 0, -1.2 * n), (0, -1.0, 0), from_surface(p))

    # shelves behind the counter
    for y in (2.1, 2.9):
        box(-2.9, 2.9, y - .1, y, ZB - .5, ZB - .1, solid((96, 60, 38)), solid((128, 82, 50)), solid((70, 44, 30)))
        for x in np.arange(-2.7, 2.7, .34):
            s = surf(7, 13)
            c = [(96, 150, 128), (188, 92, 76), (214, 168, 88), (116, 116, 168), (226, 214, 190)][rng.integers(5)]
            R(s, c, 1, 4, 5, 9); R(s, c, 2, 1, 3, 4); R(s, (255, 240, 210), 2, 5, 1, 5); R(s, (80, 46, 30), 2, 0, 3, 2)
            billboard(outlined(s), x, y, ZB - .35, 1 / 24, emit=.08)

    # a chalkboard and hanging greenery
    board = surf(52, 40); board.fill((150, 100, 60)); R(board, (34, 46, 46), 3, 3, 46, 34)
    art.text(board, 11, 6, "MENU", (240, 236, 220))
    for k, c in enumerate(((236, 200, 130), (170, 220, 200), (236, 160, 150))):
        for x in range(8, 36, 2):
            R(board, c, x, 20 + k * 6, 1 + (x % 3 == 0), 2)
        R(board, c, 40, 20 + k * 6, 5, 2)
    quad((-5.45, 3.6, ZB - .12), (1.7, 0, 0), (0, -1.35, 0), from_surface(board), emit=.3)


    def vine(seed):
        r = np.random.default_rng(seed)
        s = surf(26, 40)
        R(s, (150, 106, 60), 12, 0, 1, 10)
        pygame.draw.polygon(s, (188, 100, 66), [(6, 9), (20, 9), (17, 17), (9, 17)])
        for k in range(5):
            x = 6 + k * 3
            for y in range(10, int(r.integers(22, 38)), 3):
                x += int(r.integers(-2, 3))
                pygame.draw.ellipse(s, [(56, 116, 72), (86, 152, 82), (128, 186, 94)][r.integers(3)], (x, y, 5, 4))
        return outlined(s)


    for x, seed in ((-7.5, 1), (7.3, 2), (-3.2, 3), (3.2, 4)):
        billboard(vine(seed), x, 3.0, 10.7, 1 / 21)

    rgb, geo = finish()
    save(f"wall_{name}", rgb, geo)


def paint_curtain(name):
    """The curtains and rails alone, on nothing, lit the same way as the walls."""
    reset()
    colour = art.CURTAINS[name]

    def curtain():
        t = solid(colour, 26, 80, 3)
        for x in range(26):
            t[:, x, :3] *= .72 + .38 * abs(np.sin(x * .62))
        t[50:56, :, :3] = (222, 172, 84)
        for y in range(80):
            cut = int(9 * np.exp(-((y - 53) / 14) ** 2))
            t[y, 26 - cut:, 3] = 0
        return np.clip(t, 0, 255)

    for x in (-9.5, -6.0, 4.2, 7.7):
        c = curtain()
        quad((x - .28, 4.05, ZB - .16), (.62, 0, 0), (0, -2.55, 0), c, emit=.06)
        quad((x + 1.76, 4.05, ZB - .16), (.62, 0, 0), (0, -2.55, 0), c[:, ::-1], emit=.06)
        box(x - .4, x + 2.5, 3.98, 4.1, ZB - .2, ZB - .12, solid((216, 166, 84)), solid((240, 196, 110)),
            solid((160, 118, 60)), emit=.15)
    rgb, geo = finish()
    save(f"curtain_{name}", rgb, geo)


def paint_counter(level, stock=bakecase.FULL):
    """The counter with what each upgrade puts on it. Part stocked, only the case is kept."""
    reset()
    front = planks(200, 30, (110, 66, 42), 30, 20)
    front[:3, :, :3] = (208, 156, 72); front[-4:, :, :3] = (50, 30, 24)
    # the bakery case: the right-hand end of the front, painted finer than the planks
    front = front.repeat(2, axis=0).repeat(2, axis=1)
    goods = pygame.transform.scale(bakecase.picture(stock).subsurface((0, 8, bakecase.WIDE, bakecase.HIGH - 8)), (104, 54))
    front[6:, -104:, :3] = pygame.surfarray.array3d(goods).swapaxes(0, 1)
    box(-4.6, 4.6, 0, 1.25, 9.1, 10.0, front, planks(200, 16, (168, 112, 66), 8, 40), solid((86, 52, 34)))
    case = solid((238, 200, 130), 70, 22, 3)
    for i, x in enumerate(range(5, 62, 11)):
        c = [(196, 116, 60), (232, 168, 88), (150, 80, 60), (236, 196, 140)][i % 4]
        case[9:14, x:x + 8, :3] = c; case[8, x + 2:x + 6, :3] = c; case[18:20, x:x + 8, :3] = c
        case[15, :, :3] = (150, 104, 62)
    case[:2, :, :3] = case[-2:, :, :3] = case[:, :2, :3] = case[:, -2:, :3] = (120, 80, 50)
    box(.5 if level else 1.0, 3.1 if level else 2.6, 1.25, 2.0, 9.35, 9.85, case, solid((150, 190, 196)), solid((120, 80, 50)), emit=.5)
    box(-3.9, -2.6, 1.25, 2.15, 9.45, 9.95, solid((160, 164, 176)), solid((198, 202, 212)), solid((104, 108, 124)))
    for x in (-3.6, -3.05):
        box(x, x + .2, 1.55, 1.75, 9.4, 9.45, solid((60, 40, 40)), solid((60, 40, 40)), solid((60, 40, 40)))

    # stools
    for x in (-3.5, -2.0, 1.45):            # none in front of the bakery case
        cylinder(x, 8.55, 0, .6, .09, solid((86, 66, 50)), disc((86, 66, 50), (60, 44, 34), 12, False), 6)
        cylinder(x, 8.55, .6, .75, .36, solid((150, 52, 60)), disc((186, 72, 74), (208, 156, 72), 20, False), 10)


    if level > 1:           # a second, brass machine
        brass, top = solid((214, 164, 78)), solid((246, 204, 120))
        box(3.45, 4.35, 1.25, 2.1, 9.45, 9.95, brass, top, solid((150, 108, 50)))
        box(3.75, 4.05, 1.55, 1.75, 9.4, 9.45, solid((60, 40, 40)), solid((60, 40, 40)), solid((60, 40, 40)))
    rgb, geo = finish()
    if stock < bakecase.FULL:
        save(f"case_{stock}", rgb, geo, cut=hd.case_box())
    else:
        save(f"counter_{level}", rgb, geo)


def paint_gate():
    reset()
    # ---- the gate -----------------------------------------------------------------
    post, rail = solid((96, 60, 38)), solid((140, 92, 54))
    for x in np.arange(XL, XR, .8):
        if abs(x + .4) < 1.9:
            continue
        box(x, x + .14, 0, .75, ZF + .02, ZF + .16, post, rail, post)
    for a, b in ((XL, -1.9), (1.9, XR)):
        box(a, b, .55, .66, ZF + .04, ZF + .12, rail, rail, post)
    for x in (-1.75, 1.55):
        box(x, x + .22, 0, 1.55, ZF, ZF + .24, post, rail, post)
        cylinder(x + .11, ZF + .12, 1.55, 1.9, .2, solid((255, 208, 110)), disc((255, 224, 150), (176, 126, 66), 12, False), 8, emit=1.0)
    # a street lamp and wet cobbles outside the gate
    for x in (-8.3, 8.3):
        box(x, x + .14, -.35, 1.7, -2.1, -1.96, solid((48, 44, 60)), solid((70, 66, 84)), solid((40, 36, 50)))
        billboard(GLASS(), x + .07, 1.65, -2.05, 1 / 24, emit=1.0)


    rgb, geo = finish()
    save("gate", rgb, geo)


def paint_chandelier():
    reset()
    want_y, z = 98 * SS, 4.6
    lo, hi = 2.0, 12.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if project((0, mid, z))[1] > want_y else (lo, mid)
    CH = np.array((0.0, lo, z))
    gold = solid((208, 156, 72), noise=10)
    # put it where it frames the top of the screen, above everyone's heads
    want_y, z = 98 * SS, 4.6
    lo, hi = 2.0, 12.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if project((0, mid, z))[1] > want_y else (lo, mid)
    CH = np.array((0.0, lo, z))
    for k in range(12):
        box(-.05, .05, CH[1] + .2 + k * .34, CH[1] + .45 + k * .34, CH[2], CH[2] + .06, gold, gold, gold, emit=.2)
    a = np.linspace(0, 2 * np.pi, 9)[:-1] + np.pi / 8
    for t in np.linspace(0, 2 * np.pi, 40):
        px, pz = CH[0] + 1.15 * np.cos(t), CH[2] + .7 * np.sin(t)
        box(px - .09, px + .09, CH[1] - .08, CH[1] + .06, pz, pz + .1, gold, gold, gold, emit=.25)
    flame = surf(9, 14)
    pygame.draw.polygon(flame, (255, 226, 150), [(0, 7), (8, 7), (6, 1), (2, 1)]); R(flame, (208, 156, 72), 3, 8, 3, 6)
    flame = from_surface(flame)
    for t in a:
        px, pz = CH[0] + 1.15 * np.cos(t), CH[2] + .7 * np.sin(t)
        billboard(flame, px, CH[1] + .02, pz, 1 / 24, emit=1.0)
    box(-.14, .14, CH[1] - .3, CH[1] + .45, CH[2], CH[2] + .2, gold, gold, gold, emit=.3)
    drop = surf(5, 11); R(drop, (220, 190, 120), 2, 0, 1, 4)
    pygame.draw.polygon(drop, (214, 240, 255), [(2, 3), (4, 7), (2, 10), (0, 7)]); R(drop, (255, 255, 255), 1, 6, 1, 2)
    drop = from_surface(drop)
    for t in np.linspace(0, 2 * np.pi, 17)[:-1]:
        billboard(drop, CH[0] + 1.15 * np.cos(t), CH[1] - .42, CH[2] + .7 * np.sin(t), 1 / 30, emit=.75)


    rgb, geo = finish()
    save("chandelier", rgb, geo)
    print("chandelier candles at", [tuple(int(v / SS) for v in project(
        (CH[0] + 1.15 * np.cos(t), CH[1] + .42, CH[2] + .7 * np.sin(t)))) for t in a])


def paint_vignette():
    """Black, more solid towards the corners."""
    y, x = np.mgrid[0:800, 0:1280] + .5
    v = ((x - 640) / (1280 * .66)) ** 2 + ((y - 400) / (800 * .72)) ** 2
    s = pygame.Surface((1280, 800), pygame.SRCALPHA)
    s.fill((8, 2, 12, 0))
    a = np.clip(1 - (1.14 - .55 * v), 0, 1) * 255 + np.random.default_rng(1).random(v.shape)
    pygame.surfarray.pixels_alpha(s)[:] = a.clip(0, 255).astype(np.uint8).swapaxes(0, 1)
    pygame.image.save(s, str(OUT / "vignette.png"))
    print("vignette")


def main():
    pygame.init()
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = {**{f"floor_{n}": (lambda n=n: paint_floor(n)) for n in FLOORS},
            **{f"wall_{n}": (lambda n=n: paint_wall(n)) for n in WALLS},
            **{f"curtain_{n}": (lambda n=n: paint_curtain(n)) for n, c in art.CURTAINS.items() if c},
            **{f"counter_{n}": (lambda n=n: paint_counter(n)) for n in range(3)},
            **{f"case_{n}": (lambda n=n: paint_counter(0, n)) for n in range(bakecase.FULL)},
            "gate": paint_gate, "chandelier": paint_chandelier, "vignette": paint_vignette}
    for name, job in jobs.items():
        if len(sys.argv) < 2 or name in sys.argv[1:]:
            job()


if __name__ == "__main__":
    main()
