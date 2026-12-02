"""Cover. .venv/bin/python productions/2026-12-02-hamsterrad/cover.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np, skia
from PIL import Image
from clean import *
s = skia.Surface(W, H); c = s.getCanvas()
im = skia.Image.open(os.path.join(HERE, "assets", "berge.png")); sc = max(W / im.width(), H / im.height())
c.drawImageRect(im, skia.Rect.MakeXYWH(W / 2 - im.width() * sc / 2, H / 2 - im.height() * sc / 2, im.width() * sc, im.height() * sc), skia.SamplingOptions(skia.FilterMode.kLinear))
c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 200), (0, 1100)], [0xB0000000, 0x10000000])))
def ct(txt, y, size, weight="Black", col=0xFFFFFFFF):
    f = font(size, weight); x = W / 2 - f.measureText(txt) / 2
    c.drawString(txt, x + 3, y + 5, f, paint(0x88000000)); c.drawString(txt, x, y, f, paint(col))
ct("45 Jahre arbeiten.", 520, 104)
ct("Für einen", 660, 104)
f = font(130, "Black"); w = f.measureText("DIENSTAG.") + 80
c.drawRect(skia.Rect.MakeXYWH(W / 2 - w / 2, 705, w, 170), paint(0xFFFFFFFF))
c.drawString("DIENSTAG.", W / 2 - f.measureText("DIENSTAG.") / 2, 840, f, paint(INK))
ct("frei mit 67.", 1000, 90, "Bold")
a = np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3]
Image.fromarray(a).save(os.path.join(ROOT, "deliveries", "hamsterrad-test-cover.png"))
