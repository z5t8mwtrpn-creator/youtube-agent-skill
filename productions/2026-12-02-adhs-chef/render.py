#!/usr/bin/env python3
"""ADHS #4 "Chef: Kannst du kurz kommen?" (Gefühle/Ablehnungsempfindlichkeit) - clean kinetic, smooth cross-fades.

    .venv/bin/python productions/2026-12-02-adhs-chef/render.py [--preview 0 3 ...]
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
    ("hook", "Mein Chef schreibt: *Kannst du kurz kommen?*", None),
    ("kuendig", "Und mein Kopf plant schon meine [Kündigung.]", None),
    ("fehler", "Ich geh alle *Fehler* der letzten *3 Wochen* durch.", "Ich geh alle Fehler der letzten drei Wochen durch."),
    ("herz", "Mein Herz *rast.*", None),
    ("sorry", "Ich schreib im Kopf schon die *Entschuldigung.*", None),
    ("kuchen", "Dann sagt er: Willst du auch [Kuchen?]", None),
    ("staendig", "Das passiert mir nicht einmal. Das passiert mir *ständig.*", None),
    ("viele", "Viele mit [ADHS] kennen das.", None),
    ("schlag", "Kritik, oder nur die *Angst* davor, trifft wie ein *Schlag.*", None),
    ("fach", "Fachleute sprechen oft von *Ablehnungsempfindlichkeit.*", None),
    ("bremse", "Der Grund: Bei ADHS ist die *Bremse* für Gefühle oft *schwächer.*", None),
    ("hundert", "Das Gefühl ist sofort auf *100.* Und der Verstand kommt erst *danach* angelaufen.",
     "Das Gefühl ist sofort auf hundert. Und der Verstand kommt erst danach angelaufen."),
    ("sensibel", "Das heißt nicht, dass du zu *sensibel* bist.", None),
    ("lauter", "Dein Kopf reagiert einfach [lauter.]", None),
    ("end", "Und ganz ehrlich? Der Kuchen war richtig *gut.*", None),
]
PHOTO = {}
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



def strike_word(c, word, y, t, t0, size=170):
    f = font(size, "Bold"); w = f.measureText(word); x = W / 2 - w / 2
    c.drawString(word, x, y, f, paint(0xFFBDBDC2))
    u = ease_out((t - t0) / 0.3) if t >= t0 else 0
    if u:
        c.drawLine(x - 20, y - size * 0.32, x - 20 + (w + 40) * u, y - size * 0.32, paint(RED, stroke=size * 0.12))



def notif(c, t, t0, y, app, title, body, accent, icon):
    u = ease_out((t - t0) / 0.35) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, -40 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
    notification(c, 70, y, 940, app, title, body, accent, icon)
    c.restore(); c.restore()


def head_small(c, cy=1300):
    sc = 0.5; hp = head_path(sc, 540 - 580 * sc, cy - 540 * sc); c.drawPath(hp, paint(INK))
    c.save(); c.clipPath(hp, doAntiAlias=True)
    c.drawPath(smooth_path(scribble_pts(540 - 20, cy - 65, 130, seed=7)), paint(WHITE, stroke=10)); c.restore()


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


def bars2(c, t, t0, y=1000):
    card(c, 70, y, 940, 470, r=40)
    for k, (lab, col, delay, dur) in enumerate((("GEFÜHL", RED, 0.0, 0.25), ("VERSTAND", BLUE, 2.0, 1.2))):
        yy = y + 130 + k * 190
        c.drawString(lab, 120, yy, font(40, "Bold"), paint(SOFT))
        c.drawRoundRect(skia.Rect.MakeXYWH(120, yy + 30, 840, 60), 30, 30, paint(0xFFE5E5EA))
        u = ease_out(clamp((t - t0 - delay) / dur))
        c.drawRoundRect(skia.Rect.MakeXYWH(120, yy + 30, max(60, 840 * u), 60), 30, 30, paint(col))
        s = f"{int(100 * u)}"; f = font(44, "Bold"); c.drawString(s, 960 - f.measureText(s), yy, f, paint(INK))


def pulse(c, t, y=1250):
    beat = (t * 2.4) % 1.0; k = 1 + 0.12 * math.exp(-beat * 8)
    c.save(); c.translate(W / 2, y); c.scale(k, k)
    p = skia.Path(); p.moveTo(0, 120); p.cubicTo(-260, -40, -150, -230, 0, -110); p.cubicTo(150, -230, 260, -40, 0, 120)
    c.drawPath(p, paint(RED)); c.restore()
    f = font(90, "Black"); s = "142 BPM"; c.drawString(s, W / 2 - f.measureText(s) / 2, y + 290, f, paint(INK))


def volume(c, t, t0, y=1050):
    for k in range(9):
        h = 60 + k * 45
        on = t > t0 + k * 0.06
        c.drawRoundRect(skia.Rect.MakeXYWH(150 + k * 90, y + 420 - h, 60, h), 18, 18, paint(RED if on and k > 5 else (INK if on else 0xFFE5E5EA)))


def scene(c, k, t):
    sc = LINES[k][0]
    a, b = LINE_T[k]
    ts = word_times(k)
    background(c)
    z = 1 + 0.025 * clamp((t - a) / 4)
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    if sc == "hook":
        headline(c, k, t, top=420, size=96)
        bubble(c, t, ts[2], 950, "Chef · jetzt", "Kannst du kurz kommen?")
    elif sc == "kuendig":
        headline(c, k, t, top=420, size=96)
        notif(c, t, ts[-1] - 0.1, 900, "KOPF · Entwurf", "Kündigung.pdf", "Wird gerade erstellt …", RED, "!")
    elif sc == "fehler":
        headline(c, k, t, top=360, size=90)
        for j, (ti, bo) in enumerate((("Montag", "Mail zu spät beantwortet"), ("Mittwoch", "2 Minuten zu spät"), ("Freitag", "Tippfehler im Betreff"))):
            notif(c, t, ts[3] + j * 0.35, 820 + j * 210, ti.upper(), "Fehler gefunden", bo, 0xFFFF9F0A, "!")
    elif sc == "herz":
        headline(c, k, t, top=420, size=110)
        pulse(c, t)
    elif sc == "sorry":
        headline(c, k, t, top=400, size=96)
        input_field(c, 70, 1050, 940, "Es tut mir so leid, ich …", t, ts[3], cps=14)
    elif sc == "kuchen":
        headline(c, k, t, top=420, size=96)
        bubble(c, t, ts[2], 950, "Chef · jetzt", "Willst du auch Kuchen?", accent=0xFFD8F5DE)
    elif sc == "staendig":
        headline(c, k, t, top=400, size=96)
        f = font(300, "Black"); s = "∞"
        u = ease_out((t - ts[-1]) / 0.3) if t > ts[-1] else 0
        c.drawString(s, W / 2 - f.measureText(s) / 2, 1300, f, paint(RED, alpha=u))
    elif sc == "viele":
        headline(c, k, t, top=420, size=104)
        head_small(c, 1300)
    elif sc == "schlag":
        headline(c, k, t, top=380, size=92)
        tt = ts[-1]; sh = math.sin((t - tt) * 60) * 30 * max(0, 1 - (t - tt) / 0.4) if t > tt else 0
        u = ease_out((t - tt) / 0.15) if t > tt else 0
        c.save(); c.translate(sh, 0)
        r = skia.Rect.MakeXYWH(190, 950, 700, 300); c.drawRoundRect(r, 40, 40, paint(RED, alpha=u))
        f = font(150, "Black"); c.drawString("KRITIK", W / 2 - f.measureText("KRITIK") / 2, 1155, f, paint(WHITE, alpha=u))
        c.restore()
    elif sc == "fach":
        headline(c, k, t, top=420, size=62)
        u = ease_out((t - ts[-1]) / 0.4) if t > ts[-1] else 0
        r = skia.Rect.MakeXYWH(110, 900, 860, 330); c.saveLayerAlpha(None, int(255 * u))
        card(c, 110, 900, 860, 330, r=40)
        c.drawString("BEGRIFF", 170, 990, font(34, "Bold"), paint(SOFT))
        c.drawString("Ablehnungs-", 170, 1090, font(78, "Black"), paint(INK))
        c.drawString("empfindlichkeit", 170, 1180, font(78, "Black"), paint(INK))
        c.restore()
    elif sc == "bremse":
        headline(c, k, t, top=380, size=90)
        bars2(c, t, ts[-1])
    elif sc == "hundert":
        headline(c, k, t, top=330, size=84)
        bars2(c, t, ts[4] - 0.2, y=1050)
    elif sc == "sensibel":
        headline(c, k, t, top=420, size=96)
        strike_word(c, "ZU SENSIBEL", 1150, t, ts[-2] + 0.1, size=130)
    elif sc == "lauter":
        headline(c, k, t, top=420, size=104)
        volume(c, t, ts[-1] - 0.2)
    elif sc == "end":
        headline(c, k, t, top=420, size=96)
        chip(c, t, ts[-1] + 0.1, W / 2, 1000, "Kuchen: 10/10", GREEN)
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

