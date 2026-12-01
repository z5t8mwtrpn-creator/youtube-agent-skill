#!/usr/bin/env python3
"""story.py - render a true-story Short (1080x1920) from scenes.json + word timestamps.

    .venv/bin/python studio/pipeline/story.py productions/<slug> [--preview 0.5 4 9 ...]

productions/<slug>/scenes.json:
{
  "words": "audio/take1.words.json",
  "tail": 1.2,                                  # seconds of picture after the last word
  "scenes": [
    {"at": 0, "image": "assets/hook_d.png", "fit": "frame", "focus": 0.3, "zoom": [1.0, 1.15],
     "pan": [0, 0], "label": "ai", "stamp": "1912", "flash": [4], "shake": [[34, 36]], "grade": "dawn",
     "title": "MISS UNSINKABLE"},
    {"at": 101, "triptych": [["assets/a.jpg", "OLYMPIC", "1911"], ...], "label": "real"}
  ]
}
"at", "flash" and "shake" are word indices into the words file (scene starts on that word);
flash/shake also take "83e" = the END of word 83, to land an effect after a word instead of on it.
fit: "frame" = image in a 4:5 window over a blurred copy of itself (for 16:9 sources),
     "cover" = fill the whole screen (portraits).
label: "real" -> REAL PHOTO, "ai" -> AI RECONSTRUCTION (always shown: honest by default).

Writes render/video_only.mp4 (or preview PNGs) and render/captions.srt.
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H, FPS = 1080, 1920, 30
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-{}.otf"
GOLD, RED = (255, 196, 0), (230, 57, 70)
WIN_Y, WIN_H = 250, 1350  # the 4:5 picture window for "frame" scenes


def font(size, weight="Black"):
    return ImageFont.truetype(FONT.format(weight), size)


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def cover(img, w, h, focus=0.5):
    s = max(w / img.width, h / img.height)
    im = img.resize((math.ceil(img.width * s), math.ceil(img.height * s)), Image.LANCZOS)
    x = int((im.width - w) * focus)
    y = (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def grade(img, kind):
    if kind == "dawn":
        r, g, b = img.split()
        return Image.merge("RGB", (r.point(lambda v: min(255, v * 1.12 + 10)), g.point(lambda v: v * 1.02 + 4), b))
    if kind == "bw":
        return ImageOps.grayscale(img).convert("RGB")
    return img


class Scene:
    def __init__(self, spec, base):
        self.s = spec
        self.label = spec.get("label")
        if "triptych" in spec:
            self.kind = "triptych"
            self.parts = []
            for path, name, year in spec["triptych"]:
                im = Image.open(os.path.join(base, path)).convert("RGB")
                self.parts.append((cover(im, W, 380, 0.5), name, year))
            return
        self.kind = spec.get("fit", "frame")
        img = grade(Image.open(os.path.join(base, spec["image"])).convert("RGB"), spec.get("grade"))
        self.zoom = spec.get("zoom", [1.0, 1.12])
        self.pan = spec.get("pan", [0, 0])
        zmax = max(self.zoom) * 1.06  # headroom for shake
        if self.kind == "cover":
            self.big = cover(img, int(W * zmax), int(H * zmax), spec.get("focus", 0.5))
            self.bg = None
        else:
            self.big = cover(img, int(W * zmax), int(WIN_H * zmax), spec.get("focus", 0.5))
            bg = cover(img, W, H, 0.5).filter(ImageFilter.GaussianBlur(40))
            self.bg = Image.blend(bg, Image.new("RGB", (W, H), (0, 0, 0)), 0.55)
        self.out_h = H if self.kind == "cover" else WIN_H

    def frame(self, u, shake):
        """u = 0..1 progress through the scene; shake = (dx, dy) pixels."""
        if self.kind == "triptych":
            return None
        z = self.zoom[0] + (self.zoom[1] - self.zoom[0]) * ease(u)
        bw, bh = self.big.size
        cw = bw / (z * 1.06)  # crop width in big-image pixels; 6 % headroom for shake
        ch = cw * self.out_h / W
        cx = bw / 2 + self.pan[0] * u * bw * 0.04 + shake[0]
        cy = bh / 2 + self.pan[1] * u * bh * 0.04 + shake[1]
        box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
        pic = self.big.resize((W, self.out_h), Image.BICUBIC, box=box)
        if self.kind == "cover":
            return pic
        out = self.bg.copy()
        out.paste(pic, (0, WIN_Y))
        return out


class Story:
    def __init__(self, prod):
        self.base = prod
        spec = json.load(open(os.path.join(prod, "scenes.json"), encoding="utf-8"))
        self.words = json.load(open(os.path.join(prod, spec["words"])))["words"]
        self.dur = self.words[-1]["end"] + spec.get("tail", 1.2)
        self.specs = spec["scenes"]
        self.scenes = [Scene(s, prod) for s in self.specs]
        self.starts = [0.0 if s["at"] == 0 else self.words[s["at"]]["start"] - 0.05 for s in self.specs]
        self.flashes = sorted(self.t(i) for s in self.specs for i in s.get("flash", []))
        self.shakes = [(self.t(a), self.t(b, "end")) for s in self.specs for a, b in s.get("shake", [])]
        self.groups, a = [], 0  # caption groups: <= 3 words, never across a sentence or comma
        for k, w in enumerate(self.words):
            if k + 1 - a == 3 or w["w"][-1:] in ".,!?" or k == len(self.words) - 1:
                self.groups.append((a, k + 1)); a = k + 1
        self.vignette = self._vignette()
        self.grain = [np.random.default_rng(i).normal(0, 9, (H // 2, W // 2)).astype(np.int16) for i in range(6)]
        self.f_cap = font(86)
        self.f_lab = font(30, "Bold")
        self.f_stamp = font(150)
        self.f_title = font(118)
        self.f_trip = font(52)

    def t(self, ref, edge="start"):
        """Word reference -> seconds. 12 = start of word 12, "12e" = end of word 12."""
        if isinstance(ref, str) and ref.endswith("e"):
            return self.words[int(ref[:-1])]["end"]
        return self.words[int(ref)][edge]

    def _vignette(self):
        y, x = np.mgrid[0:H, 0:W]
        d = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
        return np.clip(1.0 - 0.45 * np.clip(d - 0.55, 0, 1) ** 1.5, 0, 1)[..., None].astype(np.float32)

    def scene_at(self, t):
        i = max(k for k, s in enumerate(self.starts) if s <= t)
        end = self.starts[i + 1] if i + 1 < len(self.starts) else self.dur
        return i, (t - self.starts[i]) / max(0.01, end - self.starts[i]), t - self.starts[i]

    def shake_at(self, t):
        for a, b in self.shakes:
            if a <= t <= b:
                k = 1 - (t - a) / max(0.01, b - a)
                return (math.sin(t * 91) * 22 * k, math.cos(t * 77) * 16 * k)
        return (0, 0)

    def draw_triptych(self, sc, local, t):
        img = Image.new("RGB", (W, H), (8, 8, 10))
        d = ImageDraw.Draw(img)
        three = [w for w in self.words if w["w"].lower().startswith("three")]
        stamp_t = three[1]["start"] if len(three) > 1 else 1e9
        for k, (pic, name, year) in enumerate(sc.parts):
            y = 250 + k * 400
            a = ease((local - k * 0.18) / 0.35)
            if a <= 0:
                continue
            p = pic if a >= 1 else Image.blend(Image.new("RGB", pic.size), pic, a)
            img.paste(p, (0, y))
            d.text((36, y + 356), name, font=self.f_trip, fill="white", anchor="ls", stroke_width=6, stroke_fill="black")
            if t >= stamp_t + k * 0.25:
                s = 1 + 0.6 * (1 - ease((t - stamp_t - k * 0.25) / 0.18))
                f = font(int(96 * s))
                d.text((W - 40, y + 70), year, font=f, fill=RED, anchor="rm", stroke_width=8, stroke_fill="black")
        return img

    def caption(self, img, t):
        # groups of up to 3 words; the spoken one is gold
        idx = next((i for i, w in enumerate(self.words) if w["start"] <= t < (self.words[i + 1]["start"] if i + 1 < len(self.words) else w["end"] + 0.6)), None)
        if idx is None:
            return
        g0 = next(a for a, b in self.groups if a <= idx < b)
        group = self.words[g0:next(b for a, b in self.groups if a == g0)]
        d = ImageDraw.Draw(img)
        texts = [w["w"].upper().strip(",.") for w in group]
        widths = [d.textlength(x, font=self.f_cap) for x in texts]
        space = 34
        total = sum(widths) + space * (len(texts) - 1)
        f = self.f_cap
        if total > 1000:
            f = font(int(86 * 1000 / total))
            widths = [d.textlength(x, font=f) for x in texts]
            total = sum(widths) + space * (len(texts) - 1)
        x = (W - total) / 2
        for k, (txt, wdt) in enumerate(zip(texts, widths)):
            on = g0 + k == idx
            pop = 1.0
            if on:
                pop = 1 + 0.06 * (1 - ease((t - self.words[idx]["start"]) / 0.12))
            ff = f if pop == 1 else font(int(f.size * pop))
            d.text((x + wdt / 2, 1470), txt, font=ff, anchor="mm", fill=GOLD if on else "white",
                   stroke_width=11, stroke_fill="black")
            x += wdt + space

    def render_frame(self, t):
        i, u, local = self.scene_at(t)
        sc, spec = self.scenes[i], self.specs[i]
        if sc.kind == "triptych":
            img = self.draw_triptych(sc, local, t)
        else:
            img = sc.frame(u, self.shake_at(t))
        # cut punch-in: first 0.12 s slightly bigger
        if local < 0.12 and i > 0:
            k = 1 + 0.06 * (1 - local / 0.12)
            img = img.resize((int(W * k), int(H * k)), Image.BICUBIC).crop(
                (int((W * k - W) / 2), int((H * k - H) / 2), int((W * k - W) / 2) + W, int((H * k - H) / 2) + H))
        d = ImageDraw.Draw(img)
        if spec.get("stamp") and local < 2.2:
            a = ease(local / 0.25)
            d.text((60, 390), spec["stamp"], font=self.f_stamp, anchor="ls",
                   fill=tuple(int(c * a) for c in (255, 255, 255)), stroke_width=8, stroke_fill="black")
        if spec.get("name") and local > 0.3:
            d.text((W / 2, 1640), spec["name"], font=font(54, "ExtraBold"), anchor="mm", fill="white",
                   stroke_width=7, stroke_fill="black")
        if spec.get("title"):
            ts = self.words[spec["title_at"]]["start"] if "title_at" in spec else self.starts[i]
            if t >= ts:
                s = 1 + 0.25 * (1 - ease((t - ts) / 0.25))
                ft = font(int(118 * s))
                for n, line in enumerate(spec["title"].split("\n")):
                    d.text((W / 2, 300 + n * 130), line, font=ft, anchor="mm", fill=GOLD if n else "white",
                           stroke_width=12, stroke_fill="black")
        lab = {"real": "REAL PHOTO", "ai": "AI RECONSTRUCTION"}.get(spec.get("label"))
        if lab:
            l, tp, r, b = d.textbbox((W - 40, 190), lab, font=self.f_lab, anchor="rm")
            d.rounded_rectangle((l - 16, tp - 10, r + 16, b + 10), radius=14, fill=(0, 0, 0))
            d.text((W - 40, 190), lab, font=self.f_lab, anchor="rm", fill=(220, 220, 220))
        self.caption(img, t)
        # flash
        a = np.asarray(img).astype(np.float32)
        for ft in self.flashes:
            if 0 <= t - ft < 0.22:
                k = 1 - (t - ft) / 0.22
                a = a + (255 - a) * 0.85 * k
        a = a * self.vignette
        g = self.grain[int(t * FPS) % len(self.grain)]
        a = a + np.repeat(np.repeat(g, 2, 0), 2, 1)[..., None]
        if t > self.dur - 0.5:  # fade out
            a = a * max(0.0, (self.dur - t) / 0.5)
        return np.clip(a, 0, 255).astype(np.uint8)

    def write_srt(self, path):
        def ts(x):
            h, r = divmod(x, 3600); m, s = divmod(r, 60)
            return f"{int(h):02}:{int(m):02}:{int(s):02},{int((s % 1) * 1000):03}"
        with open(path, "w", encoding="utf-8") as f:
            for n, g0 in enumerate(range(0, len(self.words), 6), 1):
                g = self.words[g0:g0 + 6]
                f.write(f"{n}\n{ts(g[0]['start'])} --> {ts(g[-1]['end'])}\n{' '.join(w['w'] for w in g)}\n\n")


def main():
    prod = sys.argv[1].rstrip("/")
    st = Story(prod)
    out_dir = os.path.join(prod, "render")
    os.makedirs(out_dir, exist_ok=True)
    if len(sys.argv) > 2 and sys.argv[2] == "--preview":
        for s in sys.argv[3:]:
            Image.fromarray(st.render_frame(float(s))).save(os.path.join(out_dir, f"preview_{float(s):05.1f}.png"))
        return
    st.write_srt(os.path.join(out_dir, "final.srt"))
    out = os.path.join(out_dir, "video_only.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-maxrate", "4M",
                           "-bufsize", "8M", "-pix_fmt", "yuv420p", out]  # grain explodes bitrate without a cap, stdin=subprocess.PIPE)
    n = int(st.dur * FPS)
    for k in range(n):
        ff.stdin.write(st.render_frame(k / FPS).tobytes())
        if k % 150 == 0:
            print(f"frame {k}/{n}", file=sys.stderr)
    ff.stdin.close(); ff.wait()
    print(out)


if __name__ == "__main__":
    main()
