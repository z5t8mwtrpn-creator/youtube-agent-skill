#!/usr/bin/env python3
"""words.py - word-level timestamps for a narration file (faster-whisper), plus WER vs the script.

    HF_HUB_DISABLE_XET=1 .venv/bin/python studio/pipeline/words.py voice.mp3 script.txt out.json [--lang en]
"""
import json, os, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "skills", "yt-studio"))
from qa import norm_words, wer  # noqa: E402


def main(audio, script, out, lang="en"):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", audio, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    m = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", device="cpu", compute_type="int8",
                     download_root=os.path.join(ROOT, "models", "whisper"))
    segs, _ = m.transcribe(np.frombuffer(raw, np.float32), language=lang, beam_size=5, word_timestamps=True)
    # no initial_prompt: feeding the script biases the ASR (it invented a second "twenty-eight")
    # and hides real pronunciation errors from the WER.
    words = [{"w": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)}
             for s in segs for w in s.words]
    hyp = " ".join(w["w"] for w in words)
    rate, missed = wer(norm_words(open(script, encoding="utf-8").read(), lang=lang), norm_words(hyp, lang=lang))
    json.dump({"audio": audio, "wer": rate, "misheard": missed, "words": words}, open(out, "w"), indent=1)
    print(f"{audio}: WER {rate:.1%}  misheard: {', '.join(missed) or '-'}  ({len(words)} words, ends {words[-1]['end']:.1f}s)")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], a[2], a[4] if len(a) > 4 and a[3] == "--lang" else "en")
