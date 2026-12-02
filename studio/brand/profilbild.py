"""Profilbild 'Dopaminkopf' im Clean-Stil. .venv/bin/python studio/brand/profilbild.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pipeline"))
import skia
from PIL import Image
import numpy as np
from clean import font, paint, INK, RED, GREEN
S = 1080

def battery(c, cx, cy, w, h, level, col, stroke, body=INK, inner_bg=None):
    r = h * 0.22
    rect = skia.Rect.MakeXYWH(cx - w / 2, cy - h / 2, w, h)
    if inner_bg is not None:
        c.drawRoundRect(rect, r, r, paint(inner_bg))
    c.drawRoundRect(rect, r, r, paint(body, stroke=stroke))
    c.drawRoundRect(skia.Rect.MakeXYWH(cx + w / 2 + stroke * 0.6, cy - h * 0.18, stroke * 1.3, h * 0.36), 8, 8, paint(body))
    pad = stroke * 1.4
    c.drawRoundRect(skia.Rect.MakeXYWH(rect.left() + pad, rect.top() + pad, (w - 2 * pad) * level, h - 2 * pad), r * 0.5, r * 0.5, paint(col))

def bg_light(c):
    c.drawRect(skia.Rect.MakeWH(S, S), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (0, S)], [0xFFF7F7F9, 0xFFE4E4EA])))

def ctext(c, s, y, size, weight, col):
    f = font(size, weight); c.drawString(s, S / 2 - f.measureText(s) / 2, y, f, paint(col))

def v1(c):  # schwarz, ADHS weiß, roter fast leerer Akku
    c.drawRect(skia.Rect.MakeWH(S, S), paint(INK))
    ctext(c, "ADHS", 565, 310, "Black", 0xFFFFFFFF)
    battery(c, S / 2 - 18, 740, 440, 175, 0.14, RED, 26, body=0xFFFFFFFF)

def v2(c):  # hell, Akku gross mit rotem Rest + Blitz-Gefühl, ADHS in schwarzer Box
    bg_light(c)
    f = font(230, "Black"); w = f.measureText("ADHS") + 90
    c.drawRect(skia.Rect.MakeXYWH(S / 2 - w / 2, 300, w, 270), paint(INK))
    ctext(c, "ADHS", 520, 230, "Black", 0xFFFFFFFF)
    battery(c, S / 2 - 15, 760, 420, 170, 0.14, RED, 24, inner_bg=0xFFFFFFFF)

def v3(c):  # nur Akku als Symbol, rot leer, auf schwarz – maximal simpel
    c.drawRect(skia.Rect.MakeWH(S, S), paint(INK))
    battery(c, S / 2 - 25, S / 2 - 40, 560, 280, 0.12, RED, 34, body=0xFFFFFFFF)
    ctext(c, "DOPAMIN 12 %", 790, 72, "Bold", 0xFF8E8E93)

out = []
for k, fn in enumerate((v1, v2, v3), 1):
    s = skia.Surface(S, S); fn(s.getCanvas())
    a = np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3]
    Image.fromarray(a).save(os.path.join(HERE, f"profilbild_v{k}.png")); out.append(a)
# Vorschau: als Kreis, gross + in echter Instagram-Größe (110 px)
prev = Image.new("RGB", (3 * 560, 700), (255, 255, 255))
mask = Image.new("L", (S, S), 0)
from PIL import ImageDraw
ImageDraw.Draw(mask).ellipse((0, 0, S, S), fill=255)
for k, a in enumerate(out):
    im = Image.fromarray(a); circ = Image.new("RGB", (S, S), (255, 255, 255)); circ.paste(im, mask=mask)
    prev.paste(circ.resize((500, 500), Image.LANCZOS), (30 + k * 560, 20))
    prev.paste(circ.resize((110, 110), Image.LANCZOS), (225 + k * 560, 560))
prev.save(os.path.join(HERE, "vorschau.png"))
