"""Cover. .venv/bin/python productions/2026-12-03-peter/cover.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np, skia
from PIL import Image
from clean import *
s = skia.Surface(W, H); c = s.getCanvas()
im = skia.Image.open(os.path.join(HERE, "assets", "karton.jpg"))
c.drawImageRect(im, skia.Rect.MakeWH(W, H), skia.SamplingOptions(skia.FilterMode.kLinear))
g = skia.GradientShader.MakeLinear([(0, 0), (0, 1100)], [0xC0000000, 0x00000000])
c.drawRect(skia.Rect.MakeWH(W, 1100), skia.Paint(Shader=g))
def ct(txt, y, size, weight="Black", col=0xFFFFFFFF):
    f = font(size, weight); c.save(); c.translate(3, 5)
    c.drawString(txt, W / 2 - f.measureText(txt) / 2, y, f, paint(0x88000000)); c.restore()
    c.drawString(txt, W / 2 - f.measureText(txt) / 2, y, f, paint(col))
ct("38 Jahre", 560, 170)
f = font(96, "Black"); txt = "in 14 Tagen ersetzt."; w = f.measureText(txt) + 60
c.drawRoundRect(skia.Rect.MakeXYWH(W / 2 - w / 2, 620, w, 140), 20, 20, paint(RED))
c.drawString(txt, W / 2 - f.measureText(txt) / 2, 725, f, paint(0xFFFFFFFF))
ct("Die Geschichte von Peter.", 860, 56, "Bold")
a = np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3]
Image.fromarray(a).save(os.path.join(ROOT, "deliveries", "hamsterrad-08-peter-cover.png"))
