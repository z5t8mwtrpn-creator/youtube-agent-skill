#!/usr/bin/env python3
"""Still examples for the 'clean UI kinetic typography' style (no video). Own script, own content.

    .venv/bin/python productions/style-clean-examples/examples.py
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "studio", "pipeline"))
import numpy as np  # noqa: E402
import skia  # noqa: E402
from PIL import Image  # noqa: E402
from clean import *  # noqa: E402,F401,F403

OUT = os.path.join(HERE, "frames")
os.makedirs(OUT, exist_ok=True)


def save(arr_or_surface, name):
    if isinstance(arr_or_surface, np.ndarray):
        a = arr_or_surface
    else:
        a = np.asarray(arr_or_surface.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))
    Image.fromarray(a[..., :3]).save(os.path.join(OUT, name))


def scene_hook(c, t):
    background(c)
    words_line(c, W / 2, 760, [("Du", 0.0, "Regular", None), ("arbeitest", 0.2, "Regular", None)], t, size=84)
    words_line(c, W / 2, 880, [("dein", 0.45, "Regular", None), ("ganzes", 0.6, "Regular", None),
                               ("Leben", 0.8, "Bold", "box")], t, size=84)
    words_line(c, W / 2, 1000, [("für", 1.1, "Regular", None), ("das", 1.22, "Regular", None),
                                ("Wochenende.", 1.38, "Bold", None)], t, size=84)


def scene_clock(c, t):
    background(c)
    words_line(c, W / 2, 520, [("Montag.", 0.0, "Regular", None), ("Wieder.", 0.3, "Bold", None)], t, size=72)
    day_picker(c, W / 2, 720, active=0)
    big_clock(c, W / 2, 1060, 6, 30)


def scene_salary(c, t):
    background(c)
    words_line(c, W / 2, 470, [("Am", 0.0, "Regular", None), ("3.", 0.15, "Bold", None), ("ist", 0.3, "Regular", None),
                               ("alles", 0.42, "Regular", None), ("weg.", 0.55, "Bold", None)], t, size=72)
    notification(c, 90, 640, 900, "BANK · jetzt", "Gehalt eingegangen", "+ 2.143,18 €", GREEN, "€")
    notification(c, 90, 840, 900, "BANK · jetzt", "Miete", "− 1.050,00 €", RED, "€")
    notification(c, 90, 1040, 900, "BANK · jetzt", "Handyvertrag", "− 39,99 €", RED, "€")


def scene_chat(c, t):
    background(c)
    chat_bubble(c, 80, 420, "Chef", "Kannst du Samstag kurz rein?", t, 0.0)
    words_line(c, W / 2, 860, [("Und", 0.6, "Regular", None), ("du", 0.7, "Regular", None),
                               ("schreibst:", 0.82, "Bold", None)], t, size=72)
    input_field(c, 70, 1000, 940, "Klar, kein Problem.", t, 1.2, cps=10)


def scene_end(c, t):
    background(c)
    words_line(c, W / 2, 760, [("Mit", 0.0, "Regular", None), ("67", 0.15, "Bold", "box"), ("hast", 0.35, "Regular", None),
                               ("du", 0.45, "Regular", None), ("Zeit.", 0.55, "Regular", None)], t, size=76)
    words_line(c, W / 2, 890, [("Aber", 0.9, "Regular", None), ("wofür", 1.05, "Bold", None)], t, size=92)
    words_line(c, W / 2, 1000, [("eigentlich?", 1.2, "Bold", None)], t, size=92)
    chevrons(c, W / 2, 1090, t, red_from=1.6)


ZOOM = {"scene_hook": 1.16, "scene_clock": 1.3, "scene_salary": 1.12, "scene_chat": 1.08, "scene_end": 1.22}


def zoomed(fn):
    """9:16 needs everything ~1.3x bigger than the 16:9 reference; scale around the visual centre."""
    def inner(c, t):
        background(c)
        z = ZOOM.get(fn.__name__, 1.0)
        c.save(); c.translate(W / 2, 980); c.scale(z, z); c.translate(-W / 2, -800)
        fn(c, t)
        c.restore()
    return inner


def render(fn, t):
    s = skia.Surface(W, H); zoomed(fn)(s.getCanvas(), t); return s


# 1-5: settled frames (one per scene)
save(render(scene_hook, 3.0), "1_hook.png")
save(render(scene_clock, 3.0), "2_montag.png")
save(render(scene_salary, 3.0), "3_gehalt.png")
save(render(scene_chat, 2.5), "4_chat_tippen.png")
save(render(scene_end, 3.0), "6_ende.png")


# 5: a whip transition caught mid-motion (chat slides out left, end scene slides in) with real motion blur
def whip_draw(cc, tt, off):
    cc.save(); cc.translate(-W * off, 0); zoomed(scene_chat)(cc, 2.5); cc.restore()
    cc.save(); cc.translate(W * (1 - off), 0); zoomed(scene_end)(cc, 0.05); cc.restore()


save(whip(whip_draw, 0.5, 0.5, dur=0.28, samples=32), "5_uebergang.png")

# animation strip: how a line builds up word by word (blur-in + rise), 5 moments 0.1 s apart
strip = []
for k, tt in enumerate((0.25, 0.55, 0.85, 1.2, 1.55)):
    a = np.asarray(render(scene_hook, tt).makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[700:1300, :, :3]
    strip.append(a)
Image.fromarray(np.vstack(strip)).save(os.path.join(OUT, "0_wort_fuer_wort.png"))
print("frames in", OUT)
