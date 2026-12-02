"""Cover. .venv/bin/python productions/2026-12-02-adhs-bodydouble/cover.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np, skia
from PIL import Image
from clean import *
s = skia.Surface(W, H); c = s.getCanvas()
im = skia.Image.open(os.path.join(HERE, "assets", "abwasch.jpg")); sc = max(W / im.width(), H / im.height())
c.drawImageRect(im, skia.Rect.MakeXYWH(W / 2 - im.width() * sc / 2, H / 2 - im.height() * sc / 2, im.width() * sc, im.height() * sc), skia.SamplingOptions(skia.FilterMode.kLinear))
c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 300), (0, 1100)], [0xB0000000, 0x30000000])))
def ct(txt, y, size, weight="Black", col=0xFFFFFFFF):
    f = font(size, weight); x = W / 2 - f.measureText(txt) / 2
    c.drawString(txt, x + 3, y + 5, f, paint(0x88000000)); c.drawString(txt, x, y, f, paint(col))
ct("Allein: 3 Stunden nichts.", 540, 78, "Bold")
ct("Mit jemandem im Raum:", 660, 78, "Bold")
f = font(120, "Black"); w = f.measureText("ALLES SAUBER.") + 80
c.drawRect(skia.Rect.MakeXYWH(W / 2 - w / 2, 710, w, 160), paint(GREEN))
ct("ALLES SAUBER.", 835, 120)
ct("Der ADHS-Trick: Body Doubling", 960, 52, "SemiBold")
a = np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3]
Image.fromarray(a).save(os.path.join(ROOT, "deliveries", "adhs-06-bodydoubling-cover.png"))
