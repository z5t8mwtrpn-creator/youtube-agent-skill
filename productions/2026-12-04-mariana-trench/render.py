#!/usr/bin/env python3
"""'You're about to sink 11 kilometers.' - Mariana Trench descent, Part 1 (English).

One continuous descent: the bathysphere with the hero stays in the upper third, the ocean scrolls up past
it (multi-layer marine snow, depth-graded colour, light rays near the surface), a depth ruler and live
depth/pressure counters, creatures drift into the headlamp beam, the glass cracks under pressure, dust
on landing, reveal: a plastic bag at the bottom (no "Part 2").

    USE_VOICE=1 .venv/bin/python productions/2026-12-04-mariana-trench/render.py [--preview 0 3 ...]
"""
import json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np  # noqa: E402
import skia  # noqa: E402
from PIL import Image  # noqa: E402
from flat import *  # noqa: E402,F401,F403
from align import line_times  # noqa: E402

FPS = 30
LINES = [  # (display caption, spoken text if different)
    ("You're about to sink 11 kilometers.", "You're about to sink eleven kilometers."),
    ("And you can't go back up.", None),
    ("10 meters. The pressure has already doubled.", "Ten meters. The pressure has already doubled."),
    ("200 meters. The sunlight starts to fade.", "Two hundred meters. The sunlight starts to fade."),
    ("1,000 meters. It's gone. Forever.", "One thousand meters. It's gone. Forever."),
    ("Something glows in the dark.", None),
    ("An anglerfish. With its own lamp.", None),
    ("3,800 meters.", "Three thousand eight hundred meters."),
    ("You're now deeper than the Titanic.", None),
    ("8,300 meters.", "Eight thousand three hundred meters."),
    ("The deepest fish ever filmed. No fish has ever been seen below this.", None),
    ("8,800 meters.", "Eight thousand eight hundred meters."),
    ("Mount Everest would fit in here. With 2 kilometers to spare.",
     "Mount Everest would fit in here. With two kilometers to spare."),
    ("10,900 meters. The bottom.", "Ten thousand nine hundred meters. The bottom."),
    ("Over a ton on every square centimeter. That's a car on your fingernail.", None),
    ("More people have been to space than down here.", None),
    ("Your light hits something white.", None),
    ("It's...", None),
    ("A plastic bag. At the deepest point on Earth. That's real.", None),
]
DISPLAY = [d for d, _ in LINES]
SPOKEN = [s or d for d, s in LINES]
KEY = {"11", "kilometers.", "can't", "10", "doubled.", "200", "sunlight", "1,000", "forever.", "glows", "anglerfish.",
       "lamp.", "3,800", "titanic.", "8,300", "deepest", "fish", "8,800", "everest", "2", "10,900", "bottom.", "ton",
       "car", "fingernail.", "space", "white.", "it's...", "plastic", "bag.", "deepest", "real."}

WORDS = json.load(open(os.path.join(HERE, "audio", "voice_full.words.json")))["words"]
LINE_T = line_times(SPOKEN, WORDS, lang="en")
END = LINE_T[-1][1]
DUR = END + 1.6   # no "Part 2": the video resolves itself, then holds on the payoff


def L(i):
    return LINE_T[i][0]


SNAP = LINE_T[1][1] + 0.06   # the cable snaps right after "...can't go back up." (no effect over a word)


import re  # noqa: E402
GROUPS = []
for i, line in enumerate(DISPLAY):
    a0 = LINE_T[i][0] - 0.05 if i else 0.0
    b0 = (LINE_T[i + 1][0] - 0.05) if i + 1 < len(DISPLAY) else DUR
    parts = [p for p in re.split(r"(?<=[.!?])\s+", line) if p]
    if len(parts) > 1 and len(line) > 34:          # one short sentence per caption
        span = LINE_T[i][1] - LINE_T[i][0]; tt = a0
        for k, p in enumerate(parts):
            dur = span * len(p) / len(line)
            GROUPS.append((tt, b0 if k == len(parts) - 1 else tt + dur, p)); tt += dur
    else:
        GROUPS.append((a0, b0, line))


