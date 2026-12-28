#!/usr/bin/env python3
"""Paint the view from the porch into assets/hd/vista_<hour>_<season>.jpg. Needs numpy and scipy.

An original valley: towering clouds, far snow peaks, stone pillars, floating isles and their falls,
a mirror lake with a village, woods and a flower meadow. It wraps round, one picture a full turn.
Only needed when the art changes. Name hour_season pairs to paint just those.
"""
import math
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np  # noqa: E402
import pygame  # noqa: E402
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "assets" / "hd"
S = 2                                   # painted double, then brought down to the size shown
OUT_SIZE = 4050, 840                    # sharp on the 1280x800 picture: half again the plan's size
WIDE, HIGH, HZ = 2700, 560, 300
W, H, Y0 = WIDE * S, HIGH * S, HZ * S
SUN_X = 1150

HOURS = {
    "day": dict(sky=((54, 120, 222), (112, 186, 246), (206, 240, 255)), haze=(176, 214, 246), sun=(255, 250, 222),
                key=(1.04, 1.02, .96), shade=(.60, .70, .96), cloud=((255, 255, 255), (158, 190, 236)), sun_y=70),
    "sunset": dict(sky=((60, 58, 136), (204, 104, 142), (255, 190, 116)), haze=(240, 156, 140), sun=(255, 214, 140),
                   key=(1.12, .86, .66), shade=(.52, .40, .68), cloud=((255, 206, 150), (136, 86, 146)), sun_y=226),
    "sunrise": dict(sky=((90, 122, 208), (196, 162, 214), (255, 214, 180)), haze=(226, 192, 214), sun=(255, 234, 190),
                    key=(1.08, .94, .86), shade=(.60, .58, .86), cloud=((255, 232, 214), (158, 142, 200)), sun_y=208),
    "night": dict(sky=((8, 12, 40), (24, 40, 96), (70, 96, 160)), haze=(58, 82, 150), sun=(226, 236, 255),
                  key=(.36, .46, .74), shade=(.20, .26, .52), cloud=((110, 134, 204), (34, 46, 100)), sun_y=92)}
SEASONS = {
    "spring": dict(grass=((168, 222, 92), (74, 156, 84)), leaf=((132, 198, 86), (52, 122, 82)),
                   bloom=((255, 196, 222), (214, 112, 164)), flowers=((255, 255, 255), (255, 170, 205), (255, 232, 110), (168, 150, 255)),
                   mix=.34, snow=.60),
    "summer": dict(grass=((150, 212, 74), (50, 138, 76)), leaf=((106, 184, 74), (30, 100, 76)),
                   bloom=((172, 214, 90), (74, 138, 66)), flowers=((255, 255, 255), (255, 214, 70), (255, 120, 100), (130, 180, 255)),
                   mix=.12, snow=.68),
    "autumn": dict(grass=((226, 190, 88), (164, 112, 62)), leaf=((244, 164, 58), (168, 72, 50)),
                   bloom=((236, 100, 62), (142, 44, 52)), flowers=((255, 236, 180), (228, 96, 60), (255, 196, 70), (190, 110, 140)),
                   mix=.45, snow=.58),
    "winter": dict(grass=((244, 248, 255), (164, 190, 228)), leaf=((214, 232, 246), (90, 122, 160)),
                   bloom=((250, 252, 255), (146, 172, 208)), flowers=((255, 255, 255), (206, 228, 255), (188, 40, 62), (255, 255, 255)),
                   mix=.40, snow=.20)}


def rgb(c):
    return np.array(c, np.float32) / 255


def cel(amount, steps=4, soft=.16):
    """Cel shading: a smooth light cut into flat steps, each joined by a narrow blend."""
    v = np.clip(amount, 0, 1) * (steps - 1)
    base = np.floor(v)
    t = np.clip((v - base - .5) / soft + .5, 0, 1)
    return (base + t) / (steps - 1)


class Noise:
    """Smooth noise that meets itself going round."""

    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)

    def __call__(self, cells_x, cells_y, octaves=4, shape=(H, W), gain=.55):
        out, amp, total = np.zeros(shape, np.float32), 1.0, 0.0
        for o in range(octaves):
            nx, ny = max(1, int(cells_x * 2 ** o)), max(1, int(cells_y * 2 ** o))
            grid = self.rng.random((ny + 3, nx), np.float32)
            x = np.arange(shape[1], dtype=np.float32) / shape[1] * nx
            y = np.arange(shape[0], dtype=np.float32) / max(1, shape[0]) * ny + 1
            xx, yy = np.meshgrid(x, y)
            wrapped = np.concatenate([grid, grid[:, :3]], axis=1)
            out += amp * map_coordinates(wrapped, [yy, xx], order=3, mode="nearest", prefilter=False).astype(np.float32)
            total += amp
            amp *= gain
        out /= total
        return out

    def line(self, cells, octaves=5, ridged=False):
        out, amp, total = np.zeros(W, np.float32), 1.0, 0.0
        for o in range(octaves):
            n = cells * 2 ** o
            grid = self.rng.random(n)
            x = np.arange(W) / W * n
            i = x.astype(int)
            t = x - i
            if not ridged:
                t = t * t * (3 - 2 * t)
            v = grid[i % n] * (1 - t) + grid[(i + 1) % n] * t
            if ridged:
                v = 1 - np.abs(v * 2 - 1)
            out += amp * v
            total += amp
            amp *= .52
        return out / total


