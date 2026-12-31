#!/usr/bin/env python3
"""Make the porch's sounds of nature, assets/hd/nature_*.ogg. Needs numpy and ffmpeg.

All synthesized here, no recordings. Each is its own seamless loop, and the game mixes the ones
that suit the hour and the season. Only needed when the sounds change.
"""
import subprocess
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent.parent / "assets" / "hd"
RATE, LOOP = 32000, 24
N = RATE * LOOP


def band(rng, low, high):
    """Noise between two pitches, made as a circle so that its end runs into its start."""
    f = np.fft.rfftfreq(N, 1 / RATE)
    shape = 1 / (1 + (low / np.maximum(f, 1)) ** 6) / (1 + (f / high) ** 6)
    out = np.fft.irfft(shape * np.exp(2j * np.pi * rng.random(len(f))), N)
    return out / np.sqrt(np.mean(out ** 2))


def place(out, rng, sound, at, loud=1.0, pan=None):
    """Put a sound in, somewhere between the ears, wrapping round the join."""
    pan = rng.uniform(.15, .85) if pan is None else pan
    where = (int(at * RATE) + np.arange(len(sound))) % N
    out[where, 0] += sound * loud * np.cos(pan * np.pi / 2)
    out[where, 1] += sound * loud * np.sin(pan * np.pi / 2)


def note(f0, f1, long, soft=.012, partials=(1,), wobble=0.0, speed=30):
    """A whistled or croaked note sliding from one pitch to another."""
    t = np.arange(int(long * RATE)) / RATE
    pitch = f0 + (f1 - f0) * t / long + wobble * np.sin(2 * np.pi * speed * t)
    phase = 2 * np.pi * np.cumsum(pitch) / RATE
    wave = sum(a * np.sin((n + 1) * phase) for n, a in enumerate(partials))
    return wave * np.minimum(1, t / soft) * np.minimum(1, (long - t) / soft)


def birds(rng, out):
    for singer in range(6):                       # each bird has its own phrase and perch
        pan, base = rng.uniform(.05, .95), rng.uniform(2200, 4600)
        phrase = [(base * rng.uniform(.75, 1.35), base * rng.uniform(.75, 1.35), rng.uniform(.04, .16), rng.uniform(.01, .09))
                  for _ in range(rng.integers(3, 8))]
        loud, at = rng.uniform(.25, 1.0), rng.uniform(0, LOOP)
        for _ in range(rng.integers(3, 6)):
            for f0, f1, long, gap in phrase:
                place(out, rng, note(f0, f1, long, .008, (1, .12), rng.choice((0, 90)), 38), at, loud, pan)
                at += long + gap
            at += rng.uniform(2.5, 7)


def crickets(rng, out):
    for chirper in range(9):
        pan, pitch, loud = rng.uniform(0, 1), rng.uniform(3800, 5200), rng.uniform(.15, 1.0)
        every, at = LOOP / rng.integers(22, 40), rng.uniform(0, 1)
        pulse = note(pitch, pitch, .018, .004)
        while at < LOOP - 1e-6 + 1:
            for k in range(3):
                place(out, rng, pulse, at + k * .032, loud, pan)
            at += every
            if at >= LOOP:
                break


def cicadas(rng, out):
    t = np.arange(N) / RATE
    for side in (0, 1):
        for n, pitch in enumerate((4100, 5300, 6400)):
            swell = .5 + .5 * np.sin(2 * np.pi * (n + 2 + side) / LOOP * t + rng.uniform(0, 6))
            buzz = .55 + .45 * np.sin(2 * np.pi * (31 + n * 9) * t)
            out[:, side] += band(rng, pitch * .93, pitch * 1.07) * swell ** 2 * buzz * .3


def frogs(rng, out):
    for frog in range(7):
        pan, pitch, loud = rng.uniform(0, 1), rng.uniform(260, 900), rng.uniform(.25, 1.0)
        at = rng.uniform(0, 3)
        croak = note(pitch, pitch * 1.18, rng.uniform(.09, .2), .01, (1, .6, .35, .2))
        croak = croak * (.5 + .5 * np.sign(np.sin(2 * np.pi * rng.uniform(34, 55) * np.arange(len(croak)) / RATE)))
        while at < LOOP:
            for k in range(rng.integers(1, 4)):
                place(out, rng, croak, at + k * (len(croak) / RATE + .08), loud, pan)
            at += rng.uniform(1.2, 4.5)


def owl(rng, out):
    for at, pan, pitch, loud in ((2.0, .25, 390, 1.0), (10.5, .8, 340, .55), (17.0, .3, 390, .8)):
        for delay, long, bend in ((0, .28, 1.0), (.45, .14, 1.03), (.66, .14, 1.03), (.9, .55, .94)):
            place(out, rng, note(pitch, pitch * bend, long, .06, (1, .15), 4, 7), at + delay, loud, pan)


def wind(rng, out):
    t = np.arange(N) / RATE
    for side in (0, 1):
        gust = .55 + .3 * np.sin(2 * np.pi * 2 / LOOP * t + side) + .15 * np.sin(2 * np.pi * 5 / LOOP * t + 2 * side)
        whistle = np.clip(np.sin(2 * np.pi * 3 / LOOP * t + side * 1.7), 0, 1) ** 3
        out[:, side] += band(rng, 90, 520) * gust + band(rng, 620, 760) * whistle * .16 + band(rng, 1500, 4000) * gust ** 3 * .05


def rain(rng, out):
    for side in (0, 1):
        out[:, side] += band(rng, 900, 6500) * .5 + band(rng, 200, 900) * .25
    for _ in range(1400):                       # drops you can tell apart, on the porch boards
        pitch = rng.uniform(900, 3200)
        drop = note(pitch, pitch * .6, .02, .001) * np.exp(-np.arange(int(.02 * RATE)) / (.004 * RATE))
        place(out, rng, drop, rng.uniform(0, LOOP), rng.random() ** 3 * 5)


def ice(rng, out):
    for _ in range(9):                          # the frozen lake ticking and groaning
        at, pan, loud = rng.uniform(0, LOOP), rng.uniform(.2, .8), rng.uniform(.3, 1.0)
        start = rng.uniform(900, 2600)
        ping = note(start, start * .18, rng.uniform(.25, .6), .002, (1, .3))
        ping *= np.exp(-np.arange(len(ping)) / (len(ping) / 5))
        place(out, rng, ping, at, loud, pan)
        place(out, rng, ping, at + .11, loud * .3, 1 - pan)


# name: (how it is made, how loud the loop is kept)
SOUNDS = {"birds": (birds, .07), "crickets": (crickets, .06), "cicadas": (cicadas, .05), "frogs": (frogs, .06),
          "owl": (owl, .05), "wind": (wind, .10), "rain": (rain, .10), "ice": (ice, .03)}


def main():
    for n, (name, (make, level)) in enumerate(SOUNDS.items()):
        out = np.zeros((N, 2))
        make(np.random.default_rng(100 + n), out)
        out *= level / np.sqrt(np.mean(out ** 2))
        pcm = (np.tanh(out) * 32000).astype("<i2").tobytes()
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(RATE), "-ac", "2", "-i", "-",
                        "-c:a", "libvorbis", "-q:a", "2", str(OUT / f"nature_{name}.ogg")], input=pcm, check=True)
        print("made", name)


if __name__ == "__main__":
    main()
