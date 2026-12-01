#!/usr/bin/env python3
"""mix.py - voice + music bed (+ optional sfx) -> broadcast-ready mix, then mux with the silent video.

    .venv/bin/python studio/pipeline/mix.py narration.wav music.wav video_only.mp4 final.mp4 [sfx.wav]

Voice: 48 kHz, high-pass 80 Hz, gentle compression. Music: -24 dB (was -20: a chord swell hid "One week") and side-chain ducked under the
voice. Fast limiter, two-pass loudnorm to -14 LUFS, then a 4x-oversampled limiter at -3 dBFS so
inter-sample peaks and AAC overshoot stay under -1 dBTP (a loud voice once ended at +4.3 dBTP). Output: H.264 copy + AAC 192k, +faststart.
"""
import json, re, subprocess, sys


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-2000:])
    return r.stderr


def main(voice, music, video, out, sfx=None):
    graph = ("[0:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=80,"
             "acompressor=threshold=-20dB:ratio=3:attack=5:release=120,apad=pad_dur=4,asplit[v1][v2];"
             "[1:a]aresample=48000,volume=-24dB[m];"
             "[m][v2]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[md];"
             "[v1][md]amix=inputs=2:duration=longest:normalize=0[mix]")
    inputs = ["-i", voice, "-i", music]
    if sfx:
        inputs += ["-i", sfx]
        graph = (graph.replace("asplit[v1][v2]", "asplit=3[v1][v2][v3]").replace("[mix]", "[vm]")
                 + ";[2:a]aresample=48000,aformat=channel_layouts=stereo,volume=-9dB[fx0];"
                 "[fx0][v3]sidechaincompress=threshold=0.05:ratio=4:attack=10:release=250[fx];"
                 "[vm][fx]amix=inputs=2:duration=first:normalize=0[mix]")
    vidx = len(inputs) // 2
    log = run(["ffmpeg", "-y", *inputs, "-filter_complex",
               graph + ";[mix]alimiter=limit=0.5:attack=1:release=60:level=false,loudnorm=I=-14:TP=-2:LRA=11:print_format=json", "-f", "null", "-"])
    m = json.loads(re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", log)[-1])
    ln = (f"loudnorm=I=-14:TP=-2:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    run(["ffmpeg", "-y", *inputs, "-i", video, "-filter_complex",
         graph + f";[mix]alimiter=limit=0.5:attack=1:release=60:level=false,{ln},"
         "aresample=192000,alimiter=limit=0.6:attack=0.1:release=40:level=false,aresample=48000[a]", "-map", f"{vidx}:v", "-map", "[a]", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", out])
    print(out)


if __name__ == "__main__":
    main(*sys.argv[1:6])
