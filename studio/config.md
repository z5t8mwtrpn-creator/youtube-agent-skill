# Studio config

| Setting | Value |
| --- | --- |
| Language | English |
| Platform | YouTube Shorts first |
| Short | 1080×1920, 30 fps, 35–50 s, H.264 / AAC 48 kHz, −14 LUFS, TP ≤ −1 dBTP |
| Voice | ElevenLabs `eQ3CIG9xw3bKocVQVkg2` "Adrian – Cinematic History Storyteller", model `eleven_v4` |
| Images | ElevenLabs `gpt-image-2.5-sunburst`; **set the node to 9:16** (prompt text alone gives 16:9) |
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
