#!/usr/bin/env python3
"""transcribe.py - faster-whisper transcript of a finished video/audio as SRT (for qa.py round-trip).

    HF_HUB_DISABLE_XET=1 .venv/bin/python studio/pipeline/transcribe.py final.mp4 asr.srt [--lang de]
"""
import os, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main(src, out, lang="de"):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    m = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", device="cpu", compute_type="int8",
                     download_root=os.path.join(ROOT, "models", "whisper"))
    segs, _ = m.transcribe(np.frombuffer(raw, np.float32), language=lang, beam_size=5)

    def ts(x):
        h, r = divmod(x, 3600); mi, s = divmod(r, 60)
        return f"{int(h):02}:{int(mi):02}:{int(s):02},{int((s % 1) * 1000):03}"
    with open(out, "w", encoding="utf-8") as f:
        for i, s in enumerate(segs, 1):
            f.write(f"{i}\n{ts(s.start)} --> {ts(s.end)}\n{s.text.strip()}\n\n")
    print(out)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], a[3] if len(a) > 3 and a[2] == "--lang" else "de")
