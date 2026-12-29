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
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates, median_filter  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "assets" / "hd"
S = int(os.environ.get("VISTA_S", 2))   # painted two to the plan unit, then brought down to the size shown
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
        self._relief = None
        self.haze = rgb(self.p["haze"])
        self.key, self.shade = np.array(self.p["key"], np.float32), np.array(self.p["shade"], np.float32)

    # -- helpers ----------------------------------------------------------
    def lit(self, colour, amount):
        """A colour in this hour's light: amount 0 is shadow, 1 is full sun."""
        amount = np.clip(amount, 0, 1)[..., None] if np.ndim(amount) else amount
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

    def relief(self):
        """Rock: a height map of bumps and ridges, and how the sun falls across it."""
        if self._relief is None:
            height = np.zeros((H, W), np.float32)
            for cells, deep in ((70, 15.0), (170, 7.0), (420, 3.0), (900, 1.2)):
                n = self.noise(cells, max(2, int(cells * .13)), 2)       # taller than wide, as cliffs split
                height += (1 - np.abs(n * 2 - 1)) ** 1.5 * deep * S
            gy, gx = np.gradient(height)
            nz = 1.0 / np.sqrt(gx * gx + gy * gy + 1)
            lit = (gx * .66 + gy * .52 + .55) * nz        # sun high and to the left
            hollow = np.clip((height - gaussian_filter(height, 5 * S)) / (6 * S), -1, 1)
            self._relief = np.clip(lit + hollow * .3, 0, 1).astype(np.float32)
            self._height = height
        return self._relief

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
        billow = self.noise(150, 34, 5, gain=.62) - .5
        detail = self.noise(70, 18, 5, gain=.6) - .5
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
            field = field + billow * 1.25 * np.clip(field + .7, 0, 1)
            body = np.clip(field * 2.4, 0, 1) * np.clip((foot + 10 * S - yy + wob_y * .5) / (26 * S), 0, 1)
            fray = self.fine - .5
            body = np.clip(body + fray * .9 * body * (1 - body) * 4, 0, 1)
            body = gaussian_filter(body.astype(np.float32), 2.0 * S)
            soft = gaussian_filter(np.clip(field + detail * .9, 0, 1) * body, 4 * S)
            above = np.roll(soft, 16 * S, axis=0)          # what is overhead shades what is below
            left = np.roll(soft, -12 * S, axis=1)
            tone = np.clip(.46 + detail * .75 + (soft - above) * 2.8 + (soft - left) * 1.2 - np.clip((yy - foot + 40 * S) / (60 * S), 0, 1) * .5, 0, 1)
            colour = dim + (bright - dim) * (tone * tone * (3 - 2 * tone))[..., None]
            rim = np.clip(body - np.roll(body, 3 * S, axis=0), 0, 1)
            colour = colour + (rgb(self.p["sun"]) - colour) * (rim * .5)[..., None]
            self.put((body * .9).astype(np.float32), colour.astype(np.float32))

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
        facing = np.clip((self.relief() - .5) * 1.5 + .5 + slope[None, :] * .35 + (streak - .5) * .9, 0, 1)
        colour = self.lit(rock, facing) * (.92 + .16 * self.fine[..., None])
        if snow:
            cap = np.clip((tall * S * snow - (base * S - self.yy) * -1 * -1) / (6 * S), 0, 1)
            height = (base * S - self.yy) / (tall * S)
            cap = np.clip((height - snow + (streak - .5) * .7) * 9, 0, 1)
            colour = colour + (self.lit((246, 250, 255), facing * .85 + .15) - colour) * cap[..., None]
        fade = veil + (1 - veil) * np.clip((depth - .25) * 1.1, 0, .72)
        colour = colour + (self.haze - colour) * np.clip(fade, 0, 1)[..., None]
        self.put(mask, colour.astype(np.float32))

    def pillar(self, x, top, foot, wide, veil, tree=True):
        """A tall stone column with a wooded crown, as if the valley had been carved round it."""
        x, top, foot, wide = x * S, top * S, foot * S, wide * S
        n = 26
        left, right = [], []
        jag = [gaussian_filter1d(self.rng.uniform(-.2, .2, n + 1), 1.3) for _ in range(2)]
        for i in range(n + 1):
            t = i / n
            flare = 1 + .65 * t ** 3 - .12 * math.sin(t * 5)
            left.append((x - wide / 2 * flare + jag[0][i] * wide, top + (foot - top) * t))
            right.append((x + wide / 2 * flare + jag[1][i] * wide, top + (foot - top) * t))
        mask = self.poly(left + right[::-1])
        cols = np.arange(W)[None, :]
        across = (((cols - x + W / 2) % W) - W / 2) / (wide / 2)
        strata = self.noise(3, 60, 4)
        flutes = self.noise(240, 5, 4)
        facing = np.clip(self.relief() * 1.25 - .15 + across * .4 + (flutes - .5) * 1.2, 0, 1)
        colour = self.lit((176, 148, 140), facing) * (.8 + .4 * strata)[..., None]
        moss = np.clip((self.noise(90, 40, 4) - .56) * 7, 0, 1) * np.clip(1 - (self.yy - top) / (foot - top) * 1.3, 0, 1)
        colour = colour + (self.lit(self.q["leaf"][1], facing) - colour) * moss[..., None]
        fade = veil + (1 - veil) * np.clip((self.yy - top) / (foot - top) - .35, 0, 1) * 1.1
        colour = colour + (self.haze - colour) * np.clip(fade, 0, .96)[..., None]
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
        facing = np.clip(self.relief() * 1.25 - .15 + across * .45 + (flutes - .5) * 1.2, 0, 1)
        colour = self.lit((150, 116, 134), facing) * (.82 + .36 * self.noise(40, 70, 3))[..., None]
        low = np.clip((self.yy - y) / (wide * .6), 0, 1)
        colour = colour * (1 - .4 * low[..., None])
        colour = colour + (self.haze - colour) * np.clip(veil + low * .25, 0, 1)[..., None]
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

        self.disc(x + size * .12, foot, size * .42, haze(self.lit(self.q["grass"][1], .05)), .55, .2)
        for i in range(12):                          # trunk, lit down one side
            px, py, r = x + math.sin(i * .5) * size * .02, foot - size * .05 * i, max(1, size * (.062 - .003 * i))
            self.disc(px, py, r, haze(self.lit((96, 66, 58), .25)))
            self.disc(px - r * .35, py, r * .55, haze(self.lit((150, 108, 88), .8)))
        # the crown: clumps of leaves, each a rough ball, lit from the upper left
        balls = [(0, -.94, .34), (-.28, -.72, .26), (.30, -.74, .27), (0, -.66, .28)]
        for _ in range(13):
            a, d = self.rng.uniform(0, 6.283), self.rng.uniform(.2, .36)
            balls.append((math.cos(a) * d, -.78 + math.sin(a) * d * .7, self.rng.uniform(.10, .17)))
        a, b = max(0, int(foot - size * 1.42)), min(H, int(foot - size * .3))
        cols = np.arange(int(x - size * .66), int(x + size * .66))
        if b - a < 2 or len(cols) < 2:
            return
        high, wide = b - a, len(cols)
        grain = max(1.0, size * .028)
        fuzz = gaussian_filter(self.rng.standard_normal((high, wide)), grain * .5)
        fuzz = (fuzz / (fuzz.std() + 1e-6)).astype(np.float32)
        warp_x = gaussian_filter(self.rng.standard_normal((high, wide)), grain)
        warp_x = (warp_x / (warp_x.std() + 1e-6) * grain * 1.3).astype(np.float32)
        xs, ys = cols[None, :] + warp_x, np.arange(a, b, dtype=np.float32)[:, None] + warp_x[::-1]
        height = np.full((high, wide), -1e9, np.float32)
        shade = np.zeros((high, wide), np.float32)
        cover = np.zeros((high, wide), np.float32)
        for dx, dy, r in sorted(balls, key=lambda ball: ball[1]):
            r *= size
            u, v = (xs - (x + dx * size)) / r, (ys - (foot + dy * size)) / r
            d2 = u * u + v * v
            inside = d2 < 1
            z = np.sqrt(np.clip(1 - d2, 0, 1))
            near = z * r + (dy + .8) * size * .9
            front = inside & (near > height)
            height = np.where(front, near, height)
            shade = np.where(front, np.clip(-u * .42 - v * .66 + z * .5, 0, 1), shade)
            cover = np.maximum(cover, np.clip((1 - np.sqrt(d2)) * r / grain + .5, 0, 1))
        overall = np.clip(.75 - (ys - (foot - size * .8)) / size * .9, 0, 1)
        sunny = np.clip(shade * .72 + overall * .36 + fuzz * .17 - .08, 0, 1)
        deep, pale = self.lit(dark, .12), self.lit(light, 1.0)
        mid = self.lit(dark, .8)
        colour = np.where((sunny < .5)[..., None], deep + (mid - deep) * (sunny * 2)[..., None],
                          mid + (pale - mid) * (sunny * 2 - 1)[..., None])
        colour += (np.clip(fuzz - 1.2, 0, 1) * np.clip(sunny - .4, 0, 1) * .5)[..., None]     # leaves catching the sun
        colour += (self.haze - colour) * veil
        gaps = np.clip(1 - np.clip(-fuzz - 1.4, 0, 1) * (1 - shade), 0, 1)
        m = (cover * gaps)[..., None]
        region = self.img[a:b, cols % W]
        self.img[a:b, cols % W] = region + (colour - region) * m
        if size >= 26 * S and veil < .06:           # close enough to tell one leaf from the next
            self.leaves(cols, a, cover, shade, size, light, dark)

    def leaves(self, cols, top, cover, shade, size, light, dark):
        """Pointed leaves over a near crown, treated like the grass: flat tones, inked round, a lit edge."""
        rng = np.random.default_rng(int(cols[0]) % 100000 + top)    # its own, so the rest of the picture stays put
        ys, xs = np.nonzero(cover > .55)
        if not len(ys):
            return
        tones = ((dark, .45), (light, .62), (light, 1.0))
        inked = [pygame.Surface((W, H)) for _ in tones]
        sheets = [pygame.Surface((W, H)) for _ in tones]
        picked = np.sort(rng.choice(len(ys), min(len(ys), int((size / S) * 3.2)), replace=False))     # top first
        long = max(5.0, size * .068)
        for i in picked:
            x, y = float(cols[xs[i]] % W), float(top + ys[i])
            tone = int(np.clip(shade[ys[i], xs[i]] * 3 + rng.uniform(-.7, .7), 0, 2))
            angle = math.pi / 2 + rng.uniform(-1.1, 1.1) + (x - cols[len(cols) // 2] % W) / size * -1.2
            ax, ay = math.cos(angle) * long, math.sin(angle) * long
            shape = [(x - ax / 2, y - ay / 2), (x - ay * .3, y + ax * .3), (x + ax / 2, y + ay / 2), (x + ay * .3, y - ax * .3)]
            pygame.draw.polygon(inked[tone], (255, 255, 255), shape)
            pygame.draw.lines(inked[tone], (255, 255, 255), True, shape, 2 * S)
            pygame.draw.polygon(sheets[tone], (255, 255, 255), shape)
        ink = self.lit(dark, .05)
        for sheet, edge, (colour, sun) in zip(sheets, inked, tones):
            for layer, paint, strength in ((edge, ink, .7), (sheet, np.clip(self.lit(colour, sun) * 1.04, 0, 1), 1.0)):
                mask = pygame.surfarray.pixels3d(layer)[..., 0].T.astype(np.float32) / 255
                self.put(mask * strength, paint.astype(np.float32))

    def hill(self, base, tall, cells, veil, light=1.0):
        line = base * S - self.noise.line(cells, 3) * tall * S
        mask = np.clip(self.yy - line[None, :], 0, 1).astype(np.float32)
        depth = np.clip((self.yy - line[None, :]) / (46 * S), 0, 1)
        slope = gaussian_filter(np.gradient(line), 8 * S, mode="wrap")
        bright, dark = self.q["grass"]
        sunny = np.clip(.78 + slope[None, :] * 1.6 - depth * .55 + (self.noise(26, 16, 4) - .5) * 1.5, 0, 1)
        steps = sunny * 3                                   # cel shading: flat bands with a short blend between
        cel = (np.floor(steps) + np.clip((steps % 1 - .5) * 6 + .5, 0, 1)) / 3
        sunny = cel * .75 + sunny * .25
        colour = self.lit(dark, .55) + (self.lit(bright, light) - self.lit(dark, .55)) * sunny[..., None]
        shadow = np.clip((self.noise(7, 9, 3) - .55) * 5, 0, 1)           # clouds passing over
        colour = colour * (1 - .16 * shadow * (1 - veil))[..., None]
        patches = np.clip((self.noise(90, 34, 3) - .55) * 9, 0, 1)
        grain = self.noise(1500, 130, 2)
        colour = colour * (1 - .14 * patches * (1 - veil) + (grain - .5) * .5 * (1 - veil))[..., None]
        blades = self.noise(900, 150, 2)
        colour = colour * (.86 + .28 * blades)[..., None]
        rim = np.clip(1 - (self.yy - line[None, :]) / (7 * S), 0, 1) * mask
        colour = colour + (self.lit(bright, 1) * 1.04 - colour) * (rim * .55)[..., None]
        colour = colour + (self.haze - colour) * veil
        self.put(mask, colour.astype(np.float32))
        return line

    def wood(self, line, count, size, veil, drop=10):
        for x in np.sort(self.rng.uniform(0, WIDE, count // 5)):         # in clumps, as woods grow
            for _ in range(5):
                xx = x + self.rng.normal(0, size * 1.1)
                y = line[int(xx * S) % W] / S + self.rng.uniform(2, drop)
                self.tree(xx, y, size * self.rng.uniform(.65, 1.3), veil)

    # -- places --------------------------------------------------------------
    def timber(self, points, veil, tone, sunny, planks=4.0, upright=False):
        """A face of wood: boards with their seams, grain and knots, in this hour's light."""
        mask = self.poly(points)
        ys, xs = np.nonzero(mask > 0)
        if not len(ys):
            return
        a, b, c, d = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        m = mask[a:b, c:d]
        yy, xx = np.arange(a, b)[:, None], np.arange(c, d)[None, :]
        along = np.broadcast_to(xx if upright else yy, m.shape) / (planks * S)
        board = np.floor(along).astype(int)
        round_ = np.sin((along - board) * math.pi)                    # each board or log catches the light
        shades = self.rng.uniform(.82, 1.16, 512)[board % 512]
        grain = self.fine[a:b, c:d]
        shade = shades * (.62 + .48 * round_ ** .6) * (.82 + .36 * grain)
        shade = np.where(along - board < .16, shade * .55, shade)    # the seam between
        colour = self.lit(tone, sunny) * shade[..., None]
        colour = colour + (self.haze - colour) * veil
        region = self.img[a:b, c:d]
        self.img[a:b, c:d] = region + (colour - region) * m[..., None]

    def flat(self, points, veil, tone, sunny):
        colour = self.lit(tone, sunny)
        self.put(self.poly(points), (colour + (self.haze - colour) * veil).astype(np.float32))

    def window(self, x, y, w, h, veil):
        """A small framed window with shutters; lamplit after dark."""
        self.flat([(x - 1.4 * S, y - 1.4 * S), (x + w + 1.4 * S, y - 1.4 * S), (x + w + 1.4 * S, y + h + 1.4 * S), (x - 1.4 * S, y + h + 1.4 * S)], veil, (86, 52, 36), .6)
        pane = self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)])
        if self.hour in ("night", "sunset"):
            self.light += pane[..., None] * rgb((255, 178, 80))
        else:
            colour = self.lit((84, 112, 148), .55)
            self.put(pane, (colour + (self.haze - colour) * veil).astype(np.float32))
        for bar in ([(x + w * .45, y), (x + w * .55, y), (x + w * .55, y + h), (x + w * .45, y + h)],
                    [(x, y + h * .45), (x + w, y + h * .45), (x + w, y + h * .55), (x, y + h * .55)]):
            self.flat(bar, veil, (110, 72, 48), .7)

    def house(self, x, foot, w, veil, roof):
        """A log cabin: a stone footing, stacked logs, a boarded gable and a deep shingled roof."""
        x, foot, w = x * S, foot * S, w * S * 1.22
        h = w * .62
        front, side = w * .62, w * .38
        logs = (156, 102, 62)
        self.disc(x + w * .55, foot + 2 * S, w * .66, self.lit(self.q["grass"][1], .05).astype(np.float32), .55, .16)
        self.flat([(x, foot), (x, foot - h * .14), (x + front, foot - h * .14), (x + front, foot)], veil, (150, 142, 146), .75)
        self.flat([(x + front, foot), (x + front, foot - h * .14), (x + w, foot - h * .12), (x + w, foot - h * .04)], veil, (150, 142, 146), .2)
        self.timber([(x, foot - h * .14), (x, foot - h), (x + front, foot - h), (x + front, foot - h * .14)], veil, logs, .85)
        self.timber([(x + front, foot - h * .14), (x + front, foot - h), (x + w, foot - h * .92), (x + w, foot - h * .12)], veil, logs, .25)
        peak = (x + front * .5, foot - h * 1.66)
        self.timber([(x, foot - h), peak, (x + front, foot - h)], veil, (176, 122, 78), .75, 3.2, upright=True)
        for end in (x, x + front):                                  # where the logs cross at the corners
            for i in range(int(h * .86 / (4 * S))):
                self.disc(end, foot - h * .16 - (i + .5) * 4 * S, 1.9 * S,
                          (self.lit((204, 154, 104), .7) * (1 - veil) + self.haze * veil).astype(np.float32))
        # the chimney, then the roof over everything
        cx = x + w * .72
        self.flat([(cx, foot - h * 1.2), (cx, foot - h * 1.86), (cx + w * .1, foot - h * 1.86), (cx + w * .1, foot - h * 1.2)], veil, (146, 130, 132), .6)
        self.timber([peak, (x + w * .98, foot - h * 1.56), (x + w * 1.1, foot - h * .84), (x + front * 1.1, foot - h * .9)], veil, roof, .35, 2.6)
        self.timber([(x - w * .1, foot - h * .9), peak, (peak[0], peak[1] + 4 * S), (x - w * .05, foot - h * .83)], veil, roof, .95, 2.0, upright=True)
        self.timber([peak, (x + front * 1.1, foot - h * .9), (x + front * 1.04, foot - h * .83), (peak[0], peak[1] + 4 * S)], veil, roof, .7, 2.0, upright=True)
        self.window(x + front * .12, foot - h * .72, front * .22, h * .3, veil)
        self.window(x + front * .68, foot - h * .72, front * .22, h * .3, veil)
        self.window(x + front * .41, foot - h * 1.24, front * .18, h * .24, veil)
        self.timber([(x + front * .41, foot - h * .14), (x + front * .41, foot - h * .6), (x + front * .6, foot - h * .6), (x + front * .6, foot - h * .14)], veil, (104, 62, 40), .7, 2.4, upright=True)
        self.window(x + front + side * .34, foot - h * .66, side * .3, h * .28, veil)
        if self.hour != "night":                                    # woodsmoke
            for i in range(7):
                self.disc(cx + w * .05 + i * i * .5 * S, foot - h * 1.95 - i * 6 * S, (3 + i * 1.3) * S,
                          rgb(self.p["cloud"][0]).astype(np.float32), .34 - i * .04)

    def village(self, x, foot, veil):
        roofs = ((132, 78, 56), (104, 82, 70), (150, 96, 60), (116, 70, 62))
        for i, (dx, dy, w) in enumerate(((-92, -8, 28), (-56, -18, 24), (20, -15, 26), (86, -9, 22), (-24, 0, 34), (50, 3, 31), (8, 13, 24))):
            self.house(x + dx, foot + dy, w, veil, roofs[i % 4])
            for _ in range(2):                                      # trees among the roofs
                self.tree(x + dx + self.rng.uniform(-22, 34), foot + dy + self.rng.uniform(3, 9), self.rng.uniform(9, 17), veil)
        self.jetty(x - 44, foot + 17, veil)

    def jetty(self, x, y, veil):
        x, y = x * S, y * S
        for i in range(5):
            px = x + i * 9 * S
            self.timber([(px, y), (px + 2.6 * S, y), (px + 2.6 * S, y + 9 * S), (px, y + 9 * S)], veil, (112, 76, 52), .4, 2, upright=True)
        self.timber([(x - 3 * S, y - 3 * S), (x + 40 * S, y - 3 * S), (x + 40 * S, y + 1.6 * S), (x - 3 * S, y + 1.6 * S)], veil, (170, 120, 80), .85, 3, upright=True)

    def windmill(self, x, foot, veil):
        """A boarded mill, shingle capped, with lattice sails."""
        x, foot = x * S, foot * S
        self.flat([(x - 17 * S, foot), (x - 16 * S, foot - 9 * S), (x + 16 * S, foot - 9 * S), (x + 17 * S, foot)], veil, (150, 142, 146), .6)
        self.timber([(x - 15 * S, foot - 8 * S), (x - 9 * S, foot - 58 * S), (x + 2 * S, foot - 58 * S), (x + 3 * S, foot - 8 * S)], veil, (170, 116, 74), .85, 3.6, upright=True)
        self.timber([(x + 3 * S, foot - 8 * S), (x + 2 * S, foot - 58 * S), (x + 9 * S, foot - 58 * S), (x + 15 * S, foot - 8 * S)], veil, (170, 116, 74), .25, 3.6, upright=True)
        self.timber([(x - 14 * S, foot - 56 * S), (x, foot - 78 * S), (x + 14 * S, foot - 56 * S)], veil, (118, 74, 54), .7, 3)
        self.window(x - 6 * S, foot - 36 * S, 7 * S, 9 * S, veil)
        hub = (x, foot - 58 * S)
        for a in (.5, 2.07, 3.64, 5.21):
            ux, uy = math.cos(a), math.sin(a)

            def at(r, w):
                return hub[0] + (ux * r - uy * w) * S, hub[1] + (uy * r + ux * w) * S

            self.flat([at(3, -1.2), at(46, -1.2), at(46, 1.2), at(3, 1.2)], veil, (96, 62, 42), .7)
            self.flat([at(12, 9), at(46, 9), at(46, 10.4), at(12, 10.4)], veil, (150, 108, 76), .8)
            for r in range(12, 47, 5):
                self.flat([at(r, 1), at(r + 1.4, 1), at(r + 1.4, 10), at(r, 10)], veil, (196, 160, 120), .85)
        self.disc(hub[0], hub[1], 4 * S, self.lit((100, 66, 46), .6).astype(np.float32))

    def bluff(self, x, lip, foot):
        """The near falls: a great green-topped cliff, the river pouring down it in steps."""
        x, lip, foot = x * S, lip * S, foot * S
        rock = [(x - 190 * S, foot), (x - 160 * S, lip + 88 * S), (x - 120 * S, lip + 34 * S), (x - 92 * S, lip - 6 * S),
                (x - 56 * S, lip - 18 * S), (x - 34 * S, lip + 2 * S), (x + 34 * S, lip + 2 * S), (x + 60 * S, lip - 30 * S),
                (x + 96 * S, lip - 12 * S), (x + 130 * S, lip + 40 * S), (x + 196 * S, foot)]
        rough = []                                  # broken up, as rock is
        for (ax, ay), (bx, by) in zip(rock, rock[1:]):
            for i in range(9):
                t = i / 9
                jag = self.rng.uniform(-8, 8) * S if i else 0
                rough.append((ax + (bx - ax) * t + jag, min(foot, ay + (by - ay) * t + jag * .8)))
        mask = self.poly(rough + [rock[-1]])
        cols = np.arange(W, dtype=np.float32)[None, :]
        across = (cols - x) / (190 * S)
        light = self.relief()
        strata = self.noise(30, 70, 4)
        facing = np.clip(light * 1.3 - .2 + across * .3, 0, 1)
        stone = self.noise(24, 14, 3)[..., None]
        colour = self.lit((132, 118, 124), facing) * (1 - stone) + self.lit((176, 146, 126), facing) * stone
        colour *= (.72 + .56 * strata)[..., None]
        low = np.clip((self.yy - lip) / (foot - lip), 0, 1)
        moss = np.clip((self.noise(90, 40, 4) - .47) * 7 + (light - .55) * 2, 0, 1) * np.clip(1.15 - low, 0, 1)
        green = self.lit(self.q["grass"][1], facing) * (.75 + .5 * self.noise(700, 200, 2))[..., None]
        colour = colour + (green - colour) * moss[..., None]
        wet = np.exp(-(across * 3.6) ** 2)
        colour *= (1 - .38 * wet * np.clip(low * 1.6, 0, 1))[..., None]
        colour += (self.haze - colour) * (.08 + .12 * low)[..., None]
        self.put(mask, colour.astype(np.float32))
        for side in (-1, 1):                        # woods along the top and shrubs on every ledge
            for dx, dy in ((40, -2), (56, -26), (74, -28), (90, -14), (104, 0), (122, 28)):
                self.tree(x / S + side * dx + self.rng.uniform(-6, 6), lip / S + dy + 8, self.rng.uniform(22, 38), .05)
        for _ in range(90):
            dx = self.rng.uniform(46, 165) * self.rng.choice((-1, 1))
            y = lip / S + max(0, abs(dx) - 60) * .75 + self.rng.uniform(2, 100)
            if y < foot / S:
                self.tree(x / S + dx, y, self.rng.uniform(8, 19), .08)

        drop = foot - lip
        self.pour(x, lip, lip + drop * .46, 17 * S, 24 * S)              # the great drop
        self.ledge(x, lip + drop * .46, 40 * S)
        self.pour(x - 14 * S, lip + drop * .45, lip + drop * .74, 20 * S, 26 * S)
        self.pour(x + 24 * S, lip + drop * .48, lip + drop * .80, 8 * S, 13 * S)
        self.ledge(x - 14 * S, lip + drop * .74, 46 * S)
        self.pour(x - 20 * S, lip + drop * .73, foot, 34 * S, 46 * S)    # and the wide skirt into the lake
        self.pour(x + 38 * S, lip + drop * .79, foot, 11 * S, 17 * S)
        self.pour(x - 84 * S, lip + drop * .36, foot, 2.5 * S, 7 * S)    # threads off to the side
        self.pour(x + 92 * S, lip + drop * .44, foot, 2 * S, 5 * S)

    def pour(self, x, top, foot, half_top, half_foot):
        """One sheet of falling water: many strands, thick at the lip, breaking into spray."""
        a, b = int(top), min(H, int(foot))
        cols = np.arange(int(x - half_foot - 8 * S), int(x + half_foot + 8 * S))
        t = np.clip((np.arange(a, b) - top) / max(1.0, foot - top), 0, 1)[:, None].astype(np.float32)
        half = half_top + (half_foot - half_top) * t ** 1.6
        u = (cols[None, :] - x) / half
        high, wide = b - a, len(cols)

        def strands(across, down):
            grid = self.rng.random((high // down + 3, wide // across + 3))
            yy, xx = np.meshgrid(np.arange(high) / down, np.arange(wide) / across, indexing="ij")
            return map_coordinates(grid, [yy, xx], order=3, mode="nearest").astype(np.float32)

        fine, broad, spray = strands(2 * S, 22 * S), strands(7 * S, 44 * S), strands(2 * S, 3 * S)
        ragged = (broad - .5) * .7 + (fine - .5) * .5
        body = np.clip((1.05 - np.abs(u) + ragged * (.35 + t * .5)) * 2.6, 0, 1)
        thick = np.clip(.62 + (fine - .5) * 1.5 + (broad - .5) * 1.1 - t * .12, 0, 1)
        alpha = body * (.28 + .72 * thick)
        alpha *= np.clip(t * (b - a) / (2.0 * S) + .35, 0, 1)
        shadow = self.lit((96, 150, 178), .7)
        white = self.lit((244, 252, 255), 1.0) + .06
        tone = np.clip(thick * .9 + .12 - np.clip(u, 0, 1) * .3 + np.clip(spray - .62, 0, 1) * t * 2, 0, 1)
        colour = shadow + (white - shadow) * tone[..., None]
        region = self.img[a:b, cols % W]
        self.img[a:b, cols % W] = region + (colour - region) * alpha[..., None]

    def ledge(self, x, y, wide):
        """Where the water strikes rock: foam, a few dark boulders, a puff of spray."""
        foam = (self.lit((236, 250, 255), 1.0) + .05).astype(np.float32)
        for side in (-1, 1):
            for _ in range(5):
                bx, by = x + side * self.rng.uniform(.6, 1.15) * wide, y + self.rng.uniform(2, 10) * S
                r = self.rng.uniform(3, 6) * S
                self.disc(bx, by, r, self.lit((124, 118, 132), .55).astype(np.float32), 1.0, .7)
                self.disc(bx - r * .2, by - r * .2, r * .65, self.lit((150, 138, 140), .7).astype(np.float32), 1.0, .6)
        for _ in range(90):
            dx = self.rng.normal(0, wide * .36)
            self.disc(x + dx, y + self.rng.normal(0, 2.5 * S), self.rng.uniform(1, 3.4) * S, foam, .6, .6)
        self.mist(x / S, y / S + 2, wide / S * .7, .55)

    def splash(self, x, foot):
        """Foam and spray where the near falls meet the lake."""
        foam = (self.lit((232, 248, 255), .95) + .08).astype(np.float32)
        for _ in range(1300):
            dx = self.rng.normal(-12, 34)
            self.disc((x + dx) * S, (foot + abs(self.rng.normal(0, 3.5))) * S, self.rng.uniform(.8, 3.4) * S, foam,
                      .55 * max(.25, 1 - abs(dx + 12) / 90), .45)
        self.mist(x - 34, foot - 14, 48, .8)
        self.mist(x + 26, foot - 10, 40, .7)
        self.mist(x - 6, foot - 30, 36, .4)

    def lake(self, top, foot):
        """Still water near the far shore, ripples growing wider and rounder toward you."""
        a, b = int(top * S), int(foot * S)
        deep = b - a
        ys = np.arange(deep, dtype=np.float32)[:, None]
        near = ys / deep
        # ripples come in four sizes, each periodic round the turn, and hand over to the next with distance
        height = np.zeros((deep, W), np.float32)
        for n, (long, tall) in enumerate(((16, 2.2), (34, 3.6), (70, 6.5), (150, 12))):
            layer = self.noise(WIDE / long, (deep / S) / tall, 2, (deep, W)) - .5
            height += layer * np.exp(-((near * 3 - n) / 1.1) ** 2)
        slope = np.gradient(height, axis=0) * S
        sway = np.gradient(height, axis=1) * S
        xs = (np.arange(W)[None, :] + (sway * (20 + 150 * near) + height * 26 * near) * S).astype(int) % W
        src = np.clip(a - 2 - ys * 1.35 + slope * (30 + 190 * near) * S, 0, a - 1).astype(int)
        mirror = self.img[src, xs]
        mirror = gaussian_filter1d(mirror, 2.2 * S, axis=0) * near[..., None] ** .5 + mirror * (1 - near[..., None] ** .5)
        # looking across it mirrors; looking down you see into it
        shallow, depth = self.lit((96, 196, 196), .85), self.lit((24, 98, 150), .7)
        body = shallow + (depth - shallow) * np.clip(near * 1.5, 0, 1)[..., None]
        shine = (.86 - .46 * near ** .8)[..., None]
        mixed = mirror * shine + body * (1 - shine)
        sky = rgb(self.p["sky"][1]) * .5 + rgb(self.p["cloud"][0]) * .5
        crest = np.clip(slope * 26 - .18, 0, 1)          # the faces of ripples that throw the sky back
        trough = np.clip(-slope * 26 - .22, 0, 1)
        mixed += (sky - mixed) * (crest * (.62 - .2 * near))[..., None]
        mixed *= (1 - trough * .3)[..., None]
        xx = np.arange(W)[None, :]
        dx = np.abs(xx - SUN_X * S)
        sparkle = np.clip((self.noise(WIDE / 7, deep / S / 1.8, 2, (deep, W)) - .62) * 8, 0, 1)
        path = np.exp(-(dx / (34 * S + ys * .8)) ** 2) * np.clip(sparkle * 1.4 + crest * .7, 0, 1)
        mixed += (rgb(self.p["sun"]) * 1.12 - mixed) * np.clip(path + sparkle * crest * .8, 0, 1)[..., None]
        shore = (self.noise.line(16, 4) * 9 + self.noise.line(90, 3) * 4) * S
        edge = ys - shore[None, :]
        mask = np.clip(edge, 0, 1)
        foam = np.clip(1 - edge / (2.2 * S), 0, 1) * mask
        mixed += (self.lit((226, 246, 250), 1.0) - mixed) * (foam * .75)[..., None]
        region = self.img[a:b]
        self.img[a:b] = region * (1 - mask[..., None]) + mixed * mask[..., None]

    def ice(self, top, foot):
        """Winter: the lake frozen over, a dull mirror under cracks and drifted snow."""
        a, b = int(top * S), int(foot * S)
        deep = b - a
        ys = np.arange(deep, dtype=np.float32)[:, None]
        near = ys / deep
        wob = (self.noise(WIDE / 26, deep / S / 5, 3, (deep, W)) - .5) * (4 + 16 * near) * S
        xs = (np.arange(W)[None, :] + wob).astype(int) % W
        src = np.clip(a - 2 - ys * 1.35, 0, a - 1).astype(int)
        mirror = gaussian_filter(self.img[src, xs], (5 * S, 1.2 * S, 0))
        pale, dark = self.lit((206, 232, 248), .9), self.lit((104, 150, 198), .7)
        cloudy = np.clip((self.noise(WIDE / 160, deep / S / 14, 4, (deep, W)) - .5) * 3 + .5, 0, 1)
        body = dark + (pale - dark) * cloudy[..., None]
        shine = (.55 - .35 * near)[..., None]
        mixed = mirror * shine + body * (1 - shine)
        cracks = pygame.Surface((W, deep))
        for _ in range(210):                      # long splits with short branches, finer far off
            y = self.rng.uniform(0, 1) ** 1.3 * deep
            x, k = self.rng.uniform(0, W), .3 + y / deep
            pts, heading = [(x, y)], self.rng.uniform(-.5, .5) + math.pi * self.rng.integers(2)
            for _ in range(int(self.rng.integers(4, 10))):
                heading += self.rng.uniform(-.7, .7)
                x, y = x + math.cos(heading) * 16 * k * S, y + math.sin(heading) * 5 * k * S
                pts.append((x, y))
            for dx in (-W, 0, W):
                pygame.draw.lines(cracks, (255, 255, 255), False, [(px + dx, py) for px, py in pts], max(1, int(k * S * .8)))
        line = pygame.surfarray.array3d(cracks)[..., 0].T.astype(np.float32) / 255
        mixed *= (1 - np.roll(line, int(1.2 * S), axis=0) * .22)[..., None]
        mixed += (self.lit((244, 252, 255), 1.0) - mixed) * (line * .6)[..., None]
        glints = np.clip((self.noise(WIDE / 90, deep / S / 2.2, 2, (deep, W)) - .66) * 7, 0, 1)
        mixed += (rgb(self.p["sun"]) - mixed) * (glints * .45)[..., None]
        drift = np.clip((self.noise(WIDE / 70, deep / S / 7, 4, (deep, W)) - .57) * 9, 0, 1)
        snow = self.lit((250, 252, 255), 1.0)
        mixed *= (1 - np.roll(drift, int(2 * S), axis=0) * (1 - drift) * .2)[..., None]
        mixed += (snow - mixed) * (drift * .93)[..., None]
        shore = (self.noise.line(16, 4) * 9 + self.noise.line(90, 3) * 4) * S
        mask = np.clip(ys - shore[None, :], 0, 1)
        rim = np.clip(1 - (ys - shore[None, :]) / (7 * S), 0, 1) * mask
        mixed += (snow - mixed) * rim[..., None]
        region = self.img[a:b]
        self.img[a:b] = region * (1 - mask[..., None]) + mixed * mask[..., None]

    def rings(self, x, y, count, reach):
        """Rings spreading over the lake from where the falls come down."""
        light = (self.lit((236, 250, 255), 1.0) + .04).astype(np.float32)
        for n in range(1, count + 1):
            rx = reach * n / count
            for _ in range(int(rx * .9)):
                t = self.rng.uniform(.05, math.pi - .05)
                px, py = x + math.cos(t) * rx + self.rng.normal(0, 3), y + math.sin(t) * rx * .17
                self.disc(px * S, py * S, self.rng.uniform(1.2, 2.6) * S, light, .7 * (1 - n / (count + 1)), .3)

    def bank(self, line, offset, count):
        """Where the meadow meets the water: wet stones and reeds."""
        for _ in range(count):
            x = self.rng.uniform(0, W)
            y = line[int(x) % W] + (offset + self.rng.uniform(-2, 3)) * S
            r = self.rng.uniform(1.6, 4.5) * S
            self.disc(x, y, r, self.lit((96, 90, 92), .35).astype(np.float32), 1.0, .55)
            self.disc(x - r * .2, y - r * .2, r * .6, self.lit((178, 168, 152), .9).astype(np.float32), 1.0, .5)
        reeds = []
        for _ in range(count // 5):
            cx = self.rng.uniform(0, W)
            for _ in range(int(self.rng.integers(7, 18))):
                x = cx + self.rng.normal(0, 9) * S
                reeds.append((x, line[int(x) % W] + (offset + self.rng.uniform(0, 5)) * S))
        self.blades(reeds, 13, 1.3, 0.0)

    def blades(self, roots, tall, wide, veil):
        """Cel-shaded grass: every blade a clean pointed shape in one of three flat tones."""
        bright, dark = (rgb(c) for c in self.q["grass"])
        tones = ((self.q["grass"][1], .45), (self.q["grass"][0], .62), (self.q["grass"][0], 1.0))
        if self.season == "winter":
            tones = (((138, 122, 112), .5), ((178, 162, 138), .7), ((236, 240, 250), .95))
        sheets = [pygame.Surface((W, H)) for _ in tones]
        inked = [pygame.Surface((W, H)) for _ in tones]     # the same blades a little fatter, for their outline
        glints = pygame.Surface((W, H))                     # the lit edge of the front ones
        for x, y in roots:
            for k in range(int(self.rng.integers(3, 6))):
                tone = min(2, int(self.rng.random() * 2.2 + (k > 1) * .8))
                h = tall * self.rng.uniform(.55, 1.25) * (.8 + tone * .12) * S
                bx = x + self.rng.uniform(-2.2, 2.2) * wide * S
                lean = self.rng.uniform(-.45, .45) * h
                half = wide * self.rng.uniform(.7, 1.15) * S
                shape = [(bx - half, y), (bx + lean * .3 - half * .6, y - h * .55), (bx + lean, y - h),
                         (bx + lean * .3 + half * .6, y - h * .55), (bx + half, y)]
                for dx in ((-W, 0, W) if not 60 * S < bx < W - 60 * S else (0,)):
                    points = [(float(px + dx), float(py)) for px, py in shape]
                    pygame.draw.polygon(sheets[tone], (255, 255, 255), points)
                    pygame.draw.polygon(inked[tone], (255, 255, 255), points)
                    pygame.draw.lines(inked[tone], (255, 255, 255), False, points, 2 * S)
                    if tone == 2:
                        pygame.draw.line(glints, (255, 255, 255), points[1], points[2], S)
        dark_ink = self.lit(self.q["grass"][1], .08) if self.season != "winter" else self.lit((110, 110, 140), .3)
        for n, (sheet, edge, (colour, sun)) in enumerate(zip(sheets, inked, tones)):
            c = self.lit(colour, sun)
            if sun == 1.0:
                c = np.clip(c * 1.03, 0, 1)
            for layer, shade, strength in ((edge, dark_ink, .6), (sheet, c, 1.0)):
                mask = pygame.surfarray.pixels3d(layer)[..., 0].T.astype(np.float32) / 255
                self.put(mask * strength * (1 - veil), (shade + (self.haze - shade) * veil).astype(np.float32))
        tip = np.clip(self.lit(self.q["grass"][0], 1.0) * 1.22 + .05, 0, 1)
        mask = pygame.surfarray.pixels3d(glints)[..., 0].T.astype(np.float32) / 255
        self.put(mask * (1 - veil), (tip + (self.haze - tip) * veil).astype(np.float32))

    def meadow(self, line, count, deep, tall, wide, veil):
        """Tufts over a hill, from its crest down, drawn far to near."""
        if self.season == "winter":
            count, tall, wide = count // 7, tall * .7, wide * .7
        xs = self.rng.uniform(0, W, count)
        ys = line[xs.astype(int) % W] + self.rng.uniform(0, 1, count) ** 1.2 * deep * S
        roots = sorted(zip(xs, ys), key=lambda r: r[1])
        for n in range(3):
            part = roots[n * count // 3:(n + 1) * count // 3]
            self.blades(part, tall * (.8 + n * .2), wide * (.85 + n * .15), veil)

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
            self.disc(x, y + r * .3, r * 1.25, self.lit(self.q["grass"][1], .05).astype(np.float32), .6, .42)
            for i in range(26):                     # a lumpy boulder, built of its own facets
                a, d = self.rng.uniform(0, 6.283), math.sqrt(self.rng.random()) * r * .68
                ox, oy = math.cos(a) * d, math.sin(a) * d * .55
                sunny = float(np.clip(.45 - ox / r * .5 - oy / r * 1.1 + self.rng.uniform(-.2, .2), 0, 1))
                self.disc(x + ox, y + oy, r * self.rng.uniform(.26, .46), self.lit((168, 152, 142), sunny).astype(np.float32), 1.0, .72)
            self.tufts_at(x, y + r * .42, r)

    def tufts_at(self, x, y, wide):
        """Grass grown up round the foot of something."""
        bright, dark = self.q["grass"]
        for _ in range(int(wide / S) + 6):
            gx = x + self.rng.uniform(-1.1, 1.1) * wide
            colour = self.lit(bright if self.rng.random() < .5 else dark, self.rng.uniform(.5, 1.0)).astype(np.float32)
            for i in range(5):
                self.disc(gx + self.rng.uniform(-.6, .6) * i * S, y - i * 1.7 * S, (1.3 - i * .2) * S, colour)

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
        self.meadow(far, 1500, 16, 3.6, .8, .34)
        self.wood(far, 420, 13, .34)
        mid = self.hill(HZ + 44, 30, 9, .14)
        self.meadow(mid, 1900, 22, 5, .9, .14)
        self.wood(mid, 210, 20, .14, 12)
        for x in (610, 1360):
            self.village(x, HZ + 42, .07)
        self.windmill(2012, HZ + 40, .07)
        self.house(1950, HZ + 44, 27, .1, (104, 82, 70))
        self.house(2042, HZ + 46, 23, .1, (132, 78, 56))
        self.veil((HZ + 20) * S, (HZ + 48) * S, .34)
        self.bluff(800, HZ - 96, HZ + 52)
        if self.season == "winter":
            self.ice(HZ + 46, HZ + 112)
        else:
            self.lake(HZ + 46, HZ + 112)
            self.rings(788, HZ + 52, 7, 170)
        self.splash(800, HZ + 48)
        if self.season != "winter":
            self.lilies(96, HZ + 78, HZ + 108)
        for x in () if self.season == "winter" else (340, 1300, 2480):      # little boats
            y = (HZ + 80) * S
            self.put(self.poly([(x * S - 14 * S, y), (x * S + 14 * S, y), (x * S + 8 * S, y + 6 * S), (x * S - 8 * S, y + 6 * S)]), self.lit((150, 96, 70), .6))
            self.put(self.poly([(x * S, y - 26 * S), (x * S, y - 2 * S), (x * S + 14 * S, y - 2 * S)]), self.lit((255, 250, 236), .95))
        near = self.hill(HZ + 132, 34, 7, 0, 1.06)
        self.depth(HZ + 118, HZ + 150, .22)
        self.bank(near, -3, 420)
        self.meadow(near, 3000, 50, 11, 1.4, .02)
        self.wood(near, 70, 30, .03, 16)
        front = self.hill(HZ + 176, 36, 5, 0, .96)
        self.stones(near, 34, 4, 9, 14)
        self.stones(front, 22, 6, 18, 40)
        self.meadow(front, 2000, 86, 22, 2.1, 0)
        self.flowers(4200, HZ + 122, HIGH - 4)
        self.meadow(front + 30 * S, 900, 56, 16, 1.7, 0)
        self.shade_foot(HZ + 168)
        for x, size in ((150, 96), (505, 112), (1215, 90), (1520, 104), (1800, 88), (2210, 110), (2560, 92)):
            y = front[int(x * S) % W] / S + 34
            self.tree(x, y, size, 0, bloom=bool(self.rng.random() < .55))
        return self.finish()

    def depth(self, top, foot, strength):
        """Air lying over what is far: paler and bluer the nearer the horizon, fading out downwards."""
        k = np.clip((foot * S - self.yy) / ((foot - top) * S), 0, 1) * np.clip((self.yy - (HZ + 40) * S) / (20 * S), 0, 1)
        self.img += (self.haze - self.img) * (k * strength)[..., None]

    def shade_foot(self, top):
        k = np.clip((self.yy - top * S) / (H - top * S), 0, 1)[..., None]
        self.img *= 1 - k * np.array((.30, .22, .10) if self.season != "winter" else (.14, .09, .02), np.float32)

    def finish(self):
        img = self.img
        bright = np.clip(img - .92, 0, 1)
        img = img + gaussian_filter(bright, (9 * S, 9 * S, 0)) * .55
        lamps = np.clip(self.light, 0, 1.2)
        img = img + lamps * .9 + gaussian_filter(lamps, (6 * S, 6 * S, 0)) * 2.2
        grey = img.mean(axis=2, keepdims=True)
        img = grey + (img - grey) * 1.12                # a little richer
        img = np.clip(img, 0, 1)
        soft = gaussian_filter(img, (.8, .8, 0))
        img = np.clip(img + (img - soft) * .55, 0, 1)    # crisper
        img = cel(img)
        big = pygame.surfarray.make_surface((img * 255).astype(np.uint8).swapaxes(0, 1))
        return pygame.transform.smoothscale(big, OUT_SIZE)


def cel(img, bands=5):
    """Cel shading: light falls in flat bands, and edges get an inked line, as in a drawn cartoon."""
    weight = np.array((.3, .59, .11), np.float32)
    flat = median_filter(img, size=(S + 1, S + 1, 1))       # smooths brushwork, keeps edges sharp
    lum = flat @ weight
    steps = lum * bands
    banded = (np.floor(steps) + np.clip((steps % 1 - .5) * 8 + .5, 0, 1)) / bands
    out = flat * ((banded + .04) / (lum + .04))[..., None]
    soft = gaussian_filter(lum, .45 * S)
    gy, gx = np.gradient(soft)
    near = np.clip((np.arange(H, dtype=np.float32)[:, None] - HZ * S) / (130 * S), .2, 1)     # faint far off
    ink = np.clip((np.hypot(gx, gy) * S - .11) * 7, 0, 1) * .8 * near
    out = out * (1 - ink[..., None]) + np.array((.12, .09, .20), np.float32) * ink[..., None]
    return np.clip(out, 0, 1).astype(np.float32)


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
