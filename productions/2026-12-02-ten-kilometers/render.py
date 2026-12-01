#!/usr/bin/env python3
"""'You're about to fall 10 kilometers' - flat vector stick-figure Short (Part 1).

    .venv/bin/python productions/2026-12-02-ten-kilometers/render.py [--preview 0 2.5 ...]
"""
import json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np  # noqa: E402
import skia  # noqa: E402
from flat import *  # noqa: E402,F401,F403

WORDS = json.load(open(os.path.join(HERE, "audio", "voice.words.json")))["words"]
END = WORDS[-1]["end"]
PART2_AT = END + 0.15
DUR = PART2_AT + 1.6
FPS = 30


def ts(i, edge="start"):
    return WORDS[i][edge]


# caption groups: one short sentence per display (break at . , ? !, max 6 words)
GROUPS, a = [], 0
for k, w in enumerate(WORDS):
    if k + 1 - a == 6 or w["w"][-1] in ".,?!" or k == len(WORDS) - 1:
        GROUPS.append((WORDS[a]["start"] - 0.05, WORDS[k + 1]["start"] - 0.05 if k + 1 < len(WORDS) else PART2_AT,
                       " ".join(x["w"] for x in WORDS[a:k + 1]).replace(" ,", ",")))  # "10 ,000" -> "10,000"
        a = k + 1
KEY = {"10", "no", "parachute.", "parachute", "22", "bomb", "three", "fall", "28", "27", "screaming", "medic",
       "skull", "legs", "vertebrae", "coma", "record", "2009", "never", "vesna", "-50", "50", "secret", "1972",
       "trolley", "bomb,", "1,", "2,", "5"}
PUNCH = {"IMPACT", "YOU DON'T"}

# scene boundaries (word index -> scene id)
SCENES = [(0, "fall_hook"), (8, "intro"), (16, "mixup"), (30, "cruise"), (37, "bomb"), (44, "explode"),
          (50, "trapped"), (58, "falling"), (65, "impact"), (66, "survivor"), (74, "village"),
          (87, "injuries"), (95, "coma"), (100, "record"), (106, "files"), (115, "never")]
STARTS = [0.0 if i == 0 else ts(i) - 0.08 for i, _ in SCENES]


def scene_at(t):
    k = max(n for n, s in enumerate(STARTS) if s <= t)
    end = STARTS[k + 1] if k + 1 < len(STARTS) else DUR
    return SCENES[k][1], t - STARTS[k], end - STARTS[k]


def shake(c, t, t0, dur=0.5, amp=26):
    u = (t - t0) / dur
    if 0 <= u <= 1:
        c.translate(math.sin(t * 97) * amp * (1 - u), math.cos(t * 71) * amp * (1 - u))


def flash(c, t, t0, dur=0.25):
    u = (t - t0) / dur
    if 0 <= u <= 1:
        c.drawRect(skia.Rect.MakeWH(W, H), paint(WHITE, alpha=0.9 * (1 - u)))


def rush_clouds(c, t, speed=1400, seed=1, alpha=0.9):
    rng = np.random.default_rng(seed)
    for k in range(9):
        x = rng.uniform(-100, W + 100); y0 = rng.uniform(0, H + 400); s = rng.uniform(0.7, 1.6)
        y = H + 300 - ((t * speed * s * 0.6 + y0) % (H + 600))
        cloud(c, x, y, s, 0xFF2B427F if s < 1.1 else 0xFF3A5394, alpha)


def vesna(c, x, y, s=1.0, **kw):
    stick(c, x, y, s, dress=TEAL, cap=TEAL, **kw)


def altitude(t):
    """altitude counter value over time in metres (story beats)."""
    if t < ts(8):
        return 10160 - 10160 * 0.12 * ease(t / ts(8))
    if t < ts(58):
        return 10000
    pts = [(ts(58), 10000), (ts(61), 5000), (ts(63), 2000), (ts(64), 1000), (ts(65), 0)]
    for (t0, a0), (t1, a1) in zip(pts, pts[1:]):
        if t < t1:
            return lerp(a0, a1, ease((t - t0) / (t1 - t0)))
    return 0


