#!/usr/bin/env python3
"""Hamsterrad #10 "Hoer mir zu, du Lappen" (Provokation + Open Loop, Stimme Thomas) - clean kinetic + photos.

    .venv/bin/python productions/2026-12-04-lappen/render.py [--preview 0 3 ...]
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
    ("hook", "Hör mir zu, du [Lappen.]", None),
    ("genau", "Ja, genau *du.*", None),
    ("wecker", "Du stellst dir jeden Abend *freiwillig* einen Wecker,", None),
    ("schuften", "um für einen Typen zu schuften, der deinen Namen nicht mal *kennt.*", None),
    ("ende", "Und das *Schlimmste* sag ich dir am Ende.", None),
    ("rechne", "Rechne mal *mit.*", None),
    ("achtzehn", "Du kriegst vielleicht *18* Euro die Stunde.", "Du kriegst vielleicht achtzehn Euro die Stunde."),
    ("wert", "Glaubst du ernsthaft, du bist der Firma nur *18* Euro wert?", "Glaubst du ernsthaft, du bist der Firma nur achtzehn Euro wert?"),
    ("eingestellt", "Wenn sie an dir nichts verdienen würde, hätte sie dich nie [eingestellt.]", None),
    ("jeden", "Jeden Tag schaffst du mehr Wert, als du *kriegst.*", None),
    ("modell", "Das ist das *Geschäftsmodell.*", None),
    ("bedankst", "Und du? Bedankst dich noch für *2* *%* mehr Gehalt.", "Und du? Bedankst dich noch für zwei Prozent mehr Gehalt."),
    ("miete", "Während die Miete um *10* *%* steigt.", "Während die Miete um zehn Prozent steigt."),
    ("schlimmste", "Und jetzt das *Schlimmste:*", None),
    ("weisst", "Du weißt das alles *schon.*", None),
    ("nie", "Du hast es nur nie *ausgerechnet.*", None),
    ("angst", "Weil du *Angst* hast vor dem Ergebnis.", None),
    ("heute", "Also: Rechne heute Abend aus, was deine Stunde wirklich *wert* ist.", None),
    ("end", "Und dann frag dich, wem du sie in Zukunft *verkaufst.*", None),
]
PHOTO = {"hook": "gesicht.jpg", "wecker": "wecker.jpg", "ende": "porsche.jpg", "wert": "lager.jpg",
         "jeden": "buero.jpg", "bedankst": "handschlag.jpg", "weisst": "nacht.jpg", "heute": "rechnen.jpg"}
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


def slam(c, t, t0, word, y=1250, size=260, col=RED):
    """pattern-interrupt: word slams in from big to normal with a shake."""
    if t < t0:
        return
    u = ease_out(clamp((t - t0) / 0.22))
    s = 1.8 - 0.8 * u
    shake = math.sin((t - t0) * 90) * 14 * clamp(1 - (t - t0) / 0.4)
    c.save(); c.translate(W / 2 + shake, y); c.scale(s, s)
    f = font(size, "Black"); w = f.measureText(word)
    c.drawString(word, -w / 2 + 6, 10, f, paint(0x66000000, alpha=u))
    c.drawString(word, -w / 2, 0, f, paint(col, alpha=u))
    c.restore()


def mail(c, t, t0, y=950):
    u = ease_out((t - t0) / 0.4) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, 40 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
    card(c, 90, y, 900, 560, r=36)
    c.drawString("Von: Geschäftsführung", 140, y + 80, font(36, "SemiBold"), paint(SOFT))
    c.drawString("An: alle-mitarbeiter@", 140, y + 130, font(36, "SemiBold"), paint(SOFT))
    c.drawLine(140, y + 165, 940, y + 165, paint(0xFFE5E5EA, stroke=3))
    c.drawString("Liebe Mitarbeiter*innen,", 140, y + 250, font(52, "Bold"), paint(INK))
    for k, wv in enumerate((760, 700, 540)):
        c.drawRoundRect(skia.Rect.MakeXYWH(140, y + 300 + k * 56, wv, 24), 12, 12, paint(0xFFE5E5EA))
    v = ease_out((t - t0 - 0.8) / 0.3) if t > t0 + 0.8 else 0
    if v > 0:
        c.drawRoundRect(skia.Rect.MakeXYWH(130, y + 200, 640, 72), 14, 14, paint(RED, stroke=6, alpha=v))
        ctext(c, "Dein Name? Fehlanzeige.", y + 520, 44, "Bold", RED, alpha=v)
    c.restore(); c.restore()


def calc(c, t, t0, y=950, show="18,00 €"):
    card(c, 240, y, 600, 640, r=56)
    c.drawRoundRect(skia.Rect.MakeXYWH(280, y + 40, 520, 160), 30, 30, paint(INK))
    u = clamp((t - t0) / 0.9)
    txt = show if u >= 1 else ("0" if u < 0.2 else show[:max(1, int(len(show) * u))])
    f = font(100, "Bold"); c.drawString(txt, 770 - f.measureText(txt), y + 160, f, paint(WHITE))
    for r in range(3):
        for k in range(4):
            col = RED if k == 3 else 0xFFE5E5EA
            c.drawRoundRect(skia.Rect.MakeXYWH(290 + k * 128, y + 240 + r * 128, 108, 108), 30, 30, paint(col))


def payslip(c, t, t0, y=980):
    u = ease_out((t - t0) / 0.4) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, 40 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
    card(c, 110, y, 860, 520, r=30)
    c.drawString("LOHNABRECHNUNG", 160, y + 85, font(38, "Bold"), paint(SOFT))
    rows = (("Stundenlohn", "18,00 €"), ("Stunden / Monat", "160"), ("Dein Leben / Monat", "160 h"))
    for k, (a, b) in enumerate(rows):
        yy = y + 200 + k * 110
        c.drawString(a, 160, yy, font(48, "SemiBold"), paint(INK))
        f = font(52, "Black"); col = RED if k == 2 else INK
        c.drawString(b, 920 - f.measureText(b), yy, f, paint(col))
        if k < 2:
            c.drawLine(160, yy + 38, 920, yy + 38, paint(0xFFE5E5EA, stroke=3))
    c.restore(); c.restore()


def value_bars(c, t, t0, y=1000):
    card(c, 70, y, 940, 500, r=40)
    c.drawString("PRO STUNDE", 120, y + 80, font(34, "Bold"), paint(SOFT))
    for k, (lab, val, col, txt) in enumerate((("Du kriegst", 0.38, INK, "18 €"), ("Du bringst", 1.0, GREEN, "???"))):
        yy = y + 190 + k * 160
        tk = t0 + k * 0.6
        u = ease_out((t - tk) / 0.9) if t > tk else 0
        c.drawString(lab, 120, yy, font(48, "SemiBold"), paint(INK))
        c.drawRoundRect(skia.Rect.MakeXYWH(120, yy + 30, 840, 56), 28, 28, paint(0xFFE5E5EA))
        c.drawRoundRect(skia.Rect.MakeXYWH(120, yy + 30, max(56, 840 * val * u), 56), 28, 28, paint(col))
        f = font(44, "Black"); c.drawString(txt, 960 - f.measureText(txt), yy, f, paint(col, alpha=u))


def model_card(c, t, t0, y=1000):
    card(c, 110, y, 860, 520, r=40)
    c.drawString("GESCHÄFTSMODELL", 160, y + 85, font(36, "Bold"), paint(SOFT))
    items = (("Was du schaffst", "€€€", INK), ("Was du kriegst", "€€", RED), ("Was die Firma behält", "€", GREEN))
    for k, (a, b, col) in enumerate(items):
        tk = t0 + k * 0.3
        u = ease_out((t - tk) / 0.35) if t > tk else 0
        yy = y + 210 + k * 110
        c.drawString(a, 160, yy, font(48, "SemiBold"), paint(INK, alpha=u))
        f = font(52, "Black"); c.drawString(b, 920 - f.measureText(b), yy, f, paint(col, alpha=u))


def rent_vs_pay(c, t, t0, y=1000):
    card(c, 110, y, 860, 560, r=40)
    base = y + 480
    for k, (lab, h, col, txt) in enumerate((("Gehalt", 0.2, INK, "+2 %"), ("Miete", 1.0, RED, "+10 %"))):
        x = 290 + k * 320
        u = ease_out(clamp((t - t0 - k * 0.4) / 0.8))
        hh = 320 * h * u + 20
        c.drawRoundRect(skia.Rect.MakeXYWH(x - 80, base - hh, 160, hh), 20, 20, paint(col))
        ctext_at = font(56, "Black"); c.drawString(txt, x - ctext_at.measureText(txt) / 2, base - hh - 30, ctext_at, paint(col, alpha=u))
        fl = font(40, "Bold"); c.drawString(lab, x - fl.measureText(lab) / 2, base + 60, fl, paint(SOFT))


def fear(c, t, t0, y=1150):
    u = ease_out((t - t0) / 0.4) if t >= t0 else 0
    c.save(); c.translate(W / 2, y)
    r = skia.Rect.MakeXYWH(-380, -200, 760, 400)
    soft_shadow(c, r, 40, 0.2, 26, 40)
    c.drawRoundRect(r, 40, 40, paint(CARD))
    c.drawString("Was ist meine Stunde wert?", -330, -100, font(48, "Bold"), paint(INK))
    f = font(140, "Black"); s = "?? €"
    c.drawString(s, -f.measureText(s) / 2, 110, f, paint(RED))
    c.restore()
    if u > 0:
        c.save(); c.translate(W / 2, y); c.rotate(-8)
        fs = font(64, "Black"); txt = "NICHT ÖFFNEN"; w = fs.measureText(txt) + 60
        c.drawRoundRect(skia.Rect.MakeXYWH(-w / 2, -60, w, 110), 14, 14, paint(RED, stroke=8, alpha=u))
        c.drawString(txt, -w / 2 + 30, 20, fs, paint(RED, alpha=u))
        c.restore()


def scene(c, k, t):
    sc = LINES[k][0]
    a, b = LINE_T[k]
    ts = word_times(k)
    if sc in PHOTO:
        photo_scene(c, k, t, PHOTO[sc])
        if sc == "hook":
            slam(c, t, ts[-1], "LAPPEN.", y=1350, size=210)
        elif sc == "wecker":
            chip(c, t, ts[4], W / 2, 1450, "freiwillig. jeden Tag.", RED)
        elif sc == "ende":
            chip(c, t, ts[2], W / 2, 1450, "Bleib dran. Das Ende tut weh.", RED)
        elif sc == "wert":
            chip(c, t, ts[-1], W / 2, 1450, "Nur 18 €? Ernsthaft?", RED)
        elif sc == "jeden":
            chip(c, t, ts[-1], W / 2, 1450, "Wert > Lohn", INK)
        elif sc == "bedankst":
            chip(c, t, ts[-3], W / 2, 1450, "„Danke, Chef!“", SOFT)
        elif sc == "weisst":
            chip(c, t, ts[-1], W / 2, 1450, "Tief drin weißt du's.", INK)
        elif sc == "heute":
            chip(c, t, ts[-1], W / 2, 1450, "Heute Abend. Stift. Zettel.", GREEN)
        return
    background(c)
    z = 1 + 0.02 * clamp((t - a) / 4)
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    if sc == "genau":
        headline(c, k, t, top=420, size=110)
        slam(c, t, ts[-1], "DU.", y=1300, size=420, col=INK)
    elif sc == "schuften":
        headline(c, k, t, top=280, size=78)
        mail(c, t, a + 0.1)
    elif sc == "rechne":
        headline(c, k, t, top=420, size=110)
        calc(c, t, ts[-1])
    elif sc == "achtzehn":
        headline(c, k, t, top=330, size=90)
        payslip(c, t, ts[3] if len(ts) > 3 else a)
    elif sc == "eingestellt":
        headline(c, k, t, top=300, size=80)
        value_bars(c, t, a + 0.2)
    elif sc == "modell":
        headline(c, k, t, top=420, size=100)
        model_card(c, t, a)
    elif sc == "miete":
        headline(c, k, t, top=330, size=90)
        rent_vs_pay(c, t, a)
    elif sc == "schlimmste":
        headline(c, k, t, top=640, size=140, color=RED)
    elif sc == "nie":
        headline(c, k, t, top=420, size=100)
        calc(c, t, -99, show="?? €")
    elif sc == "angst":
        headline(c, k, t, top=360, size=96)
        fear(c, t, ts[-1])
    elif sc == "end":
        headline(c, k, t, top=420, size=100)
        slam(c, t, ts[-1], "Dir selbst?", y=1300, size=170, col=GREEN)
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
