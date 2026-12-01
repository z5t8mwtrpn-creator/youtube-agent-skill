"""flat.py - flat 2D vector toolkit for scenario Shorts (skia). No outlines, few bold colours, soft shadows.

Everything is drawn in code: stick figures with poses, a DC-9-style jet, clouds, counters, cards,
pop-in with overshoot. Captions follow the channel style: centre (~58 % height), Montserrat ExtraBold,
UPPERCASE, white with black stroke, one key word yellow.
"""
import math
import numpy as np
import skia

W, H = 1080, 1920
NIGHT = 0xFF0E1B3D
NIGHT2 = 0xFF1C2F66
YELLOW = 0xFFFFC21A
ORANGE = 0xFFFF7A1A
WHITE = 0xFFFFFFFF
RED = 0xFFE5484D
TEAL = 0xFF19B3A6      # Vesna's turquoise uniform
GREY = 0xFF5B6785
SKIN = 0xFFF4E3D3
BLACK = 0xFF000000

_TF = {}


def typeface(weight="ExtraBold"):
    if weight not in _TF:
        _TF[weight] = skia.Typeface.MakeFromFile(f"/usr/share/fonts/opentype/montserrat/Montserrat-{weight}.otf")
    return _TF[weight]


# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def back(t, s=1.9):
    """ease-out-back: overshoots then settles (pop-in)."""
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- paint helpers
def paint(color, stroke=0, alpha=1.0, cap=skia.Paint.kRound_Cap):
    p = skia.Paint(AntiAlias=True, Color=color)
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeCap(cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    if alpha < 1:
        p.setAlphaf(clamp(alpha) * p.getAlphaf())
    return p


def shadow(c, x, y, w, h, alpha=0.25):
    p = paint(BLACK, alpha=alpha)
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18))
    c.drawOval(skia.Rect.MakeXYWH(x - w / 2, y - h / 2, w, h), p)


def sky(c, top=NIGHT, bottom=NIGHT2):
    p = skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (0, H)], [top, bottom]))
    c.drawRect(skia.Rect.MakeWH(W, H), p)


def stars(c, t, n=70, seed=3, alpha=1.0):
    rng = np.random.default_rng(seed)
    for i in range(n):
        x, y, r = rng.uniform(0, W), rng.uniform(0, H * 0.75), rng.uniform(1.5, 4)
        tw = 0.55 + 0.45 * math.sin(t * rng.uniform(1, 3) + i)
        c.drawCircle(x, y, r, paint(WHITE, alpha=tw * alpha))


def cloud(c, x, y, s=1.0, color=0xFF2B427F, alpha=1.0):
    p = paint(color, alpha=alpha)
    for dx, dy, r in [(-70, 10, 55), (-10, -20, 75), (60, 0, 60), (110, 20, 40), (-120, 25, 38)]:
        c.drawCircle(x + dx * s, y + dy * s, r * s, p)
    c.drawRoundRect(skia.Rect.MakeXYWH(x - 160 * s, y + 10 * s, 310 * s, 60 * s), 30 * s, 30 * s, p)


def text(c, s, x, y, size, color=WHITE, weight="ExtraBold", align="center", stroke=0, alpha=1.0, scale=1.0):
    f = skia.Font(typeface(weight), size * scale)
    w = f.measureText(s)
    ox = {"center": -w / 2, "left": 0, "right": -w}[align]
    blob = skia.TextBlob.MakeFromString(s, f)
    if stroke:
        c.drawTextBlob(blob, x + ox, y + size * scale * 0.36, paint(BLACK, stroke=stroke * scale, alpha=alpha))
    c.drawTextBlob(blob, x + ox, y + size * scale * 0.36, paint(color, alpha=alpha))
    return w


def card(c, x, y, w, h, color=WHITE, r=36, alpha=1.0, scale=1.0):
    c.save(); c.translate(x, y); c.scale(scale, scale)
    shadow(c, 0, h / 2 + 14, w * 0.9, 40, 0.3 * alpha)
    c.drawRoundRect(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), r, r, paint(color, alpha=alpha))
    c.restore()


def pop(c, t0, t, x, y):
    """Context helper: scale around (x, y) with overshoot from t0. Use: with pop(...): draw."""
    return _Pop(c, back((t - t0) / 0.35) if t >= t0 else 0, x, y)


