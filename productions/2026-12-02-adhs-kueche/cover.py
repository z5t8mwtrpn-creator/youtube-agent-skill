"""Cover (separates Bild). .venv/bin/python productions/2026-12-02-adhs-kueche/cover.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np, skia
from PIL import Image
from clean import *
s = skia.Surface(W, H); c = s.getCanvas(); background(c)
def ct(txt, y, size, weight="Black", col=INK):
    f = font(size, weight); c.drawString(txt, W / 2 - f.measureText(txt) / 2, y, f, paint(col))
ct("In der Küche.", 480, 120)
ct("Keine Ahnung,", 640, 120)
f = font(150, "Black"); w = f.measureText("WARUM.") + 80
c.drawRect(skia.Rect.MakeXYWH(W / 2 - w / 2, 690, w, 180), paint(INK))
ct("WARUM.", 835, 150, "Black", 0xFFFFFFFF)
NOTE = 0xFFFFF1A8
c.save(); c.translate(W / 2, 1220); c.rotate(-4)
r = skia.Rect.MakeXYWH(-260, -215, 520, 430); soft_shadow(c, r, 10, 0.2, 26, 34)
c.drawRoundRect(r, 10, 10, paint(NOTE)); c.drawRect(skia.Rect.MakeXYWH(-95, -237, 190, 52), paint(0x55FFFFFF))
fn = font(70, "Bold")
for i, ln in enumerate(("Wasser", "holen")):
    c.drawString(ln, -fn.measureText(ln) / 2, -20 + i * 90, fn, paint(INK))
c.restore()
f = font(280, "Black"); c.drawString("?", 800, 1180, f, paint(RED))
ct("Das ist dein Arbeitsgedächtnis.", 1620, 54, "SemiBold", SOFT)
a = np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3]
Image.fromarray(a).save(os.path.join(ROOT, "deliveries", "adhs-02-kueche-cover.png"))
