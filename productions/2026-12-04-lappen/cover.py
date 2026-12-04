"""Cover. .venv/bin/python productions/2026-12-04-lappen/cover.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np, skia
from PIL import Image
from clean import *
s = skia.Surface(W, H); c = s.getCanvas()
im = skia.Image.open(os.path.join(HERE, "assets", "gesicht.jpg"))
c.drawImageRect(im, skia.Rect.MakeWH(W, H), skia.SamplingOptions(skia.FilterMode.kLinear))
g = skia.GradientShader.MakeLinear([(0, 0), (0, 1150)], [0xD0000000, 0x00000000])
c.drawRect(skia.Rect.MakeWH(W, 1150), skia.Paint(Shader=g))
def ct(txt, y, size, weight="Black", col=0xFFFFFFFF):
    f = font(size, weight); c.save(); c.translate(3, 5)
    c.drawString(txt, W / 2 - f.measureText(txt) / 2, y, f, paint(0x88000000)); c.restore()
    c.drawString(txt, W / 2 - f.measureText(txt) / 2, y, f, paint(col))
ct("Hör mir zu,", 400, 96); ct("du Lappen.", 510, 110)
f = font(66, "Black"); txt = "Du bist mehr wert als 18 €."; w = f.measureText(txt) + 60
c.drawRoundRect(skia.Rect.MakeXYWH(W / 2 - w / 2, 580, w, 135), 20, 20, paint(RED))
c.drawString(txt, W / 2 - f.measureText(txt) / 2, 680, f, paint(0xFFFFFFFF))
ct("Das Schlimmste kommt am Ende.", 820, 52, "Bold")
a = np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3]
Image.fromarray(a).save(os.path.join(ROOT, "deliveries", "hamsterrad-10-lappen-cover.png"))