class _Pop:
    def __init__(self, c, k, x, y):
        self.c, self.k, self.x, self.y = c, k, x, y

    def __enter__(self):
        self.c.save(); self.c.translate(self.x, self.y); self.c.scale(max(self.k, 0.0001), max(self.k, 0.0001))
        self.c.translate(-self.x, -self.y)
        return self.k

    def __exit__(self, *a):
        self.c.restore()


# ---------------------------------------------------------------- characters & props
def stick(c, x, y, s=1.0, pose=None, body=WHITE, dress=None, cap=None, rot=0.0, face=True, alpha=1.0, mouth="line",
          hoodie=None, shorts=None, beanie=None, brows=None, sweat=0.0):
    """mouth: line | o | smile | frown; brows: None | worried | angry; sweat: 0..1 (drop slides down)."""
    """Stick figure standing at (x, y) = hips. pose: angles in degrees for arms/legs.
    keys: la, ra (left/right upper arm from vertical, + = outward), lf, rf (forearm extra),
          ll, rl (legs), head (tilt)."""
    q = dict(la=25, ra=25, lf=0, rf=0, ll=12, rl=12, head=0)
    q.update(pose or {})
    lw = 16 * s
    c.save(); c.translate(x, y); c.rotate(rot)
    shadow_alpha = 0 if rot else 0.22
    if shadow_alpha:
        shadow(c, 0, 150 * s, 120 * s, 22 * s, shadow_alpha * alpha)
    pb = paint(body, stroke=lw, alpha=alpha)
    torso_top = -110 * s

    def limb(px, py, a1, l1, a2, l2):
        x1 = px + math.sin(math.radians(a1)) * l1; y1 = py + math.cos(math.radians(a1)) * l1
        x2 = x1 + math.sin(math.radians(a1 + a2)) * l2; y2 = y1 + math.cos(math.radians(a1 + a2)) * l2
        path = skia.Path(); path.moveTo(px, py); path.lineTo(x1, y1); path.lineTo(x2, y2)
        c.drawPath(path, pb)

    limb(0, 0, -q["ll"], 75 * s, 0, 70 * s)          # legs
    limb(0, 0, q["rl"], 75 * s, 0, 70 * s)
    c.drawLine(0, 0, 0, torso_top, pb)                 # torso
    if dress:
        d = skia.Path(); d.moveTo(-14 * s, torso_top + 10 * s); d.lineTo(14 * s, torso_top + 10 * s)
        d.lineTo(48 * s, 28 * s); d.lineTo(-48 * s, 28 * s); d.close()
        c.drawPath(d, paint(dress, alpha=alpha))
    if shorts:
        sp = skia.Path(); sp.moveTo(-26 * s, -6 * s); sp.lineTo(26 * s, -6 * s); sp.lineTo(40 * s, 52 * s)
        sp.lineTo(6 * s, 52 * s); sp.lineTo(0, 20 * s); sp.lineTo(-6 * s, 52 * s); sp.lineTo(-40 * s, 52 * s); sp.close()
        c.drawPath(sp, paint(shorts, alpha=alpha))
    if hoodie:
        c.drawRoundRect(skia.Rect.MakeLTRB(-34 * s, torso_top - 4 * s, 34 * s, 8 * s), 22 * s, 22 * s, paint(hoodie, alpha=alpha))
    limb(0, torso_top + 12 * s, -(180 - q["la"]), 60 * s, -q["lf"], 55 * s)  # arms
    limb(0, torso_top + 12 * s, 180 - q["ra"], 60 * s, q["rf"], 55 * s)
    hx, hy = 0, torso_top - 48 * s
    c.save(); c.translate(hx, hy); c.rotate(q["head"])
    c.drawCircle(0, 0, 44 * s, paint(body, alpha=alpha))
    if face:
        c.drawCircle(-14 * s, -4 * s, 5.5 * s, paint(NIGHT, alpha=alpha))
        c.drawCircle(14 * s, -4 * s, 5.5 * s, paint(NIGHT, alpha=alpha))
        if mouth == "o":
            c.drawOval(skia.Rect.MakeXYWH(-9 * s, 8 * s, 18 * s, 24 * s), paint(NIGHT, alpha=alpha))
        elif mouth in ("smile", "frown"):
            arc = skia.Path(); r = skia.Rect.MakeXYWH(-14 * s, (4 if mouth == "smile" else 16) * s, 28 * s, 22 * s)
            arc.addArc(r, 20 if mouth == "smile" else 200, 140)
            c.drawPath(arc, paint(NIGHT, stroke=5 * s, alpha=alpha))
        else:
            c.drawLine(-9 * s, 18 * s, 9 * s, 18 * s, paint(NIGHT, stroke=5 * s, alpha=alpha))
    if face and brows:
        tilt = 1 if brows == "angry" else -1
        for side in (-1, 1):
            c.drawLine(side * 22 * s, (-17 - 5 * tilt) * s, side * 7 * s, (-17 + 5 * tilt) * s,
                       paint(NIGHT, stroke=5 * s, alpha=alpha))
    if sweat:
        dy = 30 * s * (sweat % 1.0)
        drop = skia.Path(); drop.moveTo(40 * s, -30 * s + dy); drop.cubicTo(52 * s, -10 * s + dy, 52 * s, 0 + dy, 40 * s, 2 * s + dy)
        drop.cubicTo(28 * s, 0 + dy, 28 * s, -10 * s + dy, 40 * s, -30 * s + dy)
        c.drawPath(drop, paint(0xFF7FD7FF, alpha=alpha))
    if cap:
        c.drawRoundRect(skia.Rect.MakeXYWH(-30 * s, -58 * s, 60 * s, 22 * s), 8 * s, 8 * s, paint(cap, alpha=alpha))
    if beanie:
        bp = skia.Path(); bp.addArc(skia.Rect.MakeXYWH(-46 * s, -80 * s, 92 * s, 92 * s), 180, 180)
        c.drawPath(bp, paint(beanie, alpha=alpha))
        c.drawRoundRect(skia.Rect.MakeXYWH(-48 * s, -40 * s, 96 * s, 16 * s), 8 * s, 8 * s, paint(beanie, alpha=alpha))
        c.drawCircle(0, -84 * s, 12 * s, paint(beanie, alpha=alpha))
    c.restore()
    c.restore()


