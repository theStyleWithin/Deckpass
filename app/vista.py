"""The view from the porch: an original painted valley, in soft cel colours.

Sky, far peaks, a floating isle with its waterfall, hills, a lake and blossom trees, drawn in code
to suit the hour and the season. It goes all the way round, so turning the camera looks along it.
Only for looking at: nobody can walk out into it.
"""
import math
import random

import pygame

import clock

WIDE, HIGH = 2700, 560          # one turn of the camera, and top to bottom
HORIZON = 300                   # the row of the picture that sits on the game's horizon
_cache = {}

# hour: sky top, sky low, haze, the light everything is tinted by, sun or moon colour
HOURS = {"night": ((16, 22, 58), (58, 66, 122), (70, 84, 140), (112, 124, 178), (232, 236, 255)),
         "sunrise": ((108, 132, 214), (255, 196, 160), (232, 184, 186), (255, 224, 214), (255, 236, 190)),
         "day": ((74, 150, 236), (188, 232, 255), (170, 208, 236), (255, 255, 255), (255, 250, 214)),
         "sunset": ((86, 70, 150), (255, 156, 96), (214, 130, 140), (255, 204, 178), (255, 214, 130))}
# season: grass, darker grass, tree, blossom
SEASONS = {"spring": ((132, 204, 108), (92, 168, 96), (80, 156, 98), (255, 182, 208)),
           "summer": ((124, 196, 90), (80, 156, 80), (56, 138, 82), (170, 216, 110)),
           "autumn": ((206, 176, 92), (174, 136, 72), (206, 112, 60), (240, 168, 64)),
           "winter": ((226, 236, 248), (188, 206, 232), (140, 170, 180), (240, 246, 255))}
SEASONS["plain"] = SEASONS["summer"]


def mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def lit(colour, light):
    return tuple(c * l // 255 for c, l in zip(colour, light))


def _ridge(rng, base, tall, step):
    """A skyline that meets itself after a full turn."""
    heights = [rng.uniform(.25, 1.0) for _ in range(WIDE // step)]
    points = [(n * step, base - tall * h) for n, h in enumerate(heights)]
    points.append((WIDE, points[0][1]))
    return points


def _smooth(points, cuts=8):
    out = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        for n in range(cuts):
            t = n / cuts
            s = (1 - math.cos(t * math.pi)) / 2
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * s))
    out.append(points[-1])
    return out


def _tree(s, x, foot, size, leaf, light, trunk=(112, 78, 66)):
    pygame.draw.rect(s, lit(trunk, light), (x - size // 10, foot - size, max(2, size // 5), size))
    for dx, dy, r in ((-.32, -1.0, .36), (.32, -1.02, .34), (0, -1.3, .46)):
        at = (int(x + dx * size), int(foot + dy * size))
        pygame.draw.circle(s, lit(mix(leaf, (20, 40, 70), .22), light), at, int(r * size))
        pygame.draw.circle(s, lit(leaf, light), (at[0] - size // 14, at[1] - size // 12), int(r * size * .8))
        pygame.draw.circle(s, lit(mix(leaf, (255, 255, 230), .35), light), (at[0] - size // 8, at[1] - size // 6), max(1, int(r * size * .34)))


def _wrapped(draw):
    """Draw something near a seam twice more, so the join does not show."""
    for shift in (-WIDE, 0, WIDE):
        draw(shift)


def picture(phase=None, season=None):
    phase, season = phase or clock.phase(), season or clock.season()
    key = phase, season
    if key in _cache:
        return _cache[key]
    top, low, haze, light, orb = HOURS[phase]
    grass, deep, leaf, blossom = SEASONS.get(season, SEASONS["summer"])
    rng = random.Random(21)
    s = pygame.Surface((WIDE, HIGH))
    for y in range(HORIZON + 1):
        pygame.draw.line(s, mix(top, low, (y / HORIZON) ** 1.3), (0, y), (WIDE, y))

    if phase == "night":                        # stars
        for _ in range(420):
            x, y = rng.randrange(WIDE), rng.randrange(HORIZON - 80)
            s.fill(mix((255, 250, 220), top, rng.random() * .6), (x, y, rng.choice((1, 1, 2)), 1))
    sun_y = {"night": 168, "day": 156}.get(phase, HORIZON - 96)       # sun or moon, in a soft ring
    glow = pygame.Surface((240, 240))
    for r in range(120, 0, -6):
        pygame.draw.circle(glow, [int(c * (1 - r / 120) ** 2 * .7) for c in orb], (120, 120), r)
    s.blit(glow, (1140 - 120, sun_y - 120), special_flags=pygame.BLEND_RGB_ADD)
    pygame.draw.circle(s, orb, (1140, sun_y), 24)
    if phase == "night":
        pygame.draw.circle(s, mix(orb, haze, .25), (1148, sun_y - 6), 6)

    # far peaks, fading into the air, snow on the tallest
    for base, tall, tone, step, veil in ((HORIZON - 8, 190, (96, 118, 170), 150, .55),
                                         (HORIZON + 6, 128, (80, 122, 140), 108, .30)):
        points = _ridge(rng, base, tall, step)
        pygame.draw.polygon(s, mix(lit(tone, light), haze, veil), [(0, HIGH), *points, (WIDE, HIGH)])
        for (x0, y0), (x1, y1), (x2, y2) in zip(points, points[1:], points[2:]):
            if y1 < y0 and y1 < y2 and base - y1 > tall * .62:          # a summit
                a, b = .3, .3
                pygame.draw.polygon(s, mix(lit((244, 248, 255), light), haze, veil * .5),
                                    [(x1, y1), (x1 + (x2 - x1) * b, y1 + (y2 - y1) * b), (x1 + 3, y1 + 16),
                                     (x1 - 6, y1 + 10), (x1 - (x1 - x0) * a, y1 + (y0 - y1) * a)])
                pygame.draw.polygon(s, mix(lit(tone, light), haze, veil + .12),
                                    [(x1, y1), (x1 + (x2 - x1), y2), (x1 + (x2 - x1) * .25, base)])

    # the floating isle and its falls
    isle = 1250
    float_layer, over = pygame.Surface((WIDE, HIGH), pygame.SRCALPHA), s
    s = float_layer
    rock, side = mix(lit((146, 120, 150), light), haze, .2), mix(lit((104, 86, 128), light), haze, .2)
    pygame.draw.polygon(s, rock, [(isle - 96, 92), (isle + 96, 92), (isle + 58, 128), (isle + 18, 172),
                                  (isle - 6, 204), (isle - 34, 152), (isle - 70, 124)])
    pygame.draw.polygon(s, side, [(isle + 96, 92), (isle + 58, 128), (isle + 18, 172), (isle - 6, 204), (isle + 14, 130)])
    pygame.draw.ellipse(s, lit(deep, light), (isle - 100, 76, 200, 34))
    pygame.draw.ellipse(s, lit(grass, light), (isle - 96, 74, 192, 26))
    for dx, size in ((-54, 22), (-24, 30), (44, 24)):
        _tree(s, isle + dx, 90, size, blossom if dx == -24 else leaf, light)
    pygame.draw.rect(s, lit((236, 228, 214), light), (isle + 6, 56, 22, 34))        # a little tower
    pygame.draw.polygon(s, lit((214, 96, 110), light), [(isle + 2, 58), (isle + 17, 34), (isle + 32, 58)])
    s.fill((255, 224, 140), (isle + 14, 68, 6, 10))
    for x, wide, far in ((isle - 46, 9, HORIZON + 46), (isle - 33, 3, HORIZON + 20)):
        pygame.draw.polygon(s, mix(lit((214, 240, 255), light), haze, .15),
                            [(x, 100), (x + wide, 100), (x + wide + 9, far), (x - 5, far)])
    for x, y, w in ((isle - 320, 150, 90), (isle + 330, 118, 66)):               # smaller stones adrift
        pygame.draw.polygon(s, rock, [(x, y), (x + w, y), (x + w * .6, y + w * .7)])
        pygame.draw.ellipse(s, lit(grass, light), (x - 4, y - 9, w + 8, 18))

    s = over
    s.blit(float_layer, (0, 62))                # hung where the porch can see it

    # a far castle town on its hill
    def town(dx):
        for x, w, h in ((1900, 26, 44), (1928, 18, 72), (1950, 34, 36), (1988, 16, 58), (2008, 30, 30)):
            pygame.draw.rect(s, mix(lit((232, 222, 214), light), haze, .34), (x + dx, HORIZON - 46 - h, w, h + 40))
            pygame.draw.polygon(s, mix(lit((206, 104, 118), light), haze, .34),
                                [(x + dx - 3, HORIZON - 46 - h), (x + dx + w // 2, HORIZON - 70 - h), (x + dx + w + 3, HORIZON - 46 - h)])
            if phase in ("night", "sunset"):
                s.fill((255, 214, 120), (x + dx + w // 2 - 2, HORIZON - 36 - h, 4, 6))
    _wrapped(town)

    # hills, the lake, and the near meadow
    for base, tall, colour, veil, step in ((HORIZON + 30, 66, deep, .42, 180), (HORIZON + 50, 46, deep, .2, 150)):
        points = _smooth(_ridge(rng, base, tall, step))
        pygame.draw.polygon(s, mix(lit(colour, light), haze, veil), [(0, HIGH), *points, (WIDE, HIGH)])
        for _ in range(70):
            x = rng.randrange(20, WIDE - 20)
            y = points[min(len(points) - 1, int(x / WIDE * (len(points) - 1)))][1]
            _tree(s, x, int(y) + 9, rng.randint(9, 17), mix(rng.choice((leaf, leaf, blossom)), haze, veil), light)
    water = mix(lit((86, 170, 214), light), low, .35)
    pygame.draw.rect(s, water, (0, HORIZON + 46, WIDE, 80))
    pygame.draw.rect(s, mix(water, low, .5), (0, HORIZON + 46, WIDE, 5))
    for _ in range(520):                        # light on the water
        x, y = rng.randrange(WIDE), rng.randrange(HORIZON + 52, HORIZON + 122)
        s.fill(mix(water, orb, rng.uniform(.2, .7)), (x, y, rng.randint(4, 22), 1))
    for y in range(HORIZON + 50, HORIZON + 120, 4):                              # the sun or moon on it
        w = 18 + (y - HORIZON) // 3
        s.fill(mix(water, orb, .55), (1140 - w // 2 + rng.randint(-9, 9), y, w, 2))
    for base, tall, colour, step in ((HORIZON + 138, 42, grass, 220), (HORIZON + 190, 30, deep, 260)):
        points = _smooth(_ridge(rng, base, tall, step))
        pygame.draw.polygon(s, lit(colour, light), [(0, HIGH), *points, (WIDE, HIGH)])
        for x, y in points[::2]:
            s.fill(lit(mix(colour, (255, 255, 220), .25), light), (int(x), int(y) + 1, 14, 3))
    for _ in range(900):                        # wild flowers in the grass
        x, y = rng.randrange(WIDE), rng.randrange(HORIZON + 140, HIGH)
        s.fill(lit(rng.choice((blossom, (255, 240, 150), (240, 246, 255), grass, grass)), light), (x, y, 3, 2))
    for x in (160, 520, 870, 1560, 2260, 2540):
        _tree(s, x, HORIZON + 196 + x % 23, 62 + x % 31, blossom if x % 3 else leaf, light)
    _cache.clear()                              # one hour's view at a time is plenty
    _cache[key] = s
    return s


def draw(s, yaw, horizon, tick):
    """The valley behind everything, turned to face the way you look, with its small movements."""
    view = picture()
    wide, high = s.get_size()
    left = int(yaw / math.tau * WIDE) + 930 - wide // 2
    top = int(horizon) - HORIZON
    s.fill(view.get_at((0, 0)))
    if top + HIGH < high:
        s.fill(view.get_at((5, HIGH - 1)), (0, top + HIGH, wide, high - top - HIGH))
    for x in range(-(left % WIDE), wide, WIDE):
        s.blit(view, (x, top))
    phase, season = clock.phase(), clock.season()
    haze, light = HOURS[phase][2], HOURS[phase][3]
    cloud = mix(lit((255, 255, 255), light), haze, .25)
    for n in range(9):                          # clouds sailing
        x = (n * 331 + tick * (.12 + n % 3 * .05) - left) % WIDE - 160
        y = top + 36 + (n * 47) % 130
        if x < wide:
            for dx, dy, r in ((0, 0, 18), (20, -8, 22), (44, 0, 17), (22, 6, 20)):
                pygame.draw.ellipse(s, cloud, (x + dx - r, y + dy - r // 2, r * 2, r))
    for n in range(5):                          # birds by day, fireflies by night
        if phase == "night":
            continue
        x = (n * 613 + tick * .9 - left) % WIDE
        y = top + 110 + n * 17 + math.sin(tick / 30 + n) * 10
        flap = 4 if tick // 8 % 2 else 1
        pygame.draw.lines(s, (70, 66, 96), False, [(x - 7, y - flap), (x, y), (x + 7, y - flap)])
    for n in range(26):
        x = (n * 211 + math.sin(tick / 50 + n) * 40 - left) % WIDE
        if x >= wide:
            continue
        y = top + HORIZON + 40 + (n * 37) % 170 + math.sin(tick / 23 + n * 2) * 8
        if phase == "night":
            if (tick // 6 + n) % 7 > 1:
                s.fill((214, 250, 130), (x, y, 2, 2))
        else:                                   # petals, leaves or snow on the breeze
            colour = SEASONS.get(season, SEASONS["summer"])[3]
            s.fill(lit(colour, light), (x, (y + tick * .6) % (top + HIGH), 3, 2))
