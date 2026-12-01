# The studio

Instance of `/yt-studio` for this channel: English true stories. Memory: `config.md`, `niche.md`,
`history.md`, `ideas.md`, `learnings.md` (old German map files are kept for reference).

## Make the next Short
1. Pick from `ideas.md`, check `history.md`, research → `productions/<date>-<slug>/research.md`.
2. Script ≈110–130 words → `script.txt`. ElevenLabs voice (config.md), 2 takes.
3. Images: real public-domain photos (Commons) + 4–6 AI reconstructions (9:16 node), 4 variants each.
4. `words.py` on each take → keep the take with the lowest WER → `audio/<take>.words.json`.
5. `scenes.json` (word-anchored scenes) → `story.py --preview …` → look at the frames.
6. `story.py` → `sfx.py` → `music.py` → `mix.py … sfx.wav` → `transcribe.py` → `qa.py`.
7. Contact sheet of the final file, `package.md` (title.py), `qa-report.md`, update memory, commit.

| Tool | Purpose |
| --- | --- |
| `pipeline/story.py` | story renderer: Ken Burns, shake, flash, grain, word-by-word captions, labels |
| `pipeline/words.py` | word timestamps + WER for a voice take |
| `pipeline/sfx.py` | whooshes / impacts / rumble, never on top of a word |
| `pipeline/music.py` | synthesised music bed |
| `pipeline/mix.py` | voice + music + sfx, ducking, limiter, −14 LUFS |
| `pipeline/transcribe.py` | ASR of the final file for the round-trip check |
| `pipeline/mapkit.py`, `tts.py`, `captions.py` | old map/Piper pipeline (Short #1) |