def jet(c, x, y, s=1.0, color=WHITE, stripe=TEAL, rot=0.0, alpha=1.0, part=None, windows=True):
    """DC-9-style twin-jet, nose to the right. part: None (whole) or 'front'/'mid'/'tail' (broken pieces)."""
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    p = paint(color, alpha=alpha); ps = paint(stripe, alpha=alpha)
    clip = {"front": (110, 400), "mid": (-90, 110), "tail": (-400, -90)}.get(part)
    if clip:
        c.save(); c.clipRect(skia.Rect.MakeLTRB(clip[0], -200, clip[1], 200))
    c.drawRoundRect(skia.Rect.MakeLTRB(-300, -38, 300, 38), 38, 38, p)        # fuselage
    nose = skia.Path(); nose.moveTo(280, -38); nose.cubicTo(340, -38, 360, 0, 360, 0)
    nose.cubicTo(360, 0, 340, 38, 280, 38); nose.close(); c.drawPath(nose, p)
    c.drawRect(skia.Rect.MakeLTRB(-290, 4, 330, 16), ps)                      # cheat line
    wing = skia.Path(); wing.moveTo(40, 20); wing.lineTo(-60, 110); wing.lineTo(-100, 110); wing.lineTo(-40, 20); wing.close()
    c.drawPath(wing, paint(0xFFD9DEE8, alpha=alpha))
    fin = skia.Path(); fin.moveTo(-230, -38); fin.lineTo(-300, -170); fin.lineTo(-250, -170); fin.lineTo(-170, -38); fin.close()
    c.drawPath(fin, p)
    c.drawRoundRect(skia.Rect.MakeLTRB(-330, -182, -200, -160), 10, 10, p)    # T-tail
    c.drawRoundRect(skia.Rect.MakeLTRB(-250, -86, -150, -50), 18, 18, paint(0xFFD9DEE8, alpha=alpha))  # rear engine
    if windows:
        for wx in range(-200, 250, 34):
            c.drawCircle(wx, -12, 7, paint(NIGHT2, alpha=alpha))
    c.drawPath(_cockpit(), paint(NIGHT, alpha=alpha))
    if clip:
        c.restore()
    c.restore()


