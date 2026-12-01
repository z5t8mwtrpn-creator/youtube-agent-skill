#!/usr/bin/env python3
"""'Was wäre, wenn morgen das Internet weg ist?' - Teil 1. Flat stick-figure What-If Short (German).

Built WITHOUT a voice first (no credits): lines are timed at reading pace and written to
audio/voice.words.json in the same format words.py produces, so a real voice-over later only
replaces that file and every scene re-times itself.

    .venv/bin/python productions/2026-12-03-internet-weg/render.py [--preview 0 3 ...]
"""
import json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np  # noqa: E402
import skia  # noqa: E402
from flat import *  # noqa: E402,F401,F403

FPS = 30
LINES = [  # (scene, text) - 2-6 words, one thought per line
    ("hook", "Was wäre, wenn morgen das Internet weg ist?"),
    ("hook", "Für immer."),
    ("wake", "Tag 1. 7 Uhr."),
    ("wake", "Dein Wecker klingelt. Kein WLAN."),
    ("wake", "Kein Netz. Keine Nachrichten."),
    ("wake", "Du denkst: kurze Störung."),
    ("fact", "2024 gab's das schon mal. Im Kleinen."),
    ("fact", "Ein fehlerhaftes Update."),
    ("fact", "8,5 Millionen Computer stürzen ab."),
    ("fact", "Über 5.000 Flüge fallen aus."),
    ("fact", "Gibt's wirklich."),
    ("shop", "Tag 1. Mittag."),
    ("shop", "Beim Bäcker: Karte geht nicht."),
    ("shop", "Der Geldautomat: außer Betrieb."),
    ("shop", "Du hast 4,20 € in der Tasche."),
    ("market", "Tag 3."),
    ("market", "Die Regale werden leer."),
    ("market", "Bestellt wird online."),
    ("market", "Kein Netz. Keine Lieferung."),
    ("city", "Tag 7."),
    ("city", "Die Stadt ist still."),
    ("city", "Keiner weiß, was los ist."),
    ("sms", "Tag 9. 3 Uhr nachts."),
    ("sms", "Dein Handy vibriert."),
    ("sms", "Eine SMS. Absender: unbekannt."),
    ("sms", "Da steht nur ein Wort:"),
]
PUNCH = {"FÜR IMMER", "GIBT'S WIRKLICH"}
KEY = {"internet", "immer", "wlan", "netz", "8,5", "millionen", "5.000", "karte", "außer", "betrieb", "4,20",
       "leer", "lieferung", "still", "sms", "unbekannt", "wort", "tag", "1.", "3.", "7.", "9.", "online"}

# ---- timing: reading pace (later replaced by real word timestamps) ----
WORDS_FILE = os.path.join(HERE, "audio", "voice.words.json")
if os.environ.get("USE_VOICE") and os.path.exists(WORDS_FILE):
    WORDS = json.load(open(WORDS_FILE))["words"]
else:
    WORDS, t = [], 0.0
    for _, line in LINES:
        for w in line.split():
            d = 0.30 + 0.035 * len(w)
            WORDS.append({"w": w, "start": round(t, 3), "end": round(t + d, 3)})
            t += d
        t += 0.55
    os.makedirs(os.path.dirname(WORDS_FILE), exist_ok=True)
    json.dump({"words": WORDS, "placeholder": True}, open(WORDS_FILE, "w"), ensure_ascii=False, indent=1)

# line start/end from words
LINE_T, k = [], 0
for _, line in LINES:
    n = len(line.split())
    LINE_T.append((WORDS[k]["start"], WORDS[k + n - 1]["end"]))
    k += n
END = LINE_T[-1][1]
PART2_AT = END + 0.5
DUR = PART2_AT + 1.8


def L(i):
    return LINE_T[i][0]


SCENE_START = {}
for i, (sc, _) in enumerate(LINES):
    SCENE_START.setdefault(sc, L(i) - (0.1 if i else L(i)))
