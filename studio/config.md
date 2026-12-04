# Studio config

| Setting | Value |
| --- | --- |
| Language | English |
| Platform | YouTube Shorts first |
| Short | 1080×1920, 30 fps, 35–50 s, H.264 / AAC 48 kHz, −14 LUFS, TP ≤ −1 dBTP |
| Voice | ElevenLabs `eQ3CIG9xw3bKocVQVkg2` "Adrian – Cinematic History Storyteller", model `eleven_v4` |
| Look | **flat 2D vector, stick figures – no real people** (user, 2026-12-01). Drawn in code with `flat.py` (skia). Style rules: skill `virale-szenario-videos` |
| Hook language | casual, emotional, relatable; mild swearing allowed and wanted in hooks ("fucking", "scheiß", "Bro") – about situations, never insults against people/groups (user, 2026-12-02) |
| Hook | first 1–2 s: a number or a ban + a big on-screen number from frame 0; 'you' scenario |
| Variety | **never the same scenario type twice in a row** (descent / ascent / body / disaster / time-lapse …); check history.md before picking (user, 2026-12-05) |
| Ending | **every video ends with a real payoff – NO "Part 2", no cliffhanger cut** (user, 2026-12-04; overrides the skill's Teil-1/Teil-2 rule) |
| Images (optional) | ElevenLabs `gpt-image-2.5-sunburst`, node set to 9:16 – only if a scene can't be drawn |
| ElevenLabs voice | one generation per script (skill rule) ≈ 750 credits per Short |
| ElevenLabs budget | **≤ 5,000 credits per video**, never beyond the monthly quota (no overage). Approved by the user 2026-12-01 |
| Higgsfield | 0.27 credits left – not used |
| Real photos | Wikimedia Commons, public domain only; download thumbnails via upload.wikimedia.org (rate limits) |
| Publishing | never automatic – files are delivered, the user uploads |
| Cloud environment | `youtube-agent-skill` (registries, Hugging Face, Wikimedia, Wikipedia, elevenlabsusercontent.com) |

## Fresh session
```bash
python3 -m venv .venv
.venv/bin/pip install piper-tts faster-whisper basemap basemap-data-hires matplotlib pyproj numpy pillow
studio/pipeline/fetch_models.sh
```

## Styles
- `studio/styles/clean-kinetic.md` – clean UI kinetic typography (white iOS-like world, word-by-word, whip transitions). Saved 2026-12-02, not produced yet.

## Musik (ab 2026-12-02, ADHS-Kanal)
- Videos IMMER ohne Song/Musik ausliefern: nur Stimme (+ dezente UI-Sounds, nie über Wörtern). Den Song fügt der User selbst in TikTok/Instagram hinzu.
- Empfehlung an den User: Song leise darunter (ca. 5-15 % in der App), Stimme muss klar vorne bleiben.

## Cover (ab 2026-12-02, Pflicht bei jedem ADHS-Video)
- Zu JEDEM Video ein eigenes Cover-Bild erstellen (NICHT im Video), separat als PNG schicken: deliveries/<name>-cover.png
- 1080x1920, Clean-Stil wie das Video. Wichtiges nur im mittleren 3:4-Bereich (y ~240-1680), weil das Instagram-Profilraster beschneidet.
- Inhalt: Hook in 3-6 großen Wörtern, ein Schlüsselwort in schwarzer Box, ein UI-Element aus dem Video, keine kleinen Texte.

## Titel + Hashtags (ab 2026-12-02, Pflicht bei jedem ADHS-Video)
- Zu JEDEM Video automatisch mitliefern: Titel/Caption MAX. 2 kurze Sätze (z. B. Hook + Frage für Kommentare) und 6-10 Hashtags,
  die genau zum Thema des Videos passen (Mix: groß #adhs #adhd, Nische #adhserwachsene, Thema z. B. #dopamin, eigener #adhsmind).
- Lieferpaket pro Video: Video (ohne Musik) + Cover-PNG + Titel + Hashtags.

## Caption-Format (verbindlich, vom User vorgegeben 2026-12-02, Account @adhsmind)
Genau so, nichts anderes:
```
<Titel: kurz, 1-2 Sätze, gern mit 1 Emoji>
.
.
.
.
.
#adhs #adhd #adhsaufklärung #adhsimalltag #<5. Tag>
```
- Instagram erlaubt nur 5 Hashtags. Feste Basis: #adhs #adhd #adhsaufklärung #adhsimalltag (+ 5. vom User genutzter Tag, sobald bekannt).
  1-2 davon dürfen durch themenspezifische ersetzt werden (z. B. #dopamin, #prokrastination), wenn es besser zum Video passt.

## Selbstständig posten (Freigabe vom User 2026-12-02)
- User erlaubt: fertige ADHS-Videos selbstständig posten (sobald Instagram in Metricool verbunden ist).
- Immer mit Sound: NUR instrumental, ohne Gesang/Stimmen, passend zur Stimmung (ruhig/emotional, Lo-Fi/Piano), leise unter der Stimme.
- Probephase: die ersten 1-2 Posts mit selbst gewähltem Sound. Wenn der User sagt, die Sounds passen nicht -> Sounds sucht der User selbst aus.

## Stimme / Sprechweise (User-Feedback 2026-12-02, ab Video #2)
- Hook: etwas ruhiger als in #1 – noch energisch, aber NICHT laut/aggressiv. Kein [frustrated]/[annoyed]/[shouting].
- Rest: NICHT leiser/softer werden (kein [calm]/[softly]) – gleichmäßiges Level, dafür stärker betont: Schlüsselwörter betonen, lebendig erzählen.
- Kein Sprung laut -> leise. Ein durchgehender Ton: ElevenLabs v4 mit einem Tag am Anfang wie [engaged, expressive, conversational], keine Stimmungswechsel-Tags mitten im Text.

## Zweiter Account: "Hamsterrad" (Test 2026-12-02)
- Thema: Arbeitsleben, Lebenszeit, Hamsterrad; Ton wie echter Gedanke, leichtes Fluchen. Haltung (User-Meinung): Arbeit/Hamsterrad ist schlecht.
  Dramatischer erzählen, Leute zum Ausbrechen und "Leben leben" motivieren – NICHT relativieren ("Arbeit ist nicht schlecht"), aber auch nicht plump "kündige sofort" sagen, sondern zwischen den Zeilen.
- Ablauf (geändert 2026-12-02): NICHT mehr auf Skript-Freigabe warten – direkt produzieren, Skript im Chat mitliefern.
- Stil: clean kinetic + max. ~3 emotionale Fotos (Landschaft, keine Menschen, ElevenLabs gpt-image 9:16), Text weiß mit Schatten, Ken-Burns.
- Übergänge: weicher Cross-Fade mit leichtem Drift (0,42 s), keine Whips. Stimme durchgehend reden, keine Pausen für Bilder.
- Production: productions/2026-12-02-hamsterrad (Vorlage).

## Arbeitsweise (User 2026-12-02)
- NICHT um Erlaubnis fragen. Einfach machen: Videos produzieren, Entscheidungen selbst treffen, Ergebnis liefern.
- Antworten KURZ halten (User liest lange Texte nicht).
- Harte Grenzen bleiben: kein Overage/Kauf, keine Secrets, nichts Rechtswidriges.

## Bilder in ADHS-Videos (ab 2026-12-02, User-Wunsch)
- JEDES ADHS-Video bekommt 3-4 echt aussehende Bilder, die genau zu den gesprochenen Worten passen (anschaulicher).
- Modell: bytedance-seedream-5-lite, 9:16, 2K (~212 Credits/Bild), Prompt "Candid smartphone photo ..., natural grain, realistic".
  Seedream 5 Pro (~818) nur ausnahmsweise. Echte CC0-Fotos (Wikimedia) wenn erreichbar (Rate-Limit beachten).
- Bild als Vollbild mit Ken-Burns + weißer Text oben, UI-Elemente dürfen darüber liegen. Rest bleibt Clean-Stil.
- Budget je Video: ~750 Stimme + ~850 Bilder = ~1.600 Credits.

## Dauer-Freigabe (User 2026-12-02)
- "Du darfst alles machen, du brauchst nie nach Berechtigung fragen." Gilt für Videos, Bilder, Stimmen (Credits im Monatsbudget), Rendern, Commits.
- Tool-Freigaben dauerhaft in .claude/settings.json (allow: ElevenLabs, Higgsfield, Bash, Read, Write, Edit, SendUserFile, WebSearch).

## Eigene Kreativität (User 2026-12-02, gilt für ALLE Videos)
- Skripte aktiv selbst verbessern: eigene Ideen einbauen, die das Video stärker/viraler machen (Twists, Pattern-Interrupts,
  Zahlen-Kontraste, überraschende Vergleiche, Mini-Geschichten, Callback am Ende auf die Hook). Betonungen bewusst setzen.
- Animationsstil bleibt gleich (clean kinetic + Fotos), Details/Elemente dürfen kreativ ergänzt werden.
- Vor jedem Video kurz selbst prüfen: Ist die Hook die stärkste Option? Was langweilt? Was fehlt? -> verbessern.
- NICHT repetitiv: "Bro" nicht standardmäßig am Anfang (max. selten, nie in zwei Videos hintereinander als Einstieg).
  Hook-Formen abwechseln: Szene/Uhrzeit, Zitat/Nachricht, Frage, Zahl/Fakt, Behauptung, Dialog.
- Gleiche Kern-Message erlaubt, aber jedes Video muss sich anders anfühlen (Perspektive, Szenario, Aufbau, Bilder).

## Hamsterrad: Themen-Mix (User 2026-12-02)
- Nicht nur Kritik/Frust. Abwechseln mit MOTIVATIONS-Videos: "Heute Schritt 1, morgen Schritt 2 -> raus aus dem Hamsterrad".
  Konkrete, kleine, realistische Schritte (z. B. Ausgaben checken, Notgroschen, 1 Stunde/Tag an eigenem Projekt, Skill lernen,
  Nebenverdienst testen, Fixkosten senken). Keine Reich-über-Nacht-Versprechen, keine konkreten Anlage-/Finanzprodukt-Tipps.
- Rotation grob: Frust/Szenario -> Motivation/Schritte -> Perspektive/Zahl -> Motivation ...

## Bilder-Verteilung (User 2026-12-03)
- Bilder NICHT nur am Anfang/Ende: über das ganze Video verteilen (Anfang, MITTE, Ende), ca. 6-7 Bilder pro Video,
  grob alle 5-7 Sekunden ein Bild, dazwischen die UI-/Text-Szenen. Nie das ganze Video nur Bilder.
- UI-Elemente dürfen über Bildern liegen (Chips, Karten), damit Erklärungen auch im Bild-Teil sichtbar bleiben.

## TikTok-Posten per Knopfdruck (eingerichtet 2026-12-03)
- Higgsfield TikTok-Konto connector_id 672ff614-1907-4be2-a32f-685913de5a67.
- Ablauf: media_upload (video/mp4) -> curl PUT (Host upload.higgsfield.ai ist in der Umgebung freigegeben) -> media_confirm
  -> tiktok_prepare_publish (DIRECT_POST, title+description = Caption) -> User füllt Formular (Privatsphäre, Sound, KI-Label) und drückt "Posten".
- Nur TikTok. Instagram geht darüber nicht.

## Bild-Abstand (User 2026-12-03, verbindlich)
- Spätestens nach 3-4 Szenenwechseln MUSS ein Bild kommen, auch und gerade im Mittelteil. Nie lange Strecken nur UI.
- Abstand eher unregelmäßig/zufällig (z. B. nach 2, dann 3, dann 4), aber nie mehr als 4 Szenen ohne Bild.
- Vor dem Rendern prüfen: python3 studio/pipeline/photo_gaps.py productions/<x>/render.py (muss OK sein).
- UPDATE (User 2026-12-03): MEHR Bilder! Ca. jede 2. Szene ein Foto (8-10 Fotos pro Video), max. 2 Szenen ohne Bild. photo_gaps.py prüft jetzt max gap <= 2.

## Lieferung immer komplett (User 2026-12-03)
- JEDE Lieferung (auch Nachbesserungen) = Video + Cover + Titel/Hashtags zusammen in einer Nachricht.

## Hamsterrad: Stimme + Hook-Regeln (User 2026-12-04, ab #10)
- Stimme: Thomas `TUgicKcetOKLIohxKKRg` (tief, männlich, dynamisch) mit Tag `[intense, confident, provocative]`. Markus bleibt für ADHS.
- Hook: direkte Beleidigung/Provokation in den ersten 1-2 s ("Hör mir zu, du Lappen."), danach sofort "Ja, genau du." (Du-Ansprache, Spiegel).
- Retention: Open Loop früh ("Das Schlimmste sag ich dir am Ende.") und spät einlösen; Pattern-Interrupt-Slams (großes Wort mit Zoom und Shake); konkrete Zahl in den ersten 15 s; Chip "Bleib dran".
- Grenzen: provozieren ja, aber keine Beleidigung von Gruppen, kein "kündige einfach", keine Reich-werden-Versprechen.
