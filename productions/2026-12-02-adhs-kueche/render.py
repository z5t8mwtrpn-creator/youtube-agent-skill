#!/usr/bin/env python3
"""ADHS #2 "Küche / Arbeitsgedächtnis" - clean UI kinetic typography (German, 9:16).

    .venv/bin/python productions/2026-12-02-adhs-kueche/render.py [--preview 0 3 ...]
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
NOTE = 0xFFFFF1A8
LINES = [
    ("hook", "Ich steh in der *Küche.* Und hab keinen blassen Schimmer, [warum.]", None),
    ("back", "Ich geh zurück ins Wohnzimmer. Und *zack,* da fällt's mir wieder ein.", None),
    ("wasser", "*Wasser.* Ich wollte Wasser holen. Zum *dritten* Mal heute.", None),
    ("nein", "Und nein, das ist nicht einfach nur *Vergesslichkeit.*", None),
    ("zettel", "In deinem Kopf gibt es so was wie einen *Notizzettel.* Das [Arbeitsgedächtnis.]", None),
    ("haelt", "Es hält fest, was du gerade *vorhast.*", None),
    ("klein", "Bei [ADHS] ist dieser Zettel oft *kleiner.* Und er rutscht viel *schneller* weg.", None),
    ("reize", "Ein *Geräusch,* eine *Nachricht,* ein neuer *Gedanke.* Und weg ist er.", None),
    ("dopa", "Forscher vermuten: Auch hier spielt *Dopamin* mit. Es hilft dem Kopf, Dinge *festzuhalten.*", None),
    ("egal", "Ich vergesse also nicht, weil es mir *egal* ist. Sondern weil mein Zettel zu schnell *wegfliegt.*", None),
    ("end", "Seitdem schreib ich mir alles auf. *Wirklich* alles. Sogar das [Wasser.]", None),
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



# ------------------------------------------------------------------ UI pieces for this topic
def note(c, cx, cy, w, text, rot=0.0, alpha=1.0, scale=1.0, size=64):
    if alpha <= 0.01:
        return
    h = w * 0.82
    c.save(); c.translate(cx, cy); c.rotate(rot); c.scale(scale, scale)
    c.saveLayerAlpha(None, int(255 * clamp(alpha)))
    r = skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h)
    soft_shadow(c, r, 10, 0.2, 26, 34)
    c.drawRoundRect(r, 10, 10, paint(NOTE))
    c.drawRect(skia.Rect.MakeXYWH(-w * 0.18, -h / 2 - 22, w * 0.36, 52), paint(0x55FFFFFF))   # tape
    f = font(size, "Bold"); lines = text.split("\n")
    for i, ln in enumerate(lines):
        c.drawString(ln, -f.measureText(ln) / 2, -((len(lines) - 1) * size * 0.6) + i * size * 1.2 + size * 0.3, f, paint(INK))
    c.restore(); c.restore()


def room_card(c, t, t0, y, label, sub, accent):
    u = ease_out((t - t0) / 0.35) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, 40 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
    card(c, 120, y, 840, 220, r=44)
    c.drawCircle(230, y + 110, 62, paint(accent))
    f = font(70, "Black"); c.drawString("?", 230 - f.measureText("?") / 2, y + 135, f, paint(0xFFFFFFFF))
    c.drawString(label, 330, y + 100, font(64, "Bold"), paint(INK))
    c.drawString(sub, 330, y + 160, font(40, "Medium"), paint(SOFT))
    c.restore(); c.restore()


def counter_card(c, t, t0):
    u = ease_out((t - t0) / 0.35) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, 40 * (1 - u))
    card(c, 240, 980, 600, 470, r=50)
    f = font(260, "Black"); s = "3×"; c.drawString(s, 540 - f.measureText(s) / 2, 1290, f, paint(RED, alpha=u))
    f2 = font(46, "SemiBold"); s2 = "Wasser holen · heute"
    c.drawString(s2, 540 - f2.measureText(s2) / 2, 1380, f2, paint(SOFT, alpha=u))
    c.restore()


def timer_bar(c, u, y=1520):
    c.drawRoundRect(skia.Rect.MakeXYWH(240, y, 600, 26), 13, 13, paint(0xFFE5E5EA))
    c.drawRoundRect(skia.Rect.MakeXYWH(240, y, max(26, 600 * (1 - u)), 26), 13, 13, paint(RED if u > 0.6 else INK))


def notes_app(c, t, t0, y=900):
    card(c, 90, y, 900, 640, r=44)
    c.drawString("Notizen", 140, y + 95, font(60, "Bold"), paint(INK))
    items = ["Mail an Chef", "Zahnarzt anrufen", "Wasser holen"]
    for k, it in enumerate(items):
        tk = t0 + k * 0.45
        u = ease_out((t - tk) / 0.3) if t >= tk else 0
        if u <= 0:
            continue
        yy = y + 220 + k * 130
        c.drawCircle(160, yy - 16, 28, paint(GREEN if k == 2 and t > tk + 0.6 else LINE, stroke=0 if (k == 2 and t > tk + 0.6) else 5, alpha=u))
        c.drawString(it, 220, yy, font(52, "Medium"), paint(INK, alpha=u))


# ------------------------------------------------------------------ scenes
def scene(c, k, t):
    background(c)
    sc = LINES[k][0]
    a, b = LINE_T[k]
    ts = word_times(k)
    z = 1 + 0.025 * clamp((t - a) / 4)
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    if sc == "hook":
        headline(c, k, t, top=360, size=90)
        room_card(c, t, ts[4] - 0.1, 1000, "Küche", "Grund: ???", RED)
        if t > ts[-1]:
            u = ease_out((t - ts[-1]) / 0.3); f = font(300, "Black")
            c.drawString("?", W / 2 - f.measureText("?") / 2 + math.sin(t * 6) * 8, 1560, f, paint(RED, alpha=u))
    elif sc == "back":
        headline(c, k, t, top=360, size=86)
        room_card(c, t, ts[4] - 0.1, 950, "Wohnzimmer", "Grund: …", INK)
        if t > ts[6]:
            notif(c, t, ts[6], 1260, "KOPF · jetzt", "Ach ja!", "Wasser holen", GREEN, "!")
    elif sc == "wasser":
        headline(c, k, t, top=380, size=92)
        counter_card(c, t, ts[6] - 0.1)
    elif sc == "nein":
        headline(c, k, t, top=520, size=90)
        strike_word(c, "VERGESSLICH", 1150, t, ts[-1] + 0.15, size=130)
    elif sc == "zettel":
        headline(c, k, t, top=340, size=84)
        u = ease_out((t - ts[8]) / 0.4) if t > ts[8] else 0
        note(c, W / 2, 1230 + 60 * (1 - u), 560, "Wasser\nholen", rot=-3, alpha=u)
    elif sc == "haelt":
        headline(c, k, t, top=420, size=92)
        note(c, W / 2, 1150, 560, "Wasser\nholen", rot=-3)
        timer_bar(c, 0.25 * clamp((t - a) / max(0.5, b - a)))
    elif sc == "klein":
        headline(c, k, t, top=330, size=86)
        s = 1 - 0.38 * ease_io(clamp((t - ts[6]) / 0.6))
        slide = ease_io(clamp((t - ts[-2]) / 0.7))
        note(c, W / 2 + 120 * slide, 1230 + 200 * slide, 560, "Wasser\nholen", rot=-3 + 14 * slide, scale=s, alpha=1 - 0.4 * slide)
    elif sc == "reize":
        headline(c, k, t, top=330, size=86)
        notif(c, t, ts[1] - 0.05, 760, "GERÄUSCH", "Ping!", "Irgendwo klingelt was", 0xFFFF9F0A, "!")
        notif(c, t, ts[3] - 0.05, 960, "WHATSAPP · jetzt", "Lisa", "Hast du kurz Zeit?", GREEN, "✉")
        notif(c, t, ts[6] - 0.05, 1160, "KOPF", "Neuer Gedanke", "Was gibt's heute zu essen?", BLUE, "?")
        fly = ease_io(clamp((t - ts[-3]) / 0.6))
        note(c, W / 2 + 900 * fly, 1560 - 300 * fly, 360, "Wasser\nholen", rot=-3 + 40 * fly, alpha=1 - fly, size=44)
    elif sc == "dopa":
        headline(c, k, t, top=300, size=80)
        lv = 0.6 - 0.48 * ease_io(clamp((t - ts[5]) / 0.8))
        battery(c, W / 2 - 15, 1080, 480, lv, label="DOPAMIN")
        note(c, W / 2, 1500, 300, "Wasser\nholen", rot=-4 + 3 * math.sin(t * 5), size=40)
    elif sc == "egal":
        headline(c, k, t, top=320, size=80)
        strike_word(c, "EGAL", 1050, t, ts[6] + 0.1, size=170)
        fly = ease_io(clamp((t - ts[-1]) / 0.8))
        note(c, W / 2 + 900 * fly, 1420 - 250 * fly, 360, "Wasser\nholen", rot=-3 + 40 * fly, alpha=1 - fly, size=44)
    elif sc == "end":
        headline(c, k, t, top=340, size=90)
        notes_app(c, t, a + 0.3)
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
