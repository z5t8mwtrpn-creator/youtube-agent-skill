"""Profilbild v2 'ADHS Mind': Kopf-Silhouette + Gedankenchaos. .venv/bin/python studio/brand/profilbild2.py"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pipeline"))
import numpy as np, skia
from PIL import Image, ImageDraw
from clean import font, paint, INK, RED
S = 1080
WHITE = 0xFFFFFFFF

def head(sc=1.0, dx=0, dy=0):
    p = skia.Path()
    pts = [((380, 960),), ((372, 840), (350, 740), (330, 660)), ((250, 560), (250, 300), (420, 200)),
           ((560, 120), (780, 150), (840, 330)), ((860, 390), (850, 430), (860, 470)),
           ((880, 520), (915, 560), (905, 585)), ((895, 605), (860, 600), (860, 615)),
           ((875, 640), (850, 655), (862, 680)), ((875, 705), (850, 720), (850, 740)),
           ((850, 780), (800, 790), (740, 785)), ((700, 782), (690, 860), (700, 960))]
    f = lambda q: (q[0] * sc + dx, q[1] * sc + dy)
    p.moveTo(*f(pts[0][0]))
    for seg in pts[1:]:
        p.cubicTo(*f(seg[0]), *f(seg[1]), *f(seg[2]))
    p.close(); return p

def scribble(cx, cy, r, seed=4, n=26):
    rng = np.random.default_rng(seed)
    pts = [(cx + r * 0.85 * math.cos(a) * rr, cy + r * 0.85 * math.sin(a) * rr)
           for a, rr in zip(rng.uniform(0, 2 * math.pi, n), np.sqrt(rng.uniform(0.05, 1, n)))]
    p = skia.Path(); p.moveTo(*pts[0])
    for i in range(1, len(pts) - 1):
        mx, my = (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2
        p.quadTo(*pts[i], mx, my)
    return p

def ctext(c, s, y, size, weight, col):
    f = font(size, weight); c.drawString(s, S / 2 - f.measureText(s) / 2, y, f, paint(col))

def a_black(c):   # schwarz, weißer Kopf, rotes Gedankenknäuel
    c.drawRect(skia.Rect.MakeWH(S, S), paint(INK))
    h = head(0.95, -30, 80); c.drawPath(h, paint(WHITE))
    c.save(); c.clipPath(h, doAntiAlias=True)
    c.drawPath(scribble(525, 430, 230), paint(RED, stroke=16))
    c.restore()

def b_red(c):     # roter Hintergrund, schwarzer Kopf, weißes Knäuel
    c.drawRect(skia.Rect.MakeWH(S, S), paint(RED))
    h = head(0.95, -30, 80); c.drawPath(h, paint(INK))
    c.save(); c.clipPath(h, doAntiAlias=True)
    c.drawPath(scribble(525, 430, 230, seed=7), paint(WHITE, stroke=16))
    c.restore()

def c_light(c):   # hell, schwarzer Kopf, rotes Knäuel das oben aus dem Kopf "rausspringt"
    c.drawRect(skia.Rect.MakeWH(S, S), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (0, S)], [0xFFF7F7F9, 0xFFE4E4EA])))
    h = head(0.95, -30, 80); c.drawPath(h, paint(INK))
    c.drawPath(scribble(540, 360, 300, seed=11, n=30), paint(RED, stroke=15))

def d_battery(c): # schwarz, weißer Kopf, Akku im Kopf
    c.drawRect(skia.Rect.MakeWH(S, S), paint(INK))
    h = head(0.95, -30, 80); c.drawPath(h, paint(WHITE))
    cx, cy, w, hh, st = 520, 450, 300, 130, 20
    r = skia.Rect.MakeXYWH(cx - w / 2, cy - hh / 2, w, hh)
    c.drawRoundRect(r, 28, 28, paint(INK, stroke=st))
    c.drawRoundRect(skia.Rect.MakeXYWH(cx + w / 2 + 10, cy - 24, 18, 48), 6, 6, paint(INK))
    c.drawRoundRect(skia.Rect.MakeXYWH(r.left() + 26, r.top() + 26, 44, hh - 52), 10, 10, paint(RED))

outs = []
for k, fn in enumerate((a_black, b_red, c_light, d_battery), 1):
    s = skia.Surface(S, S); fn(s.getCanvas())
    a = np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3]
    Image.fromarray(a).save(os.path.join(HERE, f"pb2_{k}.png")); outs.append(a)
mask = Image.new("L", (S, S), 0); ImageDraw.Draw(mask).ellipse((0, 0, S, S), fill=255)
prev = Image.new("RGB", (4 * 440, 560), (255, 255, 255))
for k, a in enumerate(outs):
    circ = Image.new("RGB", (S, S), (255, 255, 255)); circ.paste(Image.fromarray(a), mask=mask)
    prev.paste(circ.resize((400, 400), Image.LANCZOS), (20 + k * 440, 20))
    prev.paste(circ.resize((110, 110), Image.LANCZOS), (165 + k * 440, 440))
prev.save(os.path.join(HERE, "vorschau2.png"))
