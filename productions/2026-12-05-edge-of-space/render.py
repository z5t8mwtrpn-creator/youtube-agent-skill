#!/usr/bin/env python3
"""'You're about to jump from the edge of space.' - stratosphere jump (English), no "Part 2".

Hook at 39 km in the open capsule door -> flashback ascent from the ground (sky blue -> black, clouds and a jet
fall away, altitude ruler + counter, Armstrong-limit card) -> door, jump -> free fall with speed lines and live
altitude/speed -> Mach 1 shock cone -> flat spin with red vignette -> control -> 4:20 timer -> parachute ->
desert landing -> real payoff card (2012 record).

    .venv/bin/python productions/2026-12-05-edge-of-space/render.py [--preview 0 3 ...]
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
    ("You're about to jump from the edge of space.", None),
    ("A giant balloon pulls you up.", None),
    ("8,800 meters. Higher than Mount Everest.", "Eight thousand eight hundred meters. Higher than Mount Everest."),
    ("10 kilometers. Passenger jets are below you now.", "Ten kilometers. Passenger jets are below you now."),
    ("19 kilometers. Without your suit, your saliva would boil.", "Nineteen kilometers. Without your suit, your saliva would boil."),
    ("39 kilometers. The sky is black. The Earth curves.", "Thirty-nine kilometers. The sky is black. The Earth curves."),
    ("You open the door. And you jump.", None),
    ("You fall faster. And faster.", None),
    ("Over 1,300 kilometers per hour.", "Over thirteen hundred kilometers per hour."),
    ("You just broke the sound barrier. With your body.", None),
    ("Then you start spinning. Out of control.", None),
    ("One mistake, and you black out.", None),
    ("You fight it. You get control back.", None),
    ("4 minutes and 20 seconds of free fall.", "Four minutes and twenty seconds of free fall."),
    ("Parachute.", None),
    ("You land. Alive.", None),
    ("A real man did this in 2012. Felix Baumgartner. The first human to break the sound barrier in free fall.", None),
]
DISPLAY = [d for d, _ in LINES]
SPOKEN = [s or d for d, s in LINES]
KEY = {"edge", "space.", "balloon", "8,800", "everest.", "10", "jets", "19", "saliva", "boil.", "39", "black.",
       "curves.", "jump.", "faster.", "1,300", "sound", "barrier.", "body.", "spinning.", "control.", "black",
       "out.", "4", "20", "parachute.", "alive.", "2012.", "first", "human"}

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
    parts = [p for p in re.split(r"(?<=[.!?])\s+", line) if p]
    if len(parts) > 1 and len(line) > 30:
        span = LINE_T[i][1] - LINE_T[i][0]; tt = a0
        for k, p in enumerate(parts):
            dur = span * len(p) / len(line)
            GROUPS.append((tt, b0 if k == len(parts) - 1 else tt + dur, p)); tt += dur
    else:
        GROUPS.append((a0, b0, line))

JUMP = word_t(6, 0.72)          # "...And you jump."
MACH = Le(9) + 0.08             # boom lands after the sentence
SPIN0, SPIN1 = L(10), word_t(12, 0.6)
CHUTE = L(14)
LAND = L(15)

# ------------------------------------------------------------------ altitude (m) and speed (km/h)
ASC = [(L(1), 0), (L(2) + 0.3, 8849), (L(3) + 0.3, 10000), (L(4) + 0.3, 19000), (L(5) + 0.3, 38969)]
FALL = [(JUMP, 38969), (L(9), 33000), (L(13), 24000), (L(14), 2500), (LAND, 0)]


def curve(pts, t):
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t < t1:
            return lerp(v0, v1, ease((t - t0) / max(0.01, t1 - t0)))
    return pts[-1][1]


def altitude(t):
    if t < L(1):
        return 38969
    if t < JUMP:
        return curve(ASC, t)
    return curve(FALL, t)


def speed(t):
    if t < JUMP:
        return 0
    if t < Le(8):
        return 1342 * ease_out((t - JUMP) / (Le(8) - JUMP))
    if t < CHUTE:
        return lerp(1342, 180, ease((t - Le(8)) / (CHUTE - Le(8))))
    if t < LAND:
        return lerp(180, 18, ease_out((t - CHUTE) / 0.8))
    return 0


# ------------------------------------------------------------------ images
IMG = {}


def image(name, bg=False):
    if name not in IMG:
        im = Image.open(os.path.join(HERE, "assets", name)).convert("RGBA")
        if bg:
            im = im.resize((1080 + 240, 1920 + 426), Image.LANCZOS)
        IMG[name] = skia.Image.fromarray(np.ascontiguousarray(np.asarray(im)))
    return IMG[name]


def bg(c, name, zoom=1.0, focus=(0.5, 0.5), alpha=1.0, dy=0.0):
    img = image(name, bg=True)
    sw, sh = img.width() / zoom, img.height() / zoom
    sx = (img.width() - sw) * focus[0]; sy = (img.height() - sh) * focus[1] + dy
    p = skia.Paint(AntiAlias=True); p.setAlphaf(clamp(alpha))
    c.drawImageRect(img, skia.Rect.MakeXYWH(sx, sy, sw, sh), skia.Rect.MakeWH(W, H),
                    skia.SamplingOptions(skia.FilterMode.kLinear), p)


def argb(c, a=255):
    return (a << 24) | (c[0] << 16) | (c[1] << 8) | c[2]


def sky_for(alt):
    stops = [(0, (120, 190, 240), (205, 232, 250)), (10000, (40, 110, 200), (110, 175, 235)),
             (20000, (14, 40, 110), (40, 100, 190)), (30000, (5, 12, 40), (20, 50, 120)), (39000, (0, 0, 6), (10, 25, 70))]
    for (a0, t0, b0), (a1, t1, b1) in zip(stops, stops[1:]):
        if alt <= a1:
            u = (alt - a0) / (a1 - a0)
            return tuple(int(lerp(x, y, u)) for x, y in zip(t0, t1)), tuple(int(lerp(x, y, u)) for x, y in zip(b0, b1))
    return stops[-1][1], stops[-1][2]


# ------------------------------------------------------------------ pieces
_T = [0.0]


def hero(c, x, y, s, rot=0.0, **kw):
    """the hero in a white pressure suit: stick figure + helmet bubble with visor glare."""
    bob = 5 * s * math.sin(_T[0] * 4.0)
    stick(c, x, y - bob, s, body=WHITE, hoodie=0xFFE9EDF3, shorts=0xFF9AA4B5, beanie=None, rot=rot, **kw)
    # helmet (drawn in the same frame as the head)
    c.save(); c.translate(x, y - bob); c.rotate(rot)
    hx, hy = 0, -110 * s - 48 * s
    c.drawCircle(hx, hy, 62 * s, paint(0xFFBFD8F2, alpha=0.35))
    c.drawCircle(hx, hy, 62 * s, paint(WHITE, stroke=9 * s))
    glare = skia.Path(); glare.addArc(skia.Rect.MakeXYWH(hx - 48 * s, hy - 48 * s, 96 * s, 96 * s), 200, 60)
    c.drawPath(glare, paint(WHITE, stroke=7 * s, alpha=0.8))
    c.drawRoundRect(skia.Rect.MakeXYWH(hx - 40 * s, hy + 50 * s, 80 * s, 22 * s), 10 * s, 10 * s, paint(ORANGE))  # collar ring
    c.restore()


def balloon(c, x, y_bottom, s=1.0, alpha=1.0):
    p = skia.Path(); top = y_bottom - 1150 * s
    p.moveTo(x, y_bottom); p.cubicTo(x - 520 * s, y_bottom - 380 * s, x - 520 * s, top, x, top)
    p.cubicTo(x + 520 * s, top, x + 520 * s, y_bottom - 380 * s, x, y_bottom); p.close()
    c.drawPath(p, paint(0xFFF1F4F8, alpha=0.92 * alpha))
    for k in (-0.55, -0.2, 0.2, 0.55):
        seam = skia.Path(); seam.moveTo(x, y_bottom)
        seam.cubicTo(x + k * 520 * s, y_bottom - 380 * s, x + k * 520 * s, top + 60 * s, x, top)
        c.drawPath(seam, paint(0xFFD4DCE6, stroke=4, alpha=alpha))


def capsule(c, x, y, s=1.0, door=0.0, alpha=1.0, hero_in=True, t=0.0, mood="o"):
    """capsule centred at x,y; door 0..1 open. Hero stands inside, big."""
    c.save(); c.translate(x, y); c.scale(s, s)
    for dx in (-150, 150):
        c.drawLine(dx, -330, 0, -560, paint(0xFFCFD6E0, stroke=5, alpha=alpha))
    shadow(c, 0, 330, 420, 40, 0.25 * alpha)
    c.drawRoundRect(skia.Rect.MakeXYWH(-230, -330, 460, 640), 120, 120, paint(0xFFE2E8F0, alpha=alpha))
    c.drawRoundRect(skia.Rect.MakeXYWH(-230, -330, 460, 640), 120, 120, paint(0xFF9AA4B5, stroke=10, alpha=alpha))
    c.drawRoundRect(skia.Rect.MakeXYWH(-170, -250, 340, 500), 60, 60, paint(0xFF0B1630, alpha=alpha))     # doorway
    if hero_in:
        c.save(); clip = skia.Path(); clip.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-170, -250, 340, 520), 60, 60))
        c.clipPath(clip, doAntiAlias=True)
        hero(c, 0, 150, 1.25, mouth=mood, brows="worried" if mood != "smile" else None,
             pose=dict(la=35, ra=35, ll=14, rl=14))
        c.restore()
    if door < 1:   # glass door: you always see the hero; it slides open
        dx = 340 * ease(door)
        c.drawRoundRect(skia.Rect.MakeXYWH(-170 + dx, -250, 340, 500), 60, 60, paint(0xFFBFD8F2, alpha=0.22 * alpha * (1 - door)))
        c.drawRoundRect(skia.Rect.MakeXYWH(-170 + dx, -250, 340, 500), 60, 60, paint(0xFFC9D2DE, stroke=14, alpha=alpha * (1 - door)))
        gl = skia.Path(); gl.moveTo(-120 + dx, -200); gl.lineTo(-40 + dx, -200); gl.lineTo(-140 + dx, 60); gl.close()
        c.drawPath(gl, paint(WHITE, alpha=0.18 * alpha * (1 - door)))
    c.drawRoundRect(skia.Rect.MakeXYWH(-250, 300, 500, 40), 16, 16, paint(0xFF9AA4B5, alpha=alpha))           # step
    c.restore()


def clouds_layer(c, t, alt, rising=True):
    """clouds that fall away below during the ascent (visible up to ~13 km)."""
    a = clamp(1 - (alt - 9000) / 4000)
    if a <= 0:
        return
    rng = np.random.default_rng(5)
    for k in range(7):
        x = rng.uniform(-100, W + 100); base = rng.uniform(0, 1)
        y = 1250 + base * 900 + alt * 0.12 * (0.6 + base)
        cloud(c, x, (y % 3000) - 200, rng.uniform(1.0, 1.9), 0xFFFFFFFF, alpha=0.85 * a)


def speed_lines(c, t, v):
    if v < 40:
        return
    a = clamp(v / 900)
    rng = np.random.default_rng(11)
    for k in range(34):
        x = rng.uniform(0, W); ln = rng.uniform(120, 420) * (0.4 + a)
        y = (rng.uniform(0, H) - t * (900 + 2200 * a)) % (H + 400) - 200
        c.drawLine(x, y, x, y + ln, paint(WHITE, stroke=rng.uniform(2, 5), alpha=0.18 + 0.35 * a))


RX, RT, RB = 64, 330, 1700
RMARKS = [(8849, "EVEREST"), (10000, "JETS"), (19000, "ARMSTRONG LIMIT"), (38969, "JUMP")]


def ruler(c, t, alt):
    a = clamp((t - L(1) - 0.3) / 0.4) * (1 - clamp((t - CHUTE) / 0.5))
    if a <= 0:
        return
    y = lambda m: lerp(RB, RT, m / 40000)
    c.drawRoundRect(skia.Rect.MakeXYWH(RX - 6, RT, 12, RB - RT), 6, 6, paint(WHITE, alpha=0.25 * a))
    c.drawRoundRect(skia.Rect.MakeXYWH(RX - 6, y(alt), 12, RB - y(alt)), 6, 6, paint(YELLOW, alpha=0.9 * a))
    for m, lab in RMARKS:
        reached = alt >= m - 1 or t > JUMP
        c.drawLine(RX - 16, y(m), RX + 16, y(m), paint(YELLOW if reached else WHITE, stroke=4, alpha=a))
        text(c, lab, RX + 26, y(m), 30, YELLOW if reached else WHITE, "ExtraBold", "left", stroke=5,
             alpha=a * (1 if reached else 0.55))
    tri = skia.Path(); yy = y(alt)
    tri.moveTo(RX + 10, yy); tri.lineTo(RX + 36, yy - 16); tri.lineTo(RX + 36, yy + 16); tri.close()
    c.drawPath(tri, paint(YELLOW, alpha=a))


def hud(c, t, alt, v):
    km = alt / 1000
    text(c, "ALTITUDE", W - 50, 160, 34, WHITE, "Bold", "right", alpha=0.85)
    text(c, f"{km:,.1f} km" if km >= 1 else f"{alt:,.0f} m", W - 50, 235, 104, YELLOW, "ExtraBold", "right", stroke=10)
    if t > JUMP and t < LAND + 0.5:
        text(c, f"{v:,.0f} km/h", W - 50, 335, 70, 0xFF7FD7FF, "ExtraBold", "right", stroke=8)


def info_card(c, t, t0, t1, title, sub, y=1560, color=YELLOW):
    if not t0 - 0.05 < t < t1:
        return
    a = clamp((t - t0) / 0.25) * clamp((t1 - t) / 0.25)
    with pop(c, t0, t, 540, y):
        card(c, 540, y, 860, 220, 0xFF0A1A3A, r=40, alpha=0.93 * a)
        text(c, title, 540, y - 40, 62, color, "ExtraBold", alpha=a)
        text(c, sub, 540, y + 45, 40, WHITE, "Bold", alpha=a)


def stamp(c, s, x, y, t0, t, color=RED, size=110, rot=-8):
    if t < t0:
        return
    k = 1 + 1.3 * (1 - ease_out((t - t0) / 0.22))
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(k, k)
    f = skia.Font(typeface(), size); w = f.measureText(s)
    c.drawRoundRect(skia.Rect.MakeXYWH(-w / 2 - 30, -size * 0.75, w + 60, size * 1.5), 22, 22, paint(color, stroke=13))
    text(c, s, 0, 0, size, color)
    c.restore()


def parachute(c, x, y, s, open_u):
    if open_u <= 0:
        return
    k = back(open_u)
    c.save(); c.translate(x, y); c.scale(s * k, s * min(1.0, k))
    can = skia.Path(); can.moveTo(-330, 0); can.cubicTo(-330, -330, 330, -330, 330, 0)
    for j in range(6, -1, -1):
        xx = -330 + j * 110
        can.quadTo(xx + 55, 40, xx, 0) if j < 6 else None
    can.close()
    c.drawPath(can, paint(ORANGE))
    for j in range(1, 6, 2):
        seg = skia.Path(); xx = -330 + j * 110
        seg.moveTo(xx, 0); seg.cubicTo(xx, -200, xx + 110, -200, xx + 110, 0); seg.close()
        c.drawPath(seg, paint(WHITE))
    for xx in (-320, -160, 0, 160, 320):
        c.drawLine(xx, 10, 0, 520, paint(0xFFE6EAF0, stroke=4))
    c.restore()


def draw(t):
    _T[0] = t
    surf = new_surface(); c = surf.getCanvas()
    alt = altitude(t); v = speed(t)
    top, bot = sky_for(alt)
    c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (0, H)], [argb(top), argb(bot)])))
    stars(c, t, n=90, alpha=clamp((alt - 22000) / 12000))

    # earth-from-39-km plate: hook, the top of the ascent, and the first part of the fall
    edge_a = 0.0
    if t < L(1):
        edge_a = 1.0
    elif L(5) - 0.3 < t < CHUTE:
        edge_a = clamp((t - L(5) + 0.3) / 0.8) if t < JUMP else 1.0
    if edge_a:
        zoom = 1.0 if t < JUMP else lerp(1.0, 1.9, ease((t - JUMP) / (CHUTE - JUMP)))
        bg(c, "earth_39km.png", zoom, (0.5, 0.7), alpha=edge_a)
    if t > CHUTE - 0.6:
        bg(c, "desert.png", lerp(1.25, 1.0, ease((t - CHUTE) / 3.0)), (0.5, 0.6),
           alpha=clamp((t - CHUTE + 0.6) / 0.8))

    if L(1) <= t < JUMP:                                                     # ascent
        ground_y = 1720 + alt * 0.4
        if ground_y < H + 400:
            c.drawRect(skia.Rect.MakeLTRB(0, ground_y, W, H + 600), paint(0xFFD9B27A))
            c.drawRect(skia.Rect.MakeLTRB(0, ground_y, W, ground_y + 30), paint(0xFFC29A62))
        clouds_layer(c, t, alt)
        if L(3) - 0.3 < t < L(4):                                            # jet far below
            u = clamp((t - L(3) + 0.3) / (L(4) - L(3) + 0.3))
            jet(c, lerp(-300, W + 300, u), 1560 + 120 * u, 0.55)
        door = ease((t - L(6)) / 0.6) if t > L(6) else 0.0
        mood = "smile" if t < L(3) else "o"
        balloon(c, 540, 120 + 6 * math.sin(t * 1.2), 0.9)
        capsule(c, 540, 660 + 8 * math.sin(t * 1.2), 1.26, door=door, t=t, mood=mood)
        info_card(c, t, L(2) + 0.6, L(3) - 0.1, "8,849 m", "MOUNT EVEREST IS BELOW YOU")
        info_card(c, t, L(4) + 0.4, L(5) - 0.1, "WATER BOILS AT 37 °C", "ARMSTRONG LIMIT · 19 KM", color=0xFF7FD7FF)
    elif t < L(1):                                                           # hook: standing in the open door at 39 km
        capsule(c, 540, 660, 1.26, door=1.0, t=t, hero_in=True, mood="o")
    else:                                                                    # jump and fall
        u = clamp((t - JUMP) / 0.6)
        if u < 1:
            capsule(c, 540, lerp(660, -700, ease(u)), 1.26, door=1.0, hero_in=False)
        speed_lines(c, t, v)
        spin = 0.0
        if SPIN0 < t < SPIN1 + 1.2:
            ramp = clamp((t - SPIN0) / (SPIN1 - SPIN0))
            decay = 1 - clamp((t - SPIN1) / 1.2)
            spin = (t - SPIN0) * 620 * ramp * decay + (t - SPIN0) * 120
        rot = spin + 8 * math.sin(t * 2)
        fy = 640 if t < CHUTE else lerp(640, 760, ease((t - CHUTE) / 0.6))
        if t < LAND:
            open_u = clamp((t - CHUTE) / 0.45)
            parachute(c, 540, fy - 470, 1.0, open_u)
            pose = dict(la=150, ra=150, lf=-20, rf=-20, ll=35, rl=35) if open_u == 0 else dict(la=165, ra=165, ll=10, rl=10)
            mood = "o" if t < SPIN1 else ("smile" if t > CHUTE else "line")
            hero(c, 540, fy + 160, 2.1, rot=rot if open_u == 0 else 0, mouth=mood,
                 brows="worried" if SPIN0 < t < SPIN1 else None, pose=pose)
            if L(9) - 0.1 < t < L(10):                                       # Mach 1 shock cone
                k = clamp((t - L(9) + 0.1) / 0.4)
                cone = skia.Path(); cone.moveTo(540, fy - 280); cone.lineTo(540 - 420 * k, fy + 520); cone.lineTo(540 + 420 * k, fy + 520); cone.close()
                c.drawPath(cone, paint(WHITE, stroke=14, alpha=0.6 * (1 - 0.5 * k)))
                c.drawPath(cone, paint(WHITE, alpha=0.08))
        else:                                                                # landed
            land_u = ease_out((t - LAND) / 0.5)
            hero(c, 540, lerp(1300, 1620, land_u), 2.3, mouth="smile",
                 pose=dict(la=160, ra=160, lf=-10, rf=-10, ll=18, rl=18) if t > LAND + 0.5 else dict(la=60, ra=60))
            if t < LAND + 1.4:
                rng = np.random.default_rng(2); uu = clamp((t - LAND - 0.2) / 1.2)
                for k in range(18):
                    ang = rng.uniform(math.pi, 2 * math.pi); r = 80 + 380 * ease_out(uu) * rng.uniform(0.4, 1)
                    c.drawCircle(540 + math.cos(ang) * r, 1890 + math.sin(ang) * r * 0.3, 26 + 30 * uu,
                                 paint(0xFFE3C79A, alpha=0.5 * (1 - uu)))
        # red pulse during the spin
        if SPIN0 < t < SPIN1:
            pulse = 0.5 + 0.5 * math.sin(t * 14)
            vg = skia.GradientShader.MakeRadial((W / 2, H / 2), H * 0.7, [argb((200, 0, 0), 0), argb((200, 0, 0), int(160 * pulse))])
            c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=vg))
        if L(13) - 0.05 < t < L(14):                                         # 4:20 timer
            secs = int(260 * ease_out((t - L(13)) / max(0.3, L(14) - L(13) - 0.2)))
            with pop(c, L(13), t, 540, 1560):
                card(c, 540, 1560, 520, 200, 0xFF0A1A3A, r=40, alpha=0.93)
                text(c, f"{secs // 60}:{secs % 60:02d}", 540, 1540, 120, YELLOW, stroke=10)
                text(c, "FREE FALL", 540, 1625, 36, WHITE, "Bold")

    if t > L(9) + 0.05:
        stamp(c, "MACH 1", 760, 1500, L(9) + 0.05, t, YELLOW, 100, -8) if t < L(10) else None
    if t > L(16):                                                            # real payoff card
        with pop(c, L(16), t, 540, 470):
            card(c, 540, 470, 900, 300, 0xFF0A1A3A, r=44, alpha=0.95)
            c.drawCircle(220, 470, 80, paint(YELLOW)); text(c, "1", 220, 470, 90, NIGHT)
            text(c, "2012 · 38,969 m", 600, 400, 56, YELLOW, "ExtraBold")
            text(c, "FIRST HUMAN TO BREAK", 600, 470, 42, WHITE, "ExtraBold")
            text(c, "THE SOUND BARRIER", 600, 520, 42, WHITE, "ExtraBold")
            text(c, "IN FREE FALL", 600, 570, 42, WHITE, "ExtraBold")

    # flashes: jump and the sonic boom
    for ft, dur in ((JUMP, 0.2), (MACH, 0.25)):
        if 0 <= t - ft < dur:
            c.drawRect(skia.Rect.MakeWH(W, H), paint(WHITE, alpha=0.55 * (1 - (t - ft) / dur)))

    ruler(c, t, alt)
    if t < LAND + 0.4 or t < L(16):
        hud(c, t, alt, v)
    caption(c, GROUPS, t, keywords=KEY, punch={"PARACHUTE"})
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
