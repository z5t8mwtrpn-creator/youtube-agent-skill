#!/usr/bin/env python3
"""ADHS #7 "Die Stille am Fenster" (3 Formen, Träumer übersehen) - clean kinetic + realistic photos.

    .venv/bin/python productions/2026-12-03-adhs-fenster/render.py [--preview 0 3 ...]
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
    ("hook", "Meine Schwester war in der Schule die *Stille* am [Fenster.]", None),
    ("nie", "Nie laut. Nie Ärger. Nur mit den Gedanken immer *woanders.*", None),
    ("zwanzig", "*20 Jahre* hat keiner was gemerkt.", "Zwanzig Jahre hat keiner was gemerkt."),
    ("diag", "Dann die Diagnose: [ADHS.]", None),
    ("moment", "Moment. Aber sie war doch nie *hyperaktiv?*", None),
    ("punkt", "Genau das ist der *Punkt.*", None),
    ("drei", "ADHS hat *drei* Gesichter.", None),
    ("zappel", "Der *Zappelige,* den alle kennen.", None),
    ("traum", "Die *Träumerin,* die keiner sieht.", None),
    ("ads", "Früher nannte man das oft [ADS.]", None),
    ("misch", "Und die *Mischung* aus beidem.", None),
    ("stoeren", "Träumer stören den Unterricht *nicht.*", None),
    ("auf", "Also fallen sie nicht *auf.*", None),
    ("gelten", "Sie gelten als *faul,* *verpeilt* oder *schüchtern.*", None),
    ("maedchen", "Gerade Mädchen werden deshalb oft erst viel *später* diagnostiziert.", None),
    ("chaos", "Innen ist trotzdem *Chaos.* Nur [leise.]", None),
    ("erkennst", "Wenn du dich in der Stillen am Fenster *wiedererkennst:*", None),
    ("end", "Du bist nicht *komisch.* Vielleicht wurdest du einfach [übersehen.]", None),
]
PHOTO = {"hook": "klasse.jpg", "nie": "heft.jpg", "zappel": "fuesse.jpg", "gelten": "hof.jpg", "chaos": "regen.jpg", "erkennst": "frau.jpg", "end": "frau.jpg"}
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


def big_num(c, txt, y, size=300, col=INK, sub=None, alpha=1.0):
    f = font(size, "Black"); c.drawString(txt, W / 2 - f.measureText(txt) / 2, y, f, paint(col, alpha=alpha))
    if sub:
        f2 = font(50, "Bold"); c.drawString(sub, W / 2 - f2.measureText(sub) / 2, y + 95, f2, paint(SOFT, alpha=alpha))


def head_small(c, cy=1300):
    sc = 0.5; hp = head_path(sc, 540 - 580 * sc, cy - 540 * sc); c.drawPath(hp, paint(INK))
    c.save(); c.clipPath(hp, doAntiAlias=True)
    c.drawPath(smooth_path(scribble_pts(540 - 20, cy - 65, 130, seed=7)), paint(WHITE, stroke=10)); c.restore()


FACES = [("Zappelig", "hyperaktiv-impulsiv"), ("Träumerin", "unaufmerksam (früher ADS)"), ("Mischung", "beides")]


def icon(c, k, cx, cy, col):
    if k == 0:
        p = skia.Path(); p.moveTo(cx - 60, cy + 20)
        for j in range(6):
            p.lineTo(cx - 60 + (j + 1) * 20, cy + (-30 if j % 2 == 0 else 20))
        c.drawPath(p, paint(col, stroke=12))
    elif k == 1:
        for dx, dy, r in ((-30, 10, 34), (10, -10, 44), (48, 14, 30)):
            c.drawCircle(cx + dx, cy + dy, r, paint(col))
    else:
        for dx, dy, r in ((-20, 12, 26), (14, -4, 32)):
            c.drawCircle(cx + dx + 10, cy + dy, r, paint(col))
        p = skia.Path(); p.moveTo(cx - 70, cy + 40)
        for j in range(5):
            p.lineTo(cx - 70 + (j + 1) * 28, cy + (20 if j % 2 == 0 else 50))
        c.drawPath(p, paint(col, stroke=10))


def faces(c, t, t0, focus=None, y=900, ads=False):
    for k, (name, sub) in enumerate(FACES):
        u = ease_out((t - t0 - k * 0.25) / 0.35) if t > t0 + k * 0.25 else 0
        if u <= 0:
            continue
        yy = y + k * 230 + 30 * (1 - u)
        on = focus is None or focus == k
        c.saveLayerAlpha(None, int(255 * u * (1.0 if on else 0.35)))
        card(c, 90, yy, 900, 200, r=40, color=INK if (focus == k) else CARD)
        col = WHITE if focus == k else INK
        icon(c, k, 200, yy + 100, RED if k != 1 else BLUE)
        c.drawString(name, 310, yy + 92, font(60, "Bold"), paint(col))
        sub2 = "früher oft: ADS" if (k == 1 and ads) else sub
        c.drawString(sub2, 310, yy + 150, font(36, "Medium"), paint(SOFT if focus != k else 0xFFBBBBBB))
        c.restore()


def timeline(c, t, t0, y=1050):
    card(c, 70, y, 940, 380, r=40)
    c.drawString("ALTER BEI DIAGNOSE", 120, y + 80, font(34, "Bold"), paint(SOFT))
    c.drawLine(140, y + 200, 940, y + 200, paint(LINE, stroke=8))
    c.drawString("Kindheit", 120, y + 290, font(36, "SemiBold"), paint(SOFT))
    f = font(36, "SemiBold"); c.drawString("Erwachsen", 960 - f.measureText("Erwachsen"), y + 290, f, paint(SOFT))
    for k, (lab, x1, col, d) in enumerate((("oft Jungen", 300, BLUE, 0.0), ("oft Mädchen", 800, RED, 0.6))):
        u = ease_out((t - t0 - d) / 0.5) if t > t0 + d else 0
        if u <= 0:
            continue
        x = 140 + (x1 - 140) * u
        c.drawCircle(x, y + 200, 26, paint(col))
        fl = font(36, "Bold"); c.drawString(lab, x - fl.measureText(lab) / 2, y + 160, fl, paint(col))


def scene(c, k, t):
    sc = LINES[k][0]
    a, b = LINE_T[k]
    ts = word_times(k)
    if sc in PHOTO:
        photo_scene(c, k, t, PHOTO[sc])
        if sc == "zappel":
            chip(c, t, ts[1], W / 2, 1450, "Form 1 · hyperaktiv-impulsiv", RED)
        if sc == "gelten":
            for j, (w, wi) in enumerate((("faul?", 3), ("verpeilt?", 4), ("schüchtern?", 6))):
                chip(c, t, ts[min(wi, len(ts) - 1)], W / 2, 1150 + j * 160, w, RED)
        if sc == "chaos":
            chip(c, t, ts[-1], W / 2, 1450, "außen still · innen 100 Gedanken", BLUE)
        return
    background(c)
    z = 1 + 0.025 * clamp((t - a) / 4)
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    if sc == "zwanzig":
        headline(c, k, t, top=420, size=104)
        n = int(round(ease_out(clamp((t - a) / 1.2)) * 20))
        big_num(c, str(n), 1250, size=340, sub="Jahre unbemerkt")
    elif sc == "diag":
        headline(c, k, t, top=760, size=120)
    elif sc == "moment":
        headline(c, k, t, top=420, size=100)
        chip(c, t, ts[-1] + 0.1, W / 2, 1000, "hyperaktiv?  ✗", RED)
    elif sc == "punkt":
        headline(c, k, t, top=860, size=130)
    elif sc == "drei":
        headline(c, k, t, top=420, size=110)
        faces(c, t, ts[2] - 0.1)
    elif sc in ("zappel", "traum", "ads", "misch"):
        headline(c, k, t, top=420, size=100)
        foc = {"zappel": 0, "traum": 1, "ads": 1, "misch": 2}[sc]
        faces(c, t, -10, focus=foc, ads=(sc == "ads"))
    elif sc == "stoeren":
        headline(c, k, t, top=420, size=100)
        card(c, 70, 960, 940, 420, r=40)
        c.drawString("LAUTSTÄRKE IM UNTERRICHT", 120, 1040, font(34, "Bold"), paint(SOFT))
        for j in range(9):
            h = 40 + j * 30
            c.drawRoundRect(skia.Rect.MakeXYWH(150 + j * 90, 1330 - h, 60, h), 18, 18, paint(INK if j < 2 else 0xFFE5E5EA))
    elif sc == "auf":
        headline(c, k, t, top=420, size=110)
        u = 1 - 0.85 * ease_io(clamp((t - a) / 1.0))
        c.saveLayerAlpha(None, int(255 * u)); head_small(c, 1300); c.restore()
    elif sc == "gelten":
        headline(c, k, t, top=360, size=96)
        for j, (w, wi) in enumerate((("FAUL", 3), ("VERPEILT", 4), ("SCHÜCHTERN", 6))):
            strike_word(c, w, 900 + j * 190, t, ts[min(wi, len(ts) - 1)] + 0.1, size=110)
    elif sc == "maedchen":
        headline(c, k, t, top=360, size=90)
        timeline(c, t, ts[-3])
    elif sc == "chaos":
        headline(c, k, t, top=420, size=110)
        head_small(c, 1300)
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
