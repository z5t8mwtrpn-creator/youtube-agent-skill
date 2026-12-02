"""Cover (separates Bild, nicht im Video). .venv/bin/python productions/2026-12-02-adhs-mail/cover.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "studio", "pipeline"))
import numpy as np, skia
from PIL import Image
from clean import *
s = skia.Surface(W, H); c = s.getCanvas(); background(c)
def ct(txt, y, size, weight="Black", col=INK):
    f = font(size, weight); c.drawString(txt, W / 2 - f.measureText(txt) / 2, y, f, paint(col))
ct("3 STUNDEN", 560, 150)
ct("für eine", 700, 120, "Medium")
f = font(190, "Black"); w = f.measureText("MAIL.") + 80
c.drawRect(skia.Rect.MakeXYWH(W / 2 - w / 2, 745, w, 215), paint(INK))
ct("MAIL.", 920, 190, "Black", 0xFFFFFFFF)
# Mail-Karte mit roter Uhr
r = card(c, 140, 1060, 800, 330, r=40)
c.drawString("Neue E-Mail", 190, 1130, font(40, "SemiBold"), paint(INK))
t = "12:04"; ft = font(44, "Bold"); c.drawString(t, 890 - ft.measureText(t), 1130, ft, paint(RED))
c.drawLine(190, 1165, 890, 1165, paint(LINE, stroke=3))
c.drawString("An:  chef@firma.de", 190, 1225, font(34), paint(SOFT))
c.drawString("Hallo Herr Weber,", 190, 1300, font(38), paint(INK))
c.drawRect(skia.Rect.MakeXYWH(190 + font(38).measureText("Hallo Herr Weber,") + 8, 1268, 18, 40), paint(INK))
ct("Und nein, ich bin nicht faul.", 1520, 58, "SemiBold", SOFT)
a = np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[..., :3]
Image.fromarray(a).save(os.path.join(ROOT, "deliveries", "adhs-mail-test-cover.png"))
