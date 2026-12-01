#!/usr/bin/env python3
"""'The Sun just disappeared.' - English What-If, type: disaster / time-lapse (no falling, no Part 2).

Sunny park, the Sun pops out of existence on frame 0, an 8:20 countdown while nothing changes, light-travel inset,
instant darkness + stars, the Moon fades, space view: Earth leaves its orbit on a tangent, time-lapse with a
thermometer (day 1 -> week 1 -> month 2 -> year 1) as the city frosts over and the ocean freezes, geothermal
refuge, ocean cross-section, payoff: the Sun comes back and 5 billion years.

    .venv/bin/python productions/2026-12-05-sun-disappears/render.py [--preview 0 3 ...]
"""
import json, math, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np  # noqa: E402
import skia  # noqa: E402
from PIL import Image  # noqa: E402
from flat import *  # noqa: E402,F401,F403
from align import line_times  # noqa: E402

FPS = 30
LINES = [
    ("The Sun just disappeared. And you won't notice for 8 minutes.",
     "The Sun just disappeared. And you won't notice for eight minutes."),
    ("The sky is still bright. Sunlight takes 8 minutes to reach you.",
     "The sky is still bright. Sunlight takes eight minutes to reach you."),
    ("Then: darkness. Instantly.", None),
    ("The Moon goes dark too. It only shines because of the Sun.", None),
    ("And the Earth stops circling. It flies off in a straight line. At 30 kilometers per second.",
     "And the Earth stops circling. It flies off in a straight line. At thirty kilometers per second."),
    ("Day 1. Plants stop making food. Photosynthesis is over.", "Day one. Plants stop making food. Photosynthesis is over."),
    ("1 week. Below freezing. Everywhere.", "One week. Below freezing. Everywhere."),
    ("2 months. The surface of the oceans freezes over.", "Two months. The surface of the oceans freezes over."),
    ("1 year. Minus 70 degrees. And colder.", "One year. Minus seventy degrees. And colder."),
    ("Your only chance: the heat inside the Earth. Hot springs. Volcanoes. The deep sea.", None),
    ("Under the ice, the oceans stay liquid. For about 1,000 years.",
     "Under the ice, the oceans stay liquid. For about a thousand years."),
    ("Relax. Our Sun has enough fuel for about 5 billion more years.",
     "Relax. Our Sun has enough fuel for about five billion more years."),
]
DISPLAY = [d for d, _ in LINES]
SPOKEN = [s or d for d, s in LINES]
KEY = {"sun", "disappeared.", "8", "minutes.", "bright.", "darkness.", "instantly.", "moon", "dark", "straight",
       "line.", "30", "1.", "photosynthesis", "week.", "freezing.", "everywhere.", "2", "months.", "freezes",
       "year.", "70", "heat", "liquid.", "1,000", "relax.", "5", "billion"}

WORDS = json.load(open(os.path.join(HERE, "audio", "voice.words.json")))["words"]
LINE_T = line_times(SPOKEN, WORDS, lang="en")
END = LINE_T[-1][1]
DUR = END + 1.6


def L(i):
    return LINE_T[i][0]


def Le(i):
    return LINE_T[i][1]


def word_t(line, frac):
    a, b = LINE_T[line]
    return a + (b - a) * frac


GROUPS = []
for i, line in enumerate(DISPLAY):
    a0 = LINE_T[i][0] - 0.05 if i else 0.0
    b0 = (LINE_T[i + 1][0] - 0.05) if i + 1 < len(DISPLAY) else DUR
    parts = [p for p in re.split(r"(?<=[.!?:])\s+", line) if p]
    if len(parts) > 1 and len(line) > 30:
        span = LINE_T[i][1] - LINE_T[i][0]; tt = a0
        for k, p in enumerate(parts):
            dur = span * len(p) / len(line)
            GROUPS.append((tt, b0 if k == len(parts) - 1 else tt + dur, p)); tt += dur
    else:
        GROUPS.append((a0, b0, line))

DARK = word_t(2, 0.2)            # "Then: darkness."
SPACE0, SPACE1 = L(4), L(5)
SUN_BACK = L(11)

IMG = {}


