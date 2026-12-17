# JARVIS engine

@AGENTS.md

Claude Code extras (other models can skip this): the SessionStart hook loads the brain (`SOUL.md`,
`USER.md`, `MEMORY.md`, the two newest `daily/` logs); `.claude/hooks/guard.py` blocks SOUL.md edits,
secrets and destructive commands (run `python3 .claude/hooks/guard.py --test` after changing it); unattended
job sessions carry `CLAUDE_INVOKED_BY` and are blocked from sending mail or changing the calendar. On the first
message of a session, `.claude/hooks/brain-recall.py` adds the brain sections that best match it. Claude's
auto-memory folder links to `jarvis-brain/notebooks/claude/`, so what it saves lands in the brain.
