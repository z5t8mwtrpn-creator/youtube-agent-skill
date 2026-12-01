#!/usr/bin/env python3
"""music.py - original ambient bed, synthesised from scratch (no samples, no licence questions).

    .venv/bin/python studio/pipeline/music.py out.wav --seconds 53 [--seed 1] [--bpm 84]

Slow minor-key chord pad (detuned saws through a soft low-pass) plus a quiet pulse on the beat.
Meant to sit 18-24 dB under the voice; mix.py ducks it further under speech.
"""
import argparse, wave
import numpy as np

SR = 48000
PROGRESSIONS = [  # semitones relative to A2 (110 Hz)
    [[0, 3, 7, 12], [-4, 0, 3, 8], [-7, -3, 0, 5], [-2, 2, 5, 10]],   # Am F Dm G
    [[0, 3, 7, 10], [5, 8, 12, 15], [-2, 2, 5, 9], [3, 7, 10, 14]],
]


def saw(f, t, rng):
    ph = rng.random()
    return 2 * ((f * t + ph) % 1.0) - 1


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):  # one-pole, run twice for 12 dB/oct
        acc = (1 - a) * x[i] + a * acc; y[i] = acc
    z = np.empty_like(y); acc = 0.0
    for i in range(len(y)):
        acc = (1 - a) * y[i] + a * acc; z[i] = acc
    return z


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--seconds", type=float, required=True)
    ap.add_argument("--seed", type=int, default=1); ap.add_argument("--bpm", type=float, default=84)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    prog = PROGRESSIONS[a.seed % len(PROGRESSIONS)]
    n = int(a.seconds * SR); t = np.arange(n) / SR
    bar = 4 * 60 / a.bpm
    pad = np.zeros(n)
    for k in range(int(a.seconds / bar) + 2):
        chord = prog[k % len(prog)]
        s, e = int(k * bar * SR), min(n, int((k + 1.15) * bar * SR))
        if s >= n: break
        tt = t[s:e]; env = np.minimum(1, (tt - tt[0]) / 0.9) * np.minimum(1, (tt[-1] - tt + 1e-3) / 0.9)
        for st in chord:
            f = 110 * 2 ** (st / 12)
            for det in (-0.12, 0.12):
                pad[s:e] += saw(f * 2 ** (det / 12), tt, rng) * env * 0.08
    pad = lowpass(pad, 900)
    beat = 60 / a.bpm
    pulse = np.zeros(n)
    for b in np.arange(0, a.seconds, beat):
        s = int(b * SR); L = min(n - s, int(0.18 * SR))
        tt = np.arange(L) / SR
        pulse[s:s + L] += np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 22) * 0.35
    mix = pad + pulse
    fade = np.minimum(1, np.minimum(t / 1.5, (a.seconds - t) / 2.0))
    mix *= fade / (np.abs(mix).max() + 1e-9) * 0.7
    stereo = np.stack([mix, np.roll(mix, 240)], 1)
    with wave.open(a.out, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((stereo * 32767).astype(np.int16).tobytes())
    print(a.out)


if __name__ == "__main__":
    main()