def image(name):
    if name not in IMG:
        im = Image.open(os.path.join(HERE, "assets", name)).convert("RGBA").resize((1080 + 240, 1920 + 426), Image.LANCZOS)
        IMG[name] = skia.Image.fromarray(np.ascontiguousarray(np.asarray(im)))
    return IMG[name]


def bg(c, name, zoom=1.0, focus=(0.5, 0.5), alpha=1.0, dark=0.0, tint=None):
    img = image(name)
    sw, sh = img.width() / zoom, img.height() / zoom
    sx = (img.width() - sw) * focus[0]; sy = (img.height() - sh) * focus[1]
    p = skia.Paint(AntiAlias=True); p.setAlphaf(clamp(alpha))
    c.drawImageRect(img, skia.Rect.MakeXYWH(sx, sy, sw, sh), skia.Rect.MakeWH(W, H), skia.SamplingOptions(skia.FilterMode.kLinear), p)
    if tint:
        c.drawRect(skia.Rect.MakeWH(W, H), paint(tint[0], alpha=tint[1] * alpha))
    if dark:
        c.drawRect(skia.Rect.MakeWH(W, H), paint(0xFF02040C, alpha=dark * alpha))


def argb(c, a=255):
    return (a << 24) | (c[0] << 16) | (c[1] << 8) | c[2]


_T = [0.0]


def hero(c, x, y, s, **kw):
    bob = 5 * s * math.sin(_T[0] * 4.0)
    stick(c, x, y - bob, s, body=WHITE, hoodie=WHITE, shorts=BLACK, beanie=ORANGE, **kw)


def sun(c, x, y, r, alpha=1.0):
    if r < 2 or alpha <= 0:
        return
    g = paint(0xFFFFD45A, alpha=0.45 * alpha); g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, r * 0.6))
    c.drawCircle(x, y, r * 1.6, g)
    c.drawCircle(x, y, r, paint(0xFFFFD23F, alpha=alpha))
    c.drawCircle(x, y, r * 0.78, paint(0xFFFFE680, alpha=alpha))


def thermometer(c, x, y, frac, label, a=1.0):
    c.drawRoundRect(skia.Rect.MakeXYWH(x - 34, y - 330, 68, 380), 34, 34, paint(WHITE, alpha=a))
    c.drawCircle(x, y + 60, 62, paint(WHITE, alpha=a))
    col = RED if frac > 0.55 else 0xFF4FB3FF
    c.drawCircle(x, y + 60, 46, paint(col, alpha=a))
    hgt = 320 * frac
    c.drawRoundRect(skia.Rect.MakeXYWH(x - 18, y + 30 - hgt, 36, hgt + 20), 18, 18, paint(col, alpha=a))
    if label:
        text(c, label, x - 70, y - 300, 70, col, "ExtraBold", "right", stroke=9, alpha=a)


def period(c, t, label, t0):
    if t < t0:
        return
    k = back((t - t0) / 0.3)
    c.save(); c.translate(W - 60, 200); c.scale(k, k)
    f = skia.Font(typeface(), 92); w = f.measureText(label)
    c.drawRoundRect(skia.Rect.MakeXYWH(-w - 40, -64, w + 60, 120), 30, 30, paint(BLACK, alpha=0.55))
    text(c, label, -w / 2 - 10, -4, 92, YELLOW)
    c.restore()


def snow(c, t, amount):
    if amount <= 0:
        return
    rng = np.random.default_rng(3)
    for k in range(int(90 * amount)):
        x0, y0, sp = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(80, 200)
        x = x0 + 30 * math.sin(t * 0.8 + k); y = (y0 + t * sp) % H
        c.drawCircle(x, y, rng.uniform(3, 8), paint(WHITE, alpha=0.75))


def frost(c, amount):
    if amount <= 0:
        return
    sh = skia.GradientShader.MakeRadial((W / 2, H / 2), H * 0.72, [argb((200, 230, 255), 0), argb((220, 240, 255), int(170 * amount))])
    c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=sh))


