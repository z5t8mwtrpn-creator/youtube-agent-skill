"""Cover. .venv/bin/python productions/2026-12-03-wochen/cover.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np, skia, random
from PIL import Image
from clean import *
s = skia.Surface(W, H); c = s.getCanvas(); background(c)
def ct(txt, y, size, weight="Black", col=INK):
    f = font(size, weight); c.drawString(txt, W / 2 - f.measureText(txt) / 2, y, f, paint(col))
ct("Du hast ungefähr", 330, 84, "Bold")
f = font(170, "Black"); w = f.measureText("4.000") + 80
c.drawRect(skia.Rect.MakeXYWH(W / 2 - w / 2, 370, w, 200), paint(INK))
ct("4.000", 525, 170, "Black", 0xFFFFFFFF)
ct("Wochen. Diese ist eine davon.", 660, 58, "Bold", SOFT)
cols, rows, cell = 52, 60, 16; x0 = W / 2 - cols * cell / 2; y0 = 740
for i in range(cols * rows):
    r, ci = divmod(i, cols)
    col = BLUE if i < 780 else (0xFF3A3A3C if i < 2340 else 0xFFD8D8DE)
    c.drawRect(skia.Rect.MakeXYWH(x0 + ci * cell, y0 + r * cell, cell - 3, cell - 3), paint(col))
r, ci = divmod(1530, cols); cx, cy = x0 + ci * cell + 6, y0 + r * cell + 6
c.drawCircle(cx, cy, 40, paint(RED, alpha=0.3)); c.drawRect(skia.Rect.MakeXYWH(cx - 11, cy - 11, 22, 22), paint(RED))
a = np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3]
Image.fromarray(a).save(os.path.join(ROOT, "deliveries", "hamsterrad-07-wochen-cover.png"))
