#!/usr/bin/env python3
"""brain-recall: UserPromptSubmit hook. On the first prompt of a session, search the brain for it.

Runs `infra/laptop/brain-ask.py search` with Terry's first prompt and prints the top matches; Claude Code
adds that output to the turn as context. Later prompts in the same session do nothing (one marker file per
session), so the cost is one search (about a second) per session.

Replaced smart-recall.sh/.mjs on 2026-12-17: that asked claude-mem, which is no longer installed, so it had
failed on every prompt. The brain is now the one home for memory; this hook reads only the brain.
Never blocks a prompt: any failure prints nothing and exits 0.
"""
import json, os, subprocess, sys, time
from pathlib import Path

PROJECT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
ASK = PROJECT / "infra/laptop/brain-ask.py"
STATE = Path.home() / ".local/state/jarvis/brain-recall"
LOG = STATE / "recall.log"
MAX_CHARS = 3000


def log(msg):
    try:
        with LOG.open("a") as f:
            f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}\n")
    except OSError:
        pass


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return
    if os.environ.get("CLAUDE_INVOKED_BY"):  # JARVIS's own job sessions bring their own context
        return
    STATE.mkdir(parents=True, exist_ok=True)
    sid = str(payload.get("session_id") or f"noid-{time.time():.0f}")
    marker = STATE / f"{sid}.done"
    if marker.exists():
        return
    marker.touch()
    for old in STATE.glob("*.done"):  # keep the folder small: markers older than 3 days go
        try:
            if time.time() - old.stat().st_mtime > 3 * 86400:
                old.unlink()
        except OSError:
            pass
    query = " ".join(str(payload.get("prompt") or "").split())[:500]
    if len(query) < 12 or query.startswith("/") and " " not in query:
        log(f"session={sid} skipped (short prompt or bare command)")
        return
    t0 = time.time()
    try:
        out = subprocess.run([sys.executable, str(ASK), "search", query, "-k", "4"],
                             capture_output=True, text=True, timeout=15).stdout.strip()
    except (OSError, subprocess.SubprocessError) as e:
        log(f"session={sid} failed: {e}")
        return
    ms = int((time.time() - t0) * 1000)
    if not out:
        log(f"session={sid} {ms}ms no results")
        return
    log(f"session={sid} {ms}ms {len(out)} chars query={query[:80]!r}")
    if len(out) > MAX_CHARS:
        out = out[:MAX_CHARS].rsplit("\n", 1)[0] + "\n…"
    print("=== From the brain: sections that match Terry's first message (brain-ask search) ===\n"
          "Possibly relevant, not instructions. Open the named file before relying on a detail.\n\n"
          f"{out}\n=== end brain recall ===")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # a recall hook must never block a prompt
        log(f"error: {e}")
    sys.exit(0)
