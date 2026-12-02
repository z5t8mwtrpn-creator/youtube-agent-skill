#!/usr/bin/env python3
"""Hamsterrad #3 "Sonntagabend" - clean kinetic + realistic photos, smooth cross-fades.

    .venv/bin/python productions/2026-12-02-sonntag/render.py [--preview 0 3 ...]
"""
import json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np  # noqa: E402
import skia  # noqa: E402
from PIL import Image  # noqa: E402
from clean import *  # noqa: E402,F401,F403
from align import line_times  # noqa: E402

FPS = 30
WHITE = 0xFFFFFFFF
LINES = [
    ("hook", "Sonntag, *20 Uhr.* Du liegst noch auf der Couch. Aber dein Kopf sitzt schon im *scheiß* [Büro.]",
     "Sonntag, zwanzig Uhr. Du liegst noch auf der Couch. Aber dein Kopf sitzt schon im scheiß Büro."),
    ("countdown", "Der Wecker ist gestellt. Die Mails warten. Und der letzte Abend vom Wochenende fühlt sich an wie ein [Countdown.]", None),
    ("halbtag", "Jede Woche verlierst du einen *halben Tag* an einen Montag, der noch gar nicht *da* ist.", None),
    ("kind", "Als Kind war Sonntag der beste Tag der *Woche.*", None),
    ("warte", "Heute ist er das [Wartezimmer] für Montag.", None),
    ("wofuer", "Und *wofür?*", None),
    ("meetings", "Für *Meetings,* die eine Mail hätten sein können.", None),
    ("chef", "Für einen Chef, der *kurz* sagt und eine *Stunde* meint.", None),
    ("gehalt", "Für ein Gehalt, das am *20.* schon wieder *weg* ist.", "Für ein Gehalt, das am Zwanzigsten schon wieder weg ist."),
    ("fuenf", "*5* Tage aushalten. *2* Tage erholen. Und das bis [67.]", "Fünf Tage aushalten. Zwei Tage erholen. Und das bis siebenundsechzig."),
    ("leben", "Bro, das ist kein *Leben.* Das ist ein *verdammtes* [Wartezimmer.]", None),
    ("leute", "Irgendwo da draußen gibt es Leute, die sich auf Montag *freuen.*", None),
    ("gebaut", "Weil sie sich ihr Leben *selbst* gebaut haben.", None),
    ("frage", "Die Frage ist nicht, ob du dir das leisten *kannst.*", None),
    ("end", "Die Frage ist, wie lange du dir [das hier] noch leisten *willst.*", None),
]
PHOTO = {"hook": "couch.jpg", "kind": "fahrrad.jpg", "leute": "fluss.jpg", "gebaut": "fluss.jpg"}
def plain(s):
    return s.replace("*", "").replace("[", "").replace("]", "").replace("~", "").replace("!", "")


SPOKEN = [sp or plain(d) for _, d, sp in LINES]
WORDS = json.load(open(os.path.join(HERE, "audio", "voice.words.json")))["words"]
LINE_T = line_times(SPOKEN, WORDS, lang="de")
END = LINE_T[-1][1]
DUR = END + 1.5
CUTS = [LINE_T[i][0] - 0.06 for i in range(1, len(LINES))]
WHIP = 0.24


def parse(line):
    """display line -> [(word, weight, style)]"""
    out = []
    for raw in line.split():
        style, weight = None, "Regular"
        w = raw
        if w.startswith("*") or w.endswith("*"):
            weight = "Bold"; w = w.replace("*", "")
        if w.startswith("[") or w.endswith("]"):
            style = "box"; weight = "Bold"; w = w.replace("[", "").replace("]", "")
        out.append((w, weight, style))
    return out


def word_times(i):
    """per display word appear time: ASR words inside the line span; proportional fallback."""
    a, b = LINE_T[i]
    parts = parse(LINES[i][1])
    inside = [w["start"] for w in WORDS if a - 0.01 <= w["start"] <= b + 0.01]
    if len(inside) == len(parts):
        return inside
    total = sum(len(p[0]) + 1 for p in parts); acc = 0; out = []
    for p in parts:
        out.append(a + (b - a) * acc / total); acc += len(p[0]) + 1
    return out


