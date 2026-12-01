#!/usr/bin/env bash
# fetch_models.sh - download the studio's open models into models/ (git-ignored).
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p models/piper
B=https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/thorsten/high
for f in de_DE-thorsten-high.onnx de_DE-thorsten-high.onnx.json; do
  [ -s "models/piper/$f" ] || curl -sfL --retry 3 -o "models/piper/$f" "$B/$f"
done
HF_HUB_DISABLE_XET=1 .venv/bin/python -c "
from faster_whisper import WhisperModel
WhisperModel('mobiuslabsgmbh/faster-whisper-large-v3-turbo', device='cpu', compute_type='int8', download_root='models/whisper')"
echo "models ready"
