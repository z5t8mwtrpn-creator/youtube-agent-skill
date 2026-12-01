# Studio-Konfiguration

| Einstellung | Wert |
| --- | --- |
| Sprache | Deutsch (neutrales Standarddeutsch) |
| Plattform | YouTube (Shorts zuerst, Long-Form ab ca. 10 Shorts mit Daten) |
| Short | 1080×1920, 30 fps, 30–60 s, H.264 / AAC 48 kHz, −14 LUFS, TP ≤ −1 dBTP |
| Long-Form | 1920×1080, 30 fps, 6–10 min, gleiche Audio-Ziele |
| Credit-Budget Higgsfield | **0** (nur nach ausdrücklicher Freigabe pro Video) |
| Credit-Budget ElevenLabs | **0** (nur nach ausdrücklicher Freigabe pro Video) |
| Veröffentlichung | nie automatisch – Lieferung als Datei, Upload durch den Benutzer |
| Cloud-Umgebung | `youtube-agent-skill` (Netz: Paketregister + Hugging Face) |

## Einrichtung einer frischen Sitzung

```bash
python3 -m venv .venv
.venv/bin/pip install piper-tts faster-whisper basemap basemap-data-hires matplotlib pyproj numpy pillow
studio/pipeline/fetch_models.sh        # Piper-Stimme + Whisper nach models/ (nicht im Git)
```
