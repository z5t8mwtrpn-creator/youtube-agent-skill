#!/usr/bin/env python3
"""ADHS #1 "Was ist ADHS?" - clean UI kinetic typography (German, 9:16), dopamine battery as recurring element.

    .venv/bin/python productions/2026-12-02-adhs-was-ist/render.py [--preview 0 3 ...]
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
LINES = [
    ("hook", "*25* Jahre dachte ich, ich bin einfach [faul.]", "Fünfundzwanzig Jahre dachte ich, ich bin einfach faul."),
    ("list", "Hausaufgaben *vergessen.* Termine *verpennt.* Mitten im Satz den *Faden* verloren.", None),
    ("streng", "Und alle sagen: *Streng* dich halt mal an.", None),
    ("tag", "Bro, ich hab mich angestrengt. Jeden *scheiß* Tag.", None),
    ("kopf", "Bis mir jemand erklärt hat, was in meinem Kopf *wirklich* passiert.", None),
    ("adhs", "[ADHS] ist keine Faulheit. Es ist eine andere *Steuerung* im Gehirn.", None),
    ("dopa", "Ein wichtiger Teil davon: *Dopamin.* Es sagt deinem Kopf: Das lohnt sich. *Los!*", None),
    ("schwach", "Forscher vermuten: Bei ADHS kommt dieses Signal bei langweiligen Dingen viel zu *schwach* an.", None),
    ("vergl", "Zocken? Akku *voll.* Steuererklärung? *Leer.*", None),
    ("chaos", "Und das ist nicht nur ein bisschen *chaotisch.* Das zieht sich durch Schule, Job, *Beziehungen.*", None),
    ("wut", "Als ich das verstanden hab, war ich zum ersten Mal nicht mehr *wütend* auf mich.", None),
    ("end", "Ich war nie [faul.] Mein Kopf läuft nur *anders.*", None),
]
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


def headline(c, i, t, top=330, size=86, maxw=940):
    """the spoken line as wrapped kinetic text, word by word."""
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
        words_line(c, W / 2, top + r * size * 1.22, row, t, size=size)
    return top + len(rows) * size * 1.22


def scene_index(t):
    k = 0
    for j, ct in enumerate(CUTS):
        if t >= ct:
            k = j + 1
    return k


# ------------------------------------------------------------------ UI pieces for this topic
def strike_word(c, word, y, t, t0, size=170):
    f = font(size, "Bold"); w = f.measureText(word); x = W / 2 - w / 2
    c.drawString(word, x, y, f, paint(0xFFBDBDC2))
    u = ease_out((t - t0) / 0.3) if t >= t0 else 0
    if u:
        c.drawLine(x - 20, y - size * 0.32, x - 20 + (w + 40) * u, y - size * 0.32, paint(RED, stroke=size * 0.12))


def big_counter(c, t, a, t_end, y=1180):
    u = ease_out(clamp((t - a) / max(0.3, t_end - a)))
    s = str(int(round(25 * u))); f = font(380, "Black")
    c.drawString(s, W / 2 - f.measureText(s) / 2, y, f, paint(INK))
    f2 = font(56, "Bold"); c.drawString("JAHRE", W / 2 - f2.measureText("JAHRE") / 2, y + 100, f2, paint(SOFT))


def tag_stamp(c, word, x, y, t, t0, rot=-8):
    u = ease_out((t - t0) / 0.22) if t >= t0 else 0
    if u <= 0:
        return
    k = 1.6 - 0.6 * u
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(k, k)
    f = font(110, "Black"); w = f.measureText(word) + 70
    r = skia.Rect.MakeXYWH(-w / 2, -85, w, 150)
    c.drawRoundRect(r, 24, 24, paint(RED, stroke=12, alpha=u))
    c.drawString(word, -f.measureText(word) / 2, 32, f, paint(RED, alpha=u))
    c.restore()


def notif(c, t, t0, y, app, title, body, accent, icon):
    u = ease_out((t - t0) / 0.35) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, -40 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
    notification(c, 70, y, 940, app, title, body, accent, icon)
    c.restore(); c.restore()


def bubbles(c, t, ts):
    c.save(); c.scale(1.4, 1.4)
    for k, (who, t0) in enumerate(zip(("Mama", "Lehrer", "Chef"), ts)):
        chat_bubble(c, 30 + k * 30, 560 + k * 190, who, "Streng dich halt mal an.", t, t0)
    c.restore()


def week(c, t, a, b, y=1000):
    day = int(clamp((t - a) / max(0.5, b - a)) * 13.99) % 7
    card(c, 70, y - 120, 940, 520, r=40)
    day_picker(c, W / 2, y, active=day)
    c.drawString("ANSTRENGUNG", 120, y + 170, font(34, "Bold"), paint(SOFT))
    c.drawRoundRect(skia.Rect.MakeXYWH(120, y + 200, 840, 60), 30, 30, paint(0xFFE5E5EA))
    c.drawRoundRect(skia.Rect.MakeXYWH(120, y + 200, 840, 60), 30, 30, paint(RED))
    f = font(52, "Bold"); c.drawString("100 %", 960 - f.measureText("100 %"), y + 340, f, paint(INK))


def head_scribble(c, t, t0, cx=540, cy=1250, sc=0.62, calm=0.0, seed=7, draw_u=None):
    hp = head_path(sc, cx - 580 * sc, cy - 540 * sc)
    c.drawPath(hp, paint(INK))
    pts = scribble_pts(cx - 40 * sc, cy - 130 * sc, 260 * sc, seed=seed, n=26)
    if calm > 0:                                        # chaos untangles into one calm wave
        n = len(pts); x0 = cx - 210 * sc; x1 = cx + 130 * sc
        line = [(x0 + (x1 - x0) * i / (n - 1), cy - 130 * sc + 22 * sc * math.sin(i * 0.9)) for i in range(n)]
        e = ease_io(calm); pts = [(p[0] + (q[0] - p[0]) * e, p[1] + (q[1] - p[1]) * e) for p, q in zip(pts, line)]
    c.save(); c.clipPath(hp, doAntiAlias=True)
    u = 1.0 if draw_u is None else draw_u
    draw_partial(c, smooth_path(pts), u, paint(0xFFFFFFFF, stroke=12 * sc / 0.62))
    c.restore()


def chips(c, t, ts, y=1000):
    for k, (lab, t0) in enumerate(zip(("Schule", "Job", "Beziehungen"), ts)):
        u = ease_out((t - t0) / 0.3) if t >= t0 else 0
        if u <= 0:
            continue
        yy = y + k * 190 + 30 * (1 - u)
        c.saveLayerAlpha(None, int(255 * u))
        card(c, 140, yy, 800, 150, r=75)
        c.drawCircle(225, yy + 75, 26, paint(RED))
        c.drawString(lab, 290, yy + 95, font(60, "Bold"), paint(INK))
        c.restore()


# ------------------------------------------------------------------ scenes
def scene(c, k, t):
    background(c)
    sc = LINES[k][0]
    a, b = LINE_T[k]
    ts = word_times(k)
    z = 1 + 0.025 * clamp((t - a) / 4)
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    if sc == "hook":
        headline(c, k, t, top=360, size=92)
        big_counter(c, t, 0.0, ts[1] + 0.2)
        tag_stamp(c, "FAUL", 760, 1500, t, ts[-1] + 0.1)
    elif sc == "list":
        headline(c, k, t, top=330, size=80)
        notif(c, t, ts[1] - 0.1, 820, "SCHULE · heute", "Hausaufgaben", "Nicht abgegeben", RED, "!")
        notif(c, t, ts[3] - 0.1, 1030, "KALENDER · 14:00", "Zahnarzt", "Termin verpasst", 0xFFFF9F0A, "!")
        notif(c, t, ts[7] - 0.1, 1240, "KOPF · gerade eben", "Ähm …", "Was wollte ich sagen?", BLUE, "?")
    elif sc == "streng":
        headline(c, k, t, top=420, size=90)
        bubbles(c, t, [ts[3], ts[3] + 0.35, ts[3] + 0.7])
    elif sc == "tag":
        headline(c, k, t, top=400, size=90)
        week(c, t, a, b)
    elif sc == "kopf":
        headline(c, k, t, top=340, size=84)
        head_scribble(c, t, a, draw_u=ease_io(clamp((t - a) / max(0.5, b - a))))
    elif sc == "adhs":
        headline(c, k, t, top=340, size=86)
        strike_word(c, "FAULHEIT", 900, t, ts[3] + 0.1, size=130)
        head_scribble(c, t, a, cy=1380, sc=0.5)
    elif sc == "dopa":
        headline(c, k, t, top=330, size=84)
        lv = 0.05 + 0.95 * ease_io(clamp((t - ts[4]) / max(0.4, ts[-1] - ts[4])))
        battery(c, W / 2 - 15, 1200, 560, lv, label="DOPAMIN")
        if t > ts[-1]:
            u = ease_out((t - ts[-1]) / 0.3); f = font(90, "Black")
            c.drawString("LOS!", W / 2 - f.measureText("LOS!") / 2, 1560, f, paint(GREEN, alpha=u))
    elif sc == "schwach":
        headline(c, k, t, top=300, size=76)
        lv = 0.6 - 0.52 * ease_io(clamp((t - ts[8]) / max(0.4, b - ts[8])))
        battery(c, W / 2 - 15, 1180, 520, lv, label="DOPAMIN · LANGWEILIGE AUFGABE")
    elif sc == "vergl":
        headline(c, k, t, top=360, size=96)
        for j, (lab, lv, t0) in enumerate((("ZOCKEN", 1.0, ts[0]), ("STEUERERKLÄRUNG", 0.06, ts[3]))):
            if t >= t0:
                u = ease_out((t - t0) / 0.6)
                battery(c, W / 2 - 15, 860 + j * 470, 430, lv * u if lv > 0.5 else lv, label=lab)
    elif sc == "chaos":
        headline(c, k, t, top=300, size=80)
        chips(c, t, [ts[-3], ts[-2], ts[-1]])
    elif sc == "wut":
        headline(c, k, t, top=330, size=84)
        head_scribble(c, t, a, calm=clamp((t - ts[6]) / max(0.6, b + 0.4 - ts[6])))
    elif sc == "end":
        headline(c, k, t, top=360, size=96)
        strike_word(c, "FAUL", 820, t, ts[3] + 0.2, size=170)
        head_scribble(c, t, a, cy=1380, sc=0.5, calm=1.0)
    c.restore()


def compose(c, t):
    k = scene_index(t)
    # whip: during the last WHIP/2 before a cut the old scene leaves left, after it the new one enters from the right
    for j, ct in enumerate(CUTS):
        if ct - WHIP / 2 <= t < ct + WHIP / 2:
            u = ease_io((t - (ct - WHIP / 2)) / WHIP)
            c.save(); c.translate(-W * u, 0); scene(c, j, t); c.restore()
            c.save(); c.translate(W * (1 - u), 0); scene(c, j + 1, t); c.restore()
            return True
    scene(c, k, t)
    return False


def draw(t):
    surf = skia.Surface(W, H); c = surf.getCanvas()
    moving = compose(c, t)
    if not moving:
        return np.asarray(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3]
    acc = None; n = 10                                     # real motion blur: average sub-frames
    for s in range(n):
        tt = t + (s / n - 0.5) / FPS
        sf = skia.Surface(W, H); compose(sf.getCanvas(), tt)
        a = np.asarray(sf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)).astype(np.float32)
        acc = a if acc is None else acc + a
    return (acc / n).astype(np.uint8)[..., :3]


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
