"""clean.py - "clean UI kinetic typography" style kit (skia).

Style reference analysed on 2026-12-02 (screen recording of a German TikTok, 16:9 video letterboxed in the app):
white/light-grey UI world, Helvetica-like grotesk with mixed weights in one line, words appear one by one exactly
with the voice (blur-in + small rise), a black highlight box with white text for the key word, iOS-like mockups
(day picker, big clock, chat bubble, input field with live typing + cursor, notifications, video player, buttons),
soft long shadows, slow push-in, fast motion-blurred whip transitions, one red accent.
We copy the *style* (motion and look), never the creator's content, logo or footage.

Everything here draws one still at time t; real motion blur = average several sub-frames (see motion_blur()).
"""
import math
import numpy as np
import skia

W, H = 1080, 1920
INK = 0xFF111111
SOFT = 0xFF8E8E93
LINE = 0xFFD1D1D6
CARD = 0xFFFFFFFF
RED = 0xFFFF3B30
BLUE = 0xFF0A84FF
GREEN = 0xFF34C759
BG_TOP, BG_BOT = 0xFFF7F7F9, 0xFFE4E4EA

_F = {}


def font(size, weight="Regular"):
    key = (size, weight)
    if key not in _F:
        tf = skia.Typeface.MakeFromFile(f"/usr/share/fonts/opentype/inter/Inter-{weight}.otf")
        f = skia.Font(tf, size); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kSubpixelAntiAlias)
        _F[key] = f
    return _F[key]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 4          # snappy, AE-like "easy ease out"


def ease_io(t):
    t = clamp(t)
    return 3 * t * t - 2 * t * t * t


def paint(color, alpha=1.0, stroke=0, blur=0):
    p = skia.Paint(AntiAlias=True, Color=color)
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeCap(skia.Paint.kRound_Cap)
    if alpha < 1:
        p.setAlphaf(clamp(alpha) * p.getAlphaf())
    if blur > 0.3:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def background(c, push=0.0):
    c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (0, H)], [BG_TOP, BG_BOT])))
    v = skia.GradientShader.MakeRadial((W / 2, H * 0.42), H * 0.8, [0x00000000, 0x14000000])
    c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=v))


def soft_shadow(c, rect, r, strength=0.16, dy=24, spread=40):
    sh = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(rect.left(), rect.top() + dy, rect.width(), rect.height()), r, r)
    c.drawRRect(sh, paint(0xFF000000, alpha=strength, blur=spread))


# ------------------------------------------------------------------ kinetic text
def words_line(c, x, y, parts, t, size=72, align="center", rise=26, blur_in=14, color=INK):
    """parts: [(word, t_appear, weight, style)] with style None | 'box' (black box, white text) | 'red'.
    Each word fades in from blur + rise, exactly at its voice timestamp."""
    sp = font(size).measureText(" ")
    widths = [font(size, w[2]).measureText(w[0]) + (size * 0.36 if w[3] == "box" else 0) for w in parts]
    total = sum(widths) + sp * (len(parts) - 1)
    cx = x - total / 2 if align == "center" else x
    for (word, ta, weight, style), wd in zip(parts, widths):
        u = ease_out((t - ta) / 0.32) if t >= ta else 0.0
        if u > 0:
            yy = y + rise * (1 - u)
            b = blur_in * (1 - u)
            f = font(size, weight)
            if style == "box":
                pad = size * 0.18
                box = skia.Rect.MakeXYWH(cx, yy - size * 0.82, wd, size * 1.12)
                c.drawRect(box, paint(INK, alpha=u))
                c.drawString(word, cx + pad, yy, f, paint(0xFFFFFFFF, alpha=u, blur=b))
            else:
                col = RED if style == "red" else color
                c.drawString(word, cx, yy, f, paint(col, alpha=u, blur=b))
        cx += wd + sp


def cursor_text(c, x, y, txt, t, t0, cps=18, size=40, weight="Regular", color=INK, cursor=True):
    """live typing with a solid block cursor (like the reference's input field)."""
    n = int(max(0, (t - t0)) * cps)
    shown = txt[:n]
    f = font(size, weight)
    c.drawString(shown, x, y, f, paint(color))
    if cursor and (n < len(txt) or int(t * 2) % 2 == 0):
        w = f.measureText(shown)
        c.drawRect(skia.Rect.MakeXYWH(x + w + 4, y - size * 0.78, size * 0.5, size * 0.9), paint(INK))