def draw(t):
    surf = new_surface(); c = surf.getCanvas()
    sid, lt, sd = scene_at(t)
    c.save()
    shake_events = [ts(43, "end") + 0.06, ts(65) + 0.05]
    for e in shake_events:
        shake(c, t, e, 0.6)

    if sid == "fall_hook":
        sky(c); stars(c, t, alpha=0.5); rush_clouds(c, t, 1600)
        rot = t * 160
        vesna(c, W / 2, 700 + 18 * math.sin(t * 5), 1.3, rot=rot, mouth="o",
              pose=dict(la=150 + 20 * math.sin(t * 9), ra=150 - 20 * math.sin(t * 9), ll=40, rl=40))
        text(c, "ALTITUDE", 540, 190, 40, WHITE, "Bold", alpha=0.85)
        text(c, f"{int(altitude(t)):,} M", 540, 300, 150, YELLOW, stroke=14)
        if t >= ts(6) - 0.1:   # NO PARACHUTE icon
            with pop(c, ts(6) - 0.1, t, 270, 1530):
                cx, cy = 270, 1530
                dome = skia.Path(); dome.addArc(skia.Rect.MakeXYWH(cx - 110, cy - 110, 220, 220), 180, 180)
                c.drawPath(dome, paint(ORANGE))
                for dx in (-100, -35, 35, 100):
                    c.drawLine(cx + dx, cy, cx, cy + 120, paint(WHITE, stroke=6))
                c.drawLine(cx - 140, cy - 130, cx + 140, cy + 150, paint(RED, stroke=26))

    elif sid == "intro":
        sky(c); stars(c, t, alpha=0.7)
        c.drawRect(skia.Rect.MakeXYWH(0, 1500, W, 420), paint(0xFF16244D))
        with pop(c, STARTS[1], t, 540, 420):
            card(c, 540, 420, 520, 300)
            c.drawRoundRect(skia.Rect.MakeXYWH(280, 270, 520, 90), 36, 36, paint(RED))
            text(c, "JANUARY", 540, 315, 52, WHITE)
            text(c, "1972", 540, 450, 120, NIGHT)
        if t >= ts(10) - 0.1:
            k = ease_out((t - ts(10) + 0.1) / 0.5)
            vesna(c, lerp(-200, 380, k), 1460, 1.5, pose=dict(ra=60, rf=-60), mouth="line")
            with pop(c, ts(10), t, 380, 1720):
                card(c, 380, 1720, 300, 90, TEAL, r=45)
                text(c, "VESNA", 380, 1720, 56, WHITE)
        if t >= ts(12):
            with pop(c, ts(12), t, 780, 760):
                c.drawCircle(780, 760, 110, paint(YELLOW))
                text(c, "22", 780, 760, 110, NIGHT)
        if t >= ts(14) - 0.1:
            with pop(c, ts(14) - 0.1, t, 780, 1450):
                jet(c, 780, 1450, 0.42)

    elif sid == "mixup":
        sky(c); stars(c, t, alpha=0.5)
        c.drawRect(skia.Rect.MakeXYWH(0, 1500, W, 420), paint(0xFF16244D))
        u = ease((t - ts(24)) / 0.9)   # swap on "mixed"
        xa, xb = lerp(300, 780, u), lerp(780, 300, u)
        ya = 1450 - math.sin(u * math.pi) * 50; yb = 1450 + math.sin(u * math.pi) * 30
        vesna(c, xa, ya, 1.35, mouth="o")
        stick(c, xb, yb, 1.35, dress=0xFF7C8AA8, cap=0xFF7C8AA8, alpha=0.75)
        for (x, y, col) in ((xa, ya, TEAL), (xb, yb, GREY)):
            card(c, x, y + 250, 270, 80, col, r=40)
            text(c, "VESNA", x, y + 250, 50, WHITE)
        if t > ts(16):
            with pop(c, ts(16), t, 540, 420):
                text(c, "?", 540, 420, 300, YELLOW, stroke=14)

    elif sid == "cruise":
        sky(c, 0xFF0A1430, NIGHT); stars(c, t)
        for k in range(4):
            cloud(c, (k * 400 - t * 120) % 1600 - 250, 1500 + (k % 2) * 90, 1.4, 0xFF22366B)
        jet(c, 540 + 30 * math.sin(t), 820 + 14 * math.sin(t * 1.3), 1.25)
        counter(c, "ALTITUDE", "10,000 M", ts(30), t)
        counter(c, "OUTSIDE", "-50 °C", ts(34), t, y=460, color=0xFF7FD7FF)

    elif sid in ("bomb", "explode"):
        sky(c, 0xFF0A1430, NIGHT); stars(c, t)
        if sid == "bomb":
            jet(c, 540, 560, 1.25)
            # cargo cross-section
            c.drawRoundRect(skia.Rect.MakeXYWH(140, 1300, 800, 300), 40, 40, paint(0xFF16244D))
            c.drawLine(540, 620, 540, 1000, paint(WHITE, stroke=6, alpha=0.4))
            c.drawLine(540, 1240, 540, 1300, paint(WHITE, stroke=6, alpha=0.4))
            for k, x in enumerate((260, 420, 660, 820)):
                suitcase(c, x, 1460, 0.9, color=(GREY if k != 2 else ORANGE),
                         glow=(0.6 + 0.4 * math.sin(t * 14)) if k == 2 and t > ts(39) else 0)
            if t > ts(39):
                with pop(c, ts(39), t, 660, 1690):
                    card(c, 660, 1690, 260, 90, RED, r=45)
                    text(c, "BOMB", 660, 1690, 56, WHITE)
        else:
            u = ease_out(lt / 1.8)
            for part, dx, dy, r in (("front", 260, -80, 25), ("mid", 0, 140, -12), ("tail", -260, 40, -35)):
                jet(c, 540 + dx * u, 760 + dy * u + 200 * u * u, 1.25, rot=r * u, part=part)
            rng = np.random.default_rng(5)
            for k in range(40):
                ang = rng.uniform(0, 2 * math.pi); sp = rng.uniform(150, 600)
                c.drawCircle(540 + math.cos(ang) * sp * u, 760 + math.sin(ang) * sp * u + 300 * u * u,
                             rng.uniform(4, 12), paint(rng.choice([ORANGE, YELLOW, WHITE]), alpha=1 - u * 0.7))
            burst(c, 540, 760, t, STARTS[5], 18, ORANGE, 60, 420)
            with pop(c, ts(48), t, 540, 1560):
                text(c, "3 PIECES", 540, 1560, 120, YELLOW, stroke=12)
            flash(c, t, STARTS[5])

    elif sid == "trapped":
        sky(c, 0xFF0A1430, NIGHT); stars(c, t, alpha=0.5)
        c.save(); c.translate(540, 650); c.scale(0.85, 0.85); c.rotate(-8 + 3 * math.sin(t * 2))
        c.drawRoundRect(skia.Rect.MakeXYWH(-460, -260, 920, 520), 120, 120, paint(0xFFE8ECF3))
        c.drawRoundRect(skia.Rect.MakeXYWH(-420, -220, 840, 440), 100, 100, paint(0xFF2A3B6E))
        for k in range(6):
            c.drawCircle(-330 + k * 132, -140, 22, paint(0xFF0A1430))
        vesna(c, -80, 90, 0.95, rot=-70, mouth="o", pose=dict(la=120, ra=100, ll=20, rl=35))
        k = ease_out((t - ts(53)) / 0.5) if t > ts(53) else 0
        trolley(c, lerp(380, 60, k), 40, 1.1)
        c.restore()

    elif sid == "falling":
        sky(c); stars(c, t, alpha=0.3); rush_clouds(c, t, 2200 + 800 * lt, seed=4)
        c.save(); c.translate(540, 760); c.rotate(-25 + 40 * math.sin(t * 1.7))
        c.drawRoundRect(skia.Rect.MakeXYWH(-230, -120, 460, 240), 80, 80, paint(0xFFE8ECF3))
        for k in range(4):
            c.drawCircle(-150 + k * 100, -40, 16, paint(NIGHT2))
        c.restore()
        alt = int(altitude(t))
        k = 1 + 0.15 * math.sin(t * 20)
        text(c, f"{alt:,} M", 540, 1560, 150, YELLOW, stroke=14, scale=k)

    elif sid == "impact":
        sky(c, 0xFF1A1A1A, 0xFF2A2A2A)
        c.drawRect(skia.Rect.MakeXYWH(0, 1250, W, 670), paint(0xFF2E3B2E))
        for k in range(9):
            x = 60 + k * 125
            tri = skia.Path(); tri.moveTo(x, 1260); tri.lineTo(x - 50, 1400); tri.lineTo(x + 50, 1400); tri.close()
            c.drawPath(tri, paint(0xFF1F2B20))
        burst(c, 540, 1240, t, ts(65) + 0.05, 20, WHITE, 40, 600)
        flash(c, t, ts(65) + 0.05, 0.35)

    elif sid == "survivor":
        sky(c, 0xFF0A1430, NIGHT)
        dead = ts(70) - 0.05
        for k in range(28):
            r, col = divmod(k, 4)
            x, y = 270 + col * 180, 230 + r * 115
            survivor = k == 17
            grey = t > dead + (k % 28) * 0.025 and not survivor
            colr = (GREY if grey else (YELLOW if survivor and t > ts(72) else WHITE))
            with pop(c, STARTS[9] + k * 0.02, t, x, y):
                c.drawCircle(x, y - 22, 26, paint(colr))
                c.drawRoundRect(skia.Rect.MakeXYWH(x - 28, y + 8, 56, 48), 22, 22, paint(colr))
        if t > ts(72):
            r, col = divmod(17, 4)
            x, y = 270 + col * 180, 230 + r * 115
            g = paint(YELLOW, alpha=0.5 + 0.3 * math.sin(t * 8))
            g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 40))
            c.drawCircle(x, y, 110, g)
        counter(c, "ON BOARD", "28", STARTS[9], t, x=W - 120, y=1500)
        if t > dead:
            counter(c, "SURVIVORS", "1", dead, t, x=380, y=1500, color=YELLOW)

    elif sid == "village":
        sky(c, NIGHT, 0xFF22366B); stars(c, t)
        c.drawRect(skia.Rect.MakeXYWH(0, 1350, W, 570), paint(0xFF1B2A4F))
        for k, (x, h) in enumerate(((90, 220), (260, 180), (900, 240))):
            c.drawRect(skia.Rect.MakeXYWH(x - 70, 1350 - h, 140, h), paint(0xFF2B3E73))
            roof = skia.Path(); roof.moveTo(x - 90, 1350 - h); roof.lineTo(x, 1350 - h - 90); roof.lineTo(x + 90, 1350 - h); roof.close()
            c.drawPath(roof, paint(0xFF233462))
            c.drawRect(skia.Rect.MakeXYWH(x - 25, 1350 - h + 40, 50, 50), paint(YELLOW))
        # wreck piece with sound waves
        c.drawRoundRect(skia.Rect.MakeXYWH(620, 1320, 300, 140), 60, 60, paint(0xFFE8ECF3))
        if t > ts(77) - 0.1:
            for k in range(3):
                r = ((t * 220 + k * 80) % 240) + 40
                c.drawArc(skia.Rect.MakeXYWH(770 - r, 1360 - r, 2 * r, 2 * r), 200, 140, False,
                          paint(YELLOW, stroke=10, alpha=1 - r / 280))
        u = ease((t - ts(74)) / 2.0)
        stick(c, lerp(120, 500, u), 1500, 1.25, body=WHITE, cap=ORANGE,
              pose=dict(ll=35 * math.sin(t * 14), rl=-35 * math.sin(t * 14), la=40 * math.sin(t * 14) + 20, ra=-40 * math.sin(t * 14) + 20))
        if t > ts(79):
            with pop(c, ts(82), t, 540, 470):
                card(c, 540, 470, 560, 210)
                c.drawRect(skia.Rect.MakeXYWH(325, 420, 100, 30), paint(RED)); c.drawRect(skia.Rect.MakeXYWH(360, 385, 30, 100), paint(RED))
                text(c, "MEDIC", 640, 435, 72, NIGHT)
                text(c, "WORLD WAR II", 640, 515, 44, RED, "Bold")

    elif sid == "injuries":
        sky(c, 0xFF0A1430, NIGHT)
        vesna(c, 540, 820, 1.7, mouth="line")
        marks = [(ts(88), 540, 820 - 1.7 * 158, "SKULL", 1), (ts(91), 495, 820 + 1.7 * 95, "LEGS", -1),
                 (ts(93), 540, 820 - 1.7 * 55, "3 VERTEBRAE", -1)]
        for t0, x, y, lab, side in marks:
            if t > t0 - 0.1:
                with pop(c, t0 - 0.1, t, x, y):
                    c.drawLine(x - 55, y - 55, x + 55, y + 55, paint(RED, stroke=26))
                    c.drawLine(x + 55, y - 55, x - 55, y + 55, paint(RED, stroke=26))
                    text(c, lab, x + side * 90, y, 58, RED, align="left" if side > 0 else "right", stroke=9)

    elif sid == "coma":
        sky(c, 0xFF0A1430, NIGHT)
        c.drawRoundRect(skia.Rect.MakeXYWH(160, 1380, 760, 90), 30, 30, paint(0xFFE8ECF3))
        c.drawRoundRect(skia.Rect.MakeXYWH(160, 1300, 140, 120), 30, 30, paint(WHITE))
        vesna(c, 560, 1350, 1.2, rot=-90, mouth="line", face=True)
        days = int(clamp((t - STARTS[12]) / 1.3) * 26) + 1
        with pop(c, STARTS[12], t, 540, 520):
            card(c, 540, 520, 420, 380)
            c.drawRoundRect(skia.Rect.MakeXYWH(330, 330, 420, 100), 36, 36, paint(RED))
            text(c, "DAY", 540, 380, 58, WHITE)
            text(c, str(days), 540, 570, 190, NIGHT)
        for k in range(3):
            text(c, "z", 760 + k * 50, 1180 - k * 60 - (t * 40 % 40), 60 + k * 14, WHITE, alpha=0.7)

    elif sid == "record":
        sky(c, 0xFF0A1430, NIGHT); stars(c, t)
        burst(c, 540, 700, t, STARTS[13] + 0.1, 16, YELLOW, 200, 520)
        with pop(c, STARTS[13], t, 540, 700):
            cup = skia.Path(); cup.moveTo(400, 520); cup.lineTo(680, 520); cup.cubicTo(680, 720, 620, 780, 540, 780)
            cup.cubicTo(460, 780, 400, 720, 400, 520); cup.close()
            c.drawPath(cup, paint(YELLOW))
            c.drawRect(skia.Rect.MakeXYWH(515, 780, 50, 80), paint(YELLOW))
            c.drawRoundRect(skia.Rect.MakeXYWH(440, 860, 200, 50), 14, 14, paint(ORANGE))
            text(c, "1", 540, 640, 120, NIGHT)
        with pop(c, ts(102), t, 540, 1560):
            text(c, "10,160 M", 540, 1520, 130, YELLOW, stroke=12)
            text(c, "NO PARACHUTE", 540, 1650, 60, WHITE, stroke=8)

    elif sid == "files":
        sky(c, 0xFF0A1430, NIGHT)
        with pop(c, ts(108), t, 540, 400):
            text(c, "2009", 540, 400, 200, YELLOW, stroke=14)
        for k, x in enumerate((360, 720)):
            stick(c, x, 1450, 1.2, body=WHITE, cap=(ORANGE if k == 0 else 0xFF7FD7FF),
                  pose=dict(la=60, ra=60, lf=-50, rf=-50))
        if t > ts(111):
            u = (t - ts(111))
            for k in range(7):
                ang = -math.pi / 2 + (k - 3) * 0.35
                d = 120 + u * 420
                x, y = 540 + math.cos(ang) * d * 1.3, 1350 + math.sin(ang) * d * 0.35
                c.save(); c.translate(x, y); c.rotate(u * 160 + k * 40)
                c.drawRect(skia.Rect.MakeXYWH(-50, -65, 100, 130), paint(0xFFF5EBD0))
                c.drawRect(skia.Rect.MakeXYWH(-38, -10, 76, 18), paint(RED))
                c.restore()
        if t > ts(113) - 0.1:
            with pop(c, ts(113) - 0.1, t, 540, 1270):
                c.drawRoundRect(skia.Rect.MakeXYWH(390, 1210, 300, 120), 16, 16, paint(0xFFE2B866))
                text(c, "SECRET", 540, 1270, 56, RED)

    elif sid == "never":
        sky(c, 0xFF0A1430, NIGHT)
        glitch = t > ts(119)
        dx = (math.sin(t * 90) * 18) if glitch else 0
        text(c, "10,160 M", 540 + dx, 700, 170, YELLOW, stroke=14)
        if glitch:
            text(c, "10,160 M", 540 - dx * 1.5, 700, 170, RED, alpha=0.5)
            u = ease((t - ts(119)) / 0.3)
            c.drawLine(140, 760, lerp(140, 940, u), 640, paint(RED, stroke=30))
        if t > ts(120):
            with pop(c, ts(120), t, 540, 1500):
                text(c, "?", 540, 1500, 320, WHITE, stroke=16)
    c.restore()

    if t >= PART2_AT:   # cliffhanger end card
        u = ease((t - PART2_AT) / 0.15)
        c.drawRect(skia.Rect.MakeWH(W, H), paint(BLACK, alpha=0.85 * u))
        with pop(c, PART2_AT, t, 540, 960):
            text(c, "PART 2", 540, 960, 170, YELLOW, stroke=14)
    else:
        caption(c, GROUPS, t, keywords=KEY, punch=PUNCH)
    return to_array(surf)


def main():
    out_dir = os.path.join(HERE, "render"); os.makedirs(out_dir, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "--preview":
        from PIL import Image
        for s in sys.argv[2:]:
            Image.fromarray(draw(float(s))).save(os.path.join(out_dir, f"preview_{float(s):05.1f}.png"))
        return
    out = os.path.join(out_dir, "video_only.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "20",
                           "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for k in range(n):
        ff.stdin.write(draw(k / FPS).tobytes())
        if k % 300 == 0:
            print(f"frame {k}/{n}", file=sys.stderr)
    ff.stdin.close(); ff.wait()
    with open(os.path.join(out_dir, "final.srt"), "w") as f:
        def tc(x):
            h, r = divmod(x, 3600); m, s = divmod(r, 60)
            return f"{int(h):02}:{int(m):02}:{int(s):02},{int((s % 1) * 1000):03}"
        for n_, (a_, b_, txt) in enumerate(GROUPS, 1):
            f.write(f"{n_}\n{tc(max(0, a_))} --> {tc(b_)}\n{txt}\n\n")
    print(out)


if __name__ == "__main__":
    main()