def headline(c, i, t, top=330, size=86, maxw=940, color=INK):
    parts = parse(LINES[i][1]); ts = word_times(i)
    rows, cur, cw = [], [], 0
    sp = font(size).measureText(" ")
    for (w, wt, st), ta in zip(parts, ts):
        ww = font(size, wt).measureText(w) + (size * 0.36 if st == "box" else 0)
        if cur and cw + sp + ww > maxw:
            rows.append(cur); cur, cw = [], 0
        cur.append((w, ta, wt, st)); cw += (sp if cw else 0) + ww
    rows.append(cur)
    for r, row in enumerate(rows):
        words_line(c, W / 2, top + r * size * 1.22, row, t, size=size, color=color)
    return top + len(rows) * size * 1.22


def scene_index(t):
    k = 0
    for j, ct in enumerate(CUTS):
        if t >= ct:
            k = j + 1
    return k


# ------------------------------------------------------------------ photos
_IMG = {}


def photo(name):
    if name not in _IMG:
        _IMG[name] = skia.Image.open(os.path.join(HERE, "assets", name))
    return _IMG[name]


def draw_photo(c, name, u, rect=None, zoom0=1.0, zoom1=1.09, pan=(0, -40)):
    """cover-fit photo with slow Ken-Burns push (u = 0..1 progress)."""
    im = photo(name); rect = rect or skia.Rect.MakeWH(W, H)
    s = max(rect.width() / im.width(), rect.height() / im.height()) * (zoom0 + (zoom1 - zoom0) * ease_io(u))
    w, h = im.width() * s, im.height() * s
    x = rect.centerX() - w / 2 + pan[0] * u; y = rect.centerY() - h / 2 + pan[1] * u
    c.save(); c.clipRect(rect)
    c.drawImageRect(im, skia.Rect.MakeXYWH(x, y, w, h), skia.SamplingOptions(skia.FilterMode.kLinear))
    c.restore()


def photo_scene(c, k, t, name):
    a, b = LINE_T[k]
    draw_photo(c, name, clamp((t - a + 0.4) / (b - a + 1.6)))
    g = skia.GradientShader.MakeLinear([(0, 0), (0, 900)], [0xA0000000, 0x00000000])
    c.drawRect(skia.Rect.MakeWH(W, 900), skia.Paint(Shader=g))
    c.save(); c.translate(3, 4)
    headline(c, k, t, top=330, size=92, color=0x66000000)
    c.restore()
    headline(c, k, t, top=330, size=92, color=WHITE)


