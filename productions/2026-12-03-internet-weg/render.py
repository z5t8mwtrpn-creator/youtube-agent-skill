#!/usr/bin/env python3
"""'Morgen früh, 7 Uhr: Das Internet ist weg.' - Teil 1 (v2). Stick figure over illustrated backgrounds.

v2 after the user's "make it viral": tension hook instead of a question, illustrated 9:16 backgrounds
(studio/tiktok/backgrounds, reusable), a hero with facial expressions, faster lines (~50 s).
No voice yet: lines are timed at speaking pace and written as a words file; a real voice-over later
replaces audio/voice.words.json (USE_VOICE=1) and every scene re-times itself.

    .venv/bin/python productions/2026-12-03-internet-weg/render.py [--preview 0 3 ...]
"""
import json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np  # noqa: E402
import skia  # noqa: E402
from PIL import Image  # noqa: E402
from flat import *  # noqa: E402,F401,F403

FPS = 30
BGDIR = os.path.join(ROOT, "studio", "tiktok", "backgrounds")
LINES = [
    ("hook", "Morgen früh, 7 Uhr: Das Internet ist weg."),
    ("hook", "Für immer."),
    ("apps", "Kein WhatsApp. Kein TikTok. Kein Google."),
    ("apps", "Du denkst: kurze Störung."),
    ("fact", "2024 ist genau das passiert. Im Kleinen."),
    ("fact", "Ein falsches Update."),
    ("fact", "8,5 Millionen Computer stürzen ab."),
    ("fact", "5.000 Flüge gestrichen."),
    ("fact", "Gibt's wirklich."),
    ("shop", "Tag 1. Du willst Brötchen kaufen."),
    ("shop", "Karte? Abgelehnt."),
    ("shop", "Geldautomat? Außer Betrieb."),
    ("shop", "Du hast genau 4,20 €."),
    ("market", "Tag 3. Die Regale sind leer."),
    ("market", "Nachbestellt wird digital."),
    ("market", "Kein Netz, keine Ware."),
    ("city", "Tag 7. Die Stadt ist still."),
    ("sms", "Tag 9. 3 Uhr nachts."),
    ("sms", "Dein Handy vibriert."),
    ("sms", "Eine SMS. Absender: unbekannt."),
    ("sms", "Da steht nur ein Wort:"),
]
SPOKEN = {  # how the narrator says lines whose caption shows digits
    0: "Morgen früh, sieben Uhr: Das Internet ist weg.", 4: "Zweitausendvierundzwanzig ist genau das passiert. Im Kleinen.",
    6: "Achteinhalb Millionen Computer stürzen ab.", 7: "Fünftausend Flüge gestrichen.",
    9: "Tag eins. Du willst Brötchen kaufen.", 12: "Du hast genau vier Euro zwanzig.",
    13: "Tag drei. Die Regale sind leer.", 16: "Tag sieben. Die Stadt ist still.", 17: "Tag neun. Drei Uhr nachts.",
}
SPOKEN_LINES = [SPOKEN.get(i, line) for i, (_, line) in enumerate(LINES)]
PUNCH = {"FÜR IMMER", "GIBT'S WIRKLICH", "ABGELEHNT"}
KEY = {"7", "internet", "weg.", "whatsapp.", "tiktok.", "google.", "störung.", "2024", "8,5", "millionen", "5.000",
       "abgelehnt.", "außer", "betrieb.", "4,20", "leer.", "ware.", "still.", "sms.", "unbekannt.", "wort:", "tag",
       "vibriert.", "update."}

# ---- timing: speaking pace (replaced by real word timestamps once there is a voice) ----
WORDS_FILE = os.path.join(HERE, "audio", "voice.words.json")
if os.environ.get("USE_VOICE"):
    WORDS = json.load(open(WORDS_FILE))["words"]
else:
    WORDS, t = [], 0.0
    for _, line in LINES:
        for w in line.split():
            d = 0.26 + 0.032 * len(w)
            WORDS.append({"w": w, "start": round(t, 3), "end": round(t + d, 3)})
            t += d
        t += 0.42
    os.makedirs(os.path.dirname(WORDS_FILE), exist_ok=True)
    json.dump({"words": WORDS, "placeholder": True}, open(WORDS_FILE.replace(".json", ".placeholder.json"), "w"),
              ensure_ascii=False, indent=1)

