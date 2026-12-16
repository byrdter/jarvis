#!/usr/bin/env python3
"""Nightly reflection: turn the day's conversations into durable memory.

Once a day at REFLECT_HOUR local (03:00 by default), after Terry's day is over:
  1. Flush every conversation on this server from the last 26 hours into daily/ (catches the
     long-running Telegram chat, which seldom ends a session on its own).
  2. Claude reads the daily logs written since the last reflection and updates MEMORY.md (the
     headline layer every session loads), USER.md (facts about Terry), and wiki project/tool pages.
  3. SOUL.md is never edited. Personality changes are only proposed, in proposals/soul.md, and the
     morning brief asks Terry about them. (Stops "soul drift".)
The guard in brain_edit.py reverts anything outside those paths.

Usage: reflect.py [--force] [--no-commit]"""
import subprocess
import sys
from datetime import timedelta

from brain_edit import guarded_edit
from jarvis_jobs import BRAIN, CFG, ENGINE, HOME, log, now_local, read_state, stage_prompt, write_state

JOB = "reflect"
ALLOWED = ("MEMORY.md", "USER.md", "proposals/", "wiki/")


def main(argv) -> int:
    force = "--force" in argv
    local = now_local()
    today = local.date().isoformat()
    state = read_state(JOB, {})
    if not force and (state.get("last_run") == today or local.hour < int(CFG.get("REFLECT_HOUR", "3"))):
        return 0

    # 1. Flush recent server conversations (the flush skips anything already flushed).
    r = subprocess.run(["python3", str(ENGINE / ".claude/hooks/memory_flush.py"), "--recent", "26",
                        "--dir", str(HOME / ".claude/projects")], capture_output=True, text=True,
                       timeout=1800)
    if r.returncode != 0:
        log(JOB, f"flush sweep failed: {r.stderr[-300:]}")

    # 2. Which daily logs are new since the last reflection (both machines write them).
    since = state.get("last_run") or (local.date() - timedelta(days=2)).isoformat()
    logs = sorted(p for p in (BRAIN / "daily").glob("*.md") if p.stem >= since)
    if not logs:
        log(JOB, "no daily logs since the last reflection")
        write_state(JOB, {"last_run": today, "changes": {}})
        return 0
    log_list = "\n".join(f"- {p}" for p in logs)

    prompt = stage_prompt("06-reflect", today=f"{local:%A, %B %-d, %Y}", brain=BRAIN, since=since,
                          daily_logs=log_list)

    result = guarded_edit(JOB, prompt, marker="REFLECTED", timeout=2400,
                          commit="--no-commit" not in argv,
                          allowed=lambda p: p.startswith(ALLOWED) and p != "wiki/CURATION.md",
                          commit_msg=f"reflect: {today}")

    # 3. Tell the brief: a line on what was remembered, and any SOUL proposal (needs Terry).
    queue = read_state("brief-queue", [])
    if result.get("summary"):
        queue.append(f"Overnight memory: {result['summary']}")
    for p in result.get("soul_proposals") or []:
        queue.append(f"Needs Terry: proposed SOUL.md change (not applied): {p}")
    if result.get("error"):
        queue.append(f"Nightly reflection had a problem: {result['error']}")
    write_state("brief-queue", queue)
    write_state(JOB, {"last_run": today, "logs": [p.name for p in logs],
                      **{k: result.get(k) for k in ("memory", "user", "wiki", "soul_proposals",
                                                     "summary", "kept", "reverted", "error")}})
    log(JOB, f"{today}: {len(result.get('kept', []))} files changed ({', '.join(result.get('kept', [])) or 'none'})"
             + (f"; ERROR {result['error']}" if result.get("error") else ""))
    return 1 if result.get("error") else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