class Painting:
    def __init__(self, hour, season):
        self.p, self.q = HOURS[hour], SEASONS[season]
        self.hour, self.season = hour, season
        self.noise = Noise(11)
        self.rng = np.random.default_rng(5)
        self.yy = np.arange(H, dtype=np.float32)[:, None]
        self.img = np.zeros((H, W, 3), np.float32)
        self.light = np.zeros((H, W, 3), np.float32)        # lamps and windows, added last
        self.fine = self.noise(360, 70, 3)
        self._cracks = None
        self.haze = rgb(self.p["haze"])
        self.key, self.shade = np.array(self.p["key"], np.float32), np.array(self.p["shade"], np.float32)

    # -- helpers ----------------------------------------------------------
    def lit(self, colour, amount):
        """A colour in this hour's light: amount 0 is shadow, 1 is full sun."""
        amount = cel(amount)[..., None] if np.ndim(amount) else float(cel(amount))
        return rgb(colour) * (self.shade + (self.key - self.shade) * amount)

    def put(self, mask, colour):
        ys, xs = np.nonzero(mask.max(axis=1) > 0)[0], None
        if not len(ys):
            return
        a, b = ys[0], ys[-1] + 1
        m = mask[a:b, :, None]
        c = np.broadcast_to(colour, self.img.shape)[a:b] if np.ndim(colour) == 3 else colour
        self.img[a:b] = self.img[a:b] * (1 - m) + c * m

    def poly(self, points, wrap=True):
        surf = pygame.Surface((W, H))
        for dx in ((-W, 0, W) if wrap else (0,)):
            pygame.draw.polygon(surf, (255, 255, 255), [(x + dx, y) for x, y in points])
        return pygame.surfarray.array3d(surf)[..., 0].T.astype(np.float32) / 255

    def ink(self, mask, veil, width=1.0, strength=.85):
        """A drawn line round a shape, fainter the farther off it is."""
        ys = np.nonzero(mask.max(axis=1) > 0)[0]
        if not len(ys):
            return
        a, b = max(0, ys[0] - 4 * S), min(H, ys[-1] + 4 * S)
        part = mask[a:b]
        r = max(1, int(width * S))
        round_ = np.pad(part, ((0, 0), (r, r)), mode="wrap")     # round the turn, never top to bottom
        edge = np.clip(maximum_filter(round_, size=2 * r + 1, mode="nearest")[:, r:-r] - part, 0, 1)
        k = (edge * strength * (1 - min(1.0, veil * 1.6)))[..., None]
        self.img[a:b] = self.img[a:b] * (1 - k) + rgb((44, 38, 70)) * k

    def veil(self, top, foot, strength, colour=None):
        """Mist lying between two rows, thickest at the foot."""
        k = np.clip((self.yy - top) / max(1, foot - top), 0, 1) * np.clip((foot + 40 * S - self.yy) / (40 * S), 0, 1)
        k = (k * strength)[..., None] * (.6 + .8 * self.noise(14, 30, 3))[..., None]
        self.img += ((self.haze if colour is None else colour) - self.img) * np.clip(k, 0, 1)

    # -- sky ----------------------------------------------------------------
    def sky(self):
        top, mid, low = (rgb(c) for c in self.p["sky"])
        t = np.clip(self.yy / Y0, 0, 1)
        a = np.clip(t / .6, 0, 1)[..., None]
        b = np.clip((t - .6) / .4, 0, 1)[..., None] ** 1.2
        col = top + (mid - top) * a
        col = col + (low - col) * b
        self.img[:] = np.broadcast_to(col, self.img.shape)
        xx = np.arange(W, dtype=np.float32)[None, :]
        dx = np.minimum(np.abs(xx - SUN_X * S), W - np.abs(xx - SUN_X * S))
        d = np.hypot(dx, self.yy - self.p["sun_y"] * S)
        sun = rgb(self.p["sun"])
        night = self.hour == "night"
        glow = np.exp(-d / ((70 if night else 150) * S)) * (.45 if night else .75) + np.exp(-d / (30 * S)) * .5
        self.img += (sun - self.img) * np.clip(glow, 0, 1)[..., None]
        if night:
            stars = (self.rng.random((H, W)) > .99955) * (self.rng.random((H, W)) ** 2) * (1 - t ** 2)
            stars = np.maximum(stars, gaussian_filter(stars, 1.2) * 3)
            self.img += stars[..., None].astype(np.float32)
            band = np.exp(-((self.yy - (60 * S + 50 * S * np.sin(xx / W * 4 * math.pi))) / (38 * S)) ** 2)
            aurora = band * np.clip(self.noise(40, 5, 4) - .42, 0, 1) * 2.4
            self.img += aurora[..., None] * rgb((70, 214, 190)) * .55
        disc = np.clip((24 * S - d) / (2 * S), 0, 1)
        self.put(disc.astype(np.float32), sun * 1.08)
        if night:
            seas = np.clip(self.noise(130, 26, 3) - .45, 0, 1) * 2
            self.put((disc * seas).astype(np.float32), rgb((168, 186, 232)))

    def clouds(self):
        bright, dim = (rgb(c) for c in self.p["cloud"])
        wob_x = (self.noise(60, 13, 4) - .5) * 46 * S
        wob_y = (self.noise(60, 13, 4) - .5) * 34 * S
        xx, yy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
        wisps = np.clip(self.noise(9, 30, 5) - .52, 0, 1) * 2.2 * np.clip(1 - yy / Y0, 0, 1)
        self.put(np.clip(wisps * .6, 0, 1).astype(np.float32), bright)
        for n in range(15):                         # banks of cumulus, piled up from a flat foot
            cx = (n + self.rng.uniform(-.3, .3)) / 15 * W
            foot = self.rng.uniform(150, 262) * S
            size = self.rng.uniform(.55, 1.25) * (1.35 if n % 4 == 0 else 1)
            field = np.full((H, W), -1.0, np.float32)
            for _ in range(int(30 * size)):
                ox = self.rng.normal(0, 70 * size) * S
                rise = abs(self.rng.normal(0, 1)) * 58 * size * math.exp(-(ox / (110 * size * S)) ** 2) * S
                r = self.rng.uniform(13, 34) * size * S
                x, y = cx + ox, foot - rise - r * .35
                a, b = max(0, int(y - r - 40 * S)), min(H, int(y + r + 40 * S))
                cols = np.arange(int(x - r - 40 * S), int(x + r + 40 * S))
                sx, sy = xx[a:b, 0:len(cols)] * 0 + cols + wob_x[a:b, cols % W], yy[a:b, cols % W] + wob_y[a:b, cols % W]
                part = 1 - np.hypot(sx - x, (sy - y) * 1.1) / r
                field[a:b, cols % W] = np.maximum(field[a:b, cols % W], part)
            body = np.clip(field * 7, 0, 1) * np.clip((foot + 6 * S - yy + wob_y * .5) / (14 * S), 0, 1)
            soft = gaussian_filter(np.clip(field, 0, 1) * body, 5 * S)
            above = np.roll(soft, 16 * S, axis=0)          # what is overhead shades what is below
            left = np.roll(soft, -12 * S, axis=1)
            tone = np.clip(.62 + (soft - above) * 2.4 + (soft - left) * 1.2 - np.clip((yy - foot + 40 * S) / (60 * S), 0, 1) * .5, 0, 1)
            colour = dim + (bright - dim) * cel(tone, 4, .22)[..., None]
            rim = np.clip(body - np.roll(body, 3 * S, axis=0), 0, 1)
            colour = colour + (rgb(self.p["sun"]) - colour) * (rim * .8)[..., None]
            self.put((body * .96).astype(np.float32), colour.astype(np.float32))

    # -- rock ---------------------------------------------------------------
    def range_of_peaks(self, base, tall, cells, rock, veil, snow, seed_shift=0):
        ridge = self.noise.line(cells, 6, ridged=True)
        ridge = (ridge - ridge.min()) / (ridge.max() - ridge.min())
        swell = .45 + .55 * self.noise.line(5, 2)
        line = base * S - ridge ** 1.5 * swell * tall * S * 1.25
        mask = np.clip(self.yy - line[None, :], 0, 1).astype(np.float32)
        depth = np.clip((self.yy - line[None, :]) / (tall * S), 0, 1)
        slope = gaussian_filter(np.gradient(line), 2 * S, mode="wrap")
        gullies = self.noise(150, 6, 4)
        lean = (np.arange(W)[None, :] + (self.yy - line[None, :]) * np.tanh(slope * 1.5)[None, :] * .9).astype(int) % W
        rows = np.arange(H)[:, None]
        streak = gullies[np.clip(rows // 6, 0, H - 1), lean]
        facing = np.clip(.5 + slope[None, :] * .55 + (streak - .5) * 2.6, 0, 1)
        colour = self.lit(rock, facing) * (.92 + .16 * self.fine[..., None])
        if snow:
            cap = np.clip((tall * S * snow - (base * S - self.yy) * -1 * -1) / (6 * S), 0, 1)
            height = (base * S - self.yy) / (tall * S)
            cap = np.clip((height - snow + (streak - .5) * .7) * 9, 0, 1)
            colour = colour + (self.lit((246, 250, 255), facing * .85 + .15) - colour) * cap[..., None]
        fade = veil + (1 - veil) * np.clip((depth - .25) * 1.1, 0, .72)
        colour = colour + (self.haze - colour) * np.clip(fade, 0, 1)[..., None]
        self.ink(mask, veil * .7, 1.0, .7)
        self.put(mask, colour.astype(np.float32))

    def cracks(self):
        """Fine dark seams that break a rock face into blocks."""
        if self._cracks is None:
            a, b = self.noise(300, 34, 3), self.noise(110, 80, 3)
            self._cracks = np.maximum(np.clip(1 - np.abs(a - .5) * 34, 0, 1), np.clip(1 - np.abs(b - .5) * 40, 0, 1))
        return self._cracks

    def pillar(self, x, top, foot, wide, veil, tree=True):
        """A tall stone column with a wooded crown, as if the valley had been carved round it."""
        x, top, foot, wide = x * S, top * S, foot * S, wide * S
        n = 26
        left, right = [], []
        for i in range(n + 1):
            t = i / n
            flare = 1 + .65 * t ** 3 - .12 * math.sin(t * 5)
            left.append((x - wide / 2 * flare + self.rng.uniform(-.09, .09) * wide, top + (foot - top) * t))
            right.append((x + wide / 2 * flare + self.rng.uniform(-.09, .09) * wide, top + (foot - top) * t))
        mask = self.poly(left + right[::-1])
        cols = np.arange(W)[None, :]
        across = (((cols - x + W / 2) % W) - W / 2) / (wide / 2)
        strata = self.noise(3, 60, 4)
        flutes = self.noise(240, 5, 4)
        facing = np.clip(.55 + across * .55 + (flutes - .5) * 5.5, 0, 1)
        colour = self.lit((176, 148, 140), facing) * (.55 + .9 * strata)[..., None]
        moss = np.clip((self.noise(90, 40, 4) - .56) * 7, 0, 1) * np.clip(1 - (self.yy - top) / (foot - top) * 1.3, 0, 1)
        colour = colour + (self.lit(self.q["leaf"][1], facing) - colour) * moss[..., None]
        fade = veil + (1 - veil) * np.clip((self.yy - top) / (foot - top) - .35, 0, 1) * 1.1
        colour = colour + (self.haze - colour) * np.clip(fade, 0, .96)[..., None]
        colour = colour * (1 - .34 * self.cracks()[..., None] * (1 - veil))
        self.ink(mask, veil)
        self.put(mask, colour.astype(np.float32))
        if tree:
            for _ in range(int(wide / S / 5) + 3):
                self.tree(x / S + self.rng.uniform(-.55, .55) * wide / S, top / S + self.rng.uniform(1, 7),
                          self.rng.uniform(9, 19), veil)

    def isle(self, x, y, wide, veil, falls=True):
        x, y, wide = x * S, y * S, wide * S
        under = [(x - wide / 2, y)]
        for i in range(1, 16):
            t = i / 16
            dip = (1 - abs(t - .46) * 2) ** .8 if abs(t - .46) < .5 else 0
            under.append((x - wide / 2 + wide * t + self.rng.uniform(-3, 3) * S,
                          y + dip * wide * .62 * self.rng.uniform(.55, 1.15) + 6 * S))
        under.append((x + wide / 2, y))
        mask = self.poly(under)
        cols = np.arange(W)[None, :]
        across = (((cols - x + W / 2) % W) - W / 2) / (wide / 2)
        flutes = self.noise(230, 9, 4)
        facing = np.clip(.5 + across * .6 + (flutes - .5) * 5.5, 0, 1)
        colour = self.lit((150, 116, 134), facing) * (.82 + .36 * self.noise(40, 70, 3))[..., None]
        low = np.clip((self.yy - y) / (wide * .6), 0, 1)
        colour = colour * (1 - .4 * low[..., None])
        colour = colour + (self.haze - colour) * np.clip(veil + low * .25, 0, 1)[..., None]
        colour = colour * (1 - .34 * self.cracks()[..., None] * (1 - veil))
        self.ink(mask, veil)
        self.put(mask, colour.astype(np.float32))
        top = [(x + math.cos(a) * wide / 2 * 1.03, y + math.sin(a) * wide * .085) for a in np.linspace(0, 2 * math.pi, 40)]
        cap = self.poly(top)
        g = self.lit(self.q["grass"][0], np.clip(.55 + across * .4, 0, 1))
        self.put(cap, (g + (self.haze - g) * veil).astype(np.float32))
        for _ in range(int(wide / S / 9)):
            self.tree(x / S + self.rng.uniform(-.42, .42) * wide / S, y / S + self.rng.uniform(-4, 6),
                      self.rng.uniform(10, 24), veil, bloom=self.rng.random() < .45)
        if falls:
            fx = x - wide * .2
            drop = min(Y0 + 30 * S, y + wide * 1.5)
            fall = self.poly([(fx - 4 * S, y + 4 * S), (fx + 4 * S, y + 4 * S), (fx + 12 * S, drop), (fx - 12 * S, drop)])
            strands = np.clip(self.noise(420, 4, 3) * 1.8 - .4, 0, 1)
            thin = np.clip(1 - (self.yy - y) / (drop - y), 0, 1) ** .5
            water = self.lit((224, 244, 255), .9) + .08
            self.put((fall * (.25 + .75 * strands) * thin).astype(np.float32), water.astype(np.float32))
            self.mist(fx / S, drop / S - 12, 46, .7)

    def mist(self, x, y, r, strength):
        x, y, r = x * S, y * S, r * S
        a, b = max(0, int(y - r)), min(H, int(y + r))
        cols = np.arange(int(x - 2 * r), int(x + 2 * r))
        d = np.hypot((cols[None, :] - x) / 2, np.arange(a, b)[:, None] - y) / r
        k = (np.clip(1 - d, 0, 1) ** 1.6 * strength)[..., None].astype(np.float32)
        colour = self.haze + (rgb(self.p["cloud"][0]) - self.haze) * .55
        self.img[a:b, cols % W] += (colour - self.img[a:b, cols % W]) * k

    # -- growing things ----------------------------------------------------
    def disc(self, x, y, r, colour, alpha=1.0, squash=1.0):
        """A soft-edged dab, in supersampled places."""
        a, b = max(0, int(y - r * squash - 1)), min(H, int(y + r * squash + 2))
        if a >= b:
            return
        cols = np.arange(int(x - r - 1), int(x + r + 2))
        d = np.hypot(cols[None, :] - x, (np.arange(a, b)[:, None] - y) / squash)
        k = (np.clip(r - d + .5, 0, 1) * alpha)[..., None].astype(np.float32)
        region = self.img[a:b, cols % W]
        self.img[a:b, cols % W] = region + (colour - region) * k

    def tree(self, x, foot, size, veil, bloom=None):
        x, foot, size = x * S, foot * S, size * S
        bloom = self.rng.random() < self.q["mix"] if bloom is None else bloom
        light, dark = self.q["bloom" if bloom else "leaf"]

        def haze(c):
            return (c + (self.haze - c) * veil).astype(np.float32)

        trunk = haze(self.lit((112, 76, 66), .5))
        for i in range(8):
            self.disc(x + math.sin(i * .5) * size * .03, foot - size * .08 * i, max(1, size * (.075 - .005 * i)), trunk)
        self.disc(x + size * .1, foot, size * .34, haze(self.lit(self.q["grass"][1], .1)), .5, .22)
        crowns = ((0, -.94, .40), (-.30, -.70, .28), (.30, -.72, .28), (0, -.66, .30))
        leaves = int(min(380, 20 + size / S * 4.4))
        if size > 14 * S and veil < .5:             # the drawn line round the crown
            line = haze(rgb((40, 44, 66)))
            for dx, dy, r in crowns:
                self.disc(x + dx * size, foot + dy * size, r * size * .92 + 1.3 * S, line, .9)
        for dx, dy, r in crowns:
            self.disc(x + dx * size, foot + dy * size, r * size * .92, haze(self.lit(dark, .15)))
        for i in range(leaves):                     # dabs of leaf, lighter toward the sky and the sun
            dx, dy, r = crowns[i % 4]
            a, d = self.rng.uniform(0, 6.283), math.sqrt(self.rng.random()) * r
            ox, oy = math.cos(a) * d, math.sin(a) * d * .9
            sunny = .42 + (ox / r) * .35 - (oy / r) * .55 + self.rng.uniform(-.14, .14)
            col = self.lit(dark, .5) + (self.lit(light, .95) - self.lit(dark, .5)) * float(cel(sunny, 4, .1))
            lx, ly, lr = x + (dx + ox) * size, foot + (dy + oy) * size, size * self.rng.uniform(.03, .075)
            self.disc(lx, ly, lr, haze(col.astype(np.float32)), 1.0, .72)
            if i % 9 == 0 and sunny > .6:           # a glint on the sunny leaves
                self.disc(lx - lr * .3, ly - lr * .3, lr * .45, haze(np.clip(col * 1.22, 0, 1).astype(np.float32)))

    def hill(self, base, tall, cells, veil, light=1.0):
        line = base * S - self.noise.line(cells, 3) * tall * S
        mask = np.clip(self.yy - line[None, :], 0, 1).astype(np.float32)
        depth = np.clip((self.yy - line[None, :]) / (46 * S), 0, 1)
        slope = gaussian_filter(np.gradient(line), 8 * S, mode="wrap")
        bright, dark = self.q["grass"]
        sunny = np.clip(.78 + slope[None, :] * 1.6 - depth * .55 + (self.noise(26, 16, 4) - .5) * 1.5, 0, 1)
        colour = self.lit(dark, .55) + (self.lit(bright, light) - self.lit(dark, .55)) * cel(sunny, 5, .18)[..., None]
        patches = np.clip((self.noise(90, 34, 3) - .55) * 9, 0, 1)
        colour = colour * (1 - .10 * patches * (1 - veil))[..., None]
        blades = self.noise(900, 150, 2)
        colour = colour * (.86 + .28 * blades)[..., None]
        rim = np.clip(1 - (self.yy - line[None, :]) / (3 * S), 0, 1) * mask
        colour = colour + (self.lit(bright, 1) * 1.14 - colour) * rim[..., None]
        colour = colour + (self.haze - colour) * veil
        self.ink(mask, veil, .8, .55)
        self.put(mask, colour.astype(np.float32))
        return line

    def wood(self, line, count, size, veil, drop=10):
        for x in np.sort(self.rng.uniform(0, WIDE, count // 5)):         # in clumps, as woods grow
            for _ in range(5):
                xx = x + self.rng.normal(0, size * 1.1)
                y = line[int(xx * S) % W] / S + self.rng.uniform(2, drop)
                self.tree(xx, y, size * self.rng.uniform(.65, 1.3), veil)

    # -- places --------------------------------------------------------------
    def house(self, x, foot, w, veil, roof):
        x, foot, w = x * S, foot * S, w * S
        h = w * .72

        def haze(c):
            return (c + (self.haze - c) * veil).astype(np.float32)

        self.ink(self.poly([(x, foot), (x, foot - h), (x - w * .1, foot - h * .94), (x + w * .31, foot - h * 1.75),
                            (x + w * .64, foot - h * 1.66), (x + w * 1.06, foot - h * .86), (x + w, foot - h * .06), (x + w * .62, foot)]), veil, .9)
        self.put(self.poly([(x, foot), (x, foot - h), (x + w * .62, foot - h), (x + w * .62, foot)]), haze(self.lit((250, 234, 208), .85)))
        self.put(self.poly([(x + w * .62, foot), (x + w * .62, foot - h), (x + w, foot - h * .9), (x + w, foot - h * .06)]), haze(self.lit((214, 190, 176), .3)))
        self.put(self.poly([(x - w * .1, foot - h * .94), (x + w * .31, foot - h * 1.75), (x + w * .72, foot - h * .94)]), haze(self.lit(roof, .8)))
        self.put(self.poly([(x + w * .31, foot - h * 1.75), (x + w * .72, foot - h * .94), (x + w * 1.06, foot - h * .86), (x + w * .64, foot - h * 1.66)]), haze(self.lit(roof, .35)))
        for dx in (.1, .38):
            win = self.poly([(x + w * dx, foot - h * .62), (x + w * (dx + .14), foot - h * .62),
                             (x + w * (dx + .14), foot - h * .28), (x + w * dx, foot - h * .28)])
            if self.hour in ("night", "sunset"):
                self.light += win[..., None] * rgb((255, 190, 90))
            else:
                self.put(win, haze(self.lit((92, 116, 160), .6)))

    def village(self, x, foot, veil):
        roofs = ((206, 88, 92), (88, 128, 178), (206, 122, 76), (120, 96, 160))
        for i, (dx, dy, w) in enumerate(((-86, -6, 26), (-52, -16, 22), (-24, 0, 32), (16, -12, 24), (48, 2, 28), (84, -8, 20), (6, 12, 22))):
            self.house(x + dx, foot + dy, w, veil, roofs[i % 4])
        # a bell tower over the roofs
        tx, ty = (x - 4) * S, (foot - 18) * S
        stone = (self.lit((240, 228, 214), .75) + (self.haze - self.lit((240, 228, 214), .75)) * veil).astype(np.float32)
        self.put(self.poly([(tx - 7 * S, ty), (tx - 5 * S, ty - 56 * S), (tx + 5 * S, ty - 56 * S), (tx + 7 * S, ty)]), stone)
        roof = (self.lit((74, 110, 168), .8) + (self.haze - self.lit((74, 110, 168), .8)) * veil).astype(np.float32)
        self.put(self.poly([(tx - 9 * S, ty - 54 * S), (tx, ty - 82 * S), (tx + 9 * S, ty - 54 * S)]), roof)
        self.light += self.poly([(tx - 2 * S, ty - 46 * S), (tx + 2 * S, ty - 46 * S), (tx + 2 * S, ty - 38 * S), (tx - 2 * S, ty - 38 * S)])[..., None] * rgb((255, 196, 100)) * (self.hour != "day")

    def windmill(self, x, foot, veil):
        x, foot = x * S, foot * S

        def haze(c):
            return (c + (self.haze - c) * veil).astype(np.float32)

        self.put(self.poly([(x - 15 * S, foot), (x - 9 * S, foot - 58 * S), (x + 9 * S, foot - 58 * S), (x + 15 * S, foot)]), haze(self.lit((244, 230, 212), .8)))
        self.put(self.poly([(x - 13 * S, foot - 56 * S), (x, foot - 76 * S), (x + 13 * S, foot - 56 * S)]), haze(self.lit((190, 86, 90), .75)))
        for a in (.5, 2.07, 3.64, 5.21):
            ux, uy = math.cos(a), math.sin(a)
            hub = (x, foot - 58 * S)
            self.put(self.poly([(hub[0] + ux * r * S - uy * w * S, hub[1] + uy * r * S + ux * w * S)
                                for r, w in ((6, 0), (44, 0), (44, 9), (10, 6))]), haze(self.lit((255, 248, 232), .95)))
        self.disc(x, foot - 58 * S, 4 * S, haze(self.lit((140, 96, 70), .6)))

    def bluff(self, x, lip, foot):
        """The near falls: a green-topped crag standing out of the far shore, water pouring over it."""
        x, lip, foot = x * S, lip * S, foot * S
        rock = [(x - 130 * S, foot), (x - 100 * S, lip + 62 * S), (x - 72 * S, lip + 16 * S), (x - 46 * S, lip - 10 * S),
                (x - 24 * S, lip + 2 * S), (x + 24 * S, lip + 2 * S), (x + 44 * S, lip - 22 * S), (x + 66 * S, lip - 4 * S),
                (x + 92 * S, lip + 36 * S), (x + 140 * S, foot)]
        rough = []                                  # broken up, as rock is
        for (ax, ay), (bx, by) in zip(rock, rock[1:]):
            for i in range(6):
                t = i / 6
                jag = self.rng.uniform(-11, 11) * S if i else 0
                rough.append((ax + (bx - ax) * t + jag, min(foot, ay + (by - ay) * t + jag * .8)))
        mask = self.poly(rough + [rock[-1]])
        cols = np.arange(W)[None, :]
        across = (cols - x) / (130 * S)
        flutes, strata = self.noise(200, 7, 4), self.noise(30, 55, 3)
        facing = np.clip(.55 + across * .4 + (flutes - .5) * 5, 0, 1)
        colour = self.lit((158, 134, 140), facing) * (.6 + .8 * strata)[..., None]
        moss = np.clip((self.noise(70, 24, 4) - .47) * 9, 0, 1) * np.clip(1.1 - (self.yy - lip) / (foot - lip), 0, 1)
        colour = colour + (self.lit(self.q["grass"][1], facing) - colour) * moss[..., None]
        ledges = np.clip((self.noise(16, 26, 4) - .53) * 8, 0, 1)
        colour = colour * ((1 - .35 * ledges) * (1 - .4 * self.cracks()))[..., None]
        self.ink(mask, 0, 1.4)
        self.put(mask, colour.astype(np.float32))
        for _ in range(34):                         # shrubs clinging to the ledges
            dx = self.rng.uniform(34, 100) * self.rng.choice((-1, 1))
            self.tree(x / S + dx, lip / S + abs(dx) * .7 + self.rng.uniform(-6, 40), self.rng.uniform(9, 17), .08)
        for side in (-1, 1):
            for dx, dy in ((30, -2), (44, -18), (60, -6), (72, 8), (86, 30)):
                self.tree(x / S + side * dx + self.rng.uniform(-4, 4), lip / S + dy + 6, self.rng.uniform(18, 30), .06)
        water = self.lit((226, 246, 255), .95) + .1
        strands = np.clip(self.noise(520, 5, 3) * 2.2 - .6, 0, 1)
        sheet = self.poly([(x - 16 * S, lip), (x + 16 * S, lip), (x + 23 * S, foot), (x - 23 * S, foot)])
        self.put((sheet * (.55 + .45 * strands)).astype(np.float32), water.astype(np.float32))
        self.put((self.poly([(x - 16 * S, lip), (x + 16 * S, lip), (x + 17 * S, lip + 6 * S), (x - 17 * S, lip + 6 * S)])), water.astype(np.float32))

    def splash(self, x, foot):
        """Foam and spray where the near falls meet the lake."""
        foam = (self.lit((232, 248, 255), .95) + .08).astype(np.float32)
        for _ in range(150):
            dx = self.rng.normal(0, 24)
            self.disc((x + dx) * S, (foot + abs(self.rng.normal(0, 3.5))) * S, self.rng.uniform(2, 6) * S, foam, .75, .55)
        self.mist(x - 16, foot - 8, 30, .75)
        self.mist(x + 20, foot - 4, 26, .65)

    def lake(self, top, foot):
        a, b = int(top * S), int(foot * S)
        deep = b - a
        ys = np.arange(deep)[:, None]
        wave = (self.noise(46, 40, 3, (deep, W)) - .5) * (2 + ys / deep * 20) * S
        xs = (np.arange(W)[None, :] + wave).astype(int) % W
        src = np.clip(a - 1 - (ys * 1.9).astype(int) - (np.abs(wave) * .5).astype(int), 0, a - 1)
        mirror = self.img[src, xs]
        water = self.lit((70, 172, 214), .8)
        mixed = mirror * .72 + water * .28
        mixed *= (.96 - .24 * (ys / deep))[..., None]
        lines = np.clip((self.noise(34, 90, 2, (deep, W)) - .66) * 9, 0, 1) * np.clip(1 - ys / deep * .5, 0, 1)
        mixed += (rgb(self.p["sun"]) - mixed) * (lines * .28)[..., None]
        xx = np.arange(W)[None, :]
        dx = np.abs(xx - SUN_X * S)
        path = np.exp(-(dx / (26 * S + ys * .45)) ** 2) * np.clip((self.noise(150, 100, 2, (deep, W)) - .47) * 7, 0, 1)
        mixed += (rgb(self.p["sun"]) * 1.15 - mixed) * np.clip(path, 0, 1)[..., None]
        shore = self.noise.line(16, 4) * 12 * S
        mask = np.clip(ys - shore[None, :], 0, 1)
        mixed[:int(3 * S)] += .12
        region = self.img[a:b]
        self.img[a:b] = region * (1 - mask[..., None]) + mixed * mask[..., None]

    def flowers(self, count, top, foot):
        cols = [rgb(c) for c in self.q["flowers"]]
        for _ in range(count // 9):
            cx, cy = self.rng.uniform(0, W), self.rng.uniform(top * S, foot * S)
            colour = cols[self.rng.integers(len(cols))] * (self.shade + (self.key - self.shade) * .9)
            near = (cy / S - top) / (foot - top)
            for _ in range(9):
                self.disc(cx + self.rng.normal(0, 16 * S), cy + self.rng.normal(0, 4 * S), (1.0 + near * 2.2) * S,
                          colour.astype(np.float32), .95, .8)

    def stones(self, line, count, lo, hi, drop):
        """Boulders lying about, lit on top, shaded under, and drawn round."""
        for _ in range(count):
            x = self.rng.uniform(0, W)
            y = line[int(x) % W] + self.rng.uniform(2, drop) * S
            r = self.rng.uniform(lo, hi) * S
            ink = rgb((44, 38, 70))
            self.disc(x, y, r + 1.1 * S, ink, .85, .68)
            self.disc(x, y, r, self.lit((150, 142, 156), .2).astype(np.float32), 1.0, .68)
            self.disc(x - r * .12, y - r * .18, r * .74, self.lit((176, 166, 172), .66).astype(np.float32), 1.0, .6)
            self.disc(x - r * .28, y - r * .3, r * .34, self.lit((206, 196, 196), 1.0).astype(np.float32), 1.0, .55)

    def lilies(self, count, top, foot):
        for _ in range(count // 4):
            cx, cy = self.rng.uniform(0, W), self.rng.uniform(top, foot) * S
            for _ in range(4):
                x, y, r = cx + self.rng.normal(0, 14) * S, cy + self.rng.normal(0, 3) * S, self.rng.uniform(3, 6) * S
                self.disc(x, y, r, self.lit(self.q["grass"][1], .7).astype(np.float32), .95, .38)
                if self.rng.random() < .3:
                    self.disc(x, y - S, r * .4, self.lit((255, 190, 214), .95).astype(np.float32), 1.0, .7)

    def tufts(self, count, top, foot):
        bright, dark = self.q["grass"]
        for _ in range(count):
            x, y = self.rng.uniform(0, W), self.rng.uniform(top * S, foot * S)
            near = max(.2, (y / S - top) / (foot - top))
            colour = self.lit(bright if self.rng.random() < .55 else dark, self.rng.uniform(.6, 1.0)).astype(np.float32)
            for blade in (-1, 0, 1):
                for i in range(6):
                    self.disc(x + blade * i * near * 1.6 * S, y - i * near * 3.2 * S, max(.8, (1.6 - i * .22) * near * S), colour)

    # -- the whole picture ---------------------------------------------------
    def paint(self):
        snow = self.q["snow"]
        self.sky()
        self.clouds()
        self.range_of_peaks(HZ + 2, 176, 9, (128, 140, 190), .52, snow)
        self.veil(230 * S, (HZ + 2) * S, .5)
        self.range_of_peaks(HZ + 14, 124, 13, (112, 134, 156), .24, snow + .06)
        self.veil(246 * S, (HZ + 14) * S, .55)
        for x, top, wide, veil in ((300, 186, 44, .30), (362, 232, 30, .26), (1540, 158, 56, .22), (1620, 226, 34, .2),
                                   (1490, 244, 26, .18), (2300, 204, 40, .34), (760, 250, 24, .36), (2380, 250, 28, .3)):
            self.pillar(x, top, HZ + 36, wide, veil)
        self.veil(242 * S, (HZ + 24) * S, .6)
        self.isle(985, 216, 150, .10)
        self.isle(668, 212, 40, .28, falls=False)
        self.isle(1150, 262, 40, .26, falls=False)
        self.isle(2060, 214, 118, .18)
        far = self.hill(HZ + 30, 34, 14, .34, .9)
        self.wood(far, 420, 13, .34)
        mid = self.hill(HZ + 44, 30, 9, .14)
        self.wood(mid, 210, 20, .14, 12)
        for x in (610, 1360):
            self.village(x, HZ + 42, .12)
        self.windmill(2010, HZ + 40, .12)
        self.house(1958, HZ + 44, 26, .12, (88, 128, 178))
        self.house(2040, HZ + 46, 22, .12, (206, 88, 92))
        self.veil((HZ + 20) * S, (HZ + 48) * S, .34)
        self.bluff(800, HZ - 68, HZ + 52)
        self.lake(HZ + 46, HZ + 112)
        self.splash(800, HZ + 48)
        if self.season != "winter":
            self.lilies(260, HZ + 76, HZ + 108)
        for x in (340, 1300, 2480):                  # little boats
            y = (HZ + 80) * S
            self.put(self.poly([(x * S - 14 * S, y), (x * S + 14 * S, y), (x * S + 8 * S, y + 6 * S), (x * S - 8 * S, y + 6 * S)]), self.lit((150, 96, 70), .6))
            self.put(self.poly([(x * S, y - 26 * S), (x * S, y - 2 * S), (x * S + 14 * S, y - 2 * S)]), self.lit((255, 250, 236), .95))
        near = self.hill(HZ + 132, 34, 7, 0, 1.06)
        self.wood(near, 70, 30, .03, 16)
        front = self.hill(HZ + 176, 36, 5, 0, .96)
        self.stones(near, 90, 4, 11, 14)
        self.stones(front, 60, 5, 17, 40)
        self.flowers(4200, HZ + 122, HIGH - 4)
        self.tufts(5200, HZ + 132, HIGH)
        for x in (150, 505, 1090, 1420, 1760, 2210, 2560):
            y = front[int(x * S) % W] / S + 34
            self.tree(x, y, self.rng.uniform(78, 118), 0, bloom=bool(self.rng.random() < .55))
        return self.finish()

    def finish(self):
        img = self.img
        bright = np.clip(img - .84, 0, 1)
        img = img + gaussian_filter(bright, (9 * S, 9 * S, 0)) * .8
        lamps = np.clip(self.light, 0, 1.2)
        img = img + lamps * .9 + gaussian_filter(lamps, (6 * S, 6 * S, 0)) * 2.2
        grey = img.mean(axis=2, keepdims=True)
        img = grey + (img - grey) * 1.12                # a little richer
        img = np.clip(img, 0, 1)
        soft = gaussian_filter(img, (.8, .8, 0))
        img = np.clip(img + (img - soft) * .55, 0, 1)    # crisper
        big = pygame.surfarray.make_surface((img * 255).astype(np.uint8).swapaxes(0, 1))
        return pygame.transform.smoothscale(big, OUT_SIZE)


def main():
    pygame.init()
    names = sys.argv[1:] or [f"{h}_{s}" for h in HOURS for s in SEASONS]
    for name in names:
        hour, season = name.split("_")
        picture = Painting(hour, season).paint()
        pygame.image.save(picture, str(OUT / f"vista_{name}.jpg"))
        print("vista", name, flush=True)


if __name__ == "__main__":
    main()