# ------------------------------------------------------------------ depth over time
KEYS = [(0.0, 0), (L(1) + 0.6, 2), (L(2) + 0.3, 10), (L(3) + 0.3, 200), (L(4) + 0.3, 1000), (L(7) - 0.2, 1500),
        (L(7) + 0.4, 3800), (L(9) - 0.2, 4100), (L(9) + 0.4, 8336), (L(11) - 0.2, 8520), (L(11) + 0.4, 8849),
        (L(13) - 0.3, 9600), (L(13) + 0.5, 10935), (DUR + 5, 10935)]


def depth(t):
    for (t0, d0), (t1, d1) in zip(KEYS, KEYS[1:]):
        if t < t1:
            return lerp(d0, d1, ease((t - t0) / max(0.01, t1 - t0)))
    return KEYS[-1][1]


def sink_speed(t):
    """visual scroll speed (px/s) from descent rate, log-compressed; never zero after the cable snaps."""
    dd = abs(depth(t + 0.05) - depth(t - 0.05)) / 0.1
    base = 0 if t < L(1) + 0.3 else 90
    return 0 if depth(t) >= 10935 - 1 else base + 160 * math.log1p(dd / 40)


_SCROLL = {}


def scroll(t):
    """integrated scroll offset in px (cached per frame step)."""
    key = round(t * FPS)
    if key in _SCROLL:
        return _SCROLL[key]
    s = 0.0
    for k in range(key):
        s += sink_speed(k / FPS) / FPS
    _SCROLL[key] = s
    return s


def water_color(d):
    stops = [(0, (46, 168, 224)), (60, (24, 120, 196)), (200, (14, 76, 138)), (1000, (7, 26, 58)),
             (4000, (3, 10, 26)), (11000, (1, 3, 8))]
    for (d0, c0), (d1, c1) in zip(stops, stops[1:]):
        if d <= d1:
            u = (d - d0) / (d1 - d0)
            return tuple(int(lerp(a, b, u)) for a, b in zip(c0, c1))
    return stops[-1][1]


def argb(c, a=255):
    return (a << 24) | (c[0] << 16) | (c[1] << 8) | c[2]


# ------------------------------------------------------------------ sprites
SPRITES = {}


def sprite(name):
    if name not in SPRITES:
        im = Image.open(os.path.join(HERE, "assets", name)).convert("RGBA")
        bb = im.getbbox(); im = im.crop(bb) if bb else im
        SPRITES[name] = skia.Image.fromarray(np.ascontiguousarray(np.asarray(im)))
    return SPRITES[name]


def draw_sprite(c, name, x, y, w, rot=0.0, alpha=1.0, flip=False, glow=None):
    img = sprite(name)
    h = w * img.height() / img.width()
    c.save(); c.translate(x, y); c.rotate(rot)
    if flip:
        c.scale(-1, 1)
    if glow:
        g = paint(glow, alpha=0.35 * alpha); g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, w * 0.18))
        c.drawOval(skia.Rect.MakeXYWH(-w * 0.45, -h * 0.4, w * 0.9, h * 0.8), g)
    p = skia.Paint(AntiAlias=True); p.setAlphaf(clamp(alpha))
    c.drawImageRect(img, skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), skia.SamplingOptions(skia.FilterMode.kLinear), p)
    c.restore()


# ------------------------------------------------------------------ scene pieces
SX, SY, SR = 540, 660, 225          # bathysphere centre and radius
_T = [0.0]


def particles(c, t, d):
    off = scroll(t)
    a_snow = clamp((d - 150) / 600)
    rng = np.random.default_rng(7)
    for layer, (n, size, par) in enumerate(((60, 2.5, 0.45), (40, 4, 0.8), (18, 6.5, 1.35))):
        for k in range(n):
            x0, y0 = rng.uniform(0, W), rng.uniform(0, H + 200)
            drift = math.sin(t * 0.6 + k) * 18
            y = (y0 - off * par) % (H + 200) - 100
            col = 0xFFDDE8FF
            c.drawCircle(x0 + drift, y, size, paint(col, alpha=(0.25 + 0.35 * a_snow) * (0.6 + 0.4 * layer / 2)))


def rays(c, t, d):
    a = clamp(1 - d / 220)
    if a <= 0:
        return
    for k in range(6):
        x = 120 + k * 180 + 60 * math.sin(t * 0.4 + k)
        p = skia.Path(); p.moveTo(x - 30, -20); p.lineTo(x + 30, -20); p.lineTo(x + 160, H); p.lineTo(x + 40, H); p.close()
        pr = paint(0xFFFFFFFF, alpha=0.07 * a); pr.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 30))
        c.drawPath(p, pr)


