# JARVIS architecture (engine view)

> Moved here from the engine's CLAUDE.md on 2026-12-16, word for word. For the plain-words map, read
> `~/code/jarvis-brain/HOW-JARVIS-WORKS.md` first. Where memory goes: `docs/MEMORY.md`.

## Project Overview

JARVIS is Terry's second brain and working partner. Since the 2026-11-08 refocus, its job is agentic AI:
building and testing AI apps and capabilities, and teaching non-coders to do the same (see
`docs/jarvis-2.0/PLAN.md`). Identity lives in `~/code/jarvis-brain/SOUL.md`, loaded by the SessionStart hook.
The investment lane (Asset Revesting skills, market data) and other dropped lanes are in [`archive/`](archive/README.md).

## Architecture (JARVIS 2.0)

Two Git repos, split by role: the **engine** (code, public) and the **brain** (memory, private). Every
JARVIS body runs the same engine against the same brain.

```
        LAPTOP (Claude Code, Brain Studio)          HETZNER SERVER (always on, Tailscale only)
        ┌──────────────────────────────┐            ┌──────────────────────────────────────┐
        │ Claude Code sessions         │            │ Telegram chat (jarvis-chat.service)  │
        │ Brain Studio :4700 (voice,   │            │ systemd timers: collect 07:00,       │
        │   3D galaxy, local TTS)      │            │   curate, brief 10:00, reflect 03:00,│
        │ hourly: yt-transcribe,       │            │   audit Sun 04:00, brain index       │
        │   library ingest             │            │ Ollama (nomic-embed-text)            │
        └───────┬──────────────┬───────┘            └────────┬──────────────────┬──────────┘
                │              │                             │                  │
                │   ~/code/jarvis (engine, public)  ◄── git pull + install.sh ──┘
                │   github.com/byrdter/jarvis                    │
                │                                                │
                └──► ~/code/jarvis-brain (memory, private) ◄─────┘
                     synced every 2 min on both machines (brain-sync)

        ~/Library/CloudStorage/Dropbox/jarvis-private = cold storage (media, finished video projects)
```

## Path Conventions

Documentation in this repo references three roots via placeholders:

- `${JARVIS_HOME}` = `~/code/jarvis` (this public repo, github.com/byrdter/jarvis; moved out of Dropbox 2026-11-09, never put it back in a synced folder)
- `${JARVIS_BRAIN}` = `~/code/jarvis-brain` (private GitHub repo; **active memory**, shared by laptop and server)
- `${JARVIS_PRIVATE}` = `~/Library/CloudStorage/Dropbox/jarvis-private` (**cold storage** only: media, finished video projects, old context; not on GitHub)

When you see those placeholders in any SKILL.md or doc, substitute mentally before navigating.

## Directory Structure

```
~/code/jarvis/                   # ENGINE: public GitHub repo
├── CLAUDE.md                    # This file - project guidelines
├── README.md                    # Setup, tech stack, getting started
├── .claude/
│   ├── settings.json            # Claude Code settings
│   ├── rules/                   # Auto-loaded rules (session continuity)
│   └── hooks/                   # load-brain.sh, memory_flush.py, guard.py
├── .agents/skills/              # Canonical skills (jarvis-video-production, ...)
├── cli-tools/                   # Card makers the video pipeline uses
├── tools/walk/                  # The walk test: any model, any folder
├── templates/second-brain/      # A clean copy of the layout for others
├── infra/laptop/                # brain-ask.py, brain-studio/, hourly.sh, launchd plists
├── infra/server/                # Always-on Hetzner server: services, timers, jobs/ (+ preflight.py)
├── docs/jarvis-2.0/             # PLAN.md, SERVER-PLAN.md
├── asset-library/               # Video asset library (assets.db)
└── archive/                     # Dropped lanes, kept for reference (nothing deleted)

~/code/jarvis-brain/             # BRAIN: private GitHub repo, synced every 2 min
├── SOUL.md                      # Who JARVIS is (Terry edits only)
├── USER.md · MEMORY.md          # Terry, and headline state [S] / milestones [E]
├── daily/                       # Per-day session summaries (auto)
├── wiki/                        # Curated knowledge (rules: wiki/CURATION.md)
├── raw/                         # Sources, library text, copied Claude memory
├── audits/                      # Weekly audit (proposals/soul.md appears when reflection suggests a change)
└── scripts/brain-sync.sh        # Commit + pull + push

~/Library/CloudStorage/Dropbox/jarvis-private/   # COLD STORAGE (not on GitHub)
```

## Core Principles

### 1. Progressive Disclosure
- Don't read all context upfront; the hook already loads the essentials
- Search the brain (`brain-ask.py`) or grep only when the task needs it

