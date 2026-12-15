#!/bin/bash
# The laptop's hourly jobs (launchd: com.jarvis.laptop-hourly). Each job logs to ~/Library/Logs/.
# 1. Library ingest first: quick, local, and doesn't need the network except for the brain sync.
# 2. YouTube transcripts: needs the server and YouTube; skips quietly when offline.
# 3. Brain: pull what the server wrote, then refresh the local search index (brain-ask.py).
# 4. Library journal PDFs from EBSCO, Wiley and Taylor & Francis (ebsco-fetch.py / publisher-fetch.py), side by side.
HERE="$(cd "$(dirname "$0")" && pwd)"
PY=/opt/homebrew/bin/python3
"$PY" "$HERE/ingest-library.py"
"$PY" "$HERE/yt-transcribe.py"
# Laptop Claude memory -> the brain, so the server sees it too (copies only; never deletes).
MEM=""
for candidate in \
  "$HOME/Library/CloudStorage/Dropbox/jarvis-private/claude-memory/jarvis/memory" \
  "$HOME/Dropbox/jarvis-private/claude-memory/jarvis/memory"; do
  if [ -d "$candidate" ]; then
    MEM="$candidate"
    break
  fi
done
if [ -n "$MEM" ]; then
  rsync -a --include='*.md' --exclude='*' "$MEM/" "$HOME/code/jarvis-brain/raw/claude-memory/" \
    && echo "$(date '+%F %T') memory copy ok ($MEM)" \
    || echo "$(date '+%F %T') memory copy FAILED (launchd may be denied Dropbox access; see reference_launchd_tcc_and_storage)"
else
  echo "$(date '+%F %T') memory copy skipped (no Dropbox claude-memory folder found)"
fi
bash "$HOME/code/jarvis-brain/scripts/brain-sync.sh" || true
"$PY" "$HERE/brain-ask.py" index || true
# 4. Library journal PDFs (EBSCO): last, because a run can take most of an hour at human pace.
#    Skips quietly with no queue; messages Terry on Telegram once a day if the window needs a sign-in.
#    Different publishers, so they run side by side, each at its own human pace and daily cap.
"$PY" -P "$HERE/ebsco-fetch.py" run-queue &
"$PY" -P "$HERE/publisher-fetch.py" run-queue --publisher wiley &
"$PY" -P "$HERE/publisher-fetch.py" run-queue --publisher tandf &
wait
# 5. New journal PDFs -> Google Drive straight from the laptop (copy only; no ORICO needed). The :40 job then
#    moves them to ORICO once they're 3 h old, and the :55 job mirrors ORICO to Drive (see install.sh).
rclone copy "$HOME/JARVIS-Research/licensed-pdfs" gdrive:JARVIS-Research/licensed-pdfs --exclude '.*' \
  --transfers 4 --log-level NOTICE || true
exit 0
