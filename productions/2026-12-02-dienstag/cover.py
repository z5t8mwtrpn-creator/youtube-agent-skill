"""Cover. .venv/bin/python productions/2026-12-02-dienstag/cover.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np, skia
from PIL import Image
from clean import *
s = skia.Surface(W, H); c = s.getCanvas()
im = skia.Image.open(os.path.join(HERE, "assets", "strand.jpg")); sc = max(W / im.width(), H / im.height())
c.drawImageRect(im, skia.Rect.MakeXYWH(W / 2 - im.width() * sc / 2, H / 2 - im.height() * sc / 2, im.width() * sc, im.height() * sc), skia.SamplingOptions(skia.FilterMode.kLinear))
c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 300), (0, 1100)], [0x90000000, 0x10000000])))
def ct(txt, y, size, weight="Black", col=0xFFFFFFFF):
    f = font(size, weight); x = W / 2 - f.measureText(txt) / 2
    c.drawString(txt, x + 3, y + 5, f, paint(0x88000000)); c.drawString(txt, x, y, f, paint(col))
avatar(c, 150, 560, 50)
c.drawString("Jonas · Dienstag, 10:00", 230, 510, font(38, "SemiBold"), paint(0xFFFFFFFF))
f = font(52, "Medium"); msg = "Bro, ich fahr ans Meer. Mit?"; w = f.measureText(msg) + 80
r = skia.Rect.MakeXYWH(220, 535, w, 120); c.drawRoundRect(r, 60, 60, paint(0xFFE5E5EA))
c.drawString(msg, 260, 612, f, paint(INK))
f2 = font(140, "Black"); w2 = f2.measureText("MUSS ARBEITEN.") * 0 
ct("Ich:", 820, 90, "Bold")
f3 = font(96, "Black"); w3 = f3.measureText("MUSS ARBEITEN.") + 70
c.drawRect(skia.Rect.MakeXYWH(W / 2 - w3 / 2, 860, w3, 150), paint(RED))
ct("MUSS ARBEITEN.", 968, 96)
a = np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3]
Image.fromarray(a).save(os.path.join(ROOT, "deliveries", "hamsterrad-05-dienstag-cover.png"))
