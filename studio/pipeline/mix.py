#!/usr/bin/env python3
"""mix.py - voice + music bed -> broadcast-ready mix, then mux with the silent video.

    .venv/bin/python studio/pipeline/mix.py narration.wav music.wav video_only.mp4 final.mp4

Voice: 48 kHz, high-pass 80 Hz, gentle compression. Music: -20 dB and side-chain ducked under the
voice. Two-pass loudnorm to -14 LUFS / -1.5 dBTP. Output: H.264 copy + AAC 192k, +faststart.
"""
import json, re, subprocess, sys


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-2000:])
    return r.stderr


def main(voice, music, video, out):
    graph = ("[0:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=80,"
             "acompressor=threshold=-20dB:ratio=3:attack=5:release=120,asplit[v1][v2];"
             "[1:a]aresample=48000,volume=-20dB[m];"
             "[m][v2]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[md];"
             "[v1][md]amix=inputs=2:duration=longest:normalize=0[mix]")
    log = run(["ffmpeg", "-y", "-i", voice, "-i", music, "-filter_complex",
               graph + ";[mix]loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    m = json.loads(re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", log)[-1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    run(["ffmpeg", "-y", "-i", voice, "-i", music, "-i", video, "-filter_complex",
         graph + f";[mix]{ln},aresample=48000[a]", "-map", "2:v", "-map", "[a]", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", out])
    print(out)


if __name__ == "__main__":
    main(*sys.argv[1:5])
