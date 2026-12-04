#!/usr/bin/env python3
"""ADHS #9 "Mit 31" (spaete Diagnose + Masking) - clean kinetic + realistic photos.

    .venv/bin/python productions/2026-12-04-adhs-mit31/render.py [--preview 0 3 ...]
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
    ("hook", "Mit *31* saß ich bei einer Ärztin und hab zum ersten Mal gehört: Das ist [ADHS.]", "Mit einunddreißig saß ich bei einer Ärztin und hab zum ersten Mal gehört: Das ist ADHS."),
    ("namen", "Davor hatte ich andere *Namen* dafür.", None),
    ("labels", "*Chaotisch.* *Faul.* *Verpeilt.*", None),
    ("verstecken", "Und ich hab gelernt, das zu *verstecken.*", None),
    ("wecker", "Drei *Wecker.* Zehn *Listen.*", None),
    ("laecheln", "Immer lächeln, immer *passt* *schon.*", None),
    ("masking", "Das nennt man [Masking.]", None),
    ("fassade", "Du baust eine Fassade, damit keiner merkt, wie viel *Kraft* dich der normale Alltag kostet.", None),
    ("aussen", "Von außen sieht man jemanden, der *klarkommt.*", None),
    ("akku", "Innen läuft der Akku jeden Tag auf *null.*", None),
    ("spaet", "Genau deshalb fällt ADHS bei vielen erst *spät* auf.", None),
    ("funktionieren", "Besonders bei denen, die gut *funktionieren.*", None),
    ("entschuldigt", "Die Diagnose hat nichts *entschuldigt.*", None),
    ("erklaert", "Aber sie hat endlich *erklärt.*", None),
    ("anfang", "Und sie war der Anfang, mir nicht mehr jeden Tag vorzuwerfen, dass ich nicht wie die anderen bin.", None),
    ("beweis", "Wenn du dich wiedererkennst: Das ist kein *Beweis.*", None),
    ("end", "Aber es ist ein Grund, mal genauer [hinzuschauen.]", None),
]
PHOTO = {"hook": "arzt.jpg", "labels": "chaos.jpg", "wecker": "wecker.jpg", "masking": "spiegel.jpg",
         "aussen": "buero.jpg", "funktionieren": "couch.jpg", "anfang": "morgen.jpg", "end": "warten.jpg"}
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


LABELS = ("Chaotisch", "Faul", "Verpeilt")


def label_tags(c, t, starts, y=980, strike_t=None, cover_t=None, adhs_t=None):
    for k, s in enumerate(LABELS):
        t0 = starts[k]
        u = ease_out((t - t0) / 0.35) if t >= t0 else 0
        if u <= 0:
            continue
        rot = (-5, 4, -3)[k]; yy = y + k * 190; xx = W / 2 + (-90, 80, -40)[k]
        c.save(); c.translate(xx, yy + 30 * (1 - u)); c.rotate(rot); c.saveLayerAlpha(None, int(255 * u))
        f = font(84, "Black"); w = f.measureText(s) + 90
        r = skia.Rect.MakeXYWH(-w / 2, -70, w, 140)
        soft_shadow(c, r, 18, 0.18, 20, 30)
        c.drawRoundRect(r, 18, 18, paint(0xFFFFF4C2))
        c.drawString(s, -w / 2 + 45, 30, f, paint(INK))
        if strike_t is not None and t >= strike_t + k * 0.15:
            v = ease_out((t - strike_t - k * 0.15) / 0.3)
            c.drawLine(-w / 2 + 25, 0, -w / 2 + 25 + (w - 50) * v, 0, paint(RED, stroke=12))
        c.restore(); c.restore()
    if cover_t is not None and t >= cover_t:
        v = ease_io(clamp((t - cover_t) / 0.6))
        c.save(); c.translate(0, (1 - v) * 1100)
        r = skia.Rect.MakeXYWH(110, y - 130, 860, 620)
        soft_shadow(c, r, 48, 0.25, 30, 50); c.drawRoundRect(r, 48, 48, paint(CARD))
        ctext(c, "Alles gut!", y + 170, 110, "Black", INK)
        ctext(c, "(die Fassade)", y + 270, 44, "SemiBold", SOFT)
        c.restore()
    if adhs_t is not None and t >= adhs_t:
        v = ease_out((t - adhs_t) / 0.4)
        c.save(); c.translate(W / 2, y + 640); c.scale(0.8 + 0.2 * v, 0.8 + 0.2 * v)
        f = font(110, "Black"); w = f.measureText("ADHS") + 100
        c.drawRoundRect(skia.Rect.MakeXYWH(-w / 2, -90, w, 160), 30, 30, paint(GREEN, alpha=v))
        c.drawString("ADHS", -f.measureText("ADHS") / 2, 30, f, paint(WHITE, alpha=v))
        c.restore()


def chat(c, t, t0, t1, y=900):
    u = ease_out((t - t0) / 0.35) if t >= t0 else 0
    if u > 0:
        c.save(); c.translate(0, 30 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
        f = font(52, "SemiBold"); s = "Alles okay bei dir?"; w = f.measureText(s) + 80
        c.drawRoundRect(skia.Rect.MakeXYWH(100, y, w, 120), 50, 50, paint(0xFFE5E5EA))
        c.drawString(s, 140, y + 78, f, paint(INK))
        c.drawString("Mama", 110, y - 20, font(34, "Bold"), paint(SOFT))
        c.restore(); c.restore()
    v = ease_out((t - t1) / 0.35) if t >= t1 else 0
    if v > 0:
        c.save(); c.translate(0, 30 * (1 - v)); c.saveLayerAlpha(None, int(255 * v))
        f = font(56, "Bold"); s = "Ja klar, passt schon!"; w = f.measureText(s) + 80
        c.drawRoundRect(skia.Rect.MakeXYWH(W - 100 - w, y + 220, w, 124), 50, 50, paint(BLUE))
        c.drawString(s, W - 60 - w, y + 302, f, paint(WHITE))
        fs = font(34, "SemiBold"); g = "gelogen"; c.drawString(g, W - 110 - fs.measureText(g), y + 400, fs, paint(RED))
        c.restore(); c.restore()


def cost_card(c, t, t0, y=1020):
    card(c, 90, y, 900, 560, r=44)
    c.drawString("ENERGIE PRO TAG", 140, y + 80, font(34, "Bold"), paint(SOFT))
    rows = (("Aufstehen & los", 0.2, INK), ("Arbeit", 0.35, INK), ("Normal wirken", 0.45, RED))
    for k, (lab, val, col) in enumerate(rows):
        tk = t0 + k * 0.35
        u = ease_out((t - tk) / 0.6) if t > tk else 0
        yy = y + 170 + k * 130
        c.drawString(lab, 140, yy, font(46, "SemiBold"), paint(INK, alpha=min(1, u * 2)))
        c.drawRoundRect(skia.Rect.MakeXYWH(140, yy + 25, 800, 40), 20, 20, paint(0xFFE5E5EA))
        c.drawRoundRect(skia.Rect.MakeXYWH(140, yy + 25, max(40, 800 * val * u), 40), 20, 20, paint(col))


def age_bar(c, t, t0, y=1050):
    card(c, 70, y, 940, 400, r=40)
    c.drawString("LEBEN", 120, y + 80, font(34, "Bold"), paint(SOFT))
    u = ease_io(clamp((t - t0) / 1.4))
    c.drawRoundRect(skia.Rect.MakeXYWH(120, y + 140, 840, 50), 25, 25, paint(0xFFE5E5EA))
    c.drawRoundRect(skia.Rect.MakeXYWH(120, y + 140, max(50, 840 * 0.775 * u), 50), 25, 25, paint(0xFF8E8E93))
    f = font(42, "Bold")
    c.drawString("0", 120, y + 260, f, paint(INK)); c.drawString("40", 960 - f.measureText("40"), y + 260, f, paint(INK))
    if u >= 1:
        v = ease_out((t - t0 - 1.4) / 0.4); mx = 120 + 840 * 0.775
        c.drawCircle(mx, y + 165, 30 * v, paint(RED))
        s = "Diagnose: 31"; fs = font(46, "Black"); c.drawString(s, mx - fs.measureText(s) / 2, y + 340, fs, paint(RED, alpha=v))


def excuse(c, t, t0, y=1150):
    f = font(150, "Black"); s = "Ausrede"; w = f.measureText(s); x = W / 2 - w / 2
    c.drawString(s, x, y, f, paint(0xFFBDBDC2))
    u = ease_out((t - t0) / 0.3) if t >= t0 else 0
    if u:
        c.drawLine(x - 20, y - 50, x - 20 + (w + 40) * u, y - 50, paint(RED, stroke=18))
    ctext(c, "Die Diagnose ist keine", y - 230, 50, "SemiBold", SOFT)


def checklist(c, t, t0, y=1000):
    card(c, 90, y, 900, 520, r=44)
    c.drawString("WORAUF ES ANKOMMT", 140, y + 80, font(34, "Bold"), paint(SOFT))
    rows = ("Schon seit der Kindheit", "In mehreren Lebensbereichen", "Abklärung beim Profi")
    for k, s in enumerate(rows):
        tk = t0 + k * 0.3
        u = ease_out((t - tk) / 0.35) if t > tk else 0
        yy = y + 190 + k * 115
        c.drawCircle(170, yy - 16, 26, paint(GREEN if k < 2 else BLUE, alpha=u))
        c.drawString(s, 220, yy, font(48, "SemiBold"), paint(INK, alpha=u))


def scene(c, k, t):
    sc = LINES[k][0]
    a, b = LINE_T[k]
    ts = word_times(k)
    if sc in PHOTO:
        photo_scene(c, k, t, PHOTO[sc])
        if sc == "hook":
            chip(c, t, ts[-1], W / 2, 1450, "Diagnose mit 31", RED)
        elif sc == "labels":
            for j in range(3):
                chip(c, t, ts[j], W / 2, 1150 + j * 160, LABELS[j], RED)
        elif sc == "wecker":
            chip(c, t, ts[0], W / 2, 1250, "06:00 · 06:05 · 06:10", INK)
            chip(c, t, ts[2], W / 2, 1410, "10 To-do-Listen", INK)
        elif sc == "masking":
            chip(c, t, ts[-1], W / 2, 1450, "Symptome verstecken", RED)
        elif sc == "aussen":
            chip(c, t, ts[-1], W / 2, 1450, "Läuft doch bei ihm.", GREEN)
        elif sc == "funktionieren":
            chip(c, t, a + 0.3, W / 2, 1300, "Tagsüber: funktioniert", GREEN)
            chip(c, t, ts[-1], W / 2, 1460, "Abends: komplett leer", RED)
        elif sc == "end":
            chip(c, t, ts[-1], W / 2, 1450, "Abklärung beim Facharzt", BLUE)
        return
    background(c)
    z = 1 + 0.02 * clamp((t - a) / 4)
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    if sc == "namen":
        headline(c, k, t, top=360, size=96)
        label_tags(c, t, (ts[-1] - 0.2, ts[-1], ts[-1] + 0.2))
    elif sc == "verstecken":
        headline(c, k, t, top=300, size=86)
        label_tags(c, t, (-9, -9, -9), cover_t=ts[-1] - 0.1)
    elif sc == "laecheln":
        headline(c, k, t, top=360, size=90)
        chat(c, t, a + 0.1, ts[3])
    elif sc == "fassade":
        headline(c, k, t, top=280, size=72)
        cost_card(c, t, ts[8] if len(ts) > 8 else a + 1)
    elif sc == "akku":
        headline(c, k, t, top=360, size=90)
        lv = 1 - ease_io(clamp((t - a) / max(1.0, (b - a) - 0.2)))
        battery(c, W / 2, 1180, 620, lv, label="ENERGIE")
    elif sc == "spaet":
        headline(c, k, t, top=330, size=86)
        age_bar(c, t, a + 0.2)
    elif sc == "entschuldigt":
        headline(c, k, t, top=360, size=96)
        excuse(c, t, ts[-1])
    elif sc == "erklaert":
        headline(c, k, t, top=360, size=100)
        label_tags(c, t, (-9, -9, -9), y=900, strike_t=a + 0.1, adhs_t=ts[-1])
    elif sc == "beweis":
        headline(c, k, t, top=320, size=86)
        checklist(c, t, ts[-1] - 0.3)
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
