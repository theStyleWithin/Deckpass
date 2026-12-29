"""Jumping about in third person: a run-up, a high jump if you hold the button, and landing on things.

No pygame screen here, only the sums, so it can be checked by itself. Heights are in the same units
as the room: a table top is TABLE_TOP off the floor.
"""
import array
import math

TABLE_TOP, COUNTER_TOP = 33, 40
TOP_SPEED, SPEED_UP, SLOW_DOWN, AIR = 5.4, 1.1, 1.5, .55    # a frame; AIR is how much you can steer in a jump
RUNNING = 45                    # frames of running before the faster pace
SPRINT = 7.0
JUMPS = (11.4, 12.6, 14.0)      # each jump made straight after the last goes higher
GRAVITY_RISING, GRAVITY_LET_GO, GRAVITY_FALLING = .8, 2.2, 1.45
ALWAYS_RISE = 3                 # frames that lift fully, so the shortest tap still clears a table
COYOTE = 4                      # frames after walking off an edge when you may still jump
EARLY = 5                       # a press this soon before landing still counts
CHAIN = 8                       # frames after landing in which the next jump counts as "straight after"
STEP = 4                        # this much of a ledge you simply walk up


class Hopper:
    def __init__(self):
        self.reset()

    def reset(self):
        self.up = self.rise = 0.0           # height of your feet, and how fast it is changing
        self.vx = self.vz = 0.0
        self.air = False
        self.since_ground = self.since_land = 99
        self.asked = 99                     # frames since jump was pressed
        self.count = self.aloft = self.run = 0
        self.squash = 0                     # frames of the little crouch on landing

    def press(self):
        self.asked = 0

    def bounce(self, holding):
        """Off somebody's head: up again, higher if you are holding the button."""
        self.rise, self.air = 12.0 if holding else 8.0, True
        self.aloft, self.asked, self.since_ground, self.since_land, self.squash = 0, 99, 99, 99, 0

    def steer(self, dx, dz):
        """Pick up speed towards (dx, dz), each -1 to 1; slide to a stop when let go."""
        pushing = math.hypot(dx, dz)
        if pushing > 1:
            dx, dz = dx / pushing, dz / pushing
        self.run = self.run + 1 if pushing > .9 else 0
        top = SPRINT if self.run > RUNNING else TOP_SPEED
        grip = (SPEED_UP if pushing else SLOW_DOWN) * (AIR if self.air else 1)
        ax, az = dx * top - self.vx, dz * top - self.vz
        far = math.hypot(ax, az)
        if far > grip:
            ax, az = ax / far * grip, az / far * grip
        self.vx, self.vz = self.vx + ax, self.vz + az

    def step(self, ground, holding):
        """One frame up or down. ground: the height under you. Says "jump" or "land" when one happens."""
        event = None
        self.asked += 1
        self.since_land += 1
        self.squash = max(0, self.squash - 1)
        if not self.air and self.up > ground:           # walked off an edge
            self.air, self.rise = True, 0.0
        self.since_ground = 0 if not self.air else self.since_ground + 1
        if self.asked <= EARLY and (not self.air or self.since_ground <= COYOTE and self.rise <= 0):
            self.count = (self.count + 1) % len(JUMPS) if self.since_land <= CHAIN else 0
            self.rise, self.air, self.asked, self.since_ground, self.aloft = JUMPS[self.count], True, 99, 99, 0
            self.squash = 0
            event = "jump"
        if self.air:
            self.up += self.rise
            self.aloft += 1
            if self.rise > 0:
                self.rise -= GRAVITY_RISING if holding or self.aloft <= ALWAYS_RISE else GRAVITY_LET_GO
            else:
                self.rise -= GRAVITY_FALLING
            if self.up <= ground and self.rise <= 0:
                self.up, self.rise, self.air = ground, 0.0, False
                self.since_land, self.squash = 0, 4
                event = event or "land"
        else:
            self.up = ground
        return event


def squeak(rate=44100, channels=2):
    """The sound of a bounced head: a quick falling squeak."""
    out, phase, long = array.array("h"), 0.0, int(rate * .12)
    for n in range(long):
        t = n / long
        phase += (760 - 480 * t) / rate
        wave = math.sin(math.tau * phase + 1.6 * math.sin(math.tau * phase * .5))
        out.extend([int(wave * min(1, n / (rate * .004)) * (1 - t) ** 1.4 * 4000)] * channels)
    return out


def boing(count=0, rate=44100, channels=2):
    """The jump's sound, made in code: a soft rising bloop, a little higher for each jump in a row."""
    out, phase, long = array.array("h"), 0.0, int(rate * .14)
    for n in range(long):
        t = n / long
        phase += (300 + 80 * count + 260 * math.sin(t * math.pi / 2)) / rate
        wave = math.sin(math.tau * phase) + .25 * math.sin(math.tau * 2 * phase)
        out.extend([int(wave * min(1, n / (rate * .006)) * (1 - t) ** 1.6 * 4200)] * channels)
    return out


def purr(rate=44100, channels=2):
    """A contented rumble: a low hum fluttering, breathing in and out twice."""
    out, long = array.array("h"), int(rate * 2.4)
    for n in range(long):
        t = n / rate
        flutter = max(0.0, math.sin(math.tau * 26 * t)) ** 2
        hum = math.sin(math.tau * 52 * t) + .6 * math.sin(math.tau * 104 * t) + .35 * math.sin(math.tau * 208 * t)
        breath = .25 + .75 * abs(math.sin(math.pi * t / 1.2))
        ends = min(1.0, t * 8, (long - n) / rate * 4)
        out.extend([int(max(-1.0, min(1.0, hum * flutter * breath * ends / 1.6)) * 9000)] * channels)
    return out


def meow(rate=44100, channels=2):
    """One small hello: the pitch rises and falls, the mouth opening and closing on it."""
    out, long, turn = array.array("h"), int(rate * .65), 0.0
    for n in range(long):
        k = n / long
        turn += math.tau * (520 + 330 * math.sin(math.pi * min(1.0, k * 1.35)) - 120 * k) / rate
        wide = math.sin(math.pi * k)
        wave = math.sin(turn) + .55 * wide * math.sin(2 * turn) + .4 * wide ** 2 * math.sin(3 * turn) + .15 * math.sin(5 * turn) * wide
        out.extend([int(max(-1.0, min(1.0, wave * min(1.0, k * 14, (1 - k) * 4) / 1.9)) * 7500)] * channels)
    return out


def ring(rate=44100, channels=2):
    """A little brass table bell: two bright strikes that hang in the air."""
    out, long = array.array("h"), int(rate * 1.1)
    for n in range(long):
        wave = 0.0
        for start, loud in ((0.0, 1.0), (.17, .8)):
            t = n / rate - start
            if t >= 0:
                for pitch, part, fade in ((2093, 1.0, .34), (4190, .35, .18), (5610, .18, .09)):
                    wave += loud * part * math.sin(math.tau * pitch * t) * math.exp(-t / fade) * min(1.0, t * 800)
        out.extend([int(max(-1.0, min(1.0, wave / 2.6)) * 7000)] * channels)
    return out
