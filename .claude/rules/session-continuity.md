---
name: Session Continuity
description: Auto-reload context after clear/compaction, persist across sessions
type: behavior
---

# Session Continuity Protocol

## Automatic Context Recovery

**When to trigger:**
- Starting a new Claude Code session
- After context compaction or `/clear`
- User mentions memory loss or asks "where were we?" / "what were we working on?"

## Recovery Steps (Auto-Execute)

### 1. Start From the Loaded Brain
The `SessionStart` hook (`.claude/hooks/load-brain.sh`) injects Layer 1 from `~/code/jarvis-brain` automatically:
- `SOUL.md` (voice and working style)
- `USER.md` (Terry's preferences, goals, constraints)
- `MEMORY.md` (headline state facts `[S]` and dated milestones `[E]`)
- Tail of the two most recent `daily/YYYY-MM-DD.md` logs

### 2. Search for Deeper Context When Needed
For past decisions, people, or project details not in Layer 1, search `jarvis-brain` by meaning first:
```bash
python3 ~/code/jarvis/infra/laptop/brain-ask.py search "your question" [-k 8]
```
Check `bd ready` for open engineering tasks; build-time gotchas are in `~/code/jarvis-brain/notebooks/build-notes.md` (found by `brain-ask.py search` too).

### 3. Resume Work Directly
**Don't ask Terry to re-explain.** State what you see from `MEMORY.md` and recent `daily/` logs, confirm the immediate next step, and proceed.

## Terry's Working Patterns

- **Multi-body sync:** Laptop (Claude Code + Brain Studio) and always-on Hetzner server (Telegram + scheduled jobs) share `~/code/jarvis-brain` via Git, synced every 2 minutes. `jarvis-private` on Dropbox is cold storage for media and finished video projects.
- **Communication style:** Concise, action-oriented, American English, no filler, honest pushback when something won't work.

## Memory Doctrine

**`docs/MEMORY.md` ("Memory doctrine") is the single source of truth.**
- **Durable cross-body facts** go to `~/code/jarvis-brain` (append to `daily/YYYY-MM-DD.md` or let `.claude/hooks/memory_flush.py` flush automatically at session end/compaction; nightly `reflect.py` promotes them into `MEMORY.md`, `USER.md`, and `wiki/`).
- **Build-time gotchas** go to `~/code/jarvis-brain/notebooks/build-notes.md` (a `## short-key` section). `bd remember` is retired (2026-12-17); its notes were exported there.
- **Never edit `SOUL.md` directly** — propose changes in `~/code/jarvis-brain/proposals/soul.md`.

## Emergency: If Context Looks Missing

1. Verify `~/code/jarvis-brain` exists and is clean (`git -C ~/code/jarvis-brain status`).
2. Check `~/.local/state/jarvis/flush.log` if recent session summaries are missing.
3. Run `bash ~/code/jarvis-brain/scripts/brain-sync.sh` to pull the latest commits from GitHub.
