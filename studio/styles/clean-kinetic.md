# Style: "Clean UI kinetic typography" (analysed 2026-12-02 from two screen recordings sent by the user)

Reference: German TikTok (account "Naviou"), recorded on an iPhone (ReplayKit, 1206×2622, 60 fps, 11.6 s + 13.9 s).
The video itself is **16:9 (1206×678 in the recording)**, letterboxed in the TikTok app. We copy the **style**
(look + motion), never the creator's script, logo ("n."), footage or exact sequence.

## Theme
Life / work / rat-race reflections addressed to "you": "Ich will mir irgendwann einen Mittwoch leisten können",
"Für einen Netflix-Film gibt's einen Trailer, aber was du die nächsten 40 Jahre machst, sollst du mit 18
entscheiden". Relatable everyday situations, punchy, a bit provocative, swearing allowed ("fucking", "scheiß").

## Hook & language (user rule, 2026-12-02)
- Talk like a real person venting, not like an explainer: first line = a relatable, emotional thought in
  everyday language, e.g. "Ich will mir irgendwann einen **fucking Mittwoch** leisten können."
- **Casual swearing is wanted** where it adds emotion: "fucking", "scheiß", "Bro", "Alter", "verdammt".
  Put the strongest word in the hook and on the key word (bold / black box) – it makes people stay.
- Limits: swear about situations (work, Montag, Miete, Chef-Nachrichten), never insult real people or groups,
  no slurs, no hate. 1–3 swear words per video, not every sentence – it has to stay punchy, not cheap.

## Voice & audio
- One young German male narrator, casual, fast: **~3.5 words/s**, short pauses between sentences only.
- Loud, compressed master: **−13 LUFS**, LRA 1.9 LU. Music very low / none; small UI sounds.
- Every spoken word appears on screen **at the moment it is spoken** (word-level sync).

## Look
- Background: off-white → light grey vertical gradient (≈ #F7F7F9 → #E4E4EA), soft vignette.
  Occasionally a dark, desaturated stock clip (crowd crossing a street, silhouette in a corridor) with white text.
- Type: Helvetica/SF-like grotesk. In one line: regular words + **bold** key words; the key word sometimes in a
  **black box with white text** ("Mittwoch", "Netflix-Film"). Our substitute: **Inter** (free, SIL OFL).
- iOS-like UI mockups with soft long shadows: weekday picker (MO…SO, active day = black rounded square + red dot),
  big clock counting up (10:00 → 10:17, "Uhr" under it), chat message with grey avatar + image bubble,
  black input field with live typing + block cursor + red send arrow, video player ("Kein Trailer verfügbar",
  scrubber, button), widget cards, car key fob with red check badge, chevrons turning red.
- One accent colour: red (#FF3B30). Everything else black / grey / white.

## Motion
- Words: fade in from blur + small rise, one by one, snappy ease-out (~0.3 s).
- New lines push older lines up; layouts reflow smoothly.
- Typing: character by character with a solid block cursor.
- Elements pop in with slight scale + shadow; slow push-in on the whole frame.
- Transitions: **fast whip / zoom with heavy directional motion blur** (~0.25 s), sometimes a blur-dissolve.
- Counters tick (clock minutes), badges pop (red check, red dot).
- Likely built in After Effects-style motion software (text animators per word with blur, real motion blur,
  directional-blur whips). The screen recording carries no editing-software metadata, so this is inferred.

## Our implementation
- `studio/pipeline/clean.py`: background, words_line (blur-in per word, regular/bold/box/red), cursor typing,
  day_picker, big_clock, chat_bubble, input_field, notification, chevrons, whip() with real sub-frame motion blur.
- Examples: `productions/style-clean-examples/frames/` (stills, no video yet).
- Format: we render **9:16 full screen** (scaled ~1.15–1.3× vs. the 16:9 reference); a 16:9 version is possible.
- Voice candidate: ElevenLabs "Markus – German young natural voice" (already in the account).
- Stock clips: need a free licensed source (e.g. Pexels/Pixabay – host must be allowed) or AI clips (credits).
