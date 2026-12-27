#!/bin/bash
# Local speech-to-text on the server for Telegram voice notes (Terry, 2026-12-27). Idempotent.
# Audio never leaves the machine. Use: infra/server/transcribe.py <file.oga>
set -eu
V="$HOME/.local/share/jarvis/whisper-venv"
python3 -m venv --help >/dev/null 2>&1 && python3 -c "import ensurepip" 2>/dev/null \
  || sudo apt-get install -y -q "python3.$(python3 -c 'import sys; print(sys.version_info.minor)')-venv"
[ -x "$V/bin/python" ] || python3 -m venv "$V"
"$V/bin/pip" -q install --upgrade pip faster-whisper
# First run downloads the "small" model (~480 MB) into ~/.cache/huggingface.
echo "Whisper ready: $(dirname "$0")/transcribe.py <audio>"
