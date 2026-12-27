# JARVIS engine: start here

JARVIS is Terry's second brain and agentic-AI workbench. Two folders do all of it:

- **`~/code/jarvis`** (this repo, public): the **engine**, meaning scripts, hooks, skills, and the server and laptop jobs.
- **`~/code/jarvis-brain`** (private): the **brain**, meaning memory, knowledge, and the plain-text instructions the jobs follow.
  It has its own map: `~/code/jarvis-brain/AGENTS.md`. The plain-words tour is `~/code/jarvis-brain/HOW-JARVIS-WORKS.md`.

This file only routes. Read the one row that matches the task, then only what it points to.

## Where to go

| The task | Read |
|---|---|
| Any Byrddynasty / faceless / HyperFrames video work | `.agents/skills/jarvis-video-production/AGENTS.md` (that folder's map), then its `CHANNEL-RULES.md` |
| Terry's own on-camera videos | `~/code/jarvis-brain/workspaces/video/AGENTS.md` |
| Terry replies to the brief: "keep N", "drop that", "more like this", "fix the audit" | `~/code/jarvis-brain/workspaces/daily-brain/replies.md` |
| A scheduled job (collect, curate, brief, heartbeat, reflect, audit) | `~/code/jarvis-brain/workspaces/daily-brain/START-HERE.md` |
| Research papers, "open EBSCO", publishers, Tier 3 | `infra/laptop/RESEARCH-FETCHERS.md` and `~/code/jarvis-brain/workspaces/ai-absorption/START-HERE.md` |
| A research lens (a scholar's way of thinking, as a plain-text file) | `~/code/jarvis-brain/workspaces/lenses/START-HERE.md`; works list: `infra/laptop/lens-works.py` |
| A second opinion, "ask the council" | `.agents/skills/council/SKILL.md` (Codex and Gemini, on subscriptions; never a paid API key) |
| A Telegram voice note (`attachment_kind="voice"`) | `download_attachment`, then `~/code/jarvis/infra/server/transcribe.py <path>` (local Whisper, nothing leaves the server; setup: `infra/server/setup-whisper.sh`). Answer it and quote the transcript in one line so Terry can catch a mishearing |
| Where a fact should be saved | `docs/MEMORY.md` |
| How the pieces fit, folders, paths, past phases | `docs/ARCHITECTURE.md` |
| The server (health, timers, deploys) | `docs/jarvis-2.0/SERVER-PLAN.md`; health check: `python3 ~/bin/jarvis-jobs/preflight.py` |
| Brain Studio (voice, 3D galaxy) | `infra/laptop/brain-studio/README.md` |
| The plan and what's next | `~/code/jarvis-brain/HOW-JARVIS-WORKS.md` ("What's next"); the older build order is `docs/jarvis-2.0/PLAN.md` §10.4 |
| Test that any model can find its way in a folder (the walk test); run a local model on a folder | `tools/walk/walk.py` and `walk-test.py` (questions: `tools/walk/brain-questions.json`) |
| A new second brain for someone else (ICT University, an office, a class) | `templates/second-brain/README.md` |
| Old lanes (investments, Camino, KeyAdvances) | `archive/README.md` |

## Rules that apply to every task

1. **American English, always**, in everything JARVIS writes. Before a long deliverable ships, run the
   Britishism grep in `docs/AMERICAN-ENGLISH.md` and read the hits.
2. **Never send, reply, forward, delete, or create/change calendar events without Terry's OK in this
   conversation.** Read mail, calendar and Drive freely; write drafts. If a connector says "requires
   additional permissions", Terry reconnects it in claude.ai → Settings → Connectors and ticks **Select all**.
3. **Never edit `SOUL.md`.** Propose changes in `~/code/jarvis-brain/proposals/soul.md`.
4. **Confirm before spending money or deleting anything.** Present a recommendation; Terry decides.
5. **Measure, don't infer.** Check the real output (the rendered frame, the live job), not a document about it.
6. **Search the brain before asking Terry:**
   `python3 ~/code/jarvis/infra/laptop/brain-ask.py search "your question" [-k 8] [--full]`.
   It finds sections by meaning and names the file; read that file, then answer. Use grep for exact strings.
7. **All memory lives in the brain.** Session hooks write `jarvis-brain/daily/` and the nightly reflection
   promotes it. Build gotchas go in `jarvis-brain/notebooks/build-notes.md` (not `bd remember`). Details:
   `docs/MEMORY.md`.
8. **Shell commands non-interactive:** `cp -f`, `mv -f`, `rm -f`, `ssh -o BatchMode=yes`, `apt-get -y`.

<!-- BEGIN BEADS INTEGRATION v:1 profile:minimal hash:ca08a54f -->
## Beads Issue Tracker

This project uses **bd (beads)** for issue tracking. Run `bd prime` for full workflow context and commands.

### Quick Reference

```bash
bd ready              # Find available work
bd show <id>          # View issue details
bd update <id> --claim  # Claim work
bd close <id>         # Complete work
```

### Rules

- Use `bd` for ALL task tracking — do NOT use TodoWrite, TaskCreate, or markdown TODO lists
- Run `bd prime` for detailed command reference and session close protocol

## Session Completion

**When ending a work session**, you MUST complete ALL steps below. Work is NOT complete until `git push` succeeds.

**MANDATORY WORKFLOW:**

1. **File issues for remaining work** - Create issues for anything that needs follow-up
2. **Run quality gates** (if code changed) - Tests, linters, builds
3. **Update issue status** - Close finished work, update in-progress items
4. **PUSH TO REMOTE** - This is MANDATORY:
   ```bash
   git pull --rebase
   bd dolt push
   git push
   git status  # MUST show "up to date with origin"
   ```
5. **Clean up** - Clear stashes, prune remote branches
6. **Verify** - All changes committed AND pushed
7. **Hand off** - Provide context for next session

**CRITICAL RULES:**
- Work is NOT complete until `git push` succeeds
- NEVER stop before pushing - that leaves work stranded locally
- NEVER say "ready to push when you are" - YOU must push
- If push fails, resolve and retry until it succeeds
<!-- END BEADS INTEGRATION -->
