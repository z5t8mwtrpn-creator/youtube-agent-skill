#!/usr/bin/env python3
"""Render 'Der See ohne Grenze' (Short, 1080x1920, 30 fps) from timings.json + map bases.

    .venv/bin/python productions/2026-12-01-bodensee-ohne-grenze/render.py [--preview SECONDS ...]
"""
import json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageChops, ImageFilter  # noqa: E402
import mapkit as mk  # noqa: E402
from captions import caption_chunks, draw_caption  # noqa: E402

SIZE, FPS = (1080, 1920), 30
C = os.path.join(HERE, "cache") + "/"
WIDE = mk.Base(1.0, 43.0, 18.0, 52.5, 230, "i", C + "wide")
CLOSE = mk.Base(8.2, 46.75, 10.5, 48.55, 1150, "f", C + "close")

CAM_WIDE = (9.4, 47.6, mk.R * math.radians(6.8))
CAM_LAKE = (9.33, 47.63, mk.R * math.radians(0.98))
CAM_WEST = (9.08, 47.68, mk.R * math.radians(0.62))
CAM_OUT = (9.33, 47.62, mk.R * math.radians(1.35))

# main basin of the Obersee (without Ueberlinger See and Untersee); clipped to the lake mask
OBERSEE = [(9.205, 47.655), (9.25, 47.695), (9.30, 47.74), (9.90, 47.74), (9.90, 47.40), (9.205, 47.40)]
UNTERSEE = [(8.80, 47.60), (9.20, 47.60), (9.20, 47.672), (9.175, 47.685), (9.08, 47.70), (9.05, 47.76),
            (8.80, 47.76)]  # Untersee + Seerhein + Konstanzer Trichter, not the Ueberlinger See
OBERSEE_M = CLOSE.poly_mask(OBERSEE)
UNTERSEE_M = CLOSE.poly_mask(UNTERSEE)
LAKE_BORDERS = Image.fromarray(np.minimum(np.asarray(CLOSE.layers["borders"].getchannel("A")),
                                          np.asarray(OBERSEE_M)), "L").filter(ImageFilter.MaxFilter(7))

timings = json.load(open(os.path.join(HERE, "audio", "timings.json"), encoding="utf-8"))
SEG = {s["id"]: s for s in timings["segments"]}
DUR = timings["duration"] + 0.6
CHUNKS = caption_chunks(timings)

F_TOP = mk.font(92)
F_PILL = mk.font(46, "ExtraBold")
F_SMALL = mk.font(30, "SemiBold")
F_Q = mk.font(300)


def seg_t(name, t):
    s = SEG[name]
    return (t - s["start"]) / max(0.01, s["end"] - s["start"])


def sent_start(name, i):
    return SEG[name]["sentences"][i]["start"]


def active(t):
    for s in timings["segments"]:
        if s["start"] <= t < s["end"]:
            return s["id"]
    return timings["segments"][-1]["id"]


def camera(t, seg):
    if seg == "hook":
        return mk.lerp_cam(CAM_WIDE, CAM_LAKE, (t - 0.4) / (SEG["hook"]["end"] - 1.2))
    if seg == "vertrag":
        return mk.lerp_cam(CAM_LAKE, CAM_WEST, seg_t("vertrag", t) * 2.5)
    if seg == "at":
        return mk.lerp_cam(CAM_WEST, CAM_LAKE, seg_t("at", t) * 2.5)
    if seg == "loop":
        return mk.lerp_cam(CAM_LAKE, CAM_OUT, seg_t("loop", t))
    # gentle drift so the map never sits dead still
    d = 0.004 * math.sin(t * 0.35)
    return (CAM_LAKE[0] + d, CAM_LAKE[1], CAM_LAKE[2] * (1 - 0.01 * math.sin(t * 0.2)))


def tint(frame, mask_view, color, alpha):
    layer = Image.new("RGBA", SIZE, color)
    layer.putalpha(mask_view.point(lambda v: int(v * alpha)))
    frame.alpha_composite(layer)


def stripes(size, colors, width=34, offset=0):
    w, h = size
    y, x = np.mgrid[0:h, 0:w]
    idx = (((x + y + int(offset)) // width) % len(colors))
    pal = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in colors], np.uint8)
    return Image.fromarray(pal[idx], "RGB").convert("RGBA")


STRIPES = stripes(SIZE, [mk.STYLE["de"], mk.STYLE["at"], mk.STYLE["ch"]])


def fade(t, start, dur=0.35):
    return max(0.0, min(1.0, (t - start) / dur))