def surface_and_boat(c, t, d):
    """water surface line + boat + cable, visible only in the first metres."""
    y_surf = SY - SR - 230 - d * 60 - (scroll(t) if t > L(1) else 0) * 0.9
    if y_surf < -400:
        return
    c.drawRect(skia.Rect.MakeLTRB(0, -2000, W, y_surf), paint(0xFFFFB36B))        # sunrise sky
    c.drawRect(skia.Rect.MakeLTRB(0, y_surf - 260, W, y_surf), paint(0xFFFF8E53))
    wave = skia.Path(); wave.moveTo(0, y_surf)
    for x in range(0, W + 40, 40):
        wave.lineTo(x, y_surf + 10 * math.sin(x * 0.03 + t * 3))
    wave.lineTo(W, y_surf + 60); wave.lineTo(0, y_surf + 60); wave.close()
    c.drawPath(wave, paint(0xFF5FC6F0))
    hull = skia.Path(); hull.moveTo(300, y_surf - 70); hull.lineTo(800, y_surf - 70); hull.lineTo(740, y_surf + 20)
    hull.lineTo(360, y_surf + 20); hull.close()
    c.drawPath(hull, paint(WHITE)); c.drawRect(skia.Rect.MakeXYWH(300, y_surf - 40, 500, 16), paint(RED))
    c.drawRect(skia.Rect.MakeXYWH(470, y_surf - 170, 140, 100), paint(0xFFE8ECF3))
    # crane + cable
    c.drawLine(640, y_surf - 170, 700, y_surf - 300, paint(YELLOW, stroke=16))
    c.drawLine(700, y_surf - 300, 760, y_surf - 300, paint(YELLOW, stroke=16))
    snap = SNAP
    if t < snap:
        c.drawLine(760, y_surf - 300, SX, SY - SR, paint(0xFF2B2B2B, stroke=7))
    else:
        u = clamp((t - snap) / 0.6)
        c.drawLine(760, y_surf - 300, 760 - 60 * u, y_surf - 120 + 200 * u, paint(0xFF2B2B2B, stroke=7))
        c.drawLine(SX, SY - SR, SX + 90 * u, SY - SR - 200 + 120 * u, paint(0xFF2B2B2B, stroke=7, alpha=1 - u))


def beam(c, t, d, swing=0.0):
    a = clamp((d - 120) / 500)
    if a <= 0:
        return
    ang = math.radians(90 + swing)
    tipx, tipy = SX + math.cos(ang) * (SR - 20), SY + math.sin(ang) * (SR - 20)
    p = skia.Path(); p.moveTo(tipx - 40, tipy)
    far = 1300
    for sgn in (-1, 1):
        pass
    l = ang - 0.42; r = ang + 0.42
    p.lineTo(tipx + math.cos(l) * far, tipy + math.sin(l) * far)
    p.lineTo(tipx + math.cos(r) * far, tipy + math.sin(r) * far)
    p.lineTo(tipx + 40, tipy); p.close()
    sh = skia.GradientShader.MakeRadial((tipx, tipy), far, [argb((255, 244, 200), int(110 * a)), argb((255, 244, 200), 0)])
    c.drawPath(p, skia.Paint(AntiAlias=True, Shader=sh))


