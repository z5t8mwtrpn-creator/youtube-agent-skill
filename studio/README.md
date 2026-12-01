# GRENZFALL — das Studio

Instanz des Skills `/yt-studio` für diesen Kanal. Gedächtnis: `config.md`, `niche.md`, `brand.md`,
`voice-profile.md`, `tools.md`, `history.md`, `ideas.md`, `learnings.md`.

## Neue Sitzung

```bash
python3 -m venv .venv
.venv/bin/pip install piper-tts faster-whisper basemap basemap-data-hires matplotlib pyproj numpy pillow
studio/pipeline/fetch_models.sh
```

## Ein Video produzieren

1. `productions/YYYY-MM-DD-slug/` anlegen: `segments.json` (Skript in Segmenten), `research.md`, `storyboard.md`.
2. `render.py` der letzten Folge als Vorlage kopieren und Szenen anpassen (Kartenbasen, Kameras, Overlays).
3. Vorschau: `.venv/bin/python productions/<slug>/render.py --preview 1 5 9 …` → Frames ansehen.
4. `studio/pipeline/produce.sh productions/<slug> short` → TTS, Musik, Render, Mix, SRT, ASR, QA.
5. Kontaktbogen des fertigen Videos ansehen, `qa-report.md` und `package.md` schreiben, Memory aktualisieren.

| Pipeline | Zweck |
| --- | --- |
| `pipeline/tts.py` | Segmente → Narration + Timings pro Satz (Piper) |
| `pipeline/mapkit.py` | Kartenbasen (GSHHS), Kamera, Overlays, Typografie |
| `pipeline/captions.py` | Untertitel-Chunks, eingebrannt + SRT |
| `pipeline/music.py` | eigenes Ambient-Bett, lizenzfrei weil selbst erzeugt |
| `pipeline/mix.py` | Stimme + Musik mit Ducking, 2-Pass-Loudnorm −14 LUFS, Mux |
| `pipeline/transcribe.py` | Whisper-Transkript für die Aussprache-Rückprüfung |
| `pipeline/produce.sh` | alles am Stück |

Medien (`audio/`, `render/`, `cache/`) und Modelle liegen nicht im Git.
