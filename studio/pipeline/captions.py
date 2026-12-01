"""captions.py - short caption chunks from timings.json, drawn burned-in and written as SRT."""
from PIL import ImageDraw
import mapkit as mk

F_CAP = None


def caption_chunks(timings, max_words=4, max_chars=22):
    """Split each sentence into chunks of <= max_words; time them by character share."""
    out = []
    for seg in timings["segments"]:
        for s in seg["sentences"]:
            words = s["text"].split()
            groups, cur = [], []
            for w in words:  # greedy: at most max_words and about max_chars per chunk
                if cur and (len(cur) >= max_words or len(" ".join(cur + [w])) > max_chars):
                    groups.append(cur); cur = []
                cur.append(w)
            groups.append(cur)
            if len(groups) > 1 and len(groups[-1]) == 1 and len(" ".join(groups[-2] + groups[-1])) <= max_chars + 6:
                last = groups.pop(); groups[-1] += last  # no orphan last word
            total = sum(len(" ".join(g)) for g in groups)
            t = s["start"]
            for g in groups:
                txt = " ".join(g)
                d = (s["end"] - s["start"]) * len(txt) / total
                out.append({"start": t, "end": t + d, "text": txt})
                t += d
    return out


def draw_caption(img, chunks, t, y=1330, max_w=900):
    global F_CAP
    if F_CAP is None:
        F_CAP = mk.font(70, "Black")
    c = next((c for c in chunks if c["start"] <= t < c["end"]), None)
    if not c:
        return
    d = ImageDraw.Draw(img)
    fnt, text = F_CAP, c["text"]
    while d.textlength(text, font=fnt) > max_w and fnt.size > 40:
        fnt = mk.font(fnt.size - 4, "Black")
    d.text((540, y), text, font=fnt, fill="#ffffff", anchor="mm", stroke_width=10, stroke_fill="#000000")


def write_srt(chunks, path):
    def ts(x):
        h, r = divmod(x, 3600); m, s = divmod(r, 60)
        return f"{int(h):02}:{int(m):02}:{int(s):02},{int(round((s - int(s)) * 1000)):03}"
    with open(path, "w", encoding="utf-8") as f:
        for i, c in enumerate(chunks, 1):
            f.write(f"{i}\n{ts(c['start'])} --> {ts(c['end'])}\n{c['text']}\n\n")