def _cockpit():
    p = skia.Path(); p.moveTo(300, -24); p.lineTo(335, -20); p.lineTo(345, -6); p.lineTo(300, -6); p.close(); return p


def suitcase(c, x, y, s=1.0, color=ORANGE, glow=0.0):
    if glow:
        g = paint(YELLOW, alpha=glow * 0.6); g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 40 * s))
        c.drawCircle(x, y, 110 * s, g)
    c.drawRoundRect(skia.Rect.MakeXYWH(x - 70 * s, y - 50 * s, 140 * s, 100 * s), 16 * s, 16 * s, paint(color))
    c.drawRoundRect(skia.Rect.MakeXYWH(x - 25 * s, y - 72 * s, 50 * s, 26 * s), 10 * s, 10 * s, paint(color, stroke=10 * s))
    c.drawRect(skia.Rect.MakeXYWH(x - 70 * s, y - 6 * s, 140 * s, 12 * s), paint(0xFFB8540F))


def trolley(c, x, y, s=1.0):
    c.drawRoundRect(skia.Rect.MakeXYWH(x - 55 * s, y - 120 * s, 110 * s, 170 * s), 12 * s, 12 * s, paint(0xFFC9CED8))
    for k in range(3):
        c.drawRect(skia.Rect.MakeXYWH(x - 45 * s, y - 105 * s + k * 50 * s, 90 * s, 6 * s), paint(0xFF9AA2B1))
    for wx in (-35, 35):
        c.drawCircle(x + wx * s, y + 58 * s, 12 * s, paint(GREY))


def counter(c, label, value, t_in, t, x=W - 50, y=250, color=YELLOW):
    a = ease((t - t_in) / 0.3)
    if a <= 0:
        return
    text(c, label, x, y - 46, 34, WHITE, "Bold", "right", alpha=a * 0.85)
    text(c, value, x, y + 20, 96, color, "ExtraBold", "right", stroke=10, alpha=a)


def burst(c, x, y, t, t0, n=14, color=YELLOW, r0=40, r1=260):
    u = (t - t0) / 0.5
    if not 0 <= u <= 1:
        return
    for k in range(n):
        ang = 2 * math.pi * k / n
        a, b = lerp(r0, r1, ease_out(u)), lerp(r0, r1, ease_out(u)) + 60 * (1 - u)
        c.drawLine(x + math.cos(ang) * a, y + math.sin(ang) * a, x + math.cos(ang) * b, y + math.sin(ang) * b,
                   paint(color, stroke=14 * (1 - u) + 2))


# ---------------------------------------------------------------- frame + captions
def new_surface():
    return skia.Surface(W, H)


def to_array(surface):
    img = surface.makeImageSnapshot()
    return np.asarray(img.toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3].copy()


def caption(c, groups, t, keywords=(), punch=()):
    """groups: [(start, end, 'TEXT')]. Centre caption; keyword yellow; punch lines huge and yellow."""
    g = next((g for g in groups if g[0] <= t < g[1]), None)
    if not g:
        return
    s = g[2].upper()
    k = 1.0 if g[0] <= 0 else back((t - g[0]) / 0.18)  # the hook caption is fully there on frame 0
    big = s.strip(".!?,") in punch
    size = 150 if big else 86
    f = skia.Font(typeface(), size)
    words = s.split()
    # wrap into lines of <= 900 px
    lines, cur = [], []
    for w in words:
        if cur and f.measureText(" ".join(cur + [w])) > 900:
            lines.append(cur); cur = []
        cur.append(w)
    lines.append(cur)
    y0 = 1115 - (len(lines) - 1) * size * 0.58
    c.save(); c.translate(W / 2, 1115); c.scale(k, k); c.translate(-W / 2, -1115)
    for n, line in enumerate(lines):
        widths = [f.measureText(w) for w in line]
        sp = f.measureText(" ")
        x = W / 2 - (sum(widths) + sp * (len(line) - 1)) / 2
        for w, wd in zip(line, widths):
            col = YELLOW if big or w.strip(".,!?").lower() in keywords else WHITE
            blob = skia.TextBlob.MakeFromString(w, f)
            yy = y0 + n * size * 1.12 + size * 0.36
            c.drawTextBlob(blob, x, yy, paint(BLACK, stroke=size * 0.16))
            c.drawTextBlob(blob, x, yy, paint(col))
            x += wd + sp
    c.restore()
