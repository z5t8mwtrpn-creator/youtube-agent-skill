#!/usr/bin/env python3
"""ADHS #3 "Dopamin ist nicht dein Glückshormon" - clean kinetic, smooth cross-fades.

    .venv/bin/python productions/2026-12-02-adhs-dopamin/render.py [--preview 0 3 ...]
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
    ("hook", "Alle sagen, *Dopamin* ist das [Glückshormon.]", None),
    ("falsch", "Bro, das stimmt so *nicht.*", None),
    ("knopf", "Dopamin ist eher dein *Los-geht's-Knopf.*", None),
    ("lohnt", "Es sagt deinem Kopf: Das hier *lohnt* sich. [Mach.]", None),
    ("hunger", "Wenn du Hunger hast und Essen riechst? *Dopamin.*", None),
    ("handy", "Neue Nachricht aufm Handy? *Dopamin.*", None),
    ("antrieb", "Es ist der *Antrieb,* nicht das Glück danach.", None),
    ("kommts", "Und jetzt *kommt's.*", None),
    ("adhs", "Forscher vermuten, dass dieses System bei [ADHS] anders arbeitet.", None),
    ("spannend", "Bei spannenden Sachen springt der Knopf *sofort* an. Bei langweiligen *kaum.*", None),
    ("haie", "Deswegen kann ich *5 Stunden* ein Video über Haie schauen.", "Deswegen kann ich fünf Stunden ein Video über Haie schauen."),
    ("spuel", "Aber nicht *5 Minuten* die *Spülmaschine* ausräumen.", "Aber nicht fünf Minuten die Spülmaschine ausräumen."),
    ("wille", "Das ist kein Wille, der fehlt. Das ist ein Knopf, der nicht richtig *drückt.*", None),
    ("tricks", "Und genau deshalb helfen Tricks wie kleine *Belohnungen,* Musik oder ein *Timer.*", None),
    ("end", "Sie drücken den Knopf von [außen.]", None),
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



def go_button(c, cx, cy, r, t, t_press=None, label="LOS", weak=False, col=RED):
    """big round button; pressed = sinks + ring pulse. weak=True: barely moves, no pulse."""
    press = 0.0
    if t_press is not None and t >= t_press:
        d = t - t_press
        press = (math.sin(min(d, 0.3) / 0.3 * math.pi)) * (0.25 if weak else 1.0)
    c.drawCircle(cx, cy + 22, r, paint(0xFF8E1C17 if col == RED else 0xFF1F7A35))   # base
    c.drawCircle(cx, cy + 22 * press, r, paint(col))
    f = font(int(r * 0.42), "Black"); c.drawString(label, cx - f.measureText(label) / 2, cy + 22 * press + r * 0.15, f, paint(WHITE))
    if t_press is not None and not weak and 0 <= t - t_press < 0.7:
        u = (t - t_press) / 0.7
        c.drawCircle(cx, cy, r * (1 + 0.6 * u), paint(col, stroke=10, alpha=1 - u))


def notif(c, t, t0, y, app, title, body, accent, icon):
    u = ease_out((t - t0) / 0.35) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, -40 * (1 - u)); c.saveLayerAlpha(None, int(255 * u))
    notification(c, 70, y, 940, app, title, body, accent, icon)
    c.restore(); c.restore()


def big_time(c, s, label, y, col=INK):
    f = font(250, "Black"); c.drawString(s, W / 2 - f.measureText(s) / 2, y, f, paint(col))
    f2 = font(50, "Bold"); c.drawString(label, W / 2 - f2.measureText(label) / 2, y + 90, f2, paint(SOFT))


def head_small(c, cy=1300):
    sc = 0.5; hp = head_path(sc, 540 - 580 * sc, cy - 540 * sc); c.drawPath(hp, paint(INK))
    c.save(); c.clipPath(hp, doAntiAlias=True)
    c.drawPath(smooth_path(scribble_pts(540 - 20, cy - 65, 130, seed=7)), paint(WHITE, stroke=10)); c.restore()


# ------------------------------------------------------------------ scenes
def scene(c, k, t):
    sc = LINES[k][0]
    a, b = LINE_T[k]
    ts = word_times(k)
    background(c)
    z = 1 + 0.025 * clamp((t - a) / 4)
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    if sc == "hook":
        headline(c, k, t, top=520, size=96)
        chip(c, t, ts[-1] + 0.1, W / 2, 1050, "Glückshormon?", GREEN)
    elif sc == "falsch":
        headline(c, k, t, top=560, size=104)
        strike_word(c, "GLÜCKSHORMON", 1100, t, ts[-1] + 0.05, size=112)
    elif sc == "knopf":
        headline(c, k, t, top=420, size=96)
        go_button(c, W / 2, 1150, 230, t, ts[-1] + 0.25)
    elif sc == "lohnt":
        headline(c, k, t, top=360, size=92)
        go_button(c, W / 2, 1000, 170, t, ts[-1], col=GREEN)
        lv = 0.1 + 0.9 * ease_io(clamp((t - ts[-1]) / 0.7))
        battery(c, W / 2 - 15, 1420, 400, lv, label="DOPAMIN")
    elif sc in ("hunger", "handy"):
        headline(c, k, t, top=380, size=92)
        if sc == "hunger":
            notif(c, t, ts[3], 860, "KÜCHE · gerade", "Pizza im Ofen", "Riecht schon richtig gut", 0xFFFF9F0A, "!")
        else:
            notif(c, t, ts[0], 860, "WHATSAPP · jetzt", "Neue Nachricht", "Bist du noch wach?", GREEN, "✉")
        lv = 0.2 + 0.75 * ease_io(clamp((t - ts[-1]) / 0.6))
        battery(c, W / 2 - 15, 1360, 420, lv, label="DOPAMIN")
    elif sc == "antrieb":
        headline(c, k, t, top=420, size=96)
        chip(c, t, ts[3], W / 2, 900, "Antrieb  ✓", GREEN)
        chip(c, t, ts[-2], W / 2, 1080, "Glück danach", LINE)
    elif sc == "kommts":
        headline(c, k, t, top=860, size=130)
    elif sc == "adhs":
        headline(c, k, t, top=360, size=90)
        head_small(c, 1330)
    elif sc == "spannend":
        headline(c, k, t, top=320, size=84)
        go_button(c, 300, 1150, 150, t, ts[5], label="FUN", col=GREEN)
        go_button(c, 780, 1150, 150, t, ts[-1], label="MUSS", weak=True)
        f = font(40, "Bold")
        for x, s, col in ((300, "SPANNEND", GREEN), (780, "LANGWEILIG", RED)):
            c.drawString(s, x - f.measureText(s) / 2, 1410, f, paint(col))
    elif sc == "haie":
        headline(c, k, t, top=380, size=92)
        big_time(c, "5:00 h", "Hai-Doku", 1150)
        battery(c, W / 2 - 15, 1480, 340, 1.0, show_pct=False)
    elif sc == "spuel":
        headline(c, k, t, top=380, size=92)
        big_time(c, "0:05", "Spülmaschine ausräumen", 1150, col=RED)
        battery(c, W / 2 - 15, 1480, 340, 0.05, show_pct=False)
    elif sc == "wille":
        headline(c, k, t, top=330, size=86)
        go_button(c, W / 2, 1220, 210, t, ts[-1], label="MUSS", weak=True)
    elif sc == "tricks":
        headline(c, k, t, top=320, size=84)
        for j, (lab, wi, col) in enumerate((("Belohnung", 6, GREEN), ("Musik", 7, BLUE), ("Timer", 10, RED))):
            chip(c, t, ts[min(wi, len(ts) - 1)] - 0.05, W / 2, 920 + j * 170, lab, col)
    elif sc == "end":
        headline(c, k, t, top=420, size=100)
        tp = ts[-1] + 0.15
        go_button(c, W / 2, 1150, 200, t, tp, col=GREEN if t > tp else RED)
        for ang in (200, 270, 340):
            u = ease_out(clamp((t - a) / 0.6))
            rx, ry = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            d0 = 420 - 120 * ease_io(clamp((t - tp + 0.4) / 0.4))
            x1, y1 = W / 2 + rx * d0, 1150 + ry * d0; x2, y2 = W / 2 + rx * (d0 - 110), 1150 + ry * (d0 - 110)
            c.drawLine(x1, y1, x2, y2, paint(INK, stroke=14, alpha=u))
            hx, hy = x2, y2; px, py = -ry, rx
            p = skia.Path(); p.moveTo(hx + rx * 10 + px * 26, hy + ry * 10 + py * 26); p.lineTo(hx - rx * 30, hy - ry * 30)
            p.lineTo(hx + rx * 10 - px * 26, hy + ry * 10 - py * 26)
            c.drawPath(p, paint(INK, stroke=14, alpha=u))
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

