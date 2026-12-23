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
# (2026-12-17) No memory copy any more: Claude's notebook lives in the brain itself
# (jarvis-brain/notebooks/claude, linked from ~/.claude/projects/...-jarvis/memory).
# Tell the server which engine commit the laptop runs, so the 10:00 brief can say when it's behind.
# Never pulls code itself (Terry, 2026-12-23). Written only when it changes, so it doesn't add hourly commits.
STATUS="$HOME/code/jarvis-brain/status/laptop-code.txt"; mkdir -p "$(dirname "$STATUS")"
NOW="$(git -C "$HERE/../.." rev-parse HEAD 2>/dev/null) $(git -C "$HERE/../.." status --porcelain 2>/dev/null | wc -l | tr -d ' ')"
[ "$NOW" = "$(cat "$STATUS" 2>/dev/null)" ] || echo "$NOW" > "$STATUS"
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