# ------------------------------------------------------------------ UI mockups
def day_picker(c, cx, y, active, appear=1.0):
    days = ["MO", "DI", "MI", "DO", "FR", "SA", "SO"]
    gap = 118
    x0 = cx - gap * 3
    for k, d in enumerate(days):
        x = x0 + k * gap
        if k == active:
            r = skia.Rect.MakeXYWH(x - 44, y - 44, 88, 88)
            soft_shadow(c, r, 20, 0.18, 10, 18)
            c.drawRoundRect(r, 20, 20, paint(INK, alpha=appear))
            c.drawString(d, x - font(30, "SemiBold").measureText(d) / 2, y + 11, font(30, "SemiBold"), paint(0xFFFFFFFF, alpha=appear))
            c.drawCircle(x, y + 66, 6, paint(RED, alpha=appear))
        else:
            col = SOFT if k >= 5 else INK
            c.drawString(d, x - font(28, "Medium").measureText(d) / 2, y + 10, font(28, "Medium"), paint(col, alpha=0.75 * appear))


def big_clock(c, cx, y, hh, mm, label="Uhr", size=230):
    s = f"{hh:02d}:{mm:02d}"
    f = font(size, "Bold")
    c.drawString(s, cx - f.measureText(s) / 2, y, f, paint(INK))
    lf = font(34, "Medium")
    c.drawString(label, cx - lf.measureText(label) / 2, y + 70, lf, paint(SOFT))


def card(c, x, y, w, h, r=36, shadow=True, color=CARD):
    rect = skia.Rect.MakeXYWH(x, y, w, h)
    if shadow:
        soft_shadow(c, rect, r)
    c.drawRoundRect(rect, r, r, paint(color))
    return rect


def avatar(c, x, y, r=34):
    c.drawCircle(x, y, r, paint(0xFFE5E5EA))
    c.drawCircle(x, y - r * 0.22, r * 0.36, paint(0xFFAEAEB2))
    c.drawCircle(x, y + r * 0.62, r * 0.6, paint(0xFFAEAEB2))


def chat_bubble(c, x, y, sender, text_, t, t0):
    """incoming message: avatar + name + bubble that pops in."""
    u = ease_out((t - t0) / 0.35) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, 30 * (1 - u))
    avatar(c, x + 34, y + 40)
    c.drawString(sender, x + 90, y + 20, font(30, "SemiBold"), paint(SOFT, alpha=u))
    f = font(44, "Medium"); w = f.measureText(text_) + 64
    r = card(c, x + 90, y + 40, w, 96, r=40)
    c.drawString(text_, x + 122, y + 102, f, paint(INK, alpha=u))
    c.restore()


def input_field(c, x, y, w, txt, t, t0, cps=16):
    r = card(c, x, y, w, 120, r=60, color=0xFF111111)
    n_ok = len(txt) and t > t0
    cursor_text(c, x + 50, y + 76, txt, t, t0, cps=cps, size=40, color=0xFFFFFFFF, cursor=True) if False else None
    # white text on the black field, with a white block cursor
    n = int(max(0, (t - t0)) * cps); shown = txt[:n]; f = font(40, "Regular")
    c.drawString(shown, x + 50, y + 76, f, paint(0xFFFFFFFF))
    if n < len(txt) or int(t * 2) % 2 == 0:
        c.drawRect(skia.Rect.MakeXYWH(x + 50 + f.measureText(shown) + 4, y + 44, 20, 40), paint(0xFFFFFFFF))
    c.drawCircle(x + w - 60, y + 60, 34, paint(RED))
    arrow = skia.Path(); ax, ay = x + w - 60, y + 60
    arrow.moveTo(ax, ay - 16); arrow.lineTo(ax + 14, ay); arrow.moveTo(ax, ay - 16); arrow.lineTo(ax - 14, ay)
    arrow.moveTo(ax, ay - 16); arrow.lineTo(ax, ay + 16)
    c.drawPath(arrow, paint(0xFFFFFFFF, stroke=6))


def notification(c, x, y, w, app, title, body, accent=GREEN, icon="€"):
    r = card(c, x, y, w, 170, r=40, color=0xF2FFFFFF)
    c.drawRoundRect(skia.Rect.MakeXYWH(x + 30, y + 35, 100, 100), 24, 24, paint(accent))
    f = font(52, "Bold"); c.drawString(icon, x + 80 - f.measureText(icon) / 2, y + 104, f, paint(0xFFFFFFFF))
    c.drawString(app, x + 160, y + 62, font(28, "SemiBold"), paint(SOFT))
    c.drawString(title, x + 160, y + 108, font(40, "SemiBold"), paint(INK))
    c.drawString(body, x + 160, y + 148, font(34, "Regular"), paint(SOFT))


def chevrons(c, cx, y, t, color=INK, red_from=None):
    for k in range(2):
        yy = y + k * 34
        col = RED if (red_from is not None and t > red_from + k * 0.12) else color
        p = skia.Path(); p.moveTo(cx - 34, yy); p.lineTo(cx, yy + 28); p.lineTo(cx + 34, yy)
        c.drawPath(p, paint(col, stroke=8))


