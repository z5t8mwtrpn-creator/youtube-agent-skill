# Stimme

**Gewählt:** Piper `de_DE-thorsten-high` (Datensatz Thorsten-Voice, **CC0**; Piper: GPL-3.0, läuft lokal)
Einstellungen: `studio/voice-profile.json`. Abnahme durch den Benutzer: **ja, am 2026-12-01 gewählt**.

## Test vom 2026-12-01 (`voicetest.py`, ASR-Rückprüfung mit Whisper large-v3-turbo)

| Stimme | WER | Wörter/Min | Lizenz | Ergebnis |
| --- | --- | --- | --- | --- |
| thorsten-high | 1,4 % | 162 | CC0 | **gewählt** |
| thorsten_emotional-medium | 2,9 % | 150 | CC0 | Reserve |
| eva_k-x_low | 4,3 % | 131 | M-AILABS (unklar) | nicht nutzen |
| thorsten-medium | 4,3 % | 163 | CC0 | – |
| kerstin-low | 10,0 % | 143 | CC0 | Ich-Laut fehlt im Modell |
| ramona-low | 15,7 % | 153 | M-AILABS (unklar) | nicht nutzen |
| mls-medium | 17,1 % | 81 | CC-BY 4.0 | durchgefallen |

## Aussprache-Erkenntnisse

- Ich-Laut (ç) wird bei Thorsten korrekt verarbeitet; Kerstin fehlt das Zeichen (Warnung „Missing phoneme ̧“).
- Einzelne Wörter können im Fließtext undeutlich werden, obwohl sie isoliert sauber sind
  (Piper variiert leicht). Bisher aufgefallen: „wem“ am Satzende, „Anrainer“. Umformulieren hilft.
- Zahlen im Skript als Wort ausschreiben, wenn sie gesprochen anders klingen sollen („neunzehnten Jahrhundert“).
- Ausspracheliste für Namen: `pronunciations` in `voice-profile.json` (Wort → Schreibung für die Aussprache).