def bathysphere(c, t, d, cracks=0.0, shake=0.0):
    c.save()
    if shake:
        c.translate(math.sin(t * 83) * shake, math.cos(t * 67) * shake)
    tilt = math.sin(t * 1.3) * 3
    c.translate(SX, SY); c.rotate(tilt); c.translate(-SX, -SY)
    shadow(c, SX, SY + SR + 30, SR * 1.6, 40, 0.25)
    c.drawCircle(SX, SY, SR + 22, paint(0xFFB8C2D3))                          # steel ring
    c.drawCircle(SX, SY, SR, paint(0xFF0B2A4A))                                # inside dark
    c.save()
    clip = skia.Path(); clip.addCircle(SX, SY, SR - 6); c.clipPath(clip, doAntiAlias=True)
    c.drawRect(skia.Rect.MakeXYWH(SX - SR, SY + 95, 2 * SR, 220), paint(0xFF1A3D66))   # seat
    mood = "o" if d > 50 else "smile"
    if t > L(1):
        mood = "o"
    if d > 8000:
        mood = "frown"
    brows = "worried" if t > L(1) else None
    stick(c, SX, SY + 150, 1.5, body=WHITE, hoodie=WHITE, shorts=BLACK, beanie=ORANGE, mouth=mood, brows=brows,
          sweat=(t * 0.9) if d > 3000 else 0, pose=dict(la=150 if t < L(2) and t > L(1) else 30, ra=40, lf=-30))
    # glass glare
    g = skia.Path(); g.addArc(skia.Rect.MakeXYWH(SX - SR + 25, SY - SR + 25, 2 * SR - 50, 2 * SR - 50), 200, 70)
    c.drawPath(g, paint(WHITE, stroke=16, alpha=0.35))
    if cracks > 0:
        rng = np.random.default_rng(3)
        for k in range(int(2 + cracks * 6)):
            a0 = rng.uniform(0, 2 * math.pi); x, y = SX + math.cos(a0) * (SR - 10), SY + math.sin(a0) * (SR - 10)
            path = skia.Path(); path.moveTo(x, y)
            for s in range(4):
                a0 += rng.uniform(-0.8, 0.8)
                x -= math.cos(a0) * 35 * cracks; y -= math.sin(a0) * 35 * cracks
                path.lineTo(x, y)
            c.drawPath(path, paint(WHITE, stroke=4, alpha=0.8))
    c.restore()
    c.drawCircle(SX, SY, SR, paint(0xFF8FA3BF, stroke=10))
    for k in range(8):                                                           # bolts
        a0 = k * math.pi / 4
        c.drawCircle(SX + math.cos(a0) * (SR + 11), SY + math.sin(a0) * (SR + 11), 7, paint(0xFF6B7A90))
    c.drawRoundRect(skia.Rect.MakeXYWH(SX - 34, SY + SR + 6, 68, 34), 10, 10, paint(0xFFFFF2B0))   # lamp
    c.restore()


RULER_TOP, RULER_BOT, RULER_X = 330, 1700, 64
MARKS = [(200, "SUNLIGHT ENDS"), (3800, "TITANIC"), (8336, "LAST FISH"), (8849, "EVEREST"), (10935, "BOTTOM")]


def ruler(c, t, d):
    a = clamp((t - L(2)) / 0.4)
    if a <= 0:
        return
    y = lambda dd: lerp(RULER_TOP, RULER_BOT, dd / 11000)
    c.drawRoundRect(skia.Rect.MakeXYWH(RULER_X - 6, RULER_TOP, 12, RULER_BOT - RULER_TOP), 6, 6, paint(WHITE, alpha=0.25 * a))
    c.drawRoundRect(skia.Rect.MakeXYWH(RULER_X - 6, RULER_TOP, 12, y(d) - RULER_TOP), 6, 6, paint(YELLOW, alpha=0.9 * a))
    for dd, lab in MARKS:
        reached = d >= dd - 1
        c.drawLine(RULER_X - 16, y(dd), RULER_X + 16, y(dd), paint(YELLOW if reached else WHITE, stroke=4, alpha=a * (1 if reached else 0.5)))
        text(c, lab, RULER_X + 26, y(dd), 30, YELLOW if reached else WHITE, "ExtraBold", "left", stroke=5, alpha=a * (1 if reached else 0.55))
    tri = skia.Path(); yy = y(d)
    tri.moveTo(RULER_X + 10, yy); tri.lineTo(RULER_X + 36, yy - 16); tri.lineTo(RULER_X + 36, yy + 16); tri.close()
    c.drawPath(tri, paint(YELLOW, alpha=a))


def hud(c, t, d):
    a = clamp((t - 0.0) / 0.2)
    val = f"{int(round(d)):,} m"
    text(c, "DEPTH", W - 50, 160, 34, WHITE, "Bold", "right", alpha=0.85 * a)
    text(c, val, W - 50, 235, 104, YELLOW, "ExtraBold", "right", stroke=10, alpha=a)
    bar = 1.0 + d * 0.1005
    if t > L(2):
        text(c, f"{bar:,.0f} BAR", W - 50, 330, 60, 0xFF7FD7FF, "ExtraBold", "right", stroke=8)


