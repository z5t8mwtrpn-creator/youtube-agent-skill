"""align.py - map caption lines onto real voice timestamps.

The voice reads a *spoken* script ("achteinhalb Millionen") while captions show the *display* text
("8,5 Millionen"), and Whisper writes numbers its own way. Both sides are normalised to words
(numbers spelled out, see qa.norm_words), aligned with an edit-distance path, and each line gets the
start of its first matched word and the end of its last.

    from align import line_times
    times = line_times(spoken_lines, asr_words, lang="de")   # [(start, end), ...]
"""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                                "skills", "yt-studio"))
from qa import norm_words  # noqa: E402


def _tokens(words, lang):
    toks, owner = [], []
    for i, w in enumerate(words):
        for tok in norm_words(w, lang=lang):
            toks.append(tok); owner.append(i)
    return toks, owner


def line_times(spoken_lines, asr_words, lang="de"):
    ref_words, ref_line = [], []
    for li, line in enumerate(spoken_lines):
        for w in line.split():
            ref_words.append(w); ref_line.append(li)
    rt, rown = _tokens(ref_words, lang)
    ht, hown = _tokens([w["w"] for w in asr_words], lang)
    n, m = len(rt), len(ht)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (rt[i - 1] != ht[j - 1]))
    match = {}  # ref token -> hyp token (diagonal steps)
    i, j = n, m
    while i > 0 and j > 0:
        if d[i][j] == d[i - 1][j - 1] + (rt[i - 1] != ht[j - 1]):
            match[i - 1] = j - 1; i, j = i - 1, j - 1
        elif d[i][j] == d[i - 1][j] + 1:
            i -= 1
        else:
            j -= 1
    out = []
    for li in range(len(spoken_lines)):
        toks = [k for k in range(n) if ref_line[rown[k]] == li and k in match]
        if toks:
            a = asr_words[hown[match[toks[0]]]]["start"]; b = asr_words[hown[match[toks[-1]]]]["end"]
        else:
            a = b = None
        out.append([a, b])
    # fill gaps from neighbours
    for li, (a, b) in enumerate(out):
        if a is None:
            prev = out[li - 1][1] if li else 0.0
            nxt = next((x[0] for x in out[li + 1:] if x[0] is not None), prev + 1.0)
            out[li] = [prev + 0.05, nxt - 0.05]
    return [tuple(x) for x in out]
