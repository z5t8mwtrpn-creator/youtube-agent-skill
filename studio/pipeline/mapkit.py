"""mapkit.py - the studio's map engine: pre-rendered Mercator map layers plus a moving camera.

A *Base* is a large map image of one region (rendered once with Basemap, GSHHS full resolution),
with optional extra layers in the same pixel space (borders, masks). A *camera* is a centre in
lon/lat plus a frame width in metres of spherical Mercator. Frames are cut from the base with a
float crop box and resized to the output size, so zooms and pans are smooth and fast on a CPU.

Data: GSHHS / WDB via basemap-data-hires (LGPL-3.0). Fonts: Inter (SIL OFL).
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

R = 6370997.0  # Basemap's default sphere
STYLE = {
    "ocean": "#0b1626", "land": "#18263a", "lake": "#2f78b5", "coast": "#9cc6ea",
    "border": "#f2c14e", "text": "#ffffff", "accent": "#f2c14e",
    "de": "#e8e8e8", "at": "#e5484d", "ch": "#ff7a59",
}
FONT_DIR = "/usr/share/fonts/opentype/inter"


def font(size, weight="Black"):
    return ImageFont.truetype(os.path.join(FONT_DIR, f"InterDisplay-{weight}.otf"), size)


def merc(lon, lat):
    return R * math.radians(lon), R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


class Base:
    def __init__(self, lon0, lat0, lon1, lat1, px_per_deg, resolution="f", cache=None):
        self.x0, self.y0 = merc(lon0, lat0)
        self.x1, self.y1 = merc(lon1, lat1)
        self.W = int((lon1 - lon0) * px_per_deg)
        self.H = int(self.W * (self.y1 - self.y0) / (self.x1 - self.x0))
        self.bbox = (lon0, lat0, lon1, lat1)
        self.res, self.cache = resolution, cache
        self.layers = {}
        self._render()

    # ---- rendering -------------------------------------------------------------------------
    def _fig(self):
        import matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from mpl_toolkits.basemap import Basemap
        dpi = 100
        fig = plt.figure(figsize=(self.W / dpi, self.H / dpi), dpi=dpi)
        ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
        lon0, lat0, lon1, lat1 = self.bbox
        m = Basemap(projection="merc", llcrnrlon=lon0, llcrnrlat=lat0, urcrnrlon=lon1, urcrnrlat=lat1,
                    resolution=self.res, ax=ax)
        return plt, fig, m

    def _save(self, plt, fig, transparent=False):
        fig.canvas.draw()
        img = Image.frombuffer("RGBA", fig.canvas.get_width_height(), fig.canvas.buffer_rgba()).copy()
        plt.close(fig)
        return img if transparent else img.convert("RGB")

    def _render(self):
        if self.cache and os.path.exists(self.cache + ".base.png"):
            self.img = Image.open(self.cache + ".base.png").convert("RGB")
            self.layers["borders"] = Image.open(self.cache + ".borders.png")
            self.layers["lake"] = Image.open(self.cache + ".lake.png")
            return
        plt, fig, m = self._fig()
        m.drawmapboundary(fill_color=STYLE["ocean"], linewidth=0)
        m.fillcontinents(color=STYLE["land"], lake_color=STYLE["lake"])
        m.drawcoastlines(color=STYLE["coast"], linewidth=max(0.4, self.W / 6000))
        self.img = self._save(plt, fig)

        plt, fig, m = self._fig()
        fig.patch.set_alpha(0)
        m.drawcountries(color=STYLE["border"], linewidth=max(1.2, self.W / 1500))
        self.layers["borders"] = self._save(plt, fig, transparent=True)

        arr = np.asarray(self.img).astype(int)
        lake = np.array([int(STYLE["lake"][i:i + 2], 16) for i in (1, 3, 5)])
        mask = (np.abs(arr - lake).sum(axis=2) < 40).astype(np.uint8) * 255
        self.layers["lake"] = Image.fromarray(mask, "L")
        if self.cache:
            self.img.save(self.cache + ".base.png")
            self.layers["borders"].save(self.cache + ".borders.png")
            self.layers["lake"].save(self.cache + ".lake.png")

    # ---- geometry --------------------------------------------------------------------------
    def px(self, lon, lat):
        x, y = merc(lon, lat)
        return ((x - self.x0) / (self.x1 - self.x0) * self.W, (self.y1 - y) / (self.y1 - self.y0) * self.H)

    def poly_mask(self, lonlat, within="lake"):
        m = Image.new("L", (self.W, self.H), 0)
        ImageDraw.Draw(m).polygon([self.px(*p) for p in lonlat], fill=255)
        if within:
            m = Image.fromarray(np.minimum(np.asarray(m), np.asarray(self.layers[within])), "L")
        return m

    def covers(self, cam, size):
        x0, y0, x1, y1 = self.box(cam, size)
        return x0 >= 0 and y0 >= 0 and x1 <= self.W and y1 <= self.H

    def box(self, cam, size):
        lon, lat, width_m = cam
        cx, cy = self.px(lon, lat)
        w = width_m / (self.x1 - self.x0) * self.W
        h = w * size[1] / size[0]
        return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)

    def view(self, cam, size, layer=None):
        src = self.img if layer is None else (self.layers[layer] if isinstance(layer, str) else layer)
        return src.resize(size, Image.BICUBIC, box=self.box(cam, size))


class Camera:
    """Maps lon/lat to output pixels for a given camera, for drawing overlays."""

    def __init__(self, cam, size):
        self.lon, self.lat, self.w = cam
        self.size = size
        self.cx, self.cy = merc(self.lon, self.lat)

    def __call__(self, lon, lat):
        x, y = merc(lon, lat)
        s = self.size[0] / self.w
        return (self.size[0] / 2 + (x - self.cx) * s, self.size[1] / 2 - (y - self.cy) * s)


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def lerp_cam(a, b, t):
    t = ease(t)
    # zoom in log space so it feels constant-speed
    w = math.exp(math.log(a[2]) + (math.log(b[2]) - math.log(a[2])) * t)
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, w)


def text_box(draw, xy, text, fnt, fill="#ffffff", stroke=8, anchor="mm", stroke_fill="#000000"):
    draw.text(xy, text, font=fnt, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill)


def pill(img, xy, text, fnt, bg, fg="#0b1626", pad=(28, 14), alpha=1.0):
    d = ImageDraw.Draw(img)
    l, t, r, b = d.textbbox(xy, text, font=fnt, anchor="mm")
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle((l - pad[0], t - pad[1], r + pad[0], b + pad[1]), radius=(b - t) // 2 + pad[1],
                         fill=bg)
    ld.text(xy, text, font=fnt, fill=fg, anchor="mm")
    if alpha < 1:
        a = layer.getchannel("A").point(lambda v: int(v * alpha))
        layer.putalpha(a)
    img.alpha_composite(layer)


def glow(img, radius=6):
    return img.filter(ImageFilter.GaussianBlur(radius))
