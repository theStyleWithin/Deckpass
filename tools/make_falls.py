#!/usr/bin/env python3
"""Make the porch waterfall, assets/hd/waterfall.ogg. Needs numpy, scipy and ffmpeg.

Built up the way the real thing is: the roar of the plunge pool, the pour, spray, thousands of
little splashes and bubbles, and the stream talking to itself, each side its own so it sounds wide.
It loops without a join. Only needed when the sound changes.
"""
import subprocess
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent.parent / "assets" / "hd" / "waterfall.ogg"
RATE, LOOP = 44100, 30
N = RATE * LOOP


def band(rng, low, high, tilt=0.0):
    """Noise between two pitches, made as a circle so that its end runs into its start."""
    f = np.fft.rfftfreq(N, 1 / RATE)
    shape = 1 / (1 + (low / np.maximum(f, 1)) ** 4) / (1 + (f / high) ** 4)
    shape *= (np.maximum(f, 40) / 1000) ** -tilt
    out = np.fft.irfft(shape * np.exp(2j * np.pi * rng.random(len(f))), N)
    return out / np.sqrt(np.mean(out ** 2))


def wobble(rng, fastest, depth):
    """Gentle unevenness: water never pours the same twice."""
    return np.maximum(0, 1 + depth * band(rng, .1, fastest))


def bubbles(rng, per_second, low, high, long):
    """Plinks and gurgles: each a small bubble ringing and rising in pitch as it bursts."""
    out = np.zeros(N)
    for _ in range(per_second * LOOP):
        pitch = low * (high / low) ** rng.random()
        t = np.arange(int(RATE * long * rng.uniform(.5, 1.6))) / RATE
        ring = np.sin(2 * np.pi * (pitch * t + pitch * rng.uniform(1, 9) * t * t))
        ring *= np.minimum(1, t * 900) * np.exp(-t / (t[-1] / 4))
        start = rng.integers(N)
        out[(start + np.arange(len(t))) % N] += ring * rng.random() ** 2
    return out / np.sqrt(np.mean(out ** 2))


def side(seed, shared):
    rng = np.random.default_rng(seed)
    roar = band(rng, 45, 320, .55) * wobble(rng, 1.5, .10)
    pour = band(rng, 250, 2600, .45) * wobble(rng, 9, .16)
    spray = band(rng, 2500, 8000, .35) * wobble(rng, 25, .25)
    splash = band(rng, 700, 4200, .2) * np.maximum(0, band(rng, 3, 38)) ** 2
    return (.62 * shared + .50 * roar + .62 * pour + .17 * spray + .09 * splash
            + .17 * bubbles(rng, 90, 420, 1900, .035) + .11 * bubbles(rng, 14, 180, 520, .09))


def main():
    shared = band(np.random.default_rng(1), 40, 900, .6)      # the middle of it, heard by both ears
    stereo = np.stack([side(2, shared), side(3, shared)], axis=1)
    f = np.fft.rfftfreq(N, 1 / RATE)
    far = 1 / np.sqrt(1 + (f / 5200) ** 2)                    # the air takes the edge off at a distance
    stereo = np.fft.irfft(np.fft.rfft(stereo, axis=0) * far[:, None], N, axis=0)
    stereo *= .17 / np.sqrt(np.mean(stereo ** 2))
    pcm = (np.tanh(stereo) * 32000).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(RATE), "-ac", "2", "-i", "-",
                    "-c:a", "libvorbis", "-q:a", "4", str(OUT)], input=pcm, check=True)


if __name__ == "__main__":
    main()