# ------------------------------------------------------------------ motion
def whip(c_draw, t, t_cut, dur=0.28, direction=(1, 0), samples=9):
    """motion-blurred whip transition: average sub-frames of a fast slide. c_draw(canvas, t, offset_x, offset_y)."""
    acc = None
    for k in range(samples):
        tt = t + (k / samples - 0.5) / 30.0
        u = clamp((tt - (t_cut - dur / 2)) / dur)
        off = ease_io(u) * 1.0
        surf = skia.Surface(W, H); cc = surf.getCanvas()
        c_draw(cc, tt, off)
        a = np.asarray(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)).astype(np.float32)
        acc = a if acc is None else acc + a
    return (acc / samples).astype(np.uint8)


# ------------------------------------------------------------------ ADHS Mind brand pieces
def head_path(sc=1.0, dx=0.0, dy=0.0):
    """side-profile head facing right (same silhouette as the profile picture). Unscaled box ~250..915 x 120..960."""
    pts = [((380, 960),), ((372, 840), (350, 740), (330, 660)), ((250, 560), (250, 300), (420, 200)),
           ((560, 120), (780, 150), (840, 330)), ((860, 390), (850, 430), (860, 470)),
           ((880, 520), (915, 560), (905, 585)), ((895, 605), (860, 600), (860, 615)),
           ((875, 640), (850, 655), (862, 680)), ((875, 705), (850, 720), (850, 740)),
           ((850, 780), (800, 790), (740, 785)), ((700, 782), (690, 860), (700, 960))]
    f = lambda q: (q[0] * sc + dx, q[1] * sc + dy)
    p = skia.Path(); p.moveTo(*f(pts[0][0]))
    for seg in pts[1:]:
        p.cubicTo(*f(seg[0]), *f(seg[1]), *f(seg[2]))
    p.close()
    return p


def scribble_pts(cx, cy, r, seed=7, n=26):
    rng = np.random.default_rng(seed)
    ang = rng.uniform(0, 2 * math.pi, n); rr = np.sqrt(rng.uniform(0.05, 1, n))
    return [(cx + r * 0.85 * math.cos(a) * q, cy + r * 0.85 * math.sin(a) * q) for a, q in zip(ang, rr)]


def smooth_path(pts):
    p = skia.Path(); p.moveTo(*pts[0])
    for i in range(1, len(pts) - 1):
        p.quadTo(*pts[i], (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2)
    return p


def draw_partial(c, path, u, pnt):
    """draw the first fraction u of a path (line 'drawing itself')."""
    if u <= 0:
        return
    if u < 1:
        pnt.setPathEffect(skia.DashPathEffect.Make([u * path_len(path), 1e7], 0))
    c.drawPath(path, pnt)


def path_len(path):
    m = skia.PathMeasure(path, False); total = 0.0
    while True:
        total += m.getLength()
        if not m.nextContour():
            break
    return total


def battery(c, cx, cy, w, level, label=None, t_label=None, show_pct=True):
    """dopamine battery: rounded body + cap, fill colour by level (red < 25 % < orange < 60 % < green)."""
    h = w * 0.42; st = w * 0.05; r = h * 0.24
    rect = skia.Rect.MakeXYWH(cx - w / 2, cy - h / 2, w, h)
    soft_shadow(c, rect, r, 0.12, 18, 30)
    c.drawRoundRect(rect, r, r, paint(CARD))
    c.drawRoundRect(rect, r, r, paint(INK, stroke=st))
    c.drawRoundRect(skia.Rect.MakeXYWH(cx + w / 2 + st * 0.5, cy - h * 0.18, st * 1.3, h * 0.36), st * 0.4, st * 0.4, paint(INK))
    pad = st * 1.5; lv = clamp(level)
    col = RED if lv < 0.25 else (0xFFFF9F0A if lv < 0.6 else GREEN)
    fw = max(h * 0.18, (w - 2 * pad) * lv)
    c.drawRoundRect(skia.Rect.MakeXYWH(rect.left() + pad, rect.top() + pad, fw, h - 2 * pad), r * 0.5, r * 0.5, paint(col))
    if show_pct:
        s = f"{int(round(lv * 100))} %"; f = font(int(w * 0.13), "Bold")
        c.drawString(s, cx - f.measureText(s) / 2, cy + h / 2 + w * 0.17, f, paint(INK))
    if label:
        f = font(int(w * 0.075), "Bold")
        c.drawString(label, cx - f.measureText(label) / 2, cy - h / 2 - w * 0.06, f, paint(SOFT))
