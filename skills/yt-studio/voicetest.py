#!/usr/bin/env python3
"""voicetest.py - render one test text with several Piper voices and rank them by ASR round-trip.

    .venv/bin/python skills/yt-studio/voicetest.py models/piper/*.onnx --out studio/voicetest
    .venv/bin/python skills/yt-studio/voicetest.py models/piper/de_DE-thorsten-high.onnx --text my.txt

For every voice: synthesise -> transcribe with faster-whisper -> word error rate against the text,
the words that came back wrong, speaking rate and loudness. A low WER means the words are
intelligible and pronounced as written. It does NOT prove the voice sounds natural or has no
accent: the WAVs are written so a human can listen, and the report says so.

Needs: piper-tts, faster-whisper (pip, in the project .venv) and ffmpeg. Set HF_HUB_DISABLE_XET=1
if the network only allows the plain Hugging Face CDN.
"""
import argparse, json, os, re, subprocess, sys, time, wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qa import norm_words, wer  # noqa: E402

DEFAULT_TEXT = (
    "Warum liegt eigentlich mitten im Bodensee keine Grenze? "
    "Deutschland, Österreich und die Schweiz teilen sich den See seit über hundert Jahren, "
    "ohne sich je auf eine Linie geeinigt zu haben. "
    "Am 14. März 1879 wurde Albert Einstein in Ulm geboren, rund 70 Kilometer nördlich davon. "
    "Heute leben am Ufer etwa 1,5 Millionen Menschen. "
    "Klingt nach einem Detail? Für Fischer, Fähren und sogar für Smartphone-Netze ist es das nicht."
)


def synth(onnx, text, out_wav, length_scale=None):
    from piper import PiperVoice, SynthesisConfig
    voice = PiperVoice.load(onnx)
    cfg = SynthesisConfig(length_scale=length_scale) if length_scale else None
    with wave.open(out_wav, "wb") as wf:
        voice.synthesize_wav(text, wf, syn_config=cfg)


def pcm16k(path):
    """Decode with ffmpeg to 16 kHz mono float32 (avoids PyAV version issues in faster-whisper)."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def loudness(path):
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    s = log[log.rfind("Summary:"):]
    i = re.search(r"I:\s*(-?[\d.]+) LUFS", s)
    p = re.search(r"Peak:\s*(-?[\d.]+) dBFS", s)
    return (float(i.group(1)) if i else None, float(p.group(1)) if p else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("voices", nargs="+")
    ap.add_argument("--text", help="file with the test text (default: built-in German text)")
    ap.add_argument("--out", default="voicetest")
    ap.add_argument("--whisper", default="mobiuslabsgmbh/faster-whisper-large-v3-turbo")
    ap.add_argument("--whisper-dir", default="models/whisper")
    ap.add_argument("--lang", default="de")
    ap.add_argument("--length-scale", type=float, default=None, help=">1 slower, <1 faster")
    a = ap.parse_args()

    text = open(a.text, encoding="utf-8").read().strip() if a.text else DEFAULT_TEXT
    os.makedirs(a.out, exist_ok=True)
    from faster_whisper import WhisperModel
    asr = WhisperModel(a.whisper, device="cpu", compute_type="int8", download_root=a.whisper_dir)

    rows = []
    for onnx in a.voices:
        name = os.path.basename(onnx).replace(".onnx", "")
        print(f"... {name}", file=sys.stderr)
        wav = os.path.join(a.out, name + ".wav")
        t = time.time()
        synth(onnx, text, wav, a.length_scale)
        synth_s = time.time() - t
        segs, _ = asr.transcribe(pcm16k(wav), language=a.lang, beam_size=5, vad_filter=False)
        hyp = " ".join(s.text.strip() for s in segs)
        rate, missed = wer(norm_words(text), norm_words(hyp))
        with wave.open(wav) as wf:
            dur = wf.getnframes() / wf.getframerate()
        lufs, peak = loudness(wav)
        rows.append({"voice": name, "wav": wav, "wer": round(rate, 4), "misheard": missed,
                     "words_per_min": round(len(norm_words(text)) / dur * 60), "seconds": round(dur, 1),
                     "lufs": lufs, "peak_dbfs": peak, "synth_seconds": round(synth_s, 1), "asr_text": hyp})

    rows.sort(key=lambda r: r["wer"])
    with open(os.path.join(a.out, "report.json"), "w", encoding="utf-8") as f:
        json.dump({"text": text, "results": rows,
                   "not_checked": "naturalness and accent - a human has to listen to the WAVs"},
                  f, ensure_ascii=False, indent=2)
    print(f"{'voice':<34}{'WER':>7}{'wpm':>6}{'LUFS':>7}{'peak':>7}  misheard")
    for r in rows:
        print(f"{r['voice']:<34}{r['wer']:>7.1%}{r['words_per_min']:>6}{r['lufs'] or 0:>7.1f}"
              f"{r['peak_dbfs'] or 0:>7.1f}  {', '.join(r['misheard'][:8]) or '-'}")
    print(f"\nWAVs + report.json in {a.out}/  -  naturalness/accent NOT checked (needs a human listen)")


if __name__ == "__main__":
    main()
