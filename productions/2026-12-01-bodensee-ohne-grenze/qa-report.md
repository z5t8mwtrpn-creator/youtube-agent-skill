# QA-Bericht — Der See ohne Grenze (2026-12-01)

| Prüfung | Status | Detail |
| --- | --- | --- |
| resolution | PASS | 1080x1920, expected 1080x1920 |
| frame rate | PASS | 30.00 fps |
| video codec | PASS | h264 / yuv420p (want h264 / yuv420p) |
| duration | PASS | 52.3s, allowed 15-180s |
| audio codec | PASS | aac 48000 Hz |
| a/v length | PASS | audio 52.30s vs video 52.30s |
| black frames | PASS | none > 0.5s |
| frozen frames | PASS | none > 2.0s |
| silence gaps | PASS | none > 1.5s |
| loudness | PASS | -14.0 LUFS, target -14.0±2.0 |
| true peak | PASS | -1.5 dBTP, max -1.0 |
| pronunciation round-trip | PASS | WER 1.6% (max 15%); misheard: neunzehnten→19, sieht→siegt |
| Visuelle Stichprobe (10 Frames, je 1 pro Szene) | bestanden | 3 Fehler in Vorschau gefunden und behoben (Untersee-Maske, Schilder über Untertiteln, dünne Linie) |
| Fakten gegen Quellen | bestanden | siehe research.md; eine Formulierung korrigiert (Liechtenstein in der IBKF) |
| Titel/Thumbnail | bestanden | title.py 100/100 |
| Stimme: Natürlichkeit/Akzent | **Hörprüfung durch Mensch ausstehend** | Stimme wurde vom Benutzer per Hörprobe gewählt; dieses konkrete Video noch nicht abgehört. Grenzfall laut ASR: „sieht“ (Segment „at“) |

Gesamt: alle automatischen und visuellen Prüfungen bestanden; **nicht vollständig geprüft**, solange die Hörprüfung fehlt.
