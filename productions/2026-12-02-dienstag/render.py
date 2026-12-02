#!/usr/bin/env python3
"""Hamsterrad #5 "Random Dienstag" (Szenario: Freund will ans Meer) - clean kinetic + realistic photos.

    .venv/bin/python productions/2026-12-02-dienstag/render.py [--preview 0 3 ...]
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
    ("hook", "*Dienstag,* *10 Uhr.*", "Dienstag, zehn Uhr."),
    ("schreibt", "Mein bester Freund schreibt: Bro, ich fahr heute ans *Meer.* Kommst du mit?", None),
    ("buero", "Und ich sitz hier. Im *Büro.*", None),
    ("tippe", "Und tippe: Kann nicht, muss *arbeiten.*", None),
    ("foto", "Er schickt ein *Foto.*", None),
    ("strand", "Sonne. Wasser. Kein einziger Mensch am *Strand.*", None),
    ("meeting", "Und ich? Hab um *halb elf* ein *scheiß* Meeting über ein [Meeting.]", None),
    ("schlimm", "Weißt du, was das *Schlimmste* ist?", None),
    ("nie", "Nicht, dass ich *heute* nicht kann. Sondern dass ich [nie] kann.", None),
    ("luxus", "Spontan sein ist für uns ein *Luxus.*", None),
    ("gehoert", "Ein random Dienstag gehört nicht *dir.* Er gehört deinem [Arbeitgeber.]", None),
    ("fragt", "Und irgendwann fragt dein Freund einfach nicht *mehr.*", None),
    ("end", "Bro, das ist der Moment, wo du merkst: Du lebst nicht. Du [funktionierst] nur.", None),
]
PHOTO = {"schreibt": "auto.jpg", "buero": "buero.jpg", "strand": "strand.jpg"}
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


def price_tag(c, t, t0, y=1050, top="8 STUNDEN", bottom="DEIN LEBEN", col=INK, rot=-6):
    u = ease_out((t - t0) / 0.35) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(W / 2, y + 30 * (1 - u)); c.rotate(rot); c.saveLayerAlpha(None, int(255 * u))
    p = skia.Path(); p.moveTo(-330, -170); p.lineTo(250, -170); p.lineTo(360, 0); p.lineTo(250, 170); p.lineTo(-330, 170); p.close()
    soft_shadow(c, skia.Rect.MakeXYWH(-330, -170, 690, 340), 30, 0.2, 24, 40)
    c.drawPath(p, paint(col)); c.drawCircle(250, 0, 22, paint(BG_TOP))
    f = font(84, "Black"); c.drawString(top, -300, 10, f, paint(WHITE))
    f2 = font(44, "Bold"); c.drawString(bottom, -295, 90, f2, paint(0xCCFFFFFF))
    c.restore(); c.restore()


def bubble(c, t, t0, y, sender, text_, accent=0xFFE5E5EA, size=50, right=False):
    u = ease_out((t - t0) / 0.35) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, 40 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
    f = font(size, "Medium"); w = f.measureText(text_) + 90
    if right:
        x = 1010 - w
        r = skia.Rect.MakeXYWH(x, y + 30, w, 120); soft_shadow(c, r, 60, 0.12, 14, 24)
        c.drawRoundRect(r, 60, 60, paint(BLUE)); c.drawString(text_, x + 45, y + 108, f, paint(WHITE))
    else:
        avatar(c, 120, y + 70, 46)
        c.drawString(sender, 200, y + 12, font(36, "SemiBold"), paint(SOFT if not right else WHITE))
        r = skia.Rect.MakeXYWH(190, y + 30, w, 120); soft_shadow(c, r, 60, 0.12, 14, 24)
        c.drawRoundRect(r, 60, 60, paint(accent)); c.drawString(text_, 235, y + 108, f, paint(INK))
    c.restore(); c.restore()


def photo_msg(c, t, t0, y=880):
    u = ease_out((t - t0) / 0.4) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, 40 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
    avatar(c, 120, y + 70, 46)
    c.drawString("Jonas · Foto", 200, y + 12, font(36, "SemiBold"), paint(SOFT))
    r = skia.Rect.MakeXYWH(190, y + 30, 560, 760); soft_shadow(c, r, 40, 0.2, 20, 40)
    c.save(); c.clipRRect(skia.RRect.MakeRectXY(r, 40, 40), doAntiAlias=True)
    draw_photo(c, "strand.jpg", 0.0, rect=r, zoom0=1.0, zoom1=1.0); c.restore()
    c.restore(); c.restore()


def scene(c, k, t):
    sc = LINES[k][0]
    a, b = LINE_T[k]
    ts = word_times(k)
    if sc in PHOTO:
        photo_scene(c, k, t, PHOTO[sc])
        if sc == "schreibt":
            bubble(c, t, ts[3], 1000, "Jonas · jetzt", "Bro, ich fahr heute ans Meer 🌊".replace(" 🌊", ""))
            bubble(c, t, ts[-2], 1210, "Jonas · jetzt", "Kommst du mit?")
        if sc == "strand":
            chip(c, t, a + 0.2, W / 2, 1500, "Jonas · Dienstag, 11:42", BLUE)
        return
    background(c)
    z = 1 + 0.025 * clamp((t - a) / 4)
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    if sc == "hook":
        headline(c, k, t, top=520, size=120)
        day_picker(c, W / 2, 800, active=1)
        big_clock(c, W / 2, 1180, 10, 0, label="ein ganz normaler Dienstag")
    elif sc == "tippe":
        headline(c, k, t, top=400, size=96)
        bubble(c, t, a, 800, "Jonas", "Kommst du mit?")
        input_field(c, 70, 1150, 940, "Kann nicht, muss arbeiten.", t, ts[2], cps=14)
    elif sc == "foto":
        headline(c, k, t, top=420, size=110)
        photo_msg(c, t, ts[-1] - 0.1, y=700)
    elif sc == "meeting":
        headline(c, k, t, top=330, size=88)
        card(c, 90, 860, 900, 520, r=40)
        c.drawString("Dienstag", 140, 950, font(52, "Bold"), paint(INK))
        for j, (tm, lab) in enumerate((("10:30", "Meeting: Planung"), ("11:30", "Meeting: Planung vom Meeting"))):
            tk = ts[4] + j * 0.6
            u = ease_out((t - tk) / 0.3) if t > tk else 0
            yy = 1010 + j * 160
            c.drawRoundRect(skia.Rect.MakeXYWH(140, yy, 800, 130), 20, 20, paint(0xFFFDECEC, alpha=u))
            c.drawString(tm, 175, yy + 82, font(44, "Bold"), paint(RED, alpha=u))
            c.drawString(lab, 330, yy + 82, font(40, "SemiBold"), paint(INK, alpha=u))
    elif sc == "schlimm":
        headline(c, k, t, top=820, size=120)
    elif sc == "nie":
        headline(c, k, t, top=420, size=100)
        strike_word(c, "HEUTE", 1050, t, ts[3] + 0.1, size=150)
        if t > ts[-2]:
            u = ease_out((t - ts[-2]) / 0.3); f = font(240, "Black")
            c.drawString("NIE.", W / 2 - f.measureText("NIE.") / 2, 1380, f, paint(RED, alpha=u))
    elif sc == "luxus":
        headline(c, k, t, top=420, size=100)
        price_tag(c, t, ts[-1] + 0.05, y=1150, top="SPONTAN", bottom="NUR FÜR AUSERWÄHLTE", col=INK)
    elif sc == "gehoert":
        headline(c, k, t, top=360, size=90)
        card(c, 70, 960, 940, 380, r=40)
        day_picker(c, W / 2, 1080, active=1)
        if t > ts[-1]:
            u = ease_out((t - ts[-1]) / 0.3); s2 = "VERGEBEN · ARBEITGEBER"; f = font(46, "Bold")
            c.drawString(s2, W / 2 - f.measureText(s2) / 2, 1260, f, paint(RED, alpha=u))
    elif sc == "fragt":
        headline(c, k, t, top=360, size=96)
        card(c, 90, 900, 900, 250, r=40)
        avatar(c, 190, 1025, 60)
        c.drawString("Jonas", 290, 1010, font(54, "Bold"), paint(INK))
        u = ease_out((t - ts[-1]) / 0.4) if t > ts[-1] else 0
        c.drawString("zuletzt geschrieben: vor 3 Monaten", 290, 1070, font(36, "Medium"), paint(RED if u > 0.5 else SOFT))
    elif sc == "end":
        headline(c, k, t, top=640, size=100)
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
