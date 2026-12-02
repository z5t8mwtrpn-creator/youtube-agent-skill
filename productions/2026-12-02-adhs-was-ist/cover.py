"""Cover (separates Bild). .venv/bin/python productions/2026-12-02-adhs-was-ist/cover.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np, skia
from PIL import Image
from clean import *
s = skia.Surface(W, H); c = s.getCanvas(); background(c)
def ct(txt, y, size, weight="Black", col=INK):
    f = font(size, weight); c.drawString(txt, W / 2 - f.measureText(txt) / 2, y, f, paint(col))
ct("25 JAHRE", 520, 160)
ct("dachte ich, ich bin", 650, 84, "Medium")
c.save(); c.translate(W / 2, 860); c.rotate(-6)
f = font(170, "Black"); w = f.measureText("FAUL.") + 90
c.drawRoundRect(skia.Rect.MakeXYWH(-w / 2, -130, w, 220), 30, 30, paint(RED, stroke=16))
c.drawString("FAUL.", -f.measureText("FAUL.") / 2, 50, f, paint(RED)); c.restore()
hp = head_path(0.58, 540 - 580 * 0.58, 1360 - 540 * 0.58); c.drawPath(hp, paint(INK))
c.save(); c.clipPath(hp, doAntiAlias=True)
c.drawPath(smooth_path(scribble_pts(540 - 25, 1360 - 75, 150, seed=7)), paint(0xFFFFFFFF, stroke=12)); c.restore()
ct("Bis ich verstanden hab, was ADHS ist.", 1640, 52, "SemiBold", SOFT)
a = np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3]
Image.fromarray(a).save(os.path.join(ROOT, "deliveries", "adhs-01-was-ist-adhs-cover.png"))
