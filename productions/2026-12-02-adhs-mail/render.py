#!/usr/bin/env python3
"""ADHS test video: "3 fucking Stunden für eine Mail" - clean UI kinetic typography style (German, 9:16).

Words appear exactly with the voice (blur-in + rise), black box on the key word, iOS-like mockups, whip transitions
with real sub-frame motion blur. Style: studio/styles/clean-kinetic.md

    .venv/bin/python productions/2026-12-02-adhs-mail/render.py [--preview 0 3 ...]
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
# (scene, display text with markup, spoken text or None). Markup: *bold*  [box]  ~strike~  !red!
LINES = [
    ("hook", "Ich habe heute 3 *fucking* Stunden für eine einzige [Mail] gebraucht.",
     "Ich habe heute drei fucking Stunden für eine einzige Mail gebraucht."),
    ("stats", "*3* Sätze. *3* Stunden.", "Drei Sätze. Drei Stunden."),
    ("faul", "Und nein, ich bin nicht *faul.*", None),
    ("adhs", "Ich habe [ADHS.]", None),
    ("start", "Ich weiß genau, was zu tun ist. Ich kriege nur den *Startknopf* nicht gedrückt.", None),
    ("reward", "Forscher vermuten: Langweilige Aufgaben geben einem ADHS-Gehirn kaum *Belohnung.*", None),
    ("todo", "Also räume ich auf. Scrolle. Mache alles. Außer die *Mail.*", None),
    ("night", "Und um *23:58?* Plötzlich geht's in *5* Minuten.",
     "Und um dreiundzwanzig Uhr achtundfünfzig? Plötzlich geht's in fünf Minuten."),
    ("druck", "Viele mit ADHS kennen das: Erst der *Druck* macht den Kopf wach.", None),
    ("fehler", "Das ist kein *Charakterfehler.*", None),
    ("end", "Das ist [ADHS.] Und rund jeder *40.* Erwachsene hat es.",
     "Das ist ADHS. Und rund jeder vierzigste Erwachsene hat es."),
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
def mail_card(c, t, y, body="", t_type=None, cps=10, clock=None, sent_at=None):
    r = card(c, 70, y, 940, 560, r=40)
    c.drawString("Neue E-Mail", 120, y + 80, font(40, "Bold"), paint(INK))
    if clock:
        f = font(40, "SemiBold"); c.drawString(clock, 960 - f.measureText(clock), y + 80, f, paint(RED))
    for k, (lab, val) in enumerate((("An:", "chef@firma.de"), ("Betreff:", "Kurze Rückfrage"))):
        yy = y + 160 + k * 80
        c.drawLine(120, yy + 26, 960, yy + 26, paint(LINE, stroke=2))
        c.drawString(lab, 120, yy, font(34, "Medium"), paint(SOFT))
        c.drawString(val, 290, yy, font(34, "Regular"), paint(INK))
    if t_type is None:
        if int(t * 2) % 2 == 0:
            c.drawRect(skia.Rect.MakeXYWH(120, y + 330, 6, 46), paint(INK))
    else:
        cursor_text(c, 120, y + 370, body, t, t_type, cps=cps, size=36)
    if sent_at and t > sent_at:
        u = ease_out((t - sent_at) / 0.3)
        rr = skia.Rect.MakeXYWH(300, y + 470, 480, 70)
        c.drawRoundRect(rr, 35, 35, paint(GREEN, alpha=u))
        f = font(34, "Bold"); s = "Gesendet  ✓"
        c.drawString(s, 540 - f.measureText(s) / 2, y + 517, f, paint(0xFFFFFFFF, alpha=u))


def stat_card(c, x, y, num, label, t, t0):
    u = ease_out((t - t0) / 0.35) if t >= t0 else 0
    if u <= 0:
        return
    c.save(); c.translate(0, 40 * (1 - u))
    card(c, x, y, 400, 380, r=44)
    f = font(220, "Bold"); c.drawString(num, x + 200 - f.measureText(num) / 2, y + 250, f, paint(INK, alpha=u))
    f2 = font(40, "SemiBold"); c.drawString(label, x + 200 - f2.measureText(label) / 2, y + 330, f2, paint(SOFT, alpha=u))
    c.restore()


def strike_word(c, word, y, t, t0, size=170):
    f = font(size, "Bold"); w = f.measureText(word); x = W / 2 - w / 2
    c.drawString(word, x, y, f, paint(0xFFBDBDC2))
    u = ease_out((t - t0) / 0.3) if t >= t0 else 0
    if u:
        c.drawLine(x - 20, y - size * 0.32, x - 20 + (w + 40) * u, y - size * 0.32, paint(RED, stroke=size * 0.12))


def big_box(c, word, y, t, t0, size=210):
    u = ease_out((t - t0) / 0.3) if t >= t0 else 0
    if u <= 0:
        return
    k = 0.85 + 0.15 * u
    c.save(); c.translate(W / 2, y); c.scale(k, k)
    f = font(size, "Bold"); w = f.measureText(word); pad = size * 0.22
    c.drawRect(skia.Rect.MakeXYWH(-w / 2 - pad, -size * 0.85, w + 2 * pad, size * 1.15), paint(INK, alpha=u))
    c.drawString(word, -w / 2, 0, f, paint(0xFFFFFFFF, alpha=u))
    c.restore()


def start_button(c, t, t_tap, y=1180):
    shake = 0.0
    for k in range(3):
        tk = t_tap + k * 0.7
        if 0 <= t - tk < 0.4:
            shake = math.sin((t - tk) * 60) * 26 * (1 - (t - tk) / 0.4)
    rect = skia.Rect.MakeXYWH(240 + shake, y, 600, 190)
    soft_shadow(c, rect, 95, 0.22, 26, 40)
    c.drawRoundRect(rect, 95, 95, paint(INK))
    f = font(84, "Bold"); c.drawString("START", 540 + shake - f.measureText("START") / 2, y + 125, f, paint(0xFFFFFFFF))
    for k in range(3):                                   # tap ripple
        tk = t_tap + k * 0.7
        if 0 <= t - tk < 0.5:
            u = (t - tk) / 0.5
            c.drawCircle(700, y + 120, 40 + 90 * u, paint(RED, stroke=8, alpha=1 - u))
            c.drawCircle(700, y + 120, 34, paint(RED, alpha=0.6 * (1 - u)))


def bars(c, t, t0, y=1000):
    card(c, 70, y, 940, 520, r=40)
    c.drawString("BELOHNUNG IM KOPF", 120, y + 80, font(34, "Bold"), paint(SOFT))
    for k, (lab, val, col) in enumerate((("Mail schreiben", 0.07, RED), ("Scrollen", 0.93, GREEN))):
        yy = y + 170 + k * 170
        c.drawString(lab, 120, yy, font(44, "SemiBold"), paint(INK))
        c.drawRoundRect(skia.Rect.MakeXYWH(120, yy + 30, 840, 44), 22, 22, paint(0xFFE5E5EA))
        u = ease_out((t - t0 - k * 0.3) / 0.8) if t > t0 + k * 0.3 else 0
        c.drawRoundRect(skia.Rect.MakeXYWH(120, yy + 30, max(44, 840 * val * u), 44), 22, 22, paint(col))


def todo(c, t, times, y=950):
    items = ["Zimmer aufräumen", "TikTok scrollen", "Wäsche machen", "Mail schreiben"]
    card(c, 70, y, 940, 600, r=40)
    c.drawString("Heute", 120, y + 85, font(46, "Bold"), paint(INK))
    for k, it in enumerate(items):
        yy = y + 190 + k * 110
        done = k < 3 and t > times[k]
        last = k == 3
        c.drawCircle(150, yy - 14, 30, paint(GREEN if done else (RED if last and t > times[3] else LINE), stroke=0 if done else 5))
        if done:
            ck = skia.Path(); ck.moveTo(135, yy - 14); ck.lineTo(147, yy - 2); ck.lineTo(168, yy - 28)
            c.drawPath(ck, paint(0xFFFFFFFF, stroke=7))
        col = SOFT if done else (RED if last and t > times[3] else INK)
        c.drawString(it, 210, yy, font(44, "Medium"), paint(col))
        if done:
            w = font(44, "Medium").measureText(it)
            c.drawLine(210, yy - 15, 210 + w, yy - 15, paint(SOFT, stroke=4))


def focus_meter(c, t, t0, t1, y=1050):
    card(c, 70, y, 940, 330, r=40)
    c.drawString("FOKUS", 120, y + 80, font(34, "Bold"), paint(SOFT))
    u = ease_io(clamp((t - t0) / (t1 - t0)))
    v = 0.08 + 0.92 * u
    c.drawRoundRect(skia.Rect.MakeXYWH(120, y + 140, 840, 70), 35, 35, paint(0xFFE5E5EA))
    c.drawRoundRect(skia.Rect.MakeXYWH(120, y + 140, 840 * v, 70), 35, 35, paint(RED if v > 0.6 else 0xFFFF9F0A))
    pct = f"{int(v * 100)} %"; f = font(56, "Bold")
    c.drawString(pct, 960 - f.measureText(pct), y + 290, f, paint(INK))
    c.drawString("Deadline: 00:00", 120, y + 290, font(36, "Medium"), paint(SOFT))


def people(c, t, t0, y=1150):
    for k in range(40):
        r, col = divmod(k, 10)
        x, yy = 135 + col * 90, y + r * 120
        on = k == 27 and t > t0 + 0.6
        u = ease_out((t - t0 - k * 0.012) / 0.25) if t > t0 + k * 0.012 else 0
        if u <= 0:
            continue
        cc = RED if on else 0xFFC7C7CC
        c.drawCircle(x, yy, 20 * u, paint(cc)); c.drawRoundRect(skia.Rect.MakeXYWH(x - 24 * u, yy + 26, 48 * u, 50 * u), 20, 20, paint(cc))


# ------------------------------------------------------------------ scenes
def scene(c, k, t):
    background(c)
    sc = LINES[k][0]
    a, b = LINE_T[k]
    z = 1 + 0.025 * clamp((t - a) / 4)                     # slow push-in
    c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    if sc == "hook":
        hh = 9 + int(3 * clamp(t / max(0.5, b)))
        mm = int((3 * clamp(t / max(0.5, b)) * 60) % 60) if hh < 12 else 4
        headline(c, k, t, top=360)
        mail_card(c, t, 930, clock=f"{min(hh, 12):02d}:{mm:02d}")
    elif sc == "stats":
        headline(c, k, t, top=440, size=100)
        ts = word_times(k)
        stat_card(c, 90, 900, "3", "SÄTZE", t, ts[0])
        stat_card(c, 590, 900, "3", "STUNDEN", t, ts[2])
    elif sc == "faul":
        headline(c, k, t, top=520)
        strike_word(c, "FAUL", 1180, t, word_times(k)[-1] + 0.1)
    elif sc == "adhs":
        headline(c, k, t, top=560, size=100)
        big_box(c, "ADHS", 1260, t, word_times(k)[-1], size=230)
    elif sc == "start":
        headline(c, k, t, top=330, size=80)
        ts = word_times(k)
        start_button(c, t, ts[9] if len(ts) > 9 else a + 1.5)
    elif sc == "reward":
        headline(c, k, t, top=330, size=78)
        bars(c, t, word_times(k)[5] if len(word_times(k)) > 5 else a + 1.0)
    elif sc == "todo":
        headline(c, k, t, top=360, size=84)
        ts = word_times(k)
        todo(c, t, [ts[0] + 0.2, ts[4], ts[6], ts[-1]])
    elif sc == "night":
        headline(c, k, t, top=340, size=90)
        body = "Hallo Herr Weber, anbei die Zahlen. LG"
        ts = word_times(k)
        mail_card(c, t, 900, body=body, t_type=ts[3], cps=24, clock="23:58" if t < ts[-1] else "00:03", sent_at=b - 0.2)
    elif sc == "druck":
        headline(c, k, t, top=360, size=82)
        focus_meter(c, t, a + 0.5, b)
    elif sc == "fehler":
        headline(c, k, t, top=560, size=92)
        strike_word(c, "FAUL · DUMM · LAUT", 1180, t, word_times(k)[-1], size=86)
    elif sc == "end":
        headline(c, k, t, top=360, size=92)
        ts = word_times(k)
        people(c, t, ts[4] if len(ts) > 4 else a + 1.0, y=900)
        if t > ts[6] if len(ts) > 6 else False:
            u = ease_out((t - ts[6]) / 0.3)
            f = font(52, "Bold"); s = "≈ 2,5 % der Erwachsenen"
            c.drawString(s, W / 2 - f.measureText(s) / 2, 1520, f, paint(RED, alpha=u))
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
