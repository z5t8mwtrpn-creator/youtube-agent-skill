#!/usr/bin/env python3
"""qa.py - technical QA for a rendered video, using only ffmpeg/ffprobe and the standard library.

    python3 qa.py final.mp4                                  # all checks, long-form defaults
    python3 qa.py final.mp4 --format short                   # 9:16, 15-180 s
    python3 qa.py final.mp4 --script script.txt --transcript asr.srt   # + pronunciation round-trip
    python3 qa.py final.mp4 --json

Checks: resolution / aspect, frame rate, duration, file size / bitrate, codecs, audio present, audio vs video length,
black frames, frozen frames, silence gaps, integrated loudness (LUFS), true peak (clipping).
With --script and --transcript (an ASR transcript of the finished audio, e.g. from faster-whisper,
as .srt/.vtt/.json/.txt) it computes the word error rate and lists the words the ASR did not hear
as written - the closest an agent that cannot listen gets to a pronunciation check.

WHAT IT DOES NOT DO. It cannot judge whether a voice sounds natural, whether an accent is right,
or whether a frame looks good. Those stay "not checked" until a human listens / a frame is viewed.
Exit code: 0 all PASS, 1 any FAIL, 2 usage error.
"""
import json, os, re, subprocess, sys, unicodedata

FORMATS = {
    "long":  {"w": 1920, "h": 1080, "min": 60,  "max": 7200},
    "short": {"w": 1080, "h": 1920, "min": 15,  "max": 180},
}
LUFS_TARGET, LUFS_TOL, TP_MAX = -14.0, 2.0, -1.0
SILENCE_MAX, BLACK_MAX, FREEZE_MAX, WER_MAX = 1.5, 0.5, 2.0, 0.15


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace")


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path])
    if r.returncode:
        sys.exit(f"ffprobe failed: {r.stderr.strip()}")
    return json.loads(r.stdout)


def ffmpeg_filter(path, vf=None, af=None):
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", path]
    cmd += ["-vf", vf] if vf else ["-vn"]
    cmd += ["-af", af] if af else ["-an"]
    return run(cmd + ["-f", "null", "-"]).stderr


def spans(log, start_key, end_key, until=None):
    """Pairs of start/end times; a span still open at end of file is closed at `until`."""
    out, cur = [], None
    for line in log.splitlines():
        m = re.search(start_key + r":\s*(-?[\d.]+)", line)
        if m:
            cur = float(m.group(1))
        m = re.search(end_key + r":\s*(-?[\d.]+)", line)
        if m and cur is not None:
            out.append((cur, float(m.group(1))))
            cur = None
    if cur is not None and until is not None:
        out.append((cur, until))
    return out


_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def _say(n):
    """English words for 0..999999; four-digit years 1100-2099 read as years (1972 -> nineteen seventy two)."""
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + ("" if n % 10 == 0 else " " + _ONES[n % 10])
    if 1100 <= n <= 2099 and n % 100 != 0 and not 2000 <= n <= 2009:
        return _say(n // 100) + " " + (_say(n % 100) if n % 100 >= 10 else "oh " + _ONES[n % 10])
    if n < 1000:
        return _ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + _say(n % 100))
    if 2000 <= n <= 2009:
        return "two thousand" + ("" if n == 2000 else " " + _ONES[n % 10])
    return _say(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + _say(n % 1000))


def _say_de(n):
    try:
        from num2words import num2words
        if 1100 <= n <= 1999:
            return num2words(n, lang="de", to="year")
        return num2words(n, lang="de")
    except Exception:
        return str(n)


