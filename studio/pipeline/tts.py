#!/usr/bin/env python3
"""tts.py - narrate segments.json with the studio voice, one WAV per segment, plus timings.

    .venv/bin/python studio/pipeline/tts.py productions/<slug>/segments.json

Writes <slug>/audio/<id>.wav, <slug>/audio/narration.wav (all segments with fixed pauses) and
<slug>/audio/timings.json: per segment start/end in seconds and per sentence start/end (from
synthesising sentence by sentence), which the renderer uses for scene cuts and captions.
Voice and settings come from studio/voice-profile.json.
"""
import json, os, re, sys, wave
import numpy as np
from piper import PiperVoice, SynthesisConfig

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def main(seg_path):
    prof = json.load(open(os.path.join(ROOT, "studio", "voice-profile.json")))
    voice = PiperVoice.load(os.path.join(ROOT, prof["model"]))
    cfg = SynthesisConfig(length_scale=prof.get("length_scale", 1.0),
                          noise_scale=prof.get("noise_scale"), noise_w_scale=prof.get("noise_w_scale"))
    sr = voice.config.sample_rate
    out_dir = os.path.join(os.path.dirname(seg_path), "audio")
    os.makedirs(out_dir, exist_ok=True)
    sent_pause = np.zeros(int(sr * prof.get("sentence_pause", 0.25)), np.int16)
    seg_pause = np.zeros(int(sr * prof.get("segment_pause", 0.35)), np.int16)
    lexicon = prof.get("pronunciations", {})

    full, t, timings = [], 0.0, []
    for seg in json.load(open(seg_path, encoding="utf-8")):
        seg_start, sents = t, []
        for s in sentences(seg["text"]):
            spoken = s
            for word, say in lexicon.items():
                spoken = re.sub(rf"\b{re.escape(word)}\b", say, spoken)
            pcm = np.concatenate([np.frombuffer(c.audio_int16_bytes, np.int16)
                                  for c in voice.synthesize(spoken, syn_config=cfg)])
            dur = len(pcm) / sr
            sents.append({"text": s, "start": round(t, 3), "end": round(t + dur, 3)})
            full += [pcm, sent_pause]
            t += dur + len(sent_pause) / sr
        full.append(seg_pause)
        t += len(seg_pause) / sr
        timings.append({"id": seg["id"], "start": round(seg_start, 3), "end": round(t, 3), "sentences": sents})

    audio = np.concatenate(full)
    with wave.open(os.path.join(out_dir, "narration.wav"), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(audio.tobytes())
    json.dump({"sample_rate": sr, "duration": round(len(audio) / sr, 3), "segments": timings},
              open(os.path.join(out_dir, "timings.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"narration {len(audio)/sr:.1f}s, {len(timings)} segments -> {out_dir}")


if __name__ == "__main__":
    main(sys.argv[1])
