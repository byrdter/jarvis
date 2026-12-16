# Memory: where each kind of fact goes

> Moved here from the engine's CLAUDE.md on 2026-12-16, word for word. The short version is in `AGENTS.md`.

## Memory: the brain is active, `jarvis-private` is cold

- **`${JARVIS_BRAIN}` is where JARVIS remembers.** The SessionStart hook (`.claude/hooks/load-brain.sh`)
  loads `SOUL.md`, `USER.md`, `MEMORY.md` and the two newest `daily/` logs. Search deeper by meaning with
  `brain-ask.py` (see "Searching the brain" below). Saving is automatic (see "Automatic memory" below).
- **`${JARVIS_PRIVATE}` is cold storage.** Do not read `context/CLAUDE.md` or update
  `context/memory/work-status.md` there; those files are retired. Go there only for media or an old video
  project.
- Where each kind of fact goes: "Memory doctrine" below.

## Automatic memory (2026-11-15)

Nobody has to remember to save anything. Every session's new turns are summarized into
`jarvis-brain/daily/YYYY-MM-DD.md` (Decided / Done / Learned [S]/[E] / Open) when the session ends or
compacts (`.claude/hooks/memory_flush.py`, log at `~/.local/state/jarvis/flush.log`). At 03:00 local the
server sweeps its own conversations (the Telegram chat seldom ends), then the **nightly reflection**
(`infra/server/jobs/reflect.py`) promotes the logs into `MEMORY.md`, `USER.md` and `wiki/projects/`.
**SOUL.md is Terry's alone**: reflection only proposes changes in `jarvis-brain/proposals/soul.md` and
the brief asks him. `.claude/hooks/guard.py` (PreToolUse, every session) blocks SOUL.md edits, reading or
writing secrets, and destructive commands; run `python3 .claude/hooks/guard.py --test` after changing it.
JARVIS's own job sessions carry `CLAUDE_INVOKED_BY` and are never summarized.

## Memory doctrine — the ONE rule (settled 2026-08-07)

**This section supersedes every other statement about where knowledge goes.** Two stores, split by
role. They are not competitors and neither is being retired.

| Store | Holds | Write when |
|---|---|---|
| **`MEMORY.md` + its topic files**<br>`~/.claude/projects/…/memory/` → `jarvis-private/claude-memory/jarvis/memory/` | **Durable facts.** Who Terry is, standing preferences, project state, channel/production standards, pointers to external resources. The things worth re-reading at the *start* of a session. | A fact will still matter in a month, and a future session should load it without being asked. Keep `MEMORY.md` as a one-line-per-entry index, under 200 lines. |
| **`bd remember`**<br>(searchable via `bd memories <keyword>`) | **Build-time insights.** Gotchas, trap notes, "this API does X not Y", things discovered while doing a specific piece of work — tied to the work, not to Terry. | You learn something mid-task that would save time next time, but isn't a standing fact about the project. |

**Prior guidance said "use `bd remember` — do NOT use MEMORY.md files." That line was beads-plugin
boilerplate, not a considered choice here, and it contradicted `.claude/rules/session-continuity.md`,
which auto-loads alongside it.** Both files load every session, so the conflict was unresolvable at
read time. Measured before deciding: 41 curated MEMORY.md files (newest 2026-08-06) and 107 `bd`
memories — **both actively used**, for exactly the two different purposes above. Terry settled it
2026-08-07: keep both, split by role.

**Update 2026-11-17 (memory migration):** `jarvis-brain` is the memory every body shares (laptop,
Telegram, server jobs). Laptop `MEMORY.md` topic files are copied into `jarvis-brain/raw/claude-memory/`
hourly, so the server can search them, but only facts promoted into the brain's `USER.md`, `MEMORY.md`
or `wiki/` are loaded everywhere. A durable fact that matters off the laptop belongs in the brain.

Rule of thumb: *would I want this loaded before I know what today's task is?* → `MEMORY.md`.
*Would I only want this once I'm already doing that kind of work?* → `bd remember`.

