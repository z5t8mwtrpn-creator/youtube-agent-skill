"""Cover. .venv/bin/python productions/2026-12-02-zeit/cover.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np, skia
from PIL import Image
from clean import *
s = skia.Surface(W, H); c = s.getCanvas()
im = skia.Image.open(os.path.join(HERE, "assets", "sanduhr.jpg")); sc = max(W / im.width(), H / im.height())
c.drawImageRect(im, skia.Rect.MakeXYWH(W / 2 - im.width() * sc / 2, H / 2 - im.height() * sc / 2, im.width() * sc, im.height() * sc), skia.SamplingOptions(skia.FilterMode.kLinear))
c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 300), (0, 1100)], [0xB0000000, 0x20000000])))
def ct(txt, y, size, weight="Black", col=0xFFFFFFFF):
    f = font(size, weight); x = W / 2 - f.measureText(txt) / 2
    c.drawString(txt, x + 3, y + 5, f, paint(0x88000000)); c.drawString(txt, x, y, f, paint(col))
ct("1 Stunde deines Lebens:", 560, 80, "Bold")
f = font(170, "Black"); w = f.measureText("9,60 €") + 90
c.drawRect(skia.Rect.MakeXYWH(W / 2 - w / 2, 610, w, 210), paint(RED))
ct("9,60 €", 775, 170)
ct("Ist das wirklich fair?", 920, 64, "Bold")
a = np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3]
Image.fromarray(a).save(os.path.join(ROOT, "deliveries", "hamsterrad-04-zeit-cover.png"))
