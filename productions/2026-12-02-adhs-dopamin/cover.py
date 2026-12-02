"""Cover. .venv/bin/python productions/2026-12-02-adhs-dopamin/cover.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np, skia
from PIL import Image
from clean import *
s = skia.Surface(W, H); c = s.getCanvas(); background(c)
def ct(txt, y, size, weight="Black", col=INK):
    f = font(size, weight); c.drawString(txt, W / 2 - f.measureText(txt) / 2, y, f, paint(col))
ct("Dopamin ist", 480, 120)
ct("NICHT dein", 630, 120, "Black", RED)
f = font(120, "Black"); w = f.measureText("Glückshormon.") + 70
c.drawRect(skia.Rect.MakeXYWH(W / 2 - w / 2, 680, w, 160), paint(INK))
ct("Glückshormon.", 805, 120, "Black", 0xFFFFFFFF)
c.drawCircle(540, 1230, 220, paint(0xFF8E1C17)); c.drawCircle(540, 1208, 220, paint(RED))
f = font(95, "Black"); c.drawString("LOS", 540 - f.measureText("LOS") / 2, 1240, f, paint(0xFFFFFFFF))
ct("Was es wirklich macht (und was ADHS damit zu tun hat)", 1600, 38, "SemiBold", SOFT)
a = np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3]
Image.fromarray(a).save(os.path.join(ROOT, "deliveries", "adhs-03-dopamin-cover.png"))
