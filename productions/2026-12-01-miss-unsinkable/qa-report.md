# QA — Miss Unsinkable

- PASS · resolution · 1080x1920, expected 1080x1920
- PASS · frame rate · 30.00 fps
- PASS · video codec · h264 / yuv420p (want h264 / yuv420p)
- PASS · duration · 46.5s, allowed 15-180s
- PASS · audio codec · aac 48000 Hz
- PASS · a/v length · audio 46.53s vs video 46.53s
- PASS · black frames · none > 0.5s
- PASS · frozen frames · none > 2.0s
- PASS · silence gaps · none > 1.5s
- PASS · loudness · -14.3 LUFS, target -14.0±2.0
- PASS · true peak · -1.8 dBTP, max -1.0
- PASS · pronunciation round-trip · WER 4.2% (max 15%); misheard: jessop→jessup, nineteen→∅, eleven→1911, sixteen→16, one→i
- PASS · visual check · 19 frames from the final file; fixed: caption groups across sentences, triptych years over captions/label, collapsed word spacing
- PASS · facts · research.md, every line sourced
- **NOT CHECKED · human listen** — voice chosen by ASR (take 1: 0 % WER alone); remaining ASR diffs are spelling only (1911, 16, "World War I", Jessup/Jessop)

Found and fixed in the mix: a whoosh/impact right after "mine" made the ASR hear "mind" → sfx.py now keeps all effects out of words; a slow final limiter let AAC overshoot to +1.8 dBTP → fast limiter before loudnorm.