def frame_at(t):
    seg = active(t)
    cam = camera(t, seg)
    if CLOSE.covers(cam, SIZE):
        frame = CLOSE.view(cam, SIZE).convert("RGBA")
        base = CLOSE
    else:
        frame = WIDE.view(cam, SIZE).convert("RGBA")
        base = WIDE
    proj = mk.Camera(cam, SIZE)
    d = ImageDraw.Draw(frame)

    def borders(alpha, layer="borders"):
        if base is not CLOSE:
            v = WIDE.view(cam, SIZE, "borders")
        else:
            v = CLOSE.view(cam, SIZE, layer if layer != "lake_borders" else LAKE_BORDERS)
            if layer == "lake_borders":
                lay = Image.new("RGBA", SIZE, mk.STYLE["border"])
                lay.putalpha(v.point(lambda a: int(a * alpha)))
                frame.alpha_composite(lay)
                return
        if alpha < 1:
            v.putalpha(v.getchannel("A").point(lambda a: int(a * alpha)))
        frame.alpha_composite(v)

    if seg == "hook":
        borders(0.55)
        if base is WIDE:  # pulsing ring on the lake while zoomed out
            x, y = proj(9.35, 47.6)
            r = 40 + 18 * math.sin(t * 6)
            d.ellipse((x - r, y - r, x + r, y + r), outline=mk.STYLE["accent"], width=7)
        mk.text_box(d, (540, 330), "WEM GEHÖRT", F_TOP)
        mk.text_box(d, (540, 440), "DIESER SEE?", F_TOP, fill=mk.STYLE["accent"])

    elif seg == "drei":
        borders(0.35)
        s0 = SEG["drei"]["start"]
        span = SEG["drei"]["end"] - s0
        for i, (lbl, lon, lat, col) in enumerate([("DEUTSCHLAND", 9.33, 47.86, mk.STYLE["de"]),
                                                  ("ÖSTERREICH", 9.72, 47.465, mk.STYLE["at"]),
                                                  ("SCHWEIZ", 9.17, 47.545, mk.STYLE["ch"])]):
            a = fade(t, s0 + span * (0.02 + 0.2 * i))
            if a:
                x, y = proj(lon, lat)
                mk.pill(frame, (min(860, max(220, x)), y), lbl, F_PILL, col, alpha=a)
        mk.text_box(d, (540, 330), "BODENSEE", F_TOP)

    elif seg == "keine":
        borders(0.25)
        p = 0.5 + 0.5 * math.sin((t - SEG["keine"]["start"]) * 4)
        tint(frame, CLOSE.view(cam, SIZE, OBERSEE_M), mk.STYLE["accent"], 0.15 + 0.25 * p)
        x, y = proj(9.45, 47.62)
        mk.text_box(d, (x, y), "?", F_Q, fill=mk.STYLE["accent"], stroke=10)
        mk.text_box(d, (540, 330), "KEINE", F_TOP)
        mk.text_box(d, (540, 440), "FESTE GRENZE", F_TOP, fill=mk.STYLE["accent"])
        if t >= sent_start("keine", 1):
            mk.pill(frame, (540, 560), "Quelle: swisstopo", F_SMALL, "#ffffff", alpha=fade(t, sent_start("keine", 1)))

    elif seg == "vertrag":
        borders(1.0)
        tint(frame, CLOSE.view(cam, SIZE, UNTERSEE_M), mk.STYLE["accent"], 0.45)
        x, y = proj(9.0, 47.75)
        mk.pill(frame, (min(860, max(260, x)), y), "VERTRÄGE · 19. JH.", F_PILL, mk.STYLE["accent"])
        mk.text_box(d, (540, 330), "GEREGELT:", F_TOP)
        mk.text_box(d, (540, 440), "NUR DER WESTEN", F_TOP, fill=mk.STYLE["accent"])

    elif seg == "at":
        borders(0.25)
        st = STRIPES.copy()
        st.putalpha(CLOSE.view(cam, SIZE, OBERSEE_M).point(lambda v: int(v * 0.6 * fade(t, sent_start("at", 1)))))
        frame.alpha_composite(st)
        mk.pill(frame, (540, 340), "ÖSTERREICH", F_PILL, mk.STYLE["at"], fg="#ffffff")
        mk.text_box(d, (540, 450), "GEHÖRT ALLEN", F_TOP)
        mk.text_box(d, (540, 555), "DREIEN", F_TOP, fill=mk.STYLE["accent"])

    elif seg == "ch":
        borders(0.25)
        p = mk.ease(seg_t("ch", t) * 1.3)
        wipe = Image.new("L", SIZE, 0)
        ImageDraw.Draw(wipe).rectangle((0, 0, int(SIZE[0] * p), SIZE[1]), fill=255)
        v = ImageChops.multiply(CLOSE.view(cam, SIZE, LAKE_BORDERS), wipe)
        lay = Image.new("RGBA", SIZE, mk.STYLE["ch"])
        lay.putalpha(v)
        frame.alpha_composite(lay)
        mk.pill(frame, (540, 340), "SCHWEIZ", F_PILL, mk.STYLE["ch"])
        mk.text_box(d, (540, 450), "LINIE IN", F_TOP)
        mk.text_box(d, (540, 555), "DER MITTE", F_TOP, fill=mk.STYLE["accent"])

    elif seg == "de":
        borders(0.25)
        mk.pill(frame, (540, 340), "DEUTSCHLAND", F_PILL, mk.STYLE["de"])
        later = t >= sent_start("de", 1)
        mk.text_box(d, (540, 450), "NIE" if later else "…", F_TOP)
        mk.text_box(d, (540, 555), "FESTGELEGT" if later else "", F_TOP, fill=mk.STYLE["accent"])
        x, y = proj(9.42, 47.70)
        mk.text_box(d, (x, y), "?", F_Q, fill=mk.STYLE["de"], stroke=10)

    elif seg == "linie":
        borders(0.25)
        s2 = sent_start("linie", 2)
        v = CLOSE.view(cam, SIZE, LAKE_BORDERS)
        if t >= s2:  # the line breaks up: dashed and fading
            dash = Image.fromarray(((np.indices(SIZE[::-1]).sum(0) // 26) % 2 * 255).astype(np.uint8), "L")
            v = ImageChops.multiply(v, dash).point(lambda a: int(a * (1 - 0.6 * fade(t, s2, 1.2))))
        lay = Image.new("RGBA", SIZE, mk.STYLE["border"])
        lay.putalpha(v)
        frame.alpha_composite(lay)
        if t >= s2:
            mk.text_box(d, (540, 330), "RECHTLICH:", F_TOP)
            mk.text_box(d, (540, 440), "GIBT ES SIE NICHT", mk.font(80), fill=mk.STYLE["at"])
        else:
            mk.text_box(d, (540, 330), "DIESE LINIE?", F_TOP)
            if t >= sent_start("linie", 1):
                mk.pill(frame, (540, 450), "steht in den Kartendaten", F_SMALL, "#ffffff")

    elif seg == "alltag":
        borders(0.2)
        u = seg_t("alltag", t)
        for (a, b, ph) in [((9.48, 47.645), (9.375, 47.57), 0.0),   # Friedrichshafen - Romanshorn
                           ((9.215, 47.678), (9.275, 47.692), 0.4)]:  # Konstanz-Staad - Meersburg
            q = (u * 1.2 + ph) % 1.0
            q = q * 2 if q < 0.5 else (1 - q) * 2
            x0, y0 = proj(*a); x1, y1 = proj(*b)
            x, y = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
            d.line((x0, y0, x1, y1), fill=(255, 255, 255, 120), width=5)
            d.ellipse((x - 24, y - 24, x + 24, y + 24), fill="#ffffff", outline="#0b1626", width=6)
        mk.text_box(d, (540, 330), "TROTZDEM:", F_TOP)
        mk.text_box(d, (540, 440), "GEMEINSAME REGELN", mk.font(80), fill=mk.STYLE["accent"])

    elif seg == "loop":
        borders(0.3)
        mk.text_box(d, (540, 330), "EIN SEE", F_TOP)
        mk.text_box(d, (540, 440), "OHNE GRENZE.", F_TOP, fill=mk.STYLE["accent"])

    # brand tag + captions
    mk.text_box(d, (540, 200), "GRENZFALL", F_SMALL, fill=(255, 255, 255, 200), stroke=4)
    draw_caption(frame, CHUNKS, t, y=1330)
    return frame.convert("RGB")


def main():
    args = sys.argv[1:]
    if args and args[0] == "--preview":
        os.makedirs(os.path.join(HERE, "render"), exist_ok=True)
        for s in args[1:]:
            frame_at(float(s)).save(os.path.join(HERE, "render", f"preview_{float(s):05.1f}.png"))
        return
    out = os.path.join(HERE, "render", "video_only.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", out],
                          stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for i in range(n):
        ff.stdin.write(frame_at(i / FPS).tobytes())
        if i % 150 == 0:
            print(f"frame {i}/{n}", file=sys.stderr)
    ff.stdin.close(); ff.wait()
    print(out)


if __name__ == "__main__":
    main()