def norm_words(text, numbers=True, lang="en"):
    """Lower-case word list. Digits become English words so "10,000" == "ten thousand" and only
    real misreadings count; roman II/III after 'war' count as two/three."""
    text = unicodedata.normalize("NFKC", text).lower()
    text = re.sub(r"(?<=\d)[,.](?=\d{3})" if lang == "de" else r"(?<=\d),(?=\d{3})", "", text)
    text = re.sub(r"\bwar (ii|iii|i)\b", lambda m: "war " + {"i": "one", "ii": "two", "iii": "three"}[m.group(1)], text)
    text = text.replace("-", " ")
    text = re.sub(r"(?<=\d)\s*km\b", " kilometers", text); text = re.sub(r"(?<=\d)\s*m\b", " meters", text)
    if numbers:
        say = _say_de if lang == "de" else _say
        text = re.sub(r"\d+", lambda m: " " + say(int(m.group())) + " " if int(m.group()) < 10**6 else m.group(), text)
    return re.findall(r"[\w']+", text)


def load_text(path):
    raw = open(path, encoding="utf-8", errors="replace").read()
    if path.endswith(".json"):
        d = json.loads(raw)
        segs = d.get("segments", d if isinstance(d, list) else [])
        return " ".join((s.get("text") or "") for s in segs) if segs else d.get("text", "")
    if path.endswith((".srt", ".vtt")):
        keep = [l for l in raw.splitlines()
                if l.strip() and "-->" not in l and not l.strip().isdigit() and l.strip() != "WEBVTT"]
        return " ".join(keep)
    return raw


def wer(ref, hyp):
    """Levenshtein over words; returns (wer, list of reference words that were not matched)."""
    n, m = len(ref), len(hyp)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i-1][j] + 1, d[i][j-1] + 1, d[i-1][j-1] + (ref[i-1] != hyp[j-1]))
    i, j, missed = n, m, []
    while i > 0 and j > 0:
        if ref[i-1] == hyp[j-1] and d[i][j] == d[i-1][j-1]:
            i, j = i - 1, j - 1
        elif d[i][j] == d[i-1][j-1] + 1:
            missed.append(f"{ref[i-1]}→{hyp[j-1]}"); i, j = i - 1, j - 1
        elif d[i][j] == d[i-1][j] + 1:
            missed.append(f"{ref[i-1]}→∅"); i -= 1
        else:
            j -= 1
    missed += [f"{w}→∅" for w in ref[:i]]
    return (d[n][m] / n if n else 0.0), list(reversed(missed))


