#!/usr/bin/env python3
"""cut_sfx.py - soft whoosh on every scene cut of a clean render.py, placed in the pause (never on a word).

    .venv/bin/python studio/pipeline/cut_sfx.py productions/<slug>      # -> audio/sfx.wav
"""
import importlib.util, json, os, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sfx import whoosh, SR  # noqa: E402

GAIN = 0.16


def main(prod):
    spec = importlib.util.spec_from_file_location("r", os.path.join(prod, "render.py"))
    r = importlib.util.module_from_spec(spec); sys.argv = ["x"]; spec.loader.exec_module(r)
    words = r.WORDS
    out = np.zeros(int((r.DUR + 1) * SR)); rng = np.random.default_rng(3)
    for ct in r.CUTS:
        prev_end = max([w["end"] for w in words if w["end"] <= ct + 0.1] or [0])
        nxt = min([w["start"] for w in words if w["start"] >= ct - 0.1] or [ct + 0.4])
        gap = nxt - prev_end
        dur = min(0.45, max(0.18, gap))
        s = whoosh(rng, dur) * GAIN * (1.0 if gap >= 0.18 else 0.6)
        i = int(max(prev_end, nxt - dur) * SR)
        out[i:i + len(s)] += s[:len(out) - i]
    pcm = (np.clip(out, -1, 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(prod, "audio", "sfx.wav"), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes(pcm.tobytes())
    print("sfx.wav", len(r.CUTS), "whooshes")


if __name__ == "__main__":
    main(sys.argv[1])
