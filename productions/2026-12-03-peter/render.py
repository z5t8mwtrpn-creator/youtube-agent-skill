#!/usr/bin/env python3
"""Hamsterrad #8 "38 Jahre" (Kollege Peter) - clean kinetic + realistic photos.

    .venv/bin/python productions/2026-12-03-peter/render.py [--preview 0 3 ...]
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
    ("hook", "Mein Kollege Peter hat *38* Jahre in derselben [Firma] gearbeitet.", "Mein Kollege Peter hat achtunddreißig Jahre in derselben Firma gearbeitet."),
    ("jahre", "*38* *Jahre.*", "Achtunddreißig Jahre."),
    ("krank", "Kaum einen Tag *krank.*", None),
    ("kuchen", "Bei seinem Abschied gab's Kuchen aus dem *Supermarkt.*", None),
    ("karte", "Und eine Karte, auf der die Hälfte nur *Alles* *Gute* geschrieben hat.", None),
    ("online", "Zwei Wochen später war seine Stelle *online.*", None),
    ("gleich", "Gleicher Text. Neue *Stellennummer.*", None),
    ("ersetzt", "*38* Jahre. Ersetzt in *14* [Tagen.]", "Achtunddreißig Jahre. Ersetzt in vierzehn Tagen."),
    ("weisst", "Und weißt du, was er mir am letzten Tag *gesagt* hat?", None),
    ("kinder", "Ich hätte mehr Zeit mit meinen *Kindern* verbringen sollen.", None),
    ("erwachsen", "Die sind jetzt *erwachsen.*", None),
    ("stelle", "Für deine Firma bist du eine *Stelle.*", None),
    ("leute", "Für deine Leute bist du [unersetzlich.]", None),
    ("end", "Also überleg dir gut, wem du deine besten Jahre *gibst.*", None),
]
PHOTO = {"hook": "flur.jpg", "kuchen": "kuchen.jpg", "ersetzt": "karton.jpg", "kinder": "album.jpg", "leute": "familie.jpg"}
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


def ctext(c, s, y, size, weight="Bold", col=INK, alpha=1.0):
    f = font(size, weight); c.drawString(s, W / 2 - f.measureText(s) / 2, y, f, paint(col, alpha=alpha))


def years_counter(c, t, t0, y=1000):
    card(c, 120, y, 840, 560, r=48)
    u = ease_io(clamp((t - t0) / 1.4))
    yr = 1987 + int(round(38 * u))
    ctext(c, "IM UNTERNEHMEN SEIT", y + 90, 34, "Bold", SOFT)
    ctext(c, "1987", y + 200, 80, "Bold", SOFT)
    ctext(c, str(yr), y + 400, 190, "Black", RED if u >= 1 else INK)
    ctext(c, f"{int(round(38 * u))} Jahre", y + 500, 50, "Bold", SOFT)


def sick_card(c, t, t0, y=1000):
    card(c, 120, y, 840, 520, r=48)
    ctext(c, "PERSONALAKTE · PETER", y + 90, 34, "Bold", SOFT)
    rows = (("Jahre im Betrieb", "38"), ("Überstunden", "∞"), ("Krankheitstage", "4"))
    for k, (a, b) in enumerate(rows):
        u = ease_out((t - t0 - k * 0.25) / 0.35) if t > t0 + k * 0.25 else 0
        yy = y + 200 + k * 110
        c.drawString(a, 180, yy, font(46, "SemiBold"), paint(INK, alpha=u))
        f = font(56, "Black"); col = RED if k == 2 else INK
        c.drawString(b, 900 - f.measureText(b), yy, f, paint(col, alpha=u))
        if k < 2:
            c.drawLine(180, yy + 40, 900, yy + 40, paint(0xFFE5E5EA, stroke=3))


def farewell_card(c, t, ts, y=900):
    c.save(); c.translate(W / 2, y + 380); c.rotate(-3)
    r = skia.Rect.MakeXYWH(-400, -380, 800, 760)
    soft_shadow(c, r, 20, 0.25, 26, 40)
    c.drawRoundRect(r, 20, 20, paint(0xFFFFFDF7))
    c.drawLine(-400, 0, 400, 0, paint(0x14000000, stroke=4))
    f = font(64, "Bold"); s = "Alles Gute, Peter!"; c.drawString(s, -f.measureText(s) / 2, -270, f, paint(INK))
    sigs = [("Alles Gute!", INK), ("Alles Gute", BLUE), ("Alles Gute!", INK), ("Viel Erfolg!", SOFT),
            ("Alles Gute", BLUE), ("AG", INK)]
    start = ts[min(7, len(ts) - 1)] - 0.3
    for k, (s, col) in enumerate(sigs):
        t0 = start + k * 0.22
        u = ease_out((t - t0) / 0.3) if t > t0 else 0
        fs = font(52, "Regular")
        x = -350 + (k % 2) * 380; yy = -130 + (k // 2) * 170 + (k % 2) * 50
        c.drawString(s, x, yy, fs, paint(col, alpha=u))
    c.restore()


def job_post(c, t, t0, y=900, num="4471", flash_t=None, stamp_t=None):
    u = ease_out((t - t0) / 0.4) if t >= t0 else 0
    c.save(); c.translate(0, 40 * (1 - u)); c.saveLayerAlpha(None, int(255 * max(u, 0.001)))
    card(c, 90, y, 900, 720, r=40)
    c.drawRoundRect(skia.Rect.MakeXYWH(140, y + 60, 230, 60), 30, 30, paint(GREEN))
    c.drawString("NEU", 205, y + 104, font(36, "Bold"), paint(WHITE))
    c.drawString("Sachbearbeiter (m/w/d)", 140, y + 210, font(58, "Bold"), paint(INK))
    c.drawString("Vollzeit · ab sofort · unbefristet", 140, y + 275, font(38, "SemiBold"), paint(SOFT))
    for k, wv in enumerate((760, 700, 780, 520)):
        c.drawRoundRect(skia.Rect.MakeXYWH(140, y + 340 + k * 60, wv, 26), 13, 13, paint(0xFFE5E5EA))
    lab = "Stellen-Nr. "; f = font(46, "SemiBold"); fb = font(46, "Black")
    c.drawString(lab, 140, y + 650, f, paint(SOFT))
    col = INK
    if flash_t is not None and t >= flash_t:
        num = str(int(num) + 1); col = RED
        v = clamp(1 - (t - flash_t) / 0.6)
        x0 = 140 + f.measureText(lab) - 14
        c.drawRoundRect(skia.Rect.MakeXYWH(x0, y + 600, fb.measureText("#" + num) + 28, 66), 14, 14,
                        paint(RED, alpha=0.12 + 0.25 * v))
    c.drawString("#" + num, 140 + f.measureText(lab), y + 650, fb, paint(col))
    c.restore(); c.restore()
    if stamp_t is not None and t >= stamp_t:
        v = ease_out((t - stamp_t) / 0.3); s = 1.6 - 0.6 * v
        c.save(); c.translate(720, y + 470); c.rotate(-14); c.scale(s, s)
        fs = font(64, "Black"); txt = "GLEICHER TEXT"; w = fs.measureText(txt) + 50
        c.drawRoundRect(skia.Rect.MakeXYWH(-w / 2, -55, w, 100), 14, 14, paint(RED, stroke=8, alpha=v))
        c.drawString(txt, -w / 2 + 25, 20, fs, paint(RED, alpha=v))
        c.restore()


def bubble(c, t, t0, y=1050):
    u = ease_out((t - t0) / 0.4) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, 30 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
    r = skia.Rect.MakeXYWH(240, y, 600, 260)
    soft_shadow(c, r, 130, 0.2, 24, 40)
    c.drawRoundRect(r, 130, 130, paint(CARD))
    p = skia.Path(); p.moveTo(330, y + 230); p.lineTo(290, y + 330); p.lineTo(420, y + 250); p.close()
    c.drawPath(p, paint(CARD))
    for k in range(3):
        ph = 0.5 + 0.5 * math.sin(t * 6 - k * 0.9)
        c.drawCircle(420 + k * 120, y + 130, 30, paint(SOFT, alpha=0.35 + 0.65 * ph))
    c.restore(); c.restore()
    ctext(c, "Peter, letzter Arbeitstag", y + 420, 40, "SemiBold", SOFT, alpha=u)


def grown(c, t, t0, y=980):
    card(c, 120, y, 840, 560, r=48)
    ctext(c, "VERPASST", y + 90, 34, "Bold", SOFT)
    items = ("Einschulung", "Fußballspiele", "Geburtstage", "Abiball")
    for k, s in enumerate(items):
        tk = t0 + k * 0.18
        u = ease_out((t - tk) / 0.3) if t > tk else 0
        yy = y + 190 + k * 95
        c.drawString(s, 200, yy, font(50, "SemiBold"), paint(INK, alpha=u))
        f = font(46, "Bold"); m = "Meeting"; c.drawString(m, 880 - f.measureText(m), yy, f, paint(RED, alpha=u))


def tag(c, t, t0, y=1150):
    u = ease_out((t - t0) / 0.35) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(W / 2, y + 30 * (1 - u)); c.rotate(-6); c.saveLayerAlpha(None, int(255 * u))
    p = skia.Path(); p.moveTo(-330, -150); p.lineTo(250, -150); p.lineTo(360, 0); p.lineTo(250, 150); p.lineTo(-330, 150); p.close()
    soft_shadow(c, skia.Rect.MakeXYWH(-330, -150, 690, 300), 30, 0.2, 24, 40)
    c.drawPath(p, paint(INK)); c.drawCircle(250, 0, 22, paint(BG_TOP))
    c.drawString("#4471", -300, 20, font(120, "Black"), paint(WHITE))
    c.drawString("ERSETZBAR", -295, 100, font(44, "Bold"), paint(0xCCFFFFFF))
    c.restore(); c.restore()


def scene(c, k, t):
    sc = LINES[k][0]
    a, b = LINE_T[k]
    ts = word_times(k)
    if sc in PHOTO:
        photo_scene(c, k, t, PHOTO[sc])
        if sc == "hook":
            chip(c, t, ts[4], W / 2, 1450, "seit 1987 dabei", SOFT)
        elif sc == "kuchen":
            chip(c, t, ts[-1], W / 2, 1450, "3,49 € · Supermarkt", RED)
        elif sc == "ersetzt":
            chip(c, t, ts[1], W / 2, 1300, "38 Jahre Einsatz", INK)
            chip(c, t, ts[-1], W / 2, 1460, "14 Tage bis Ersatz", RED)
        elif sc == "kinder":
            chip(c, t, ts[-2], W / 2, 1480, "Peter, 63", SOFT)
        elif sc == "leute":
            chip(c, t, ts[-1], W / 2, 1460, "nicht ersetzbar", GREEN)
        return
    background(c)
    z = 1 + 0.02 * clamp((t - a) / 4)
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    if sc == "jahre":
        headline(c, k, t, top=420, size=150)
        years_counter(c, t, a)
    elif sc == "krank":
        headline(c, k, t, top=420, size=100)
        sick_card(c, t, a + 0.1)
    elif sc == "karte":
        headline(c, k, t, top=260, size=78)
        farewell_card(c, t, ts)
    elif sc == "online":
        headline(c, k, t, top=300, size=86)
        job_post(c, t, a + 0.2)
    elif sc == "gleich":
        headline(c, k, t, top=300, size=86)
        job_post(c, t, -10, stamp_t=ts[1], flash_t=ts[-1])
    elif sc == "weisst":
        headline(c, k, t, top=360, size=86)
        bubble(c, t, ts[-2])
    elif sc == "erwachsen":
        headline(c, k, t, top=420, size=100)
        grown(c, t, a - 0.2)
    elif sc == "stelle":
        headline(c, k, t, top=420, size=96)
        tag(c, t, ts[-1])
    elif sc == "end":
        headline(c, k, t, top=360, size=88)
        chip(c, t, ts[3], W / 2, 1050, "Firma: ersetzbar", RED)
        chip(c, t, ts[-2], W / 2, 1210, "Deine Leute: nicht", GREEN)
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
