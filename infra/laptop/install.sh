#!/bin/bash
# Run on the laptop: installs the hourly job (library ingest, YouTube transcripts, brain sync + search
# index; see hourly.sh) and the brain chat page at http://localhost:8765 (brain-ask.py).
# Needs yt-dlp, ffmpeg, whisper-cpp (brew), pypdf, and a model at ~/.whisper-models/ggml-small.en.bin.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
UID_=$(id -u)
# Replace the older single-purpose job if it's installed.
launchctl bootout "gui/$UID_/com.jarvis.yt-transcribe" 2>/dev/null || true
rm -f "$HOME/Library/LaunchAgents/com.jarvis.yt-transcribe.plist"
DEST="$HOME/Library/LaunchAgents/com.jarvis.laptop-hourly.plist"
sed "s#__HOME__#$HOME#" "$HERE/com.jarvis.laptop-hourly.plist" > "$DEST"
launchctl bootout "gui/$UID_/com.jarvis.laptop-hourly" 2>/dev/null || true
launchctl bootstrap "gui/$UID_" "$DEST"
DEST2="$HOME/Library/LaunchAgents/com.jarvis.brain-ask.plist"
sed "s#__HOME__#$HOME#" "$HERE/com.jarvis.brain-ask.plist" > "$DEST2"
launchctl bootout "gui/$UID_/com.jarvis.brain-ask" 2>/dev/null || true
launchctl bootstrap "gui/$UID_" "$DEST2"
# Brain sync every 2 minutes (matches the server), so Obsidian edits don't sit for an hour.
DEST3="$HOME/Library/LaunchAgents/com.jarvis.brain-sync.plist"
sed "s#__HOME__#$HOME#" "$HERE/com.jarvis.brain-sync.plist" > "$DEST3"
launchctl bootout "gui/$UID_/com.jarvis.brain-sync" 2>/dev/null || true
launchctl bootstrap "gui/$UID_" "$DEST3"
mkdir -p "$HOME/JARVIS-Library"
# Journal PDFs: laptop -> ORICO (move) -> Google Drive (mirror). These jobs run a pinned copy of rclone directly,
# so Full Disk Access can go to that one binary (System Settings > Privacy & Security > Full Disk Access > +
# ~/.local/share/jarvis/bin/rclone). The copy is made once; a brew upgrade won't silently break the grant.
# Re-copy (and re-grant) only if the Google link stops working: rm it and rerun this script.
mkdir -p "$HOME/.local/share/jarvis/bin"
[ -x "$HOME/.local/share/jarvis/bin/rclone" ] || cp "$(readlink -f /opt/homebrew/bin/rclone)" "$HOME/.local/share/jarvis/bin/rclone"
for job in papers-to-orico papers-to-drive evidence-crosscheck; do
  D="$HOME/Library/LaunchAgents/com.jarvis.$job.plist"
  sed "s#__HOME__#$HOME#g" "$HERE/com.jarvis.$job.plist" > "$D"
  launchctl bootout "gui/$UID_/com.jarvis.$job" 2>/dev/null || true
  launchctl bootstrap "gui/$UID_" "$D"
done
# brain-ask uses this Mac's Ollama. To use the home Mac mini instead, put http://terrys-mac-mini:11434 in
# ~/.config/jarvis/ollama-url. Measured 2026-12-13: the mini answers in ~43 s vs ~6 s here, so it stays local.
echo "installed. Brain chat: http://localhost:8765. Drop documents in ~/JARVIS-Library/<creator>/. Logs: ~/Library/Logs/jarvis-*.log"
