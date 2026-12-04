#!/usr/bin/env python3
"""Hamsterrad #9 "Hast du einen Plan?" (Motivation, 3 Schritte) - clean kinetic + realistic photos.

    .venv/bin/python productions/2026-12-04-plan/render.py [--preview 0 3 ...]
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
    ("hook", "Was würdest du machen, wenn du morgen nicht zur [Arbeit] müsstest?", None),
    ("ehrlich", "*Ehrlich.* Nicht ausschlafen. *Danach.*", None),
    ("eingefallen", "Wenn dir jetzt sofort was eingefallen ist, dann ist das kein *Traum.*", None),
    ("plan", "Das ist ein Plan, dem nur der erste *Schritt* fehlt.", None),
    ("kleiner", "Und der ist kleiner, als du *denkst.*", None),
    ("eins", "Schritt *1:* Schreib es heute Abend *auf.*", "Schritt eins: Schreib es heute Abend auf."),
    ("papier", "Ein Satz. Auf *Papier.*", None),
    ("zwei", "Schritt *2:* Such dir einen Menschen, der genau das schon *macht.*", "Schritt zwei: Such dir einen Menschen, der genau das schon macht."),
    ("frag", "Und frag ihn, wie er *angefangen* hat.", None),
    ("antworten", "Die meisten *antworten.*", None),
    ("drei", "Schritt *3:* Jede Woche ein kleiner *Schritt.*", "Schritt drei: Jede Woche ein kleiner Schritt."),
    ("zehn", "*10* Minuten *reichen.*", "Zehn Minuten reichen."),
    ("richtung", "Hauptsache, die *Richtung* stimmt.", None),
    ("monat", "Du wirst nicht in einem Monat *frei* sein.", None),
    ("jahr", "Aber in einem Jahr bist du jemand [anders.]", None),
    ("chef", "Denn eins ist sicher: Dein Chef hat einen Plan für deine nächsten *fünf* Jahre.", None),
    ("end", "Die Frage ist: Hast du auch [einen?]", None),
]
PHOTO = {"hook": "bett.jpg", "eingefallen": "zug.jpg", "kleiner": "treppe.jpg", "papier": "notizbuch.jpg",
         "frag": "cafe.jpg", "zehn": "laptop.jpg", "monat": "strasse.jpg", "end": "huegel.jpg"}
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
    sz = 92 if len(parse(LINES[k][1])) <= 9 else 76
    headline(c, k, t, top=330, size=sz, color=0x66000000)
    c.restore()
    headline(c, k, t, top=330, size=sz, color=WHITE)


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


def ctext(c, s, y, size, weight="Bold", col=INK, alpha=1.0):
    f = font(size, weight); c.drawString(s, W / 2 - f.measureText(s) / 2, y, f, paint(col, alpha=alpha))


def alarm_off(c, t, t0, y=1000):
    card(c, 110, y, 860, 420, r=48)
    c.drawString("06:30", 170, y + 190, font(150, "Bold"), paint(INK))
    c.drawString("Wecker · Mo–Fr", 175, y + 280, font(40, "SemiBold"), paint(SOFT))
    u = ease_io(clamp((t - t0) / 0.4))
    tx, ty, tw, th = 760, y + 120, 160, 90
    col = GREEN if u < 0.5 else 0xFFE5E5EA
    c.drawRoundRect(skia.Rect.MakeXYWH(tx, ty, tw, th), 45, 45, paint(col))
    kx = tx + 45 + (tw - 90) * (1 - u)
    c.drawCircle(kx, ty + 45, 38, paint(WHITE))
    if u >= 1:
        v = ease_out((t - t0 - 0.4) / 0.4)
        s = "Kein Wecker. Und dann?"; ctext(c, s, y + 380, 46, "Bold", RED, alpha=v)


def steps(c, t, active, t0, y=980, done=0):
    labels = ("Aufschreiben", "Jemanden fragen", "Jede Woche ein Schritt")
    card(c, 90, y, 900, 560, r=44)
    c.drawString("DEIN PLAN", 140, y + 80, font(34, "Bold"), paint(SOFT))
    for k, s in enumerate(labels):
        yy = y + 190 + k * 125
        on = k < active or (k == active and t >= t0)
        u = ease_out((t - t0) / 0.35) if (k == active and t >= t0) else (1 if k < active else 0)
        cx = 175
        c.drawCircle(cx, yy - 16, 36, paint(0xFFE5E5EA))
        if on:
            c.drawCircle(cx, yy - 16, 36 * u, paint(GREEN if k < active else BLUE))
        f = font(40, "Black"); n = str(k + 1)
        c.drawString(n, cx - f.measureText(n) / 2, yy - 2, f, paint(WHITE if on else SOFT))
        c.drawString(s, 240, yy, font(50, "Bold" if k == active else "SemiBold"), paint(INK if on else 0xFFBDBDC2))


def dm(c, t, t0, t1, y=900):
    u = ease_out((t - t0) / 0.35) if t >= t0 else 0
    if u > 0:
        c.save(); c.translate(0, 30 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
        f = font(48, "SemiBold"); lines = ("Hey, wie hast du damals", "angefangen?")
        w = max(f.measureText(s) for s in lines) + 80
        c.drawRoundRect(skia.Rect.MakeXYWH(W - 100 - w, y, w, 190), 50, 50, paint(BLUE))
        for i, s in enumerate(lines):
            c.drawString(s, W - 60 - w, y + 80 + i * 64, f, paint(WHITE))
        c.restore(); c.restore()
    v = ease_out((t - t1) / 0.35) if t >= t1 else 0
    if v > 0:
        c.save(); c.translate(0, 30 * (1 - v)); c.saveLayerAlpha(None, int(255 * v))
        f = font(48, "SemiBold"); lines = ("Klar! Gute Frage.", "Lass mal telefonieren.")
        w = max(f.measureText(s) for s in lines) + 80
        c.drawRoundRect(skia.Rect.MakeXYWH(100, y + 260, w, 190), 50, 50, paint(0xFFE5E5EA))
        for i, s in enumerate(lines):
            c.drawString(s, 140, y + 340 + i * 64, f, paint(INK))
        c.drawString("Antwort nach 2 Std.", 110, y + 510, font(34, "SemiBold"), paint(GREEN))
        c.restore(); c.restore()


def trend(c, t, t0, y=950):
    card(c, 90, y, 900, 600, r=44)
    c.drawString("WOCHE FÜR WOCHE", 140, y + 80, font(34, "Bold"), paint(SOFT))
    x0, x1, yb, yt = 150, 930, y + 520, y + 160
    c.drawLine(x0, yb, x1, yb, paint(0xFFE5E5EA, stroke=4))
    u = ease_io(clamp((t - t0) / 1.6))
    p = skia.Path(); n = 52
    import random as _rr
    rr = _rr.Random(4)
    pts = []
    v = 0.05
    for i in range(n):
        v += 0.018 + rr.uniform(-0.02, 0.025)
        pts.append((x0 + (x1 - x0) * i / (n - 1), yb - (yb - yt) * clamp(v)))
    m = max(2, int(n * u))
    p.moveTo(*pts[0])
    for q in pts[1:m]:
        p.lineTo(*q)
    c.drawPath(p, paint(GREEN, stroke=10))
    c.drawCircle(*pts[m - 1], 16, paint(GREEN))


def year_bar(c, t, t0, y=1000):
    card(c, 70, y, 940, 430, r=40)
    c.drawString("1 JAHR · 52 KLEINE SCHRITTE", 120, y + 80, font(34, "Bold"), paint(SOFT))
    u = ease_io(clamp((t - t0) / 1.4))
    for i in range(52):
        r, cc = divmod(i, 13)
        x = 130 + cc * 64; yy = y + 130 + r * 62
        on = i < 52 * u
        c.drawRoundRect(skia.Rect.MakeXYWH(x, yy, 48, 48), 10, 10, paint(GREEN if on else 0xFFE5E5EA))
    if u >= 1:
        ctext(c, "Jeder Kasten: ein Schritt nach vorn", y + 405, 40, "Bold", INK)


def boss_plan(c, t, t0, y=900):
    u = ease_out((t - t0) / 0.4) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, 40 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
    card(c, 110, y, 860, 640, r=36)
    c.drawString("PERSONALPLANUNG 2027–2031", 160, y + 85, font(36, "Bold"), paint(SOFT))
    rows = (("Position", "gleich"), ("Gehalt", "+2 % / Jahr"), ("Arbeitszeit", "40 h"), ("Dein Traum", "—"))
    for k, (a, b) in enumerate(rows):
        yy = y + 200 + k * 110
        c.drawString(a, 160, yy, font(48, "SemiBold"), paint(INK))
        f = font(48, "Bold"); col = RED if k == 3 else INK
        c.drawString(b, 920 - f.measureText(b), yy, f, paint(col))
        if k < 3:
            c.drawLine(160, yy + 38, 920, yy + 38, paint(0xFFE5E5EA, stroke=3))
    c.restore(); c.restore()


def scene(c, k, t):
    sc = LINES[k][0]
    a, b = LINE_T[k]
    ts = word_times(k)
    if sc in PHOTO:
        photo_scene(c, k, t, PHOTO[sc])
        if sc == "eingefallen":
            chip(c, t, ts[-1], W / 2, 1450, "Kein Traum. Ein Plan.", GREEN)
        elif sc == "kleiner":
            chip(c, t, ts[-1], W / 2, 1450, "Schritt 1 von vielen", BLUE)
        elif sc == "papier":
            chip(c, t, ts[1], W / 2, 1450, "1 Satz reicht", INK)
        elif sc == "frag":
            chip(c, t, ts[-2], W / 2, 1450, "Menschen helfen gern", GREEN)
        elif sc == "zehn":
            chip(c, t, ts[0], W / 2, 1450, "Klein anfangen. Dranbleiben.", BLUE)
        elif sc == "monat":
            chip(c, t, ts[-1], W / 2, 1450, "Kein Schnellweg", SOFT)
        elif sc == "end":
            chip(c, t, ts[-1], W / 2, 1450, "Heute Abend: Schritt 1", GREEN)
        return
    background(c)
    z = 1 + 0.02 * clamp((t - a) / 4)
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    if sc == "ehrlich":
        headline(c, k, t, top=380, size=100)
        alarm_off(c, t, ts[1])
    elif sc == "plan":
        headline(c, k, t, top=330, size=86)
        steps(c, t, 0, 99)
    elif sc == "eins":
        headline(c, k, t, top=330, size=86)
        steps(c, t, 0, ts[1])
    elif sc == "zwei":
        headline(c, k, t, top=300, size=78)
        steps(c, t, 1, ts[1])
    elif sc == "antworten":
        headline(c, k, t, top=380, size=100)
        dm(c, t, a - 0.2, ts[-1])
    elif sc == "drei":
        headline(c, k, t, top=330, size=86)
        steps(c, t, 2, ts[1])
    elif sc == "richtung":
        headline(c, k, t, top=360, size=96)
        trend(c, t, a)
    elif sc == "jahr":
        headline(c, k, t, top=360, size=96)
        year_bar(c, t, a)
    elif sc == "chef":
        headline(c, k, t, top=280, size=78)
        boss_plan(c, t, ts[4] if len(ts) > 4 else a)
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