### 2. Memory Management
- Let the hooks save session memory to `${JARVIS_BRAIN}/daily/`; nightly reflection promotes it
- Durable cross-body facts belong in the brain; build-time gotchas go in `jarvis-brain/notebooks/build-notes.md` (see `docs/MEMORY.md`)
- Respect Terry's preferences in `${JARVIS_BRAIN}/USER.md`; never edit `SOUL.md`

### 3. Skill Execution
- Skills are in `.agents/skills/` and `skills/`
- Always read `SKILL.md` before executing a skill
- Follow design requirements exactly
- Produce high-quality, detailed outputs

### 4. Human-in-the-Loop
- Confirm before sending, deleting or spending anything (see "Email, calendar, Drive" below)
- Present analysis and recommendations, await approval
- Log decisions and rationale (the daily log captures them)

## Development Phases

Phases 0–3B are complete. Full details in [`archive/engine-leftovers/PHASES-ARCHIVE.md`](../archive/engine-leftovers/PHASES-ARCHIVE.md).

| Phase | Shipped | One-liner |
|---|---|---|
| 0 | Jan 2026 | Terminal foundation, market data, first MACD signal |
| 1 | Feb 2026 | Full Asset Revesting workflow (screener → monitor → tracker) |
| 1-Ext | Feb 2026 | Content creation domain, 234+ pieces, multi-platform |
| 2 | Apr 2026 | Agent SDK, vector search, Gmail/Calendar, $0 cost |
| 3A | Apr 2026 | Persistent Bun server, CLI subprocess, 24/7 execution |
| 3B | Apr 2026 | Daily reflection, morning briefings, auto-memory |
| 2.0 | Nov 2026 | Brain repo, Hetzner server + Telegram, brain intake, archive of dropped lanes |
| 2.0 face | Nov 2026 | Brain Studio v1 (2026-11-21/22): 3D galaxy, two-way voice, local TTS, screen view |

**Current work:** JARVIS 2.0, `docs/jarvis-2.0/PLAN.md` §10.4. The always-on server (step 5) went live
2026-11-15 (`docs/jarvis-2.0/SERVER-PLAN.md`); step 6 (archive lanes) done 2026-11-15; Brain Studio v1
(step 9, `infra/laptop/brain-studio/`) done 2026-11-22; next is step 7 (dark factory on the VPS).

## Key References

- **Context recovery:** `~/code/jarvis-brain/MEMORY.md` and the newest `daily/` logs (loaded by the SessionStart hook); `brain-ask.py search` for anything older
- **JARVIS 2.0 plan and server:** `docs/jarvis-2.0/PLAN.md`, `docs/jarvis-2.0/SERVER-PLAN.md`; server health: `python3 ~/bin/jarvis-jobs/preflight.py`
- **Brain Studio:** `infra/laptop/brain-studio/README.md`
- **Archived lanes (investments, Camino, KeyAdvances, old phase docs):** [`archive/README.md`](archive/README.md)



## Council: second opinions from Codex and Gemini (Gemini added 2026-12-27)

When Terry asks for a second opinion, "ask the council", or consensus across models, follow
`.agents/skills/council/SKILL.md` (linked into `~/.claude/skills/council`). `council.py` sends one
neutral prompt to both; Claude records its own answer first, then reports all three verdicts,
disagreements in the jurors' own words, and its synthesis last, labeled as Claude's. Gemini runs through
Google's Antigravity CLI (`agy`) on Terry's Google sign-in. Subscriptions only: never propose a paid API key.

## Searching the brain (2026-11-17)

To find something in `jarvis-brain` by meaning (a past decision, a person, "what did we say about X"),
run this first instead of grepping blind. It works on the laptop and on the server:

```
python3 ~/code/jarvis/infra/laptop/brain-ask.py search "your question" [-k 8] [--full]
```

It prints the best-matching sections with their file paths (meaning + shared rare words, at most two
per file; new or changed files are indexed on the fly). Read the files it points to, then answer and
name the file. Grep is still right for exact strings (an ID, a filename). Embeddings come from Ollama's
`nomic-embed-text` on localhost (server: `infra/server/setup-ollama.sh`, user service `ollama`).

## Email, calendar, Drive (connected 2026-11-17)

Gmail, Google Calendar and Google Drive are claude.ai connectors on Terry's Google account
so every session (laptop, Telegram, server jobs) has them. **Read freely;
write drafts; never send, reply, forward, delete, or create/change calendar events without Terry's
explicit OK in this conversation.** Unattended job sessions (`CLAUDE_INVOKED_BY` set) are blocked from
those actions by `.claude/hooks/guard.py`. If a call fails with "requires additional permissions", Terry
reconnects that connector in claude.ai → Settings → Connectors and checks **Select all**.

