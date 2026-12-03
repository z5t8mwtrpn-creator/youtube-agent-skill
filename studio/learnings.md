# Learnings

## 2026-12-01 — niche switch
- Short #1 (German map Short) was judged non-viral by the user, rightly: local topic, weak hook,
  calm visuals, ordinary TTS. Lesson: choose the niche by what people watch, then solve production.
- Ask unambiguous questions. "Voice only" was read as a ban on AI images; the user meant images
  should be made autonomously. When an answer contradicts the task's goal, check instead of complying silently.

## 2026-12-01 — Short #2 "Miss Unsinkable"
- ElevenLabs image nodes default to 16:9 even if the prompt says vertical → set aspect on the node.
  16:9 images work in a 4:5 window over a blurred copy, but true 9:16 would be sharper.
- One of 4 baby images was blocked by ElevenLabs' policy (still charged). Budget for it.
- Wikimedia: API rate-limits (429) and blocks full-size downloads by scripts → use thumburl, swapped
  to upload.wikimedia.org, with pauses.
- ASR round-trip caught a real mix bug: a whoosh + impact right after "mine" turned it into "mind".
  Rule (now in sfx.py): effects never overlap a word; impacts land ≥ 160 ms after the word end.
- Compare like with like: a 4-second clip and the full file transcribe differently; test both the same way.
- A slow final limiter made true peak worse (+1.8 dBTP after AAC). Fast limiter before loudnorm fixed it.
- Visual QA on the final file found 3 more issues (caption groups crossing sentences, triptych years
  over text, collapsed spacing from the word pop). Always look at a contact sheet of the final file.
- Cost: ≈4,400 credits per Short (2 voice takes + 16 images).
- **219 MB file:** per-frame random grain at CRF 18 gave 38 Mbit/s; the user could not save the video.
  Fix: story.py encodes with -crf 23 -maxrate 4M (≈24 MB for 46 s, same look); qa.py now fails
  anything above 12 Mbit/s. I had told the user "5.5 MB" without checking — always read the real size.

## 2026-12-02 — Short #3 "10 kilometers" (stick figures)
- User feedback on #2: no real people, and there was no hook. A spoken first line is not a hook if
  frame 0 is a calm picture. Now: huge number on screen from frame 0, figure already falling.
- Whole video drawn in code (skia + flat.py): 0 image credits, motion every second, 6.7 MB file.
- Captions sit at ~58 % height, so every scene keeps that band free – first previews had graphics under
  the captions in 5 scenes.
- words.py no longer feeds the script to Whisper: it invented a duplicate "twenty-eight".
- qa.py normalises numbers (10,000 = ten thousand, 1972 = nineteen seventy two, km, World War II),
  otherwise number-heavy scripts show 13 % fake WER.
- A loud ElevenLabs take hit +4.3 dBTP: mix.py ends with a 4x-oversampled limiter now.
- ElevenLabs: 6,400 of 121,186 credits used this period (resets 2027-01-01). At ~750 credits per
  stick-figure Short that is ~150 more Shorts.

## 2026-12-03 — TikTok "Was wäre, wenn" (German), "Internet weg" Teil 1
- User: a video I don't believe can go viral should not be shown as done. v1 (code-only scenes) → v2:
  tension hook ("Morgen früh, 7 Uhr: Das Internet ist weg. Für immer."), illustrated 9:16 backgrounds,
  hero with expressions, one short sentence per caption, ~50 s.
- **Hero size must match the room.** Measure against furniture: a bedside table ≈ 300 px = 55 cm, so a
  standing person ≈ 2.2–2.4× stick scale. Put him in the lower third, legs cropped by the frame edge,
  head just under the caption band.
- ElevenLabs image nodes: set aspect 9:16 with creative_update_node, then creative_run_flow_nodes.
- Spoken text ≠ caption text (achteinhalb vs 8,5): align.py maps lines onto Whisper words.
- Run qa.py with .venv python (num2words) for German, else German numbers count as errors.
- Final limiter at 0.6 – the 0.7 one let AAC overshoot to −0.1 dBTP with voice + impacts.
- Don't ask the user for permission at every step; ask only before publishing or big spends.
  The Claude Code auto-mode classifier still blocks credit spending without a clear user message.

## 2026-12-04 — "You're about to sink 11 kilometers" (Mariana Trench, English)
- Concept rule that fixed "boring": personal danger + a number that keeps getting more extreme + a real
  wow-fact at every step + a real (not invented) cliffhanger. The vertical descent fits 9:16 perfectly.
- Transparent sprites (background=transparent on the node) let creatures swim into the shot; ~270–340 credits each.
- Long captions: split per sentence inside a line, timed by character share (no 4-line captions).
- Effects only between words: the cable snap lands right after "...can't go back up."
- Labels attached to moving objects must fade before they reach captions or the HUD.
- Cost: voice 749 + 4 sprites 1,210 = ~1,960 credits.

- User: stop ending every video with "Part 2". Each video must resolve its own question (payoff on screen).

## 2026-12-05 — "You're about to jump from the edge of space" (English)
- Hook at the climax (standing in the open door at 39 km), then the flashback ascent: stronger than starting at 0.
- A closed opaque door hid the hero for 15 s – vehicles get glass so the character is always visible.
- Hero size: inside a vehicle ≈ 1.6× stick scale, in free fall 2.1×, standing in a landscape 2.3×.
- Same formula as Mariana: danger + escalating number + a wow fact per step + real payoff (record card).
- Cost: voice 755 + 2 backgrounds 380 = ~1,140 credits.

## 2026-12-05 — "The Sun just disappeared" (English) – type: disaster / time-lapse
- User: "why is every video about someone falling?" Two vertical journeys in a row = repetition.
  New rule in config.md: never the same scenario type twice in a row; history.md now records the type.
- A render crashed on the last scene (blur radius 0) and qa.py still passed the shorter file.
  qa.py now checks that the script's last words are in the audio ("ending present").
- Music -24 dB in mix.py: a chord swell after a pause hid "One week" even without effects.
- Cost: voice 724 + 3 backgrounds 570 = ~1,290 credits.
- 2026-12-02 ADHS-Mail: User: "gut als erstes Video", aber zu wenig Aufklärung/Emotion/Spannung, Hook zu schwach, darf nicht wie Ausrede klingen -> Regeln in niche.md (ADHS-Feedback).
- 2026-12-02 ADHS #2: Stimme gleichmäßig durch ffmpeg dynaudnorm=f=400:g=21:m=4:p=0.9 vor mix.py (Kurzzeit-Lautheit -13..-16 statt Sprung). Standard ab jetzt.
- Große Dateien durch feine Grafik (Raster) / viele Fotos: final mit crf 24, maxrate 2.5M nachkodieren -> < 12 MB.
- Cut-Whooshes jetzt reproduzierbar: `studio/pipeline/cut_sfx.py productions/<slug>` (liest render.py CUTS + Wörter, legt Whoosh in die Pause).
- Wort-Timings direkt mit `words.py voice.mp3 script.txt audio/voice.words.json --lang de`.