def main(argv):
    args = {"format": "long", "json": False, "script": None, "transcript": None, "lang": "en"}
    files, it = [], iter(argv)
    for a in it:
        if a == "--json":
            args["json"] = True
        elif a in ("--format", "--script", "--transcript", "--lang"):
            args[a[2:]] = next(it, None)
        elif a in ("-h", "--help"):
            print(__doc__); return 0
        else:
            files.append(a)
    if len(files) != 1 or args["format"] not in FORMATS or not os.path.exists(files[0]):
        print(__doc__, file=sys.stderr); return 2
    if bool(args["script"]) != bool(args["transcript"]):
        print("--script and --transcript go together", file=sys.stderr); return 2
    path, spec, res = files[0], FORMATS[args["format"]], []

    def add(name, ok, detail):
        res.append({"check": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    info = probe(path)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"].get("duration", 0))

    if not v:
        add("video stream", False, "no video stream"); v = {}
    else:
        w, h = v.get("width"), v.get("height")
        add("resolution", (w, h) == (spec["w"], spec["h"]), f"{w}x{h}, expected {spec['w']}x{spec['h']}")
        num, den = (v.get("avg_frame_rate") or "0/1").split("/")
        fps = float(num) / float(den) if float(den) else 0
        add("frame rate", 23.9 <= fps <= 60.1, f"{fps:.2f} fps")
        add("video codec", v.get("codec_name") == "h264" and v.get("pix_fmt") == "yuv420p",
            f"{v.get('codec_name')} / {v.get('pix_fmt')} (want h264 / yuv420p)")
    add("duration", spec["min"] <= dur <= spec["max"], f"{dur:.1f}s, allowed {spec['min']}-{spec['max']}s")
    size_mb = os.path.getsize(path) / 1e6
    mbps = size_mb * 8 / dur if dur else 0
    add("file size / bitrate", mbps <= 12, f"{size_mb:.1f} MB, {mbps:.1f} Mbit/s (max 12 - bigger files fail to save/upload on phones)")

    if not a:
        add("audio stream", False, "no audio stream")
    else:
        add("audio codec", a.get("codec_name") == "aac" and a.get("sample_rate") in ("48000", "44100"),
            f"{a.get('codec_name')} {a.get('sample_rate')} Hz")
        adur = float(a.get("duration") or dur)
        vdur = float(v.get("duration") or dur)
        add("a/v length", abs(adur - vdur) <= 0.25, f"audio {adur:.2f}s vs video {vdur:.2f}s")

    if v:
        blacks = [s for s in spans(ffmpeg_filter(path, vf="blackdetect=d=0.1:pix_th=0.10"),
                                   "black_start", "black_end", dur) if s[1] - s[0] > BLACK_MAX]
        add("black frames", not blacks, ", ".join(f"{s:.1f}-{e:.1f}s" for s, e in blacks) or "none > %.1fs" % BLACK_MAX)
        freezes = [s for s in spans(ffmpeg_filter(path, vf="freezedetect=n=0.001:d=%s" % FREEZE_MAX),
                                    "freeze_start", "freeze_end", dur)]
        add("frozen frames", not freezes,
            ", ".join(f"{s:.1f}-{e:.1f}s" for s, e in freezes) or "none > %.1fs" % FREEZE_MAX)

    if a:
        log = ffmpeg_filter(path, af=f"silencedetect=n=-45dB:d={SILENCE_MAX},ebur128=peak=true")
        sil = spans(log, "silence_start", "silence_end", dur)
        add("silence gaps", not sil, ", ".join(f"{s:.1f}-{e:.1f}s" for s, e in sil) or "none > %.1fs" % SILENCE_MAX)
        summary = log[log.rfind("Summary:"):] if "Summary:" in log else ""
        m_i = re.search(r"I:\s*(-?[\d.]+|-inf) LUFS", summary)
        m_p = re.search(r"Peak:\s*(-?[\d.]+|-inf) dBFS", summary)
        if m_i and m_i.group(1) != "-inf":
            lufs = float(m_i.group(1))
            add("loudness", abs(lufs - LUFS_TARGET) <= LUFS_TOL, f"{lufs:.1f} LUFS, target {LUFS_TARGET}±{LUFS_TOL}")
        else:
            add("loudness", False, "could not measure (silent?)")
        if m_p and m_p.group(1) != "-inf":
            tp = float(m_p.group(1))
            add("true peak", tp <= TP_MAX, f"{tp:.1f} dBTP, max {TP_MAX}")

    if args["script"]:
        ref = norm_words(load_text(args["script"]), lang=args["lang"])
        hyp = norm_words(load_text(args["transcript"]), lang=args["lang"])
        rate, missed = wer(ref, hyp)
        tail = ref[-6:]
        covered = sum(1 for w in tail if w in hyp[-15:]) >= 4
        add("ending present", covered, "last words of the script are in the audio" if covered else
            f"the end of the script is missing from the video ({' '.join(tail)}) - render cut short?")
        add("pronunciation round-trip", rate <= WER_MAX,
            f"WER {rate:.1%} (max {WER_MAX:.0%}); misheard: {', '.join(missed[:25]) or 'none'}")

    not_checked = ["voice naturalness / accent (needs a human listen)",
                   "visual quality, continuity, subtitle placement (view sample frames)",
                   "facts vs sources"]
    if not args["script"]:
        not_checked.insert(0, "pronunciation round-trip (pass --script and --transcript)")

    failed = any(r["status"] == "FAIL" for r in res)
    if args["json"]:
        print(json.dumps({"file": path, "format": args["format"], "results": res,
                          "not_checked": not_checked, "passed": not failed}, ensure_ascii=False, indent=2))
    else:
        print(f"QA  {path}  ({args['format']})\n")
        for r in res:
            print(f"  {r['status']:4}  {r['check']:<26} {r['detail']}")
        print("\n  NOT CHECKED")
        for n in not_checked:
            print(f"        {n}")
        print(f"\n  {'FAIL - fix and re-render' if failed else 'PASS on every automated check'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