if os.environ.get("USE_VOICE"):
    from align import line_times
    LINE_T = line_times(SPOKEN_LINES, WORDS, lang="de")
else:
    LINE_T, k = [], 0
    for _, line in LINES:
        n = len(line.split())
        LINE_T.append((WORDS[k]["start"], WORDS[k + n - 1]["end"]))
        k += n
END = LINE_T[-1][1]
PART2_AT = END + 0.45
DUR = PART2_AT + 1.7


def L(i):
    return LINE_T[i][0]


def W_(line, word):
    """start time of the n-th word of a line (for word-exact pops); with a real voice: proportional."""
    if os.environ.get("USE_VOICE"):
        a, b = LINE_T[line]; n = len(LINES[line][1].split())
        return a + (b - a) * word / n
    k = sum(len(l.split()) for _, l in LINES[:line]) + word
    return WORDS[k]["start"]


SCENE_START = {}
for i, (sc, _) in enumerate(LINES):
    SCENE_START.setdefault(sc, L(i) - (0.08 if i else L(i)))
ORDER = list(dict.fromkeys(sc for sc, _ in LINES))


def scene_at(t):
    cur = ORDER[0]
    for sc in ORDER:
        if SCENE_START[sc] <= t:
            cur = sc
    return cur, t - SCENE_START[cur]


# ---- backgrounds as skia images, cover 1080x1920 with slow push-in ----
_BG = {}


def bg(c, name, lt, zoom=(1.0, 1.10), dur=9.0, dark=0.0, focus=(0.5, 0.5)):
    if name not in _BG:
        im = Image.open(os.path.join(BGDIR, name)).convert("RGBA").resize((1080 + 240, 1920 + 426), Image.LANCZOS)
        _BG[name] = skia.Image.fromarray(np.ascontiguousarray(np.asarray(im)))
    img = _BG[name]
    z = lerp(zoom[0], zoom[1], ease(lt / dur))
    sw, sh = img.width() / z, img.height() / z
    sx = (img.width() - sw) * focus[0]; sy = (img.height() - sh) * focus[1]
    c.drawImageRect(img, skia.Rect.MakeXYWH(sx, sy, sw, sh), skia.Rect.MakeWH(W, H),
                    skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(AntiAlias=True))
    if dark:
        c.drawRect(skia.Rect.MakeWH(W, H), paint(0xFF02040A, alpha=dark))


_T = [0.0]


def hero(c, x, y, s=1.0, **kw):
    bob = 6 * s * math.sin(_T[0] * 4.0)
    stick(c, x, y - bob, s, body=WHITE, hoodie=WHITE, shorts=BLACK, beanie=ORANGE, **kw)


def day_counter(c, t, label, t0):
    if t < t0:
        return
    k = back((t - t0) / 0.3)
    c.save(); c.translate(W - 60, 200); c.scale(k, k)
    f = skia.Font(typeface(), 92); w = f.measureText(label)
    c.drawRoundRect(skia.Rect.MakeXYWH(-w - 40, -64, w + 60, 120), 30, 30, paint(BLACK, alpha=0.55))
    text(c, label, -w / 2 - 10, -4, 92, YELLOW)
    c.restore()