ORDER = list(dict.fromkeys(sc for sc, _ in LINES))


def scene_at(t):
    cur = ORDER[0]
    for sc in ORDER:
        if SCENE_START[sc] <= t:
            cur = sc
    return cur, t - SCENE_START[cur]


_T = [0.0]


def hero(c, x, y, s=1.0, **kw):
    """main character; breathes (small bob) so he is never frozen."""
    bob = 6 * s * math.sin(_T[0] * 4.0)
    stick(c, x, y - bob, s, body=WHITE, hoodie=WHITE, shorts=BLACK, beanie=ORANGE, **kw)


def day_counter(c, t, label, t0):
    counter(c, "", label, t0, t, x=W - 50, y=220)


def phone(c, x, y, s=1.0, screen=0xFF1C2F66, rot=0.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    shadow(c, 0, 250, 260, 40, 0.3)
    c.drawRoundRect(skia.Rect.MakeXYWH(-120, -230, 240, 460), 40, 40, paint(0xFF111827))
    c.drawRoundRect(skia.Rect.MakeXYWH(-104, -200, 208, 400), 26, 26, paint(screen))
    c.drawRoundRect(skia.Rect.MakeXYWH(-30, -218, 60, 10), 5, 5, paint(0xFF374151))
    c.restore()


def wifi(c, x, y, s=1.0, bars=3, color=WHITE, crossed=0.0):
    for k in range(3):
        r = (40 + k * 45) * s
        col = color if k < bars else GREY
        c.drawArc(skia.Rect.MakeXYWH(x - r, y - r, 2 * r, 2 * r), 225, 90, False, paint(col, stroke=20 * s))
    c.drawCircle(x, y - 6 * s, 14 * s, paint(color if bars else GREY))
    if crossed:
        e = ease_out(crossed)
        c.drawLine(x - 130 * s, y - 170 * s, lerp(x - 130 * s, x + 130 * s, e), lerp(y - 170 * s, y + 60 * s, e),
                   paint(RED, stroke=26 * s))


def notification(c, x, y, title, body, t0, t, w=960):
    if t < t0:
        return
    k = back((t - t0) / 0.35)
    c.save(); c.translate(x, lerp(y - 120, y, clamp(k)));
    card(c, 0, 0, w, 180, WHITE, r=40)
    c.drawRoundRect(skia.Rect.MakeXYWH(-w / 2 + 30, -55, 110, 110), 26, 26, paint(TEAL))
    text(c, "SMS", -w / 2 + 85, 0, 36, WHITE)
    text(c, title, -w / 2 + 170, -30, 50, NIGHT, align="left")
    text(c, body, -w / 2 + 170, 36, 40, GREY, "Bold", align="left")
    c.restore()


def stamp(c, s, x, y, t0, t, color=RED, size=110, rot=-8):
    if t < t0:
        return
    k = 1 + 1.2 * (1 - ease_out((t - t0) / 0.25))
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(k, k)
    f = skia.Font(typeface(), size); w = f.measureText(s)
    c.drawRoundRect(skia.Rect.MakeXYWH(-w / 2 - 30, -size * 0.75, w + 60, size * 1.5), 20, 20,
                    paint(color, stroke=12, alpha=clamp((t - t0) / 0.1)))
    text(c, s, 0, 0, size, color, alpha=clamp((t - t0) / 0.1))
    c.restore()


def xmark(c, x, y, t0, t, size=90, color=RED):
    if t < t0:
        return
    k = 1 + 1.0 * (1 - ease_out((t - t0) / 0.22))
    r = size * k
    c.drawLine(x - r, y - r, x + r, y + r, paint(color, stroke=size * 0.32))
    c.drawLine(x + r, y - r, x - r, y + r, paint(color, stroke=size * 0.32))


def city(c, t, lights=1.0):
    rng = np.random.default_rng(11)
    x = -20
    while x < W:
        w = rng.integers(120, 210); h = rng.integers(380, 820)
        c.drawRect(skia.Rect.MakeXYWH(x, 1750 - h, w - 12, h), paint(0xFF16244D))
        for wy in range(1750 - h + 40, 1720, 70):
            for wx in range(x + 22, x + w - 40, 46):
                on = rng.random() < 0.45 * lights
                c.drawRect(skia.Rect.MakeXYWH(wx, wy, 22, 30), paint(YELLOW if on else 0xFF22366B, alpha=0.9))
        x += w
    c.drawRect(skia.Rect.MakeXYWH(0, 1750, W, 170), paint(0xFF0B1530))


def draw(t):
    surf = new_surface(); c = surf.getCanvas()
    _T[0] = t
    sc, lt = scene_at(t)
    z = 1 + 0.006 * lt + 0.012 * math.sin(t * 0.9)  # never stops: push-in + slow sway
    c.save(); c.translate(W / 2 + 10 * math.sin(t * 0.7), H / 2 + 8 * math.cos(t * 0.6)); c.scale(z, z)
    c.translate(-W / 2, -H / 2)

    if sc == "hook":
        sky(c); stars(c, t, alpha=0.6)
        k = 1 + 0.03 * math.sin(t * 3)
        cut = L(1)
        phone(c, 540, 560, 1.05 * k, screen=(0xFF1C2F66 if t < cut else 0xFF05070F), rot=-4 + 2 * math.sin(t * 2))
        if t < cut:
            bars = 3 - int(clamp(t / max(0.1, cut - 0.3)) * 3)
            wifi(c, 540, 620, 1.0, bars=bars)
        else:
            wifi(c, 540, 620, 1.0, bars=0, crossed=(t - cut) / 0.3)
        hero(c, 540, 1560, 1.25, pose=dict(la=150, ra=150, lf=-30, rf=-30), mouth="o")
        if t > cut:  # impact shake + burst on "Für immer."
            burst(c, 540, 560, t, cut, 16, RED, 260, 520)

    elif sc == "wake":
        sky(c, 0xFF14234A, 0xFF1C2F66)
        c.drawRoundRect(skia.Rect.MakeXYWH(-40, 1640, 760, 140), 30, 30, paint(0xFF2B427F))   # bed
        c.drawRoundRect(skia.Rect.MakeXYWH(-40, 1560, 220, 130), 40, 40, paint(WHITE))        # pillow
        up = ease_out((t - L(3)) / 0.5) if t > L(3) else 0
        hero(c, lerp(380, 520, up), lerp(1590, 1560, up), 1.0, rot=lerp(-90, 0, up), mouth="line" if up < 1 else "o",
             pose=dict(la=30 + 120 * up, ra=40, lf=-40 * up))
        # alarm clock
        ring = math.sin(t * 40) * 6 if L(2) < t < L(4) else 0
        c.save(); c.translate(860 + ring, 1520)
        c.drawCircle(0, 0, 95, paint(RED)); c.drawCircle(0, 0, 78, paint(WHITE))
        text(c, "07:00", 0, 0, 44, NIGHT)
        c.restore()
        day_counter(c, t, "TAG 1", SCENE_START["wake"])
        notification(c, 540, 470, "Kein Netz", "WLAN nicht verfügbar", L(3) + 0.6, t)
        notification(c, 540, 690, "WhatsApp", "Verbindung wird hergestellt …", L(4), t)
        if t > L(5):
            with pop(c, L(5), t, 780, 1310):
                c.drawCircle(780, 1310, 90, paint(WHITE)); c.drawCircle(700, 1395, 20, paint(WHITE))
                text(c, "?", 780, 1310, 120, NIGHT)

    elif sc == "fact":
        sky(c, 0xFF0A1430, NIGHT)
        with pop(c, SCENE_START["fact"], t, 540, 300):
            text(c, "2024", 540, 300, 170, YELLOW, stroke=14)
        # screens turning blue (crash) on the 8.5 million line
        crash = clamp((t - L(8)) / 1.2)
        for r in range(3):
            for col in range(5):
                x, y = 140 + col * 200, 1300 + r * 150
                n = r * 5 + col
                crashed = crash * 15 > n
                c.drawRoundRect(skia.Rect.MakeXYWH(x - 80, y - 55, 160, 100), 12, 12, paint(0xFF2A3B6E))
                c.drawRect(skia.Rect.MakeXYWH(x - 70, y - 45, 140, 80), paint(0xFF1E5FD6 if crashed else 0xFF0E1B3D))
                if crashed:
                    text(c, ":(", x, y - 8, 40, WHITE)
        if t > L(8):
            n = int(8_500_000 * ease_out((t - L(8)) / 1.2))
            text(c, f"{n:,}".replace(",", "."), 540, 520, 120, WHITE, stroke=12)
            text(c, "COMPUTER", 540, 625, 50, GREY, "Bold")
        if t > L(9):
            for k in range(3):
                x = 220 + k * 320
                with pop(c, L(9) + k * 0.12, t, x, 820):
                    jet(c, x, 820, 0.28, windows=False)
                    c.drawLine(x - 90, 760, x + 90, 880, paint(RED, stroke=16))
                    c.drawLine(x + 90, 760, x - 90, 880, paint(RED, stroke=16))
        if t > L(7):
            with pop(c, L(7), t, 540, 760):
                if t < L(8):
                    card(c, 540, 760, 520, 120, ORANGE, r=40)
                    text(c, "UPDATE", 540, 760, 64, WHITE)

    elif sc == "shop":
        sky(c, 0xFF14234A, 0xFF1C2F66)
        c.drawRect(skia.Rect.MakeXYWH(60, 380, 960, 140), paint(ORANGE))
        text(c, "BÄCKEREI", 540, 450, 80, WHITE)
        c.drawRoundRect(skia.Rect.MakeXYWH(60, 1380, 960, 200), 24, 24, paint(0xFF8A5A2B))     # counter
        for k in range(4):
            c.drawOval(skia.Rect.MakeXYWH(140 + k * 110, 1320, 90, 60), paint(0xFFE0A050))       # rolls
        hero(c, 300, 1560, 1.0, pose=dict(ra=70, rf=-20))
        day_counter(c, t, "TAG 1", SCENE_START["shop"])
        if t > L(12):
            with pop(c, L(12), t, 760, 1440):
                c.drawRoundRect(skia.Rect.MakeXYWH(640, 1300, 240, 280), 26, 26, paint(0xFF111827))
                c.drawRect(skia.Rect.MakeXYWH(660, 1325, 200, 110), paint(0xFF1E5FD6))
                text(c, "FEHLER", 760, 1380, 42, WHITE)
            xmark(c, 940, 1330, L(12) + 0.4, t, 55)
        if t > L(13):
            with pop(c, L(13), t, 540, 860):
                card(c, 540, 860, 760, 210, 0xFF374151, r=30)
                text(c, "GELDAUTOMAT", 540, 815, 56, WHITE)
                text(c, "AUSSER BETRIEB", 540, 900, 64, RED)
        if t > L(14):
            counter(c, "IN DER TASCHE", "4,20 €", L(14), t, x=W - 50, y=640)

    elif sc == "market":
        sky(c, 0xFF14234A, 0xFF1C2F66)
        day_counter(c, t, "TAG 3", SCENE_START["market"])
        empty = clamp((t - L(16)) / 2.5)
        rng = np.random.default_rng(2)
        for r in range(3):
            y = 400 + r * 190
            c.drawRect(skia.Rect.MakeXYWH(80, y + 120, 920, 18), paint(0xFF5B6785))
            for k in range(10):
                if rng.random() > empty * 1.05:
                    col = [ORANGE, YELLOW, RED, TEAL, WHITE][k % 5]
                    c.drawRoundRect(skia.Rect.MakeXYWH(100 + k * 90, y + 40, 70, 80), 10, 10, paint(col))
        if t > L(17):
            with pop(c, L(17), t, 300, 1520):
                card(c, 300, 1520, 360, 120, WHITE, r=30)
                text(c, "ONLINE", 300, 1520, 64, NIGHT)
        if t > L(18):
            truck_x = 760
            with pop(c, L(18), t, truck_x, 1560):
                c.drawRoundRect(skia.Rect.MakeXYWH(truck_x - 160, 1470, 230, 150), 16, 16, paint(WHITE))
                c.drawRoundRect(skia.Rect.MakeXYWH(truck_x + 70, 1520, 100, 100), 16, 16, paint(0xFFC9CED8))
                for wx in (-110, 30, 120):
                    c.drawCircle(truck_x + wx, 1630, 26, paint(0xFF111827))
            xmark(c, truck_x, 1545, L(18) + 0.5, t, 90)
        hero(c, 540, 1690, 0.75, pose=dict(la=150, ra=150, lf=-40, rf=-40), mouth="o") if t > L(16) else None

    elif sc == "city":
        sky(c, 0xFF070D20, NIGHT); stars(c, t)
        city(c, t, lights=1 - 0.6 * clamp((t - L(20)) / 2))
        day_counter(c, t, "TAG 7", SCENE_START["city"])
        hero(c, 540, 1610, 0.8, pose=dict(la=15, ra=15))
        if t > L(21):
            for k, (x, y) in enumerate(((300, 760), (780, 700), (540, 560))):
                with pop(c, L(21) + k * 0.2, t, x, y):
                    c.drawCircle(x, y, 70, paint(WHITE, alpha=0.9))
                    text(c, "?", x, y, 90, NIGHT)

    elif sc == "sms":
        sky(c, 0xFF04070F, 0xFF0A1430)
        day_counter(c, t, "TAG 9", SCENE_START["sms"])
        text(c, "03:00", 540, 360, 120, WHITE, alpha=0.6)
        buzz = math.sin(t * 60) * 10 if t > L(23) else 0
        glow = 0.0 if t < L(23) else (0.5 + 0.5 * math.sin(t * 6))
        if glow:
            g = paint(TEAL, alpha=0.35 * glow); g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 80))
            c.drawCircle(540, 1480, 300, g)
        phone(c, 540 + buzz, 1480, 0.8, screen=(0xFF1C2F66 if t > L(23) else 0xFF05070F))
        notification(c, 540, 700, "Absender: unbekannt", "1 neue Nachricht", L(24), t)
        if t > L(25):
            k = 1 + 0.08 * math.sin(t * 8)
            text(c, "• • •", 540, 1480, 110, WHITE, scale=k)

    c.restore()
    if t >= PART2_AT:
        u = ease((t - PART2_AT) / 0.15)
        c.drawRect(skia.Rect.MakeWH(W, H), paint(BLACK, alpha=0.88 * u))
        with pop(c, PART2_AT, t, 540, 960):
            text(c, "TEIL 2", 540, 960, 180, YELLOW, stroke=14)
    else:
        groups = [(LINE_T[i][0] - 0.05, (LINE_T[i + 1][0] - 0.05) if i + 1 < len(LINES) else PART2_AT, line)
                  for i, (_, line) in enumerate(LINES)]
        caption(c, groups, t, keywords=KEY, punch=PUNCH)
    return to_array(surf)


def main():
    out_dir = os.path.join(HERE, "render"); os.makedirs(out_dir, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "--preview":
        from PIL import Image
        for s in sys.argv[2:]:
            Image.fromarray(draw(float(s))).save(os.path.join(out_dir, f"preview_{float(s):05.1f}.png"))
        print(f"duration {DUR:.1f}s, lines at", [round(a, 1) for a, _ in LINE_T])
        return
    out = os.path.join(out_dir, "video_only.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "20",
                           "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for k in range(int(DUR * FPS)):
        ff.stdin.write(draw(k / FPS).tobytes())
    ff.stdin.close(); ff.wait()
    print(out, f"{DUR:.1f}s")


if __name__ == "__main__":
    main()