def seabed(c, t, d):
    if d < 10400:
        return
    rise = ease((d - 10400) / 535)
    y0 = lerp(H + 200, 1380, rise)
    p = skia.Path(); p.moveTo(0, y0)
    for x in range(0, W + 60, 60):
        p.lineTo(x, y0 + 30 * math.sin(x * 0.01) + 18 * math.sin(x * 0.031))
    p.lineTo(W, H); p.lineTo(0, H); p.close()
    c.drawPath(p, paint(0xFF2A3446))
    p2 = skia.Path(); p2.moveTo(0, y0 + 80)
    for x in range(0, W + 60, 60):
        p2.lineTo(x, y0 + 80 + 22 * math.sin(x * 0.015 + 1))
    p2.lineTo(W, H); p2.lineTo(0, H); p2.close()
    c.drawPath(p2, paint(0xFF1C2432))
    land = L(13) + 0.5
    if t > land:                                                                 # dust cloud on landing
        u = clamp((t - land) / 2.5)
        rng = np.random.default_rng(9)
        for k in range(26):
            ang = rng.uniform(math.pi, 2 * math.pi); r = 60 + 380 * ease_out(u) * rng.uniform(0.4, 1)
            c.drawCircle(SX + math.cos(ang) * r, y0 + 10 + math.sin(ang) * r * 0.35, 30 + 40 * u,
                         paint(0xFF6B7A90, alpha=0.35 * (1 - u)))


def everest_panel(c, t):
    t0, t1 = L(11), L(13) - 0.2
    if not t0 - 0.1 < t < t1:
        return
    a = clamp((t - t0) / 0.3) * clamp((t1 - t) / 0.3)
    c.save(); c.translate(0, 40 * (1 - a))
    card(c, 560, 1560, 900, 560, 0xFF0A2140, r=40, alpha=0.92 * a)
    base, top_ocean = 1810, 1310
    scale = (base - top_ocean) / 10935
    c.drawRect(skia.Rect.MakeLTRB(150, top_ocean, 970, base), paint(0xFF0F3D6E, alpha=a))
    c.drawLine(150, top_ocean, 970, top_ocean, paint(0xFF7FD7FF, stroke=5, alpha=a))
    grow = ease((t - t0 - 0.6) / 1.0)
    peak = base - 8849 * scale * grow
    m = skia.Path(); m.moveTo(330, base); m.lineTo(560, peak); m.lineTo(790, base); m.close()
    c.drawPath(m, paint(0xFF8A94A6, alpha=a))
    if grow > 0.6:
        s = skia.Path(); s.moveTo(560, peak); s.lineTo(520, peak + 70); s.lineTo(600, peak + 70); s.close()
        c.drawPath(s, paint(WHITE, alpha=a))
        text(c, "EVEREST 8,849 m", 560, peak + 120, 34, WHITE, "ExtraBold", alpha=a)
    if t > L(12) + 1.2:
        y1, y2 = top_ocean + 6, peak - 6
        c.drawLine(880, y1, 880, y2, paint(YELLOW, stroke=8, alpha=a))
        text(c, "+2 KM", 900, (y1 + y2) / 2, 44, YELLOW, "ExtraBold", "left", alpha=a)
    c.restore()


def finger_car(c, t):
    t0 = L(14) + 1.6
    if not t0 < t < L(15) + 0.2:
        return
    a = clamp((t - t0) / 0.3) * clamp((L(15) + 0.2 - t) / 0.3)
    c.save(); c.translate(0, 80 * (1 - a)); c.translate(720, 1700); c.scale(1.45, 1.45); c.translate(-720, -1600)
    f = skia.Path(); f.moveTo(620, H + 10); f.lineTo(620, 1560); f.cubicTo(620, 1470, 820, 1470, 820, 1560); f.lineTo(820, H + 10); f.close()
    c.drawPath(f, paint(SKIN, alpha=a))
    c.drawRoundRect(skia.Rect.MakeXYWH(655, 1500, 130, 110), 40, 40, paint(0xFFF7C9C2, alpha=a))   # nail
    car_y = 1500 - 60 + 30 * (1 - ease_out((t - t0) / 0.4))
    c.drawRoundRect(skia.Rect.MakeXYWH(600, car_y - 10, 240, 70), 24, 24, paint(RED, alpha=a))
    c.drawRoundRect(skia.Rect.MakeXYWH(650, car_y - 55, 130, 60), 22, 22, paint(RED, alpha=a))
    c.drawRect(skia.Rect.MakeXYWH(670, car_y - 45, 90, 34), paint(0xFFBFE6FF, alpha=a))
    for wx in (650, 790):
        c.drawCircle(wx, car_y + 62, 26, paint(0xFF111827, alpha=a))
    text(c, "1 TON", 470, 1500, 70, YELLOW, stroke=9, alpha=a)
    text(c, "PER cm²", 470, 1570, 38, WHITE, "Bold", alpha=a)
    c.restore()


