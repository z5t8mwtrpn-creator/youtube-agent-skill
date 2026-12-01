#!/usr/bin/env bash
# produce.sh <production-dir> [short|long] - TTS -> music -> render -> mix -> ASR -> QA, end to end.
set -euo pipefail
P=${1%/}; FMT=${2:-short}
ROOT=$(cd "$(dirname "$0")/../.." && pwd); PY="$ROOT/.venv/bin/python"; export HF_HUB_DISABLE_XET=1
cd "$ROOT"
$PY studio/pipeline/tts.py "$P/segments.json"
$PY -c "import json;print(' '.join(s['text'] for s in json.load(open('$P/segments.json'))))" > "$P/script.txt"
D=$($PY -c "import json;print(json.load(open('$P/audio/timings.json'))['duration']+1.2)")
$PY studio/pipeline/music.py "$P/audio/music.wav" --seconds "$D" --seed "$(date +%j)" >/dev/null
$PY "$P/render.py"
$PY studio/pipeline/mix.py "$P/audio/narration.wav" "$P/audio/music.wav" "$P/render/video_only.mp4" "$P/render/final.mp4"
$PY -c "
import json,sys; sys.path.insert(0,'studio/pipeline'); from captions import caption_chunks, write_srt
write_srt(caption_chunks(json.load(open('$P/audio/timings.json'))), '$P/render/final.srt')"
$PY studio/pipeline/transcribe.py "$P/render/final.mp4" "$P/render/asr.srt" 2>/dev/null
python3 skills/yt-studio/qa.py "$P/render/final.mp4" --format "$FMT" --script "$P/script.txt" \
  --transcript "$P/render/asr.srt" | tee "$P/render/qa.txt"
