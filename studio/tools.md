# Tool-Register

| Tool | Version | Lizenz | Quelle | Zweck | Test | Status |
| --- | --- | --- | --- | --- | --- | --- |
| ffmpeg | 6.1.1 | LGPL/GPL | System | Schnitt, Mix, Render, Messung | qa.py-Läufe | aktiv |
| piper-tts | 1.8.0 | GPL-3.0 | PyPI / OHF-Voice | Sprachsynthese, lokal | Stimmtest 7 Stimmen | aktiv |
| Thorsten-Voice (high) | – | CC0 | huggingface.co/rhasspy/piper-voices | deutsche Stimme | WER 1,4 % | aktiv |
| faster-whisper | 1.2.1 | MIT | PyPI | ASR für Aussprache-Rückprüfung | Rückprüfung Short #1 | aktiv |
| whisper-large-v3-turbo (CT2) | – | MIT | huggingface.co/mobiuslabsgmbh | ASR-Modell, int8 auf CPU | ~1 min Laden | aktiv |
| basemap | 2.0.0 | MIT | PyPI | Kartenprojektion/-zeichnung | Bodensee-Render | aktiv |
| basemap-data-hires | 2.0.0 | LGPL-3.0 | PyPI | GSHHS-Küsten/Seen, Grenzen | Bodensee-Render | aktiv |
| matplotlib, numpy, Pillow, pyproj | aktuell | BSD/PSF/HPND/MIT | PyPI | Rendering, Bildbearbeitung | Short #1 | aktiv |
| Inter | System | SIL OFL | System-Fonts | Typografie | Short #1 | aktiv |
| Higgsfield | – | bezahlt (Zugang vorhanden) | MCP | optional | – | Budget 0 |
| ElevenLabs | – | bezahlt (Zugang vorhanden) | MCP | optional | – | Budget 0 |

Verworfen: Coqui XTTS-v2 (Modelllizenz CPML, nicht kommerziell), F5-TTS-Deutsch-Feintunings (meist CC-BY-NC),
Kokoro (kein Deutsch), lokale Videomodelle (keine GPU in der Cloud-Umgebung).

Hinweis: In dieser Umgebung `HF_HUB_DISABLE_XET=1` setzen, sonst will huggingface_hub zusätzliche Hosts.