def space_vs_deep(c, t):
    t0, t1 = L(15), L(16) - 0.1
    if not t0 - 0.05 < t < t1:
        return
    a = clamp((t - t0) / 0.25) * clamp((t1 - t) / 0.25)
    for k, (x, label, num, col) in enumerate(((300, "SPACE", "600+", 0xFF7FD7FF), (780, "DOWN HERE", "~27", YELLOW))):
        with pop(c, t0 + k * 0.25, t, x, 1540):
            card(c, x, 1540, 390, 300, 0xFF0A2140, r=40, alpha=0.95 * a)
            if k == 0:
                rk = skia.Path(); rk.moveTo(x, 1420); rk.cubicTo(x + 40, 1450, x + 40, 1520, x + 30, 1560)
                rk.lineTo(x - 30, 1560); rk.cubicTo(x - 40, 1520, x - 40, 1450, x, 1420); rk.close()
                c.drawPath(rk, paint(WHITE, alpha=a))
            else:
                c.drawCircle(x, 1490, 55, paint(0xFFB8C2D3, alpha=a)); c.drawCircle(x, 1490, 40, paint(0xFF0B2A4A, alpha=a))
            text(c, num, x, 1615, 80, col, stroke=8, alpha=a)
            text(c, label, x, 1675, 32, WHITE, "Bold", alpha=a)


def plastic_bag(c, x, y, s, t, alpha=1.0):
    """translucent white carrier bag, gently drifting."""
    c.save(); c.translate(x, y + 10 * math.sin(t * 1.4)); c.rotate(6 * math.sin(t * 0.9)); c.scale(s, s)
    body = skia.Path(); body.moveTo(-95, -60); body.cubicTo(-110, 40, -90, 120, -60, 140)
    body.cubicTo(-20, 155, 30, 150, 70, 138); body.cubicTo(105, 110, 112, 30, 95, -60); body.close()
    c.drawPath(body, paint(0xFFF4F7FB, alpha=0.88 * alpha))
    for hx in (-60, 60):
        h = skia.Path(); h.addArc(skia.Rect.MakeXYWH(hx - 30, -118, 60, 100), 180, 180)
        c.drawPath(h, paint(0xFFF4F7FB, stroke=11, alpha=0.88 * alpha))
    for k in range(4):
        c.drawLine(-70 + k * 40, -30 + 8 * k, -50 + k * 38, 110, paint(0xFFC9D3E0, stroke=4, alpha=0.7 * alpha))
    c.restore()


