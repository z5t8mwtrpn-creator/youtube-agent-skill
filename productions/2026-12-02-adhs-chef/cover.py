"""Cover. .venv/bin/python productions/2026-12-02-adhs-chef/cover.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np, skia
from PIL import Image
from clean import *
s = skia.Surface(W, H); c = s.getCanvas(); background(c)
def ct(txt, y, size, weight="Black", col=INK):
    f = font(size, weight); c.drawString(txt, W / 2 - f.measureText(txt) / 2, y, f, paint(col))
avatar(c, 150, 600, 60)
c.drawString("Chef · jetzt", 240, 545, font(44, "SemiBold"), paint(SOFT))
f = font(52, "Medium"); w = f.measureText("Kannst du kurz kommen?") + 100
r = skia.Rect.MakeXYWH(230, 575, w, 130); soft_shadow(c, r, 70, 0.15, 16, 26)
c.drawRoundRect(r, 70, 70, paint(0xFFE5E5EA)); c.drawString("Kannst du kurz kommen?", 280, 658, f, paint(INK))
ct("Mein Kopf:", 960, 96, "Bold")
f = font(120, "Black"); w = f.measureText("KÜNDIGUNG.") + 80
c.drawRect(skia.Rect.MakeXYWH(W / 2 - w / 2, 1010, w, 180), paint(RED))
ct("KÜNDIGUNG.", 1145, 120, "Black", 0xFFFFFFFF)
ct("Warum ADHS-Köpfe so reagieren.", 1460, 54, "SemiBold", SOFT)
a = np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3]
Image.fromarray(a).save(os.path.join(ROOT, "deliveries", "adhs-04-chef-cover.png"))