def draw(t):
    _T[0] = t
    surf = new_surface(); c = surf.getCanvas()

    if t < SPACE0:                                                     # park: bright -> instant dark -> moon fades
        dark = 0.0 if t < DARK else 0.86
        bg(c, "park.png", lerp(1.0, 1.08, ease(t / SPACE0)), (0.5, 0.55), dark=dark)
        if t < 0.7:                                                    # the Sun pops out of existence
            k = 1 - ease((t - 0.15) / 0.5) if t > 0.15 else 1
            sun(c, 250, 330, 120 * k + 0.1, alpha=k)
            if t > 0.15:
                r = 120 + 500 * ease_out((t - 0.15) / 0.55)
                c.drawCircle(250, 330, r, paint(WHITE, stroke=10, alpha=1 - clamp((t - 0.15) / 0.55)))
        if t > DARK:
            stars(c, t, n=110, alpha=clamp((t - DARK) / 0.3))
            if t < L(4):                                               # the Moon, then it goes dark
                fade = clamp((t - word_t(3, 0.25)) / 0.8)
                c.drawCircle(820, 420, 80, paint(lerp_col(0xFFF2F0E6, 0xFF1A1E2A, fade)))
                if fade > 0.5:
                    c.drawCircle(820, 420, 80, paint(0xFF5B6785, stroke=4, alpha=fade))
        # countdown 8:20 -> 0:00 while "nothing happens"
        if t < DARK + 0.6:
            secs = max(0, int(500 * (1 - clamp(t / max(0.1, DARK - 0.15)))))
            a = 1 - clamp((t - DARK - 0.3) / 0.3)
            with pop(c, 0, t, 540, 330):
                card(c, 540, 330, 460, 190, 0xFF0A1A3A, r=40, alpha=0.9 * a)
                text(c, f"{secs // 60}:{secs % 60:02d}", 540, 320, 130, RED if secs < 60 else YELLOW, stroke=10, alpha=a)
        # light travel inset
        if L(1) - 0.05 < t < DARK:
            a = clamp((t - L(1)) / 0.3) * clamp((DARK - t) / 0.2)
            Y = 640
            card(c, 540, Y, 880, 260, 0xFF0A1A3A, r=40, alpha=0.92 * a)
            c.drawCircle(200, Y + 20, 60, paint(0xFFFFD23F, stroke=6, alpha=a))     # ghost sun (outline)
            c.drawCircle(880, Y + 20, 46, paint(0xFF3DA5F5, alpha=a))
            u = clamp((t - L(1)) / (DARK - L(1)))
            x = lerp(270, 830, u)
            c.drawLine(270, Y + 20, x, Y + 20, paint(0xFFFFE680, stroke=12, alpha=a))
            c.drawCircle(x, Y + 20, 16, paint(WHITE, alpha=a))
            text(c, "LAST SUNLIGHT · 8 MIN 20 S", 540, Y - 80, 34, WHITE, "ExtraBold", alpha=a)
        mood = "smile" if t < 0.3 else ("o" if t < DARK else "o")
        hero(c, 560, 1830, 2.3, mouth=mood, brows=None if t < 0.3 else "worried",
             pose=dict(la=30, ra=150, rf=-40) if t < DARK else dict(la=150, ra=150, lf=-30, rf=-30), sweat=(t * 0.9) if t > DARK else 0)
        if DARK <= t < DARK + 0.25:
            c.drawRect(skia.Rect.MakeWH(W, H), paint(BLACK, alpha=0.6 * (1 - (t - DARK) / 0.25)))

    elif t < SPACE1:                                                   # space view: Earth flies off on a tangent
        c.drawRect(skia.Rect.MakeWH(W, H), paint(0xFF02030A))
        stars(c, t, n=140, seed=8)
        cx, cy, R = 540, 640, 290
        dash = skia.Paint(AntiAlias=True, Color=0x55FFFFFF, Style=skia.Paint.kStroke_Style, StrokeWidth=4)
        dash.setPathEffect(skia.DashPathEffect.Make([18, 14], 0))
        c.drawCircle(cx, cy, R, dash)
        c.drawCircle(cx, cy, 70, skia.Paint(AntiAlias=True, Color=0x88FFD23F, Style=skia.Paint.kStroke_Style, StrokeWidth=6))
        text(c, "SUN: GONE", cx, cy, 34, 0xFFFFD23F, "ExtraBold")
        leave = word_t(4, 0.45)
        a0 = -math.pi / 2 - 0.6
        if t < leave:
            ang = a0 + (t - SPACE0) * 0.9
            ex, ey = cx + math.cos(ang) * R, cy + math.sin(ang) * R
        else:
            ang = a0 + (leave - SPACE0) * 0.9
            px, py = cx + math.cos(ang) * R, cy + math.sin(ang) * R
            tx, ty = -math.sin(ang), math.cos(ang)
            d = (t - leave) * 300
            ex, ey = px + tx * d, py + ty * d
            c.drawLine(px, py, ex, ey, paint(0xFF3DA5F5, stroke=6, alpha=0.7))
        c.drawCircle(ex, ey, 46, paint(0xFF3DA5F5)); c.drawCircle(ex - 12, ey - 10, 16, paint(0xFF5CC46B))
        if t > word_t(4, 0.75):
            with pop(c, word_t(4, 0.75), t, 540, 1560):
                card(c, 540, 1560, 560, 170, 0xFF0A1A3A, r=40, alpha=0.92)
                text(c, "30 km/s", 540, 1545, 96, YELLOW, stroke=9)
                text(c, "STRAIGHT INTO SPACE", 540, 1610, 30, WHITE, "Bold")

    else:
        # time-lapse of the freeze
        if t < L(7):                                                   # day 1 / week 1: dark park frosting over
            bg(c, "park.png", 1.08, (0.5, 0.55), dark=0.8, tint=(0xFF9FD3FF, 0.12 * clamp((t - L(6)) / 1.5)))
            stars(c, t, n=110, alpha=1)
            frost(c, clamp((t - L(6)) / 2.0) * 0.8)
            snow(c, t, clamp((t - L(6)) / 1.0))
            if L(5) - 0.05 < t < L(6):                                 # leaf goes grey
                g = clamp((t - word_t(5, 0.3)) / 1.0)
                with pop(c, L(5), t, 540, 560):
                    leaf = skia.Path(); leaf.moveTo(540, 430); leaf.cubicTo(700, 470, 700, 690, 540, 720)
                    leaf.cubicTo(380, 690, 380, 470, 540, 430); leaf.close()
                    c.drawPath(leaf, paint(lerp_col(0xFF4CAF50, 0xFF6B6B6B, g)))
                    c.drawLine(540, 450, 540, 720, paint(lerp_col(0xFF2E7D32, 0xFF4A4A4A, g), stroke=8))
                if t > word_t(5, 0.55):
                    xmark_(c, 540, 575, word_t(5, 0.55), t, 120)
            hero(c, 560, 1830, 2.3, mouth="frown", brows="worried", pose=dict(la=20, ra=20, lf=40, rf=40),
                 sweat=0)
            period(c, t, "DAY 1" if t < L(6) else "1 WEEK", L(5) if t < L(6) else L(6))
            thermometer(c, 960, 800, lerp(0.6, 0.3, clamp((t - L(6)) / 1.5)), "< 0 °C" if t > L(6) + 0.4 else "", 1.0)
        elif t < L(9):                                                 # month 2 / year 1: frozen ocean
            bg(c, "frozen_ocean.png", lerp(1.0, 1.1, ease((t - L(7)) / 6)), (0.5, 0.6))
            snow(c, t, 0.6)
            frost(c, 0.35 + 0.4 * clamp((t - L(8)) / 1.5))
            shiver = math.sin(t * 50) * (6 if t > L(8) else 2)
            hero(c, 560 + shiver, 1840, 2.3, mouth="o", brows="worried", pose=dict(la=20, ra=20, lf=50, rf=50))
            period(c, t, "2 MONTHS" if t < L(8) else "1 YEAR", L(7) if t < L(8) else L(8))
            thermometer(c, 960, 800, lerp(0.3, 0.06, clamp((t - L(8)) / 1.2)), "-70 °C" if t > word_t(8, 0.3) else "< 0 °C")
        elif t < L(10):                                                # geothermal refuge
            bg(c, "hot_spring.png", lerp(1.0, 1.08, ease((t - L(9)) / 6)), (0.5, 0.6))
            snow(c, t, 0.4)
            hero(c, 560, 1840, 2.3, mouth="smile", brows="worried", pose=dict(la=60, ra=60, lf=-60, rf=-60))
            for k, lab in enumerate(("HOT SPRINGS", "VOLCANOES", "DEEP SEA")):
                tk = word_t(9, 0.55 + 0.15 * k)
                if t > tk:
                    with pop(c, tk, t, 540, 400 + k * 120):
                        card(c, 540, 400 + k * 120, 520, 96, 0xFF0A1A3A, r=48, alpha=0.9)
                        text(c, lab, 540, 400 + k * 120, 52, ORANGE, "ExtraBold")
        elif t < SUN_BACK:                                             # ocean cross-section: ice on top, liquid below
            c.drawRect(skia.Rect.MakeWH(W, H), paint(0xFF02030A)); stars(c, t, n=80)
            c.drawRect(skia.Rect.MakeXYWH(0, 480, W, 220), paint(0xFFDCEFFF))
            for k in range(9):
                c.drawLine(k * 130, 480, k * 130 + 60, 700, paint(0xFFAFCFEA, stroke=5))
            c.drawRect(skia.Rect.MakeXYWH(0, 700, W, H - 700), skia.Paint(Shader=skia.GradientShader.MakeLinear(
                [(0, 700), (0, H)], [0xFF1E6FB8, 0xFF061C3A])))
            text(c, "ICE", 120, 590, 54, NIGHT, "ExtraBold", "left")
            text(c, "LIQUID WATER", 120, 1330, 54, 0xFF7FD7FF, "ExtraBold", "left", stroke=6)
            rng = np.random.default_rng(4)
            for k in range(6):
                fx = (rng.uniform(0, W) + t * rng.uniform(60, 140)) % (W + 200) - 100
                fy = rng.uniform(1400, 1800)
                f = skia.Path(); f.moveTo(fx, fy); f.lineTo(fx - 50, fy - 18); f.lineTo(fx - 50, fy + 18); f.close()
                c.drawOval(skia.Rect.MakeXYWH(fx - 10, fy - 16, 60, 32), paint(0xFF7FD7FF, alpha=0.8)); c.drawPath(f, paint(0xFF7FD7FF, alpha=0.8))
            if t > word_t(10, 0.55):
                with pop(c, word_t(10, 0.55), t, 540, 1560):
                    card(c, 540, 1560, 600, 170, 0xFF0A1A3A, r=40, alpha=0.92)
                    text(c, "~1,000 YEARS", 540, 1560, 92, YELLOW, stroke=9)
        else:                                                          # payoff: the Sun comes back
            u = ease_out((t - SUN_BACK) / 0.8)
            bg(c, "park.png", lerp(1.1, 1.0, u), (0.5, 0.55), dark=0.86 * (1 - u))
            sun(c, 250, 330, 120 * back((t - SUN_BACK) / 0.6), alpha=u)
            hero(c, 560, 1830, 2.3, mouth="smile", pose=dict(la=160, ra=160, lf=-10, rf=-10))
            if t > word_t(11, 0.55):
                with pop(c, word_t(11, 0.55), t, 600, 560):
                    card(c, 620, 560, 760, 200, 0xFF0A1A3A, r=44, alpha=0.93)
                    text(c, "5,000,000,000", 620, 535, 90, YELLOW, stroke=9)
                    text(c, "MORE YEARS", 620, 615, 40, WHITE, "ExtraBold")

    caption(c, GROUPS, t, keywords=KEY, punch={"THEN: DARKNESS"})
    return to_array(surf)


def lerp_col(a, b, u):
    u = clamp(u)
    ch = [int(lerp((a >> s) & 255, (b >> s) & 255, u)) for s in (24, 16, 8, 0)]
    return (ch[0] << 24) | (ch[1] << 16) | (ch[2] << 8) | ch[3]


def xmark_(c, x, y, t0, t, size=90, color=RED):
    k = 1 + 1.0 * (1 - ease_out((t - t0) / 0.22)); r = size * k
    c.drawLine(x - r, y - r, x + r, y + r, paint(color, stroke=size * 0.3))
    c.drawLine(x + r, y - r, x - r, y + r, paint(color, stroke=size * 0.3))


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