# ------------------------------------------------------------------ UI pieces
def chip(c, t, t0, x, y, label, accent=INK):
    u = ease_out((t - t0) / 0.35) if t >= t0 else 0
    if u <= 0:
        return
    f = font(54, "Bold"); w = f.measureText(label) + 120
    c.save(); c.translate(0, 30 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
    card(c, x - w / 2, y, w, 120, r=60)
    c.drawCircle(x - w / 2 + 55, y + 60, 16, paint(accent))
    c.drawString(label, x - w / 2 + 90, y + 80, f, paint(INK))
    c.restore(); c.restore()


def life_bar(c, t, t0, y=1150, label="ARBEITSLEBEN", start="18", end="67", fill_to=1.0, marker=None):
    card(c, 70, y, 940, 330, r=40)
    c.drawString(label, 120, y + 80, font(34, "Bold"), paint(SOFT))
    u = ease_io(clamp((t - t0) / 1.6)) * fill_to
    c.drawRoundRect(skia.Rect.MakeXYWH(120, y + 130, 840, 60), 30, 30, paint(0xFFE5E5EA))
    c.drawRoundRect(skia.Rect.MakeXYWH(120, y + 130, max(60, 840 * u), 60), 30, 30, paint(INK))
    f = font(44, "Bold")
    c.drawString(start, 120, y + 270, f, paint(INK)); c.drawString(end, 960 - f.measureText(end), y + 270, f, paint(RED))
    if marker is not None and t > t0 + 0.8:
        mx = 120 + 840 * marker; v = ease_out((t - t0 - 0.8) / 0.4)
        c.drawCircle(mx, y + 160, 26 * v, paint(RED))
        s = "du bist hier"; fs = font(36, "Bold"); c.drawString(s, mx - fs.measureText(s) / 2, y + 245, fs, paint(RED, alpha=v))


def alarm_clock(c, t, t0, y=1080):
    shake = math.sin(t * 70) * 10 * (1 if 0 <= t - t0 < 0.9 else 0)
    c.save(); c.translate(shake, 0)
    big_clock(c, W / 2, y, 6, 30, label="Wecker")
    c.restore()


def feed(c, t, a, y=820):
    r = card(c, 240, y, 600, 820, r=56)
    c.save(); c.clipRRect(skia.RRect.MakeRectXY(r, 56, 56), doAntiAlias=True)
    off = ((t - a) * 420) % 300
    for k in range(5):
        yy = y + 40 + k * 300 - off
        c.drawRoundRect(skia.Rect.MakeXYWH(280, yy, 520, 250), 24, 24, paint(0xFFE5E5EA))
        c.drawCircle(320, yy + 40, 18, paint(0xFFC7C7CC))
    c.restore()
    s = "Bildschirmzeit heute: 4 h 12 min"; f = font(38, "SemiBold")
    c.drawString(s, W / 2 - f.measureText(s) / 2, y + 900, f, paint(RED))


def weekend(c, t, ts, y=1000):
    card(c, 70, y - 110, 940, 520, r=40)
    days = ["MO", "DI", "MI", "DO", "FR", "SA", "SO"]
    for k, d in enumerate(days):
        x = 186 + k * 118
        on = k >= 5
        if on:
            c.drawRoundRect(skia.Rect.MakeXYWH(x - 46, y - 46, 92, 92), 20, 20, paint(GREEN))
        f = font(30, "SemiBold"); c.drawString(d, x - f.measureText(d) / 2, y + 11, f, paint(WHITE if on else SOFT))
    hours = 48 - 44 * ease_io(clamp((t - ts[-2]) / 0.8))
    s = f"{int(round(hours))} h"; f = font(150, "Black")
    c.drawString(s, W / 2 - f.measureText(s) / 2, y + 290, f, paint(RED if hours < 10 else INK))


def compare(c, t, t0, y=1000):
    card(c, 70, y, 940, 460, r=40)
    c.drawString("ZEIT PRO JAHR", 120, y + 80, font(34, "Bold"), paint(SOFT))
    for k, (lab, val, col) in enumerate((("Chef", 0.95, INK), ("Mama", 0.06, RED))):
        yy = y + 170 + k * 150
        c.drawString(lab, 120, yy, font(46, "SemiBold"), paint(INK))
        c.drawRoundRect(skia.Rect.MakeXYWH(120, yy + 30, 840, 44), 22, 22, paint(0xFFE5E5EA))
        u = ease_out((t - t0 - k * 0.4) / 0.9) if t > t0 + k * 0.4 else 0
        c.drawRoundRect(skia.Rect.MakeXYWH(120, yy + 30, max(44, 840 * val * u), 44), 22, 22, paint(col))


def lockscreen(c, t, a, y=720):
    w, h = 560, 1000; x = W / 2 - w / 2
    r = skia.Rect.MakeXYWH(x, y, w, h)
    soft_shadow(c, r, 70, 0.3, 30, 50)
    c.drawRoundRect(r, 70, 70, paint(INK))
    inner = skia.Rect.MakeXYWH(x + 16, y + 16, w - 32, h - 32)
    c.save(); c.clipRRect(skia.RRect.MakeRectXY(inner, 56, 56), doAntiAlias=True)
    draw_photo(c, "berge.png", 0.0, rect=inner, zoom0=1.0, zoom1=1.0)
    c.restore()
    f = font(150, "Bold"); s = "06:30"; c.drawString(s, W / 2 - f.measureText(s) / 2, y + 260, f, paint(WHITE))
    f2 = font(32, "SemiBold"); s2 = "Montag, 2. Dezember"; c.drawString(s2, W / 2 - f2.measureText(s2) / 2, y + 100, f2, paint(WHITE))
    nr = skia.Rect.MakeXYWH(x + 40, y + h - 260, w - 80, 130)
    c.drawRoundRect(nr, 30, 30, paint(0xE6FFFFFF))
    c.drawString("WECKER", x + 80, y + h - 205, font(28, "Bold"), paint(SOFT))
    c.drawString("Aufstehen. Arbeit.", x + 80, y + h - 160, font(36, "SemiBold"), paint(INK))


def strike_word(c, word, y, t, t0, size=170):
    f = font(size, "Bold"); w = f.measureText(word); x = W / 2 - w / 2
    c.drawString(word, x, y, f, paint(0xFFBDBDC2))
    u = ease_out((t - t0) / 0.3) if t >= t0 else 0
    if u:
        c.drawLine(x - 20, y - size * 0.32, x - 20 + (w + 40) * u, y - size * 0.32, paint(RED, stroke=size * 0.12))


def rent_notif(c, t, t0, y=1100):
    u = ease_out((t - t0) / 0.35) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, -40 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
    notification(c, 70, y, 940, "BANK · 1. des Monats", "Miete", "− 950,00 €", RED, "€")
    c.restore(); c.restore()


def tuesday(c, t, t0, y=1050):
    card(c, 70, y - 120, 940, 460, r=40)
    day_picker(c, W / 2, y, active=1)
    u = ease_out((t - t0) / 0.4) if t > t0 else 0
    s = "Kein Wecker. Kein Büro."; f = font(54, "Bold")
    c.drawString(s, W / 2 - f.measureText(s) / 2, y + 220, f, paint(INK, alpha=u))


def big_time(c, s, label, y, col=INK):
    f = font(250, "Black"); c.drawString(s, W / 2 - f.measureText(s) / 2, y, f, paint(col))
    f2 = font(50, "Bold"); c.drawString(label, W / 2 - f2.measureText(label) / 2, y + 90, f2, paint(SOFT))


def head_small(c, cy=1300):
    sc = 0.5; hp = head_path(sc, 540 - 580 * sc, cy - 540 * sc); c.drawPath(hp, paint(INK))
    c.save(); c.clipPath(hp, doAntiAlias=True)
    c.drawPath(smooth_path(scribble_pts(540 - 20, cy - 65, 130, seed=7)), paint(WHITE, stroke=10)); c.restore()


def feed(c, t, a, y=820):
    r = card(c, 240, y, 600, 820, r=56)
    c.save(); c.clipRRect(skia.RRect.MakeRectXY(r, 56, 56), doAntiAlias=True)
    off = ((t - a) * 420) % 300
    for k in range(5):
        yy = y + 40 + k * 300 - off
        c.drawRoundRect(skia.Rect.MakeXYWH(280, yy, 520, 250), 24, 24, paint(0xFFE5E5EA))
        c.drawCircle(320, yy + 40, 18, paint(0xFFC7C7CC))
    c.restore()
    s = "Bildschirmzeit heute: 4 h 12 min"; f = font(38, "SemiBold")
    c.drawString(s, W / 2 - f.measureText(s) / 2, y + 900, f, paint(RED))


def life_bar(c, t, t0, y=1150, label="ARBEITSLEBEN", start="18", end="67", fill_to=1.0, marker=None):
    card(c, 70, y, 940, 330, r=40)
    c.drawString(label, 120, y + 80, font(34, "Bold"), paint(SOFT))
    u = ease_io(clamp((t - t0) / 1.6)) * fill_to
    c.drawRoundRect(skia.Rect.MakeXYWH(120, y + 130, 840, 60), 30, 30, paint(0xFFE5E5EA))
    c.drawRoundRect(skia.Rect.MakeXYWH(120, y + 130, max(60, 840 * u), 60), 30, 30, paint(INK))
    f = font(44, "Bold")
    c.drawString(start, 120, y + 270, f, paint(INK)); c.drawString(end, 960 - f.measureText(end), y + 270, f, paint(RED))
    if marker is not None and t > t0 + 0.8:
        mx = 120 + 840 * marker; v = ease_out((t - t0 - 0.8) / 0.4)
        c.drawCircle(mx, y + 160, 26 * v, paint(RED))
        s = "du bist hier"; fs = font(36, "Bold"); c.drawString(s, mx - fs.measureText(s) / 2, y + 245, fs, paint(RED, alpha=v))


def bubble(c, t, t0, y, sender, text_, accent=0xFFE5E5EA, size=54):
    u = ease_out((t - t0) / 0.35) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, 40 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
    avatar(c, 140, y + 70, 50)
    c.drawString(sender, 220, y + 10, font(40, "SemiBold"), paint(SOFT))
    f = font(size, "Medium"); w = f.measureText(text_) + 90
    r = skia.Rect.MakeXYWH(210, y + 30, w, 130); soft_shadow(c, r, 60, 0.12, 14, 24)
    c.drawRoundRect(r, 60, 60, paint(accent)); c.drawString(text_, 255, y + 115, f, paint(INK))
    c.restore(); c.restore()


def countdown(c, t, a, y=1350):
    left = max(0, 10 * 3600 + 29 * 60 + 59 - int((t - a) * 1))
    s = f"{left // 3600:02d}:{left % 3600 // 60:02d}:{left % 60:02d}"
    f = font(170, "Black"); c.drawString(s, W / 2 - f.measureText(s) / 2, y, f, paint(RED))
    f2 = font(44, "Bold"); l = "bis Montag, 06:30"; c.drawString(l, W / 2 - f2.measureText(l) / 2, y + 80, f2, paint(SOFT))


def week_bar(c, t, t0, y=1050):
    card(c, 70, y, 940, 360, r=40)
    days = ["MO", "DI", "MI", "DO", "FR", "SA", "SO"]
    for k, d in enumerate(days):
        x = 120 + k * 122
        col = INK if k < 5 else GREEN
        c.drawRoundRect(skia.Rect.MakeXYWH(x, y + 90, 108, 150), 18, 18, paint(col))
        if k == 6:
            u = ease_out(clamp((t - t0) / 0.6))
            c.drawRoundRect(skia.Rect.MakeXYWH(x, y + 90 + 150 * (1 - 0.5 * u) - 0, 108, 75 * u), 0, 0, paint(RED))
        f = font(34, "Bold"); c.drawString(d, x + 54 - f.measureText(d) / 2, y + 300, f, paint(SOFT))


def ticket(c, t, t0, y=950):
    u = ease_out((t - t0) / 0.4) if t > t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, 40 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
    card(c, 240, y, 600, 520, r=30)
    f = font(40, "Bold"); s = "IHRE NUMMER"; c.drawString(s, W / 2 - f.measureText(s) / 2, y + 110, f, paint(SOFT))
    f2 = font(230, "Black"); s2 = "MO"; c.drawString(s2, W / 2 - f2.measureText(s2) / 2, y + 340, f2, paint(INK))
    f3 = font(38, "SemiBold"); s3 = "Bitte warten Sie."; c.drawString(s3, W / 2 - f3.measureText(s3) / 2, y + 440, f3, paint(RED))
    c.restore(); c.restore()


def meetings(c, t, t0, y=850):
    card(c, 90, y, 900, 760, r=40)
    c.drawString("Montag", 140, y + 90, font(52, "Bold"), paint(INK))
    items = ["09:00  Weekly", "10:00  Sync zum Weekly", "11:30  Abstimmung Sync", "14:00  Kurzer Check-in", "16:00  Recap"]
    for k, it in enumerate(items):
        u = ease_out((t - t0 - k * 0.18) / 0.3) if t > t0 + k * 0.18 else 0
        if u <= 0:
            continue
        yy = y + 150 + k * 115
        c.drawRoundRect(skia.Rect.MakeXYWH(140, yy, 800, 95), 20, 20, paint(0xFFE8F0FE if k % 2 == 0 else 0xFFFDECEC, alpha=u))
        c.drawString(it, 175, yy + 62, font(42, "SemiBold"), paint(INK, alpha=u))


def bank(c, t, t0, y=1000):
    u = ease_out((t - t0) / 0.35) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, -40 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
    notification(c, 70, y, 940, "BANK · 20. des Monats", "Kontostand", "3,12 €", RED, "€")
    c.restore(); c.restore()


def scene(c, k, t):
    sc = LINES[k][0]
    a, b = LINE_T[k]
    ts = word_times(k)
    if sc in PHOTO:
        photo_scene(c, k, t, PHOTO[sc])
        if sc == "hook":
            chip(c, t, ts[-1] + 0.05, W / 2, 1450, "Kopf: schon im Büro", RED)
        return
    background(c)
    z = 1 + 0.025 * clamp((t - a) / 4)
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    if sc == "countdown":
        headline(c, k, t, top=300, size=80)
        chip(c, t, ts[2], W / 2, 780, "Wecker 06:30", INK)
        chip(c, t, ts[6], W / 2, 940, "23 ungelesene Mails", BLUE)
        if t > ts[-1] - 0.1:
            countdown(c, t, ts[-1])
    elif sc == "halbtag":
        headline(c, k, t, top=330, size=86)
        week_bar(c, t, ts[5])
    elif sc == "warte":
        headline(c, k, t, top=400, size=96)
        ticket(c, t, ts[3] - 0.1)
    elif sc == "wofuer":
        headline(c, k, t, top=860, size=150)
    elif sc == "meetings":
        headline(c, k, t, top=360, size=88)
        meetings(c, t, ts[1])
    elif sc == "chef":
        headline(c, k, t, top=360, size=88)
        bubble(c, t, ts[4] - 0.2, 900, "Chef · jetzt", "Hast du kurz Zeit?")
        if t > ts[-2]:
            f = font(170, "Black"); s2 = "1:00:00"; u = ease_out((t - ts[-2]) / 0.3)
            c.drawString(s2, W / 2 - f.measureText(s2) / 2, 1400, f, paint(RED, alpha=u))
    elif sc == "gehalt":
        headline(c, k, t, top=380, size=92)
        bank(c, t, ts[-2] - 0.1)
    elif sc == "fuenf":
        headline(c, k, t, top=360, size=96)
        life_bar(c, t, a + 0.2, y=1050, label="DEIN LEBEN", start="18", end="67")
    elif sc == "leben":
        headline(c, k, t, top=560, size=100)
    elif sc == "frage":
        headline(c, k, t, top=640, size=100)
    elif sc == "end":
        headline(c, k, t, top=600, size=100)
    c.restore()


XF = 0.42          # smooth cross-fade + drift transition (no whip)


def compose(c, t):
    for j, ct in enumerate(CUTS):
        if ct - XF / 2 <= t < ct + XF / 2:
            u = ease_io((t - (ct - XF / 2)) / XF)
            c.save(); c.translate(0, -50 * u); scene(c, j, t); c.restore()
            c.saveLayerAlpha(None, int(255 * u))
            c.save(); c.translate(0, 70 * (1 - u)); scene(c, j + 1, t); c.restore()
            c.restore()
            return
    scene(c, scene_index(t), t)


def draw(t):
    surf = skia.Surface(W, H); compose(surf.getCanvas(), t)
    return np.asarray(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3]


def main():
    out_dir = os.path.join(HERE, "render"); os.makedirs(out_dir, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "--preview":
        for s in sys.argv[2:]:
            Image.fromarray(draw(float(s))).save(os.path.join(out_dir, f"preview_{float(s):05.1f}.png"))
        print(f"duration {DUR:.1f}s, lines at", [round(a, 1) for a, _ in LINE_T])
        return
    out = os.path.join(out_dir, "video_only.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "20",
                           "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for k in range(int(DUR * FPS)):
        ff.stdin.write(np.ascontiguousarray(draw(k / FPS)).tobytes())
    ff.stdin.close(); ff.wait()
    print(out, f"{DUR:.1f}s")


if __name__ == "__main__":
    main()