def phone(c, x, y, s=1.0, screen=0xFF1C2F66, rot=0.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    c.drawRoundRect(skia.Rect.MakeXYWH(-120, -230, 240, 460), 40, 40, paint(0xFF111827))
    c.drawRoundRect(skia.Rect.MakeXYWH(-104, -200, 208, 400), 26, 26, paint(screen))
    c.drawRoundRect(skia.Rect.MakeXYWH(-30, -218, 60, 10), 5, 5, paint(0xFF374151))
    c.restore()


def wifi(c, x, y, s=1.0, bars=3, color=WHITE, crossed=0.0):
    for k in range(3):
        r = (40 + k * 45) * s
        c.drawArc(skia.Rect.MakeXYWH(x - r, y - r, 2 * r, 2 * r), 225, 90, False,
                  paint(color if k < bars else GREY, stroke=20 * s))
    c.drawCircle(x, y - 6 * s, 14 * s, paint(color if bars else GREY))
    if crossed:
        e = ease_out(crossed)
        c.drawLine(x - 130 * s, y - 170 * s, lerp(x - 130 * s, x + 130 * s, e), lerp(y - 170 * s, y + 60 * s, e),
                   paint(RED, stroke=26 * s))


def xmark(c, x, y, t0, t, size=90, color=RED):
    if t < t0:
        return
    k = 1 + 1.0 * (1 - ease_out((t - t0) / 0.22))
    r = size * k
    c.drawLine(x - r, y - r, x + r, y + r, paint(color, stroke=size * 0.32))
    c.drawLine(x + r, y - r, x - r, y + r, paint(color, stroke=size * 0.32))


def notification(c, x, y, title, body, t0, t, w=960, icon=TEAL, tag="SMS"):
    if t < t0:
        return
    k = back((t - t0) / 0.35)
    c.save(); c.translate(x, lerp(y - 120, y, clamp(k)))
    card(c, 0, 0, w, 180, WHITE, r=40)
    c.drawRoundRect(skia.Rect.MakeXYWH(-w / 2 + 30, -55, 110, 110), 26, 26, paint(icon))
    text(c, tag, -w / 2 + 85, 0, 34, WHITE)
    text(c, title, -w / 2 + 170, -30, 50, NIGHT, align="left")
    text(c, body, -w / 2 + 170, 36, 40, GREY, "Bold", align="left")
    c.restore()


def app_tile(c, x, y, label, color, t0, t, dead_t):
    if t < t0:
        return
    with pop(c, t0, t, x, y):
        grey = t > dead_t
        c.drawRoundRect(skia.Rect.MakeXYWH(x - 115, y - 115, 230, 230), 56, 56, paint(GREY if grey else color))
        text(c, label, x, y, 46, WHITE)
    xmark(c, x + 85, y - 85, dead_t, t, 40)


def screen_shake(c, t, t0, dur=0.45, amp=22):
    u = (t - t0) / dur
    if 0 <= u <= 1:
        c.translate(math.sin(t * 97) * amp * (1 - u), math.cos(t * 71) * amp * (1 - u))


def draw(t):
    surf = new_surface(); c = surf.getCanvas()
    _T[0] = t
    sc, lt = scene_at(t)
    c.save()
    for e in (L(1), L(10) + 0.05):         # hits: "Für immer." and "Abgelehnt."
        screen_shake(c, t, e)

    if sc == "hook":
        bg(c, "schlafzimmer.png", lt, (1.18, 1.0), 4.0, dark=0.15 if t < L(1) else 0.55, focus=(0.5, 0.45))
        # alarm clock rings, wifi dies, phone screen goes black on "Für immer."
        ring = math.sin(t * 45) * 8
        c.save(); c.translate(850 + ring, 520)
        c.drawCircle(0, 0, 150, paint(RED)); c.drawCircle(0, 0, 124, paint(WHITE))
        text(c, "07:00", 0, 0, 74, NIGHT)
        c.restore()
        if t < L(1):
            bars = 3 - int(clamp(t / max(0.1, L(1) - 0.4)) * 3)
            wifi(c, 300, 560, 1.15, bars=bars)
        else:
            wifi(c, 300, 560, 1.15, bars=0, crossed=(t - L(1)) / 0.25)
            burst(c, 300, 520, t, L(1), 16, RED, 200, 420)
        hero(c, 330, 1500, 1.25, mouth="o", brows="worried",
             pose=dict(la=150, ra=150, lf=-30, rf=-30), sweat=(t * 0.8) if t > L(1) else 0)

    elif sc == "apps":
        bg(c, "schlafzimmer.png", lt, (1.0, 1.08), 6.0, dark=0.35, focus=(0.5, 0.6))
        dead = [W_(2, 1) + 0.25, W_(2, 3) + 0.25, W_(2, 5) + 0.25]
        for k, (lab, col) in enumerate((("CHAT", 0xFF25D366), ("VIDEO", 0xFF111111), ("SUCHE", 0xFF4285F4))):
            app_tile(c, 220 + k * 320, 520, lab, col, SCENE_START["apps"] + k * 0.12, t, dead[k])
        hero(c, 540, 1600, 1.15, mouth="frown" if t > dead[-1] else "o", brows="worried",
             pose=dict(ra=110, rf=-70, la=20), sweat=t * 0.8)
        phone(c, 640, 1290, 0.32, screen=0xFF05070F)
        if t > L(3):
            with pop(c, L(3), t, 760, 1420):
                card(c, 790, 1420, 440, 110, WHITE, r=55)
                text(c, "kurze Störung …", 790, 1420, 44, NIGHT, "Bold")

    elif sc == "fact":
        sky(c, 0xFF0A1430, NIGHT); stars(c, t, alpha=0.8)
        z = 1 + 0.012 * lt
        c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
        with pop(c, SCENE_START["fact"], t, 540, 300):
            text(c, "2024", 540, 300, 180, YELLOW, stroke=14)
        crash = clamp((t - L(6)) / 1.0)
        for r in range(3):
            for col in range(5):
                x, y = 140 + col * 200, 1370 + r * 150
                n = r * 5 + col
                crashed = crash * 15 > n
                c.drawRoundRect(skia.Rect.MakeXYWH(x - 80, y - 55, 160, 100), 12, 12, paint(0xFF2A3B6E))
                c.drawRect(skia.Rect.MakeXYWH(x - 70, y - 45, 140, 80), paint(0xFF1E5FD6 if crashed else 0xFF0E1B3D))
                if crashed:
                    text(c, ":(", x, y - 8, 40, WHITE)
                elif int(t * 3 + n) % 2:   # blinking cursor while the machines still work
                    c.drawRect(skia.Rect.MakeXYWH(x - 55, y - 30, 14, 26), paint(0xFF7FD7FF))
        if t > L(6):
            n = int(8_500_000 * ease_out((t - L(6)) / 1.0))
            text(c, f"{n:,}".replace(",", "."), 540, 520, 130, WHITE, stroke=12)
            text(c, "COMPUTER", 540, 630, 52, GREY, "Bold")
        elif t > L(5):
            with pop(c, L(5), t, 540, 560):
                card(c, 540, 560, 460, 130, ORANGE, r=40)
                text(c, "UPDATE", 540, 560, 70, WHITE)
        if t > L(7):
            for k in range(3):
                x = 220 + k * 320
                with pop(c, L(7) + k * 0.1, t, x, 820):
                    jet(c, x, 820, 0.28, windows=False)
                xmark(c, x, 820, L(7) + 0.25 + k * 0.1, t, 60)

    elif sc == "shop":
        bg(c, "baeckerei.png", lt, (1.0, 1.08), 8.0, focus=(0.5, 0.55))
        day_counter(c, t, "TAG 1", SCENE_START["shop"])
        mood = "smile" if t < L(10) else "frown"
        hero(c, 330, 1690, 1.15, mouth=mood, brows=None if t < L(10) else "worried",
             pose=dict(ra=75, rf=-25), sweat=(t * 0.8) if t > L(11) else 0)
        if t > L(10):
            with pop(c, L(10), t, 820, 760):
                c.drawRoundRect(skia.Rect.MakeXYWH(700, 600, 240, 330), 30, 30, paint(0xFF111827))
                c.drawRect(skia.Rect.MakeXYWH(720, 625, 200, 130), paint(RED))
                text(c, "ABGELEHNT", 820, 690, 30, WHITE)
                for r in range(3):
                    for q in range(3):
                        c.drawRoundRect(skia.Rect.MakeXYWH(735 + q * 60, 780 + r * 45, 45, 32), 8, 8, paint(0xFF374151))
        if t > L(11):
            with pop(c, L(11), t, 540, 470):
                card(c, 540, 470, 760, 200, 0xFF374151, r=30)
                text(c, "GELDAUTOMAT", 540, 425, 56, WHITE)
                text(c, "AUSSER BETRIEB", 540, 510, 64, RED)
        if t > L(12):
            n = 4.20 * ease_out((t - W_(12, 2)) / 0.6) if t > W_(12, 2) else 0
            with pop(c, L(12), t, 820, 1430):
                card(c, 820, 1430, 330, 140, YELLOW, r=40)
                text(c, f"{n:.2f} €".replace(".", ","), 820, 1430, 74, NIGHT)

    elif sc == "market":
        bg(c, "supermarkt_leer.png", lt, (1.0, 1.12), 6.0, focus=(0.5, 0.6))
        day_counter(c, t, "TAG 3", SCENE_START["market"])
        hero(c, 620, 1700, 1.0, mouth="o", brows="worried", pose=dict(la=150, ra=150, lf=-40, rf=-40), sweat=t * 0.8)
        if t > L(14):
            x0 = 300
            with pop(c, L(14), t, x0, 560):
                card(c, x0, 560, 400, 230, WHITE, r=36)
                c.drawRoundRect(skia.Rect.MakeXYWH(x0 - 150, 480, 180, 110), 14, 14, paint(ORANGE))
                for wx in (-110, 10):
                    c.drawCircle(x0 + wx, 600, 24, paint(0xFF111827))
                c.drawRoundRect(skia.Rect.MakeXYWH(x0 + 40, 500, 110, 90), 14, 14, paint(0xFFC9CED8))
            xmark(c, x0, 560, W_(15, 2), t, 80)

    elif sc == "city":
        bg(c, "stadt_nacht.png", lt, (1.0, 1.15), 4.0, focus=(0.5, 0.55))
        day_counter(c, t, "TAG 7", SCENE_START["city"])
        walk = lt * 60
        hero(c, 540, 1690 - walk * 0.3, 0.9 - lt * 0.03, mouth="line", brows="worried",
             pose=dict(ll=25 * math.sin(t * 9), rl=-25 * math.sin(t * 9), la=20, ra=20))

    elif sc == "sms":
        bg(c, "schlafzimmer.png", lt, (1.0, 1.06), 8.0, dark=0.78, focus=(0.5, 0.6))
        day_counter(c, t, "TAG 9", SCENE_START["sms"])
        text(c, "03:00", 540, 380, 130, WHITE, alpha=0.7)
        vib = t > L(18)
        buzz = math.sin(t * 60) * 12 if vib else 0
        if vib:
            g = paint(TEAL, alpha=0.4 * (0.5 + 0.5 * math.sin(t * 6)))
            g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 90))
            c.drawCircle(540, 1500, 320, g)
        phone(c, 540 + buzz, 1500, 0.8, screen=(0xFF1C2F66 if vib else 0xFF05070F))
        notification(c, 540, 700, "Absender: unbekannt", "1 neue Nachricht", L(19), t)
        if t > L(20):
            text(c, "• • •", 540, 1500, 110, WHITE, scale=1 + 0.08 * math.sin(t * 8))
    c.restore()

    if t >= PART2_AT:
        u = ease((t - PART2_AT) / 0.15)
        c.drawRect(skia.Rect.MakeWH(W, H), paint(BLACK, alpha=0.88 * u))
        with pop(c, PART2_AT, t, 540, 960):
            text(c, "TEIL 2", 540, 960, 190, YELLOW, stroke=14)
    else:
        groups = [(LINE_T[i][0] - 0.05 if i else 0.0, (LINE_T[i + 1][0] - 0.05) if i + 1 < len(LINES) else PART2_AT, line)
                  for i, (_, line) in enumerate(LINES)]
        caption(c, groups, t, keywords=KEY, punch=PUNCH)
    return to_array(surf)


def main():
    out_dir = os.path.join(HERE, "render"); os.makedirs(out_dir, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "--preview":
        for s in sys.argv[2:]:
            Image.fromarray(draw(float(s))).save(os.path.join(out_dir, f"preview_{float(s):05.1f}.png"))
        print(f"duration {DUR:.1f}s, lines at", [round(a, 1) for a, _ in LINE_T])
        return
    out = os.path.join(out_dir, "video_only.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "21",
                           "-maxrate", "6M", "-bufsize", "12M", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for k in range(int(DUR * FPS)):
        ff.stdin.write(draw(k / FPS).tobytes())
    ff.stdin.close(); ff.wait()
    print(out, f"{DUR:.1f}s")


if __name__ == "__main__":
    main()
