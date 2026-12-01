#!/usr/bin/env python3
"""sfx.py - synthesised sound-effects track for a story Short (no samples, no licences).

Rule learned the hard way: effects never overlap a word. A whoosh on top of the last consonant
of "mine" made the ASR round-trip hear "mind" - and a listener could too.

    .venv/bin/python studio/pipeline/sfx.py productions/<slug>      # -> audio/sfx.wav

Reads scenes.json + the words file: a soft whoosh on every scene cut, a deep impact on every
"flash" word, a low rumble under every "shake" window.
"""
import json, os, sys, wave
import numpy as np

SR = 48000


def whoosh(rng, dur=0.45):
    n = int(dur * SR); t = np.arange(n) / SR
    x = rng.normal(0, 1, n)
    # sweep a one-pole low-pass from dark to bright and back
    cut = 400 + 5000 * np.sin(np.pi * t / dur) ** 2
    y = np.empty(n); acc = 0.0
    for i in range(n):
        a = np.exp(-2 * np.pi * cut[i] / SR); acc = (1 - a) * x[i] + a * acc; y[i] = acc
    return y * np.sin(np.pi * t / dur) ** 2 * 0.5


def impact(rng, dur=0.9):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 55 * np.exp(-t * 2.5) + 28
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5.0)
    crack = rng.normal(0, 1, n) * np.exp(-t * 18) * 0.5
    return np.tanh((boom + crack) * 1.8) * 0.9


def rumble(rng, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    x = rng.normal(0, 1, n); y = np.empty(n); acc = 0.0; a = np.exp(-2 * np.pi * 120 / SR)
    for i in range(n):
        acc = (1 - a) * x[i] + a * acc; y[i] = acc
    env = np.minimum(1, t / 0.2) * np.minimum(1, (dur - t) / 0.4)
    return y / (np.abs(y).max() + 1e-9) * env * 0.6


def main(prod):
    spec = json.load(open(os.path.join(prod, "scenes.json")))
    words = json.load(open(os.path.join(prod, spec["words"])))["words"]
    dur = words[-1]["end"] + spec.get("tail", 1.2) + 1.0
    track = np.zeros(int(dur * SR)); rng = np.random.default_rng(7)

    def t(ref, edge="start"):
        if isinstance(ref, str) and ref.endswith("e"):
            return words[int(ref[:-1])]["end"]
        return words[int(ref)][edge]

    def add(sig, at, gain):
        s = int(at * SR); e = min(len(track), s + len(sig)); track[s:e] += sig[:e - s] * gain

    hits = [t(i) + 0.16 for sc in spec["scenes"] for i in sc.get("flash", [])]  # never on top of a word end
    for sc in spec["scenes"][1:]:
        cut = words[sc["at"]]["start"]
        gap_start = words[sc["at"] - 1]["end"] + 0.08 if sc["at"] > 0 else 0
        dur = min(0.45, cut + 0.1 - gap_start)  # only inside the pause before the cut, never over a word
        if dur >= 0.18 and all(abs(cut - h) > 0.6 for h in hits):  # an impact already marks this cut
            add(whoosh(rng, dur), gap_start, 0.35)
    for h in hits:
        add(impact(rng), h, 0.55)
        for a, b in sc.get("shake", []):
            add(rumble(rng, t(b, "end") - t(a) + 0.4), t(a), 0.5)
    track = np.clip(track, -1, 1)
    out = os.path.join(prod, "audio", "sfx.wav")
    with wave.open(out, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((track * 32767).astype(np.int16).tobytes())
    print(out)


if __name__ == "__main__":
    main(sys.argv[1].rstrip("/"))