def draw(t):
    _T[0] = t
    surf = new_surface(); c = surf.getCanvas()
    d = depth(t)
    col = water_color(d)
    deeper = water_color(min(11000, d + 900))
    c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (0, H)],
                                                                                           [argb(col), argb(deeper)])))
    rays(c, t, d)
    surface_and_boat(c, t, d)
    particles(c, t, d)

    # jellyfish drifting up on the sides between 200 and 1,000 m
    if 150 < d < 3000:
        u = clamp((d - 150) / 1500)
        for k, (x, w) in enumerate(((900, 230), (170, 170))):
            y = lerp(H + 300, -300, (u * 1.4 + k * 0.35) % 1.0)
            draw_sprite(c, "jellyfish.png", x + 20 * math.sin(t + k), y, w, alpha=0.9, glow=0xFF7FD7FF)

    swing = 0.0
    if t > L(16):
        swing = 38 * ease((t - L(16)) / 0.8) * (1 - ease((t - L(18)) / 0.8))   # back onto the bag
    beam(c, t, d, swing)

    # anglerfish swims into the beam
    if L(5) - 0.2 < t < L(7) + 0.6:
        u = ease((t - L(5) + 0.2) / 1.4)
        leave = ease((t - L(7)) / 0.6)
        x = lerp(1350, 690, u) - 900 * leave
        draw_sprite(c, "anglerfish.png", x, 1560 + 20 * math.sin(t * 2), 430, rot=4 * math.sin(t * 2),
                    glow=0xFFFFE08A if t > L(5) else None)

    # Titanic wreck drifts past in the lower half; label only while it is clear of captions and sphere
    if L(7) < t < L(9):
        u = clamp((t - L(7)) / (L(9) - L(7)))
        wy = lerp(H + 260, 880, ease_out(u))
        fade = clamp((L(9) - t) / 0.5)
        draw_sprite(c, "wreck.png", 760, wy, 640, alpha=0.95 * fade)
        yl = wy + 190
        if t > L(7) + 0.3:
            text(c, "TITANIC  3,800 m", W - 50, yl, 46, WHITE, "ExtraBold", "right", stroke=8,
                 alpha=clamp((t - L(7) - 0.3) / 0.25) * clamp((yl - 1400) / 120))

    # deepest fish: arrives, looks, swims away up
    if L(9) - 0.2 < t < L(11) + 0.5:
        u = ease((t - L(9) + 0.2) / 1.2)
        leave = ease((t - (L(10) + 1.8)) / 1.6)
        draw_sprite(c, "snailfish.png", lerp(-250, 470, u) + 500 * leave, 1560 - 900 * leave, 320,
                    rot=-30 * leave + 5 * math.sin(t * 3), flip=True, glow=0xFFFFC1D6)

    seabed(c, t, d)

    cracks = clamp((d - 8000) / 2900) if d > 8000 else 0
    shake = (3 + 5 * cracks) if d > 8000 and d < 10930 else (14 * (1 - clamp((t - SNAP) / 0.4)) if SNAP < t < SNAP + 0.4 else 0)
    bathysphere(c, t, d, cracks, shake)

    everest_panel(c, t)
    finger_car(c, t)
    space_vs_deep(c, t)
    ruler(c, t, d)
    hud(c, t, d)

    # darkness creeps in at the edges with depth
    dark = clamp((d - 500) / 6000)
    if dark:
        v = skia.GradientShader.MakeRadial((W / 2, H * 0.45), H * 0.75, [argb((0, 0, 0), 0), argb((0, 0, 0), int(200 * dark))])
        c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=v))

    # the thing in the light, then the reveal: a plastic bag
    if t > L(16) + 0.3:
        a = clamp((t - L(16) - 0.3) / 0.8)
        grow = ease((t - L(18)) / 1.0) if t > L(18) else 0.0
        bx, by = lerp(230, 560, grow), lerp(1520, 1560, grow)
        plastic_bag(c, bx, by, lerp(0.75, 1.6, grow), t, a)
        if t > L(18) + 0.1:
            g = paint(0xFFFFF4C8, alpha=0.25 * grow); g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 60))
            c.drawCircle(bx, by, 260, g)

    # snap flash
    if SNAP <= t < SNAP + 0.2:
        c.drawRect(skia.Rect.MakeWH(W, H), paint(WHITE, alpha=0.6 * (1 - (t - SNAP) / 0.2)))

    real_t = GROUPS[-1][0]
    if t > real_t:   # stamp on "That's real."
        k = 1 + 1.4 * (1 - ease_out((t - real_t) / 0.22))
        c.save(); c.translate(820, 1330); c.rotate(-10); c.scale(k, k)
        c.drawRoundRect(skia.Rect.MakeXYWH(-170, -70, 340, 140), 22, 22, paint(RED, stroke=14))
        text(c, "REAL.", 0, 0, 96, RED)
        c.restore()
    caption(c, GROUPS, t, keywords=KEY, punch=set())
    return to_array(surf)


def main():
    out_dir = os.path.join(HERE, "render"); os.makedirs(out_dir, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "--preview":
        for s in sys.argv[2:]:
            Image.fromarray(draw(float(s))).save(os.path.join(out_dir, f"preview_{float(s):05.1f}.png"))
        print(f"duration {DUR:.1f}s, lines at", [round(a, 1) for a, _ in LINE_T])
        return
    out = os.path.join(out_dir, "video_only.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "21",
                           "-maxrate", "6M", "-bufsize", "12M", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for k in range(int(DUR * FPS)):
        ff.stdin.write(draw(k / FPS).tobytes())
    ff.stdin.close(); ff.wait()
    print(out, f"{DUR:.1f}s")


if __name__ == "__main__":
    main()
