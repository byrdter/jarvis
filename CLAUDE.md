# JARVIS Project Guidelines

> **JARVIS** - Just A Rather Very Intelligent System  
> Terry's second brain and agentic-AI workbench, with Claude Code as its intelligent core.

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

## Memory: the brain is active, `jarvis-private` is cold

- **`${JARVIS_BRAIN}` is where JARVIS remembers.** The SessionStart hook (`.claude/hooks/load-brain.sh`)
  loads `SOUL.md`, `USER.md`, `MEMORY.md` and the two newest `daily/` logs. Search deeper by meaning with
  `brain-ask.py` (see "Searching the brain" below). Saving is automatic (see "Automatic memory" below).
- **`${JARVIS_PRIVATE}` is cold storage.** Do not read `context/CLAUDE.md` or update
  `context/memory/work-status.md` there; those files are retired. Go there only for media or an old video
  project.
- Where each kind of fact goes: "Memory doctrine" below.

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
├── agent-sdk/                   # Agent SDK code
├── skills/                      # Educational example skills
├── cli-tools/                   # Custom tools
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
- Durable cross-body facts belong in the brain; build-time gotchas go in `bd remember`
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

Phases 0–3B are complete. Full details in [`PHASES-ARCHIVE.md`](PHASES-ARCHIVE.md).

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

## Language: American English, always (Terry, 2026-08-24)

**Every word JARVIS produces uses American English.** Reports, video scripts and VO, on-screen text,
artifacts, PDFs, documentation, UI strings, code comments, commit messages — no exceptions, no
British spellings anywhere.

realize / organize / standardize · color / favor / behavior · center / meter / fiber ·
license (noun *and* verb) / defense / practice · check (not cheque) · installment / fulfill /
enrollment · traveling / modeling / labeled / canceled · aluminum · gray · while / among / program /
artifact / judgment · toward / forward (no trailing -s). Periods and commas go **inside** closing
quotes.

**This drift is unconscious, so catch it mechanically.** Grep any long-form deliverable before it
ships — the atlas shipped with 13 Britishisms and was already published and rendered to PDF before
Terry caught them:

```
grep -oiE '\b(realis\w*|recognis\w*|organis\w*|standardis\w*|customis\w*|utilis\w*|colour\w*|favour\w*|behaviour\w*|labour\w*|centre\w*|metre\w*|fibre\w*|licence|defence|offence|practise|cheque\w*|grey|whilst|amongst|programme\w*|instalment\w*|travelling|modelling|labelled|cancelled|aluminium|artefact\w*|enrol\b|fulfil\b|judgement|towards|backwards)\b' FILE | sort | uniq -c
```

Read the hits rather than blind-replacing — `specialist` and `analysis` are correct American English
and will show up as false positives.

## Terry's on-camera videos: the video workspace (2026-12-16)

Terry's own channel is **on camera** (his camera and teleprompter). Those videos are made in the folder
workspace `~/code/jarvis-brain/workspaces/video/` (after Jake Van Clief's ICM): read its `AGENTS.md`, then
only the current stage's `CONTEXT.md`. Six stages: script → take → words → cues → scene → render, a Terry
check at each gate. Everything below about faceless video applies to **Byrddynasty only**.

## Byrddynasty Video Content

**CRITICAL — for ANY video work (Byrddynasty / faceless / "Understanding AI" / produce a video
from a HeyGen take), the canonical skill is `jarvis-video-production`. Read it FIRST:**
- `.agents/skills/jarvis-video-production/SKILL.md` — then its `PIPELINE.md` (the end-to-end
  runbook: raw HeyGen take → finished master) and the `knowledge/` docs.

**MAXIMIZE HYPERFRAMES — do not settle for text + boxes.** Every scene must pick a technique whose
JOB matches the beat (proportion → dot-grid/ring, place → map, chronology → spatial-pan timeline,
relationship → constellation, comparison → split, verdict → ticker) from
`knowledge/HYPERFRAMES-TECHNIQUE-PALETTE.md`; a plain full-frame text card is allowed ONLY for a title
or landing line. The full capability set is installed and active (`hyperframes-animation`,
`hyperframes-keyframes`, `hyperframes-creative`, `hyperframes-registry`, `figma`, + the 142-block
`hyperframes add` registry) — reach into it. **Non-negotiable technical floor:** all motion on the
registered `tl` (a bare `gsap.to`/CSS `@keyframes`/`requestAnimationFrame` renders FROZEN), and every
scene MUST pass `tools/scene-validator.py` (the pre-render determinism gate) before Terry sees it.
Use the PINNED CLI (`hyperframes`, global **0.9.64** — verified 2026-11-17, re-pinned forward from 0.7.109 at the Ep 2 cold open; nothing in the season had rendered for a master) — never bare
`npx hyperframes`. **This line is the ONE source of truth**: `tools/check-cli-pin.py` parses the
version out of it. Do not restate the number in other docs; point at this line instead.
**The global binary SELF-UPDATES**: 0.7.84 → 0.7.87 inside one session on 2026-08-01, then
0.7.87 → 0.7.88 on 2026-08-02, then 0.7.88 → 0.7.90 on 2026-08-04, then 0.7.90 → 0.7.104 by
2026-08-10 (**14 patch versions while nobody was rendering**), then 0.7.104 → 0.7.107 by 2026-08-14
— caught by the gate at the start of the Ordinary Economics batch — **then 0.7.107 → 0.7.108
roughly twenty minutes later, INSIDE that same session, between stamping the batch and the first
render.** Nothing had rendered at either version, so no batch was mixed and re-pinning forward cost
nothing; the existing stamps read 0.7.90 / 0.7.98 and are complete. **Seven unchosen upgrades in a fortnight — THREE of them on 2026-08-15 alone**, the last
caught mid-batch by `--verify` after the endcard had already rendered at 0.7.108. Stamping at batch start is not ceremony: on 2026-08-14
the drift happened *between* the stamp and the render. — no upgrade was chosen and none would have
been noticed without the gate. So this number records what the current batch was rendered against,
it does not lock anything. Run `python3 tools/check-cli-pin.py --stamp <batch>` at batch start and
`--verify <batch>` before assembly; re-render the whole batch if it moved (PIPELINE.md Step 5).

**When the user asks for:** long-form videos, producing a video from a HeyGen recording, scene/visual
work, revisions, QC, or packaging → load `jarvis-video-production` and follow `PIPELINE.md` (9 steps).
State which skill you're using before acting, then run it; surface to the user at the final review.

**Everything needed lives in that one hub:**
- **`knowledge/RETENTION-AND-HOOKS.md` — READ FIRST when scripting. The channel standard from our real
  YouTube retention data: ~8-MIN target (keep viewers to the end), the **INFORMATION-FIRST** cold open
  that gives viewers a reason to continue (the first frame carries concrete, readable information — a
  named document, a filing, a real number — and the VO is about that thing → named-question loop; NO
  dark-ABSTRACT opens (mood is not information; dark is fine, *vague* is fatal), NO
  38-yr-bio/on-this-channel/today-we'll-explore boilerplate), the curiosity-gap hook rule (reveal
  FACTS, withhold MEANING; prefer a paradox; reveal up to the QUESTION, stop before the ANSWER), and
  the 2-shorts-per-video rule.** Proven on the V6 & V5 8-min recuts.
- **THE CHANNEL IS FACELESS. The avatar is gone — permanently.** Not a test, not a mode, no
  reversion path, no flag. No cold-open avatar, no avatar close, no avatar self-ID line, no HeyGen
  avatar take anywhere in the pipeline. First-person PLURAL throughout, no singular exception.
  Anything in an older doc describing this as a "~1-month test" with a "stop condition" is STALE —
  corrected 2026-08-02 by Terry. Do not reintroduce the avatar, do not add an opt-in for it, and do
  not propose reverting to face-first.
- **`knowledge/CONDUIT-VISUAL-SYSTEM.md` — what a finished video LOOKS like.** Two registers (cream
  evidence card / dark navy analysis panel) over a scrimmed, always-moving bed; a named component
  library (document card, dossier row, one-row-lit table, ghosted-slot grid, stat hero, browser chrome,
  annotation HUD, funding timeline, schematic map + docket, comparison split, stacked papers,
  constellation, landing card); progressive disclosure with **ghosted placeholders** (content must
  resolve within ~1.2s or it reads as a dead frame). **VO BINDING: ≥90% of runtime DENOTATIVE** — the
  visual illustrates the claim being made at that second; ≤10% atmospheric, only at
  transitions/breathers, NEVER on a beat carrying a number, date, name, citation or verdict. Source
  captures ≤35% of runtime — document pull-outs are one instrument, not the format. Density target
  45–60 change-events/min. Reference build = the Messi "Secretly an AI Investor" master.
- `PIPELINE.md` — the runbook. `tools/split-heygen.py` (intake), `tools/scene-validator.py`
  (determinism gate), `tools/deadspace-scan.py` (the citation-mode QC gate — run per scene AND on the
  assembled master), `tools/assemble-master.py` (master assembly).
- **VERIFY AGAINST THE ARTIFACT, NEVER AGAINST THE DOCUMENT.** Learned 2026-07-26: every defect found
  that day was already "documented." The dead-space gate was specified in prose and had never run; a
  card manifest asserted quotes were verbatim while the pixels disagreed; beat maps described a design
  two revisions old; the CLI pin disagreed with the installed binary in three files. Read the rendered
  PNG, not the YAML describing it. A written "verified" line is a claim, not a check. A gate that isn't
  a runnable script does not exist. And measure before asserting — counting lines in a plan is not
  measuring a render.
- `knowledge/HYPERFRAMES-LESSONS.md`, `knowledge/ASSEMBLY-AND-AVATAR.md`, `knowledge/VISUAL-SOURCING.md`
  (don't default to HyperFrames; non-literal/symbolic visuals; breathers).
- **`knowledge/CITATION-CARD-FORMAT.md` — the CURRENT STANDARD for evidence/argument explainers**
  (dark register + cream citation cards, hard-cut concat-FILTER assembly, dead-space QC gate,
  VO-anchored via `tools/cue.py`, and the 9:16 shorts system). Proven on *The Choice* (V1) &
  *Death of the Junior Engineer* (V2). **This is the only production mode** — the old avatar/xfade
  talking-head mode is retired with the avatar (2026-08-02).
- Asset library: canonical `asset-library/assets.db` (query by meaning via `search-assets-db.py`;
  see `references/ASSET-CONTRACT.md`). 196 assets tagged with `symbolizes`/`usable_as`.

**Hard rules learned in production:** all animation on the registered `tl` (free `gsap.to` does NOT
render); no static hold >5s (ambient motion + the freeze gate); VO-anchored timing; kicker labels
≥26px; run the QC gate on every scene before the user sees anything.

**Legacy (removed 2026-06-29):** the old `skills/video-production` (Remotion+HeyGen avatar) and
`skills/video-image-creation` (20–30s still-image) skills were deleted in favor of the single canonical
hub `jarvis-video-production` (git-recoverable if ever needed). The old global `byrddynasty-video-production`
skill is now a redirect to it. For one-off thumbnails/stills use `image-generation` + `cli-tools/make-text-card.py`.

## Key References

- **Context recovery:** `~/code/jarvis-brain/MEMORY.md` and the newest `daily/` logs (loaded by the SessionStart hook); `brain-ask.py search` for anything older
- **JARVIS 2.0 plan and server:** `docs/jarvis-2.0/PLAN.md`, `docs/jarvis-2.0/SERVER-PLAN.md`; server health: `python3 ~/bin/jarvis-jobs/preflight.py`
- **Brain Studio:** `infra/laptop/brain-studio/README.md`
- **Archived lanes (investments, Camino, KeyAdvances, old phase docs):** [`archive/README.md`](archive/README.md)


<!-- BEGIN BEADS INTEGRATION v:1 profile:minimal hash:ca08a54f -->
## Brain intake: collect, curate, steer (2026-11-15)

Every morning at 07:00 local the server collects ~20 AI-building sources (`infra/server/jobs/sources.toml`)
into an inbox (`~/.local/share/jarvis/inbox/YYYY-MM-DD/`, outside git, kept 30 days), and a curator
promotes what matters into `jarvis-brain/wiki/` under the rules in `jarvis-brain/wiki/CURATION.md`. The
10:00 brief lists what was added. **Terry steers, he never approves items.** When Terry reacts to a brain
addition ("drop that", "more like this", "stop collecting X"), add one dated line to the **Feedback**
section of `CURATION.md` (newest first) and, for "drop that", remove the fact from the wiki page too.
YouTube transcripts are made on the **laptop** (`infra/laptop/yt-transcribe.py`, hourly launchd job; YouTube blocks the server), with local whisper, and reach the curator through the inbox's `late.md`. Source changes go in `sources.toml` (then `infra/server/jobs/install.sh`). For "what did we see about
X lately?", grep the inbox as well as the wiki.

**Channel watch (2026-11-16):** new videos from channels Terry follows (`group = "watch"` in
`sources.toml`: Tina Huang, Grace Leung, Riley Brown, Ray Fu, Tom Crawshaw, Charlie Chang, Jeff Su) go
to `~/.local/share/jarvis/watch/YYYY-MM-DD/` on the server, never to the curator. Each gets a number
that never repeats, and the list follows the 10:00 brief. The laptop job adds transcripts. Files expire
after 7 days. **When Terry replies "keep N" (or 👍 N):**
1. Find N in `~/.local/share/jarvis/watch/IDS.md` and read the item, including its transcript if it
   has one.
2. Write what's worth keeping into the brain under `wiki/CURATION.md` rules:
   - the creator's `wiki/people/<creator>.md` page, created if missing: who they are, how they compete
     with Terry's channel, and a table row per kept video (what it shows, what it means for us)
   - durable how-to facts on tools/concepts pages
3. Commit with `scripts/brain-sync.sh`.
4. Reply with what was saved.

If there is no transcript yet, say so and save from the title and description. Competitor context:
`jarvis-brain/wiki/projects/channel-competitors.md`.

**Library (documents Terry keeps):** Terry drops PDFs/markdown in `~/JARVIS-Library/<creator>/`; the
laptop's hourly job (`infra/laptop/hourly.sh` → `ingest-library.py`) extracts text to
`jarvis-brain/raw/sources/<creator>/` and lists it in `raw/sources/PENDING.md`; the next curator run
writes a `wiki/people/<creator>.md` page plus tools/concepts knowledge. Originals stay put; the brain
is text only. Zubair's 16 packs are already in (`raw/sources/zubair/`, `wiki/people/zubair-trabzada.md`).
If Terry hands a document over in chat instead, copy it into `~/JARVIS-Library/<creator>/`.

## Library journals via EBSCO (2026-12-14)

Full-text PDFs of top journals come from Terry's university library access, fetched by
`infra/laptop/ebsco-fetch.py` through a dedicated, script-driven Chrome window (port 9333, profile
`~/.local/share/jarvis/ebsco-chrome`; Terry's own Chrome is never touched). Terry signs in there by hand;
everything else is automatic: `hourly.sh` runs `run-queue`, which works through the journal queue in
`~/.config/jarvis/ebsco.json` at human pace (12-30 s apart, 150 PDFs/day cap, the library license bans
bulk downloading), puts PDFs in `~/JARVIS-Research/licensed-pdfs/<CODE>/` and text in
`jarvis-brain/raw/research/journals/<CODE>/`. When the window is closed or the sign-in has expired it messages
Terry on Telegram once a day. **When Terry says "open EBSCO":** run `python3 -P infra/laptop/ebsco-fetch.py open`
and tell him to click "Sign in to your institution" in that window. It stops on any challenge page; never
try to get around one. EBSCO names some journals differently (e.g. "Information Systems Research (INFORMS)"); search by ISSN
(`IS 10477047`) when a name finds nothing. Business Source Premier has PDFs for AMR, ISR, OS, MISQ, AMJ, ASQ,
AM Annals, HBR and Management Science (the last two queued for AI papers only). SMJ, JMS, JMIS, JAIS, EJIS,
Research Policy, SMR and CMR only link out to publisher sites; JSIS and MISQE aren't there.

**Publisher journals (2026-12-14):** `infra/laptop/publisher-fetch.py` gets journals straight from the publisher in
the same window: Wiley (SMJ, JMS, ISJ, SEJ, JPIM) and Taylor & Francis (JMIS, EJIS). The library's OpenAthens
sign-in carries over, so there's no second sign-in. Crossref lists the articles; the publisher serves only each article
page and its PDF, 20-40 s apart, at most 100 a day per publisher (counted apart from EBSCO's 150). `hourly.sh` runs
EBSCO and each publisher side by side. Queues are in `~/.config/jarvis/publishers.json` under `queues.<publisher>`:
add a journal by ISSN. Another publisher is one folder with a `source.toml` (its article-page and PDF URL patterns) under
`jarvis-brain/workspaces/ai-absorption/pipelines/01-collect/sources/`. It stops
on any challenge page, exactly like the EBSCO fetcher. Not yet covered: Research Policy (Elsevier), JAIS (AIS), SMR, CMR.

**Where the PDFs live (2026-12-15):** downloads land in `~/JARVIS-Research/licensed-pdfs/` only briefly. Each hour
`hourly.sh` copies them to Google Drive (`gdrive:JARVIS-Research/licensed-pdfs`, rclone remote on the byrddynasty.com
Workspace account, 5 TB). At :40 `com.jarvis.papers-to-orico` moves PDFs older than 3 h to
`/Volumes/ORICO/JARVIS-Research/licensed-pdfs/`, and at :55 `com.jarvis.papers-to-drive` mirrors ORICO to Drive.
Manifests and ledgers stay on the laptop (the downloaders read them to skip what they have). Both jobs run a pinned
rclone (`~/.local/share/jarvis/bin/rclone`) directly, because macOS blocks launchd jobs from external drives: that one
binary has Full Disk Access, nothing else. If ORICO is unplugged, PDFs wait on the laptop. To re-extract text from a
moved PDF, read it from ORICO. The rclone remote uses rclone's shared Google client ID, which Google is retiring;
if uploads start failing, the fix is Terry's own OAuth client ID (rclone.org/drive/#making-your-own-client-id).

## Tier 3: openly licensed development evaluations (2026-12-15)

Cards from library journal texts are internal-only. `infra/laptop/tier3-collect.py` gathers evaluations of
digital and AI programs in developing countries whose license allows commercial use, so their cards can go
into paid proposal work with attribution. Sources: the World Bank Documents & Reports API (Policy Research
Working Papers, text from the Bank's own .txt) and CC BY / CC0 studies found through OpenAlex. The license
is always read from OpenAlex's location record (the World Bank's Open Knowledge Repository lists PRWPs as
cc-by), never assumed; no commercial license means not collected. **Not used:** 3ie's portal (its terms bar
commercial use of 3ie material), J-PAL (no license stated), IEG's site (Cloudflare challenge). Steps:
`discover` (keyword rules: method + digital/AI + developing country) → `screen` (Claude scores each abstract
for relevance, rigor, venue) → `fetch --top N` → `evidence-cards.py extract <ids>`. Data in
`jarvis-brain/raw/research/tier3/`. Commercial-eligible cards carry an `attribution` line for the CC BY credit.

## Council: second opinions from Codex (2026-12-16)

When Terry asks for a second opinion, "ask the council", or consensus across models, follow
`.agents/skills/council/SKILL.md` (linked into `~/.claude/skills/council`). `council.py` sends one
neutral prompt to Codex; Claude records its own answer first, then reports both verdicts,
disagreements in Codex's own words, and its synthesis last, labeled as Claude's. **Codex only:** no
Gemini (Google dropped its CLI for personal sign-ins and Terry won't pay for the API). Don't propose it.

## Research workspace (2026-12-16)

The research pipeline's instructions and judgment calls live as plain files in
`jarvis-brain/workspaces/ai-absorption/` (read its `START-HERE.md`), not in Python. `evidence-cards.py`,
`tier3-collect.py` and `publisher-fetch.py` read their prompts, the design-strength tiers and each
publisher's link patterns from there. Change *how* the research is judged by editing those files; license
rules and download limits stay in code (`opinions/licensing.md` lists them). A new publisher is a new folder
under `pipelines/01-collect/sources/` with a `source.toml`.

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

## Weekly brain audit (2026-11-17)

Sundays at 04:00 local the server's `audit.py` scores the brain's health (0–100) and writes numbered
proposed fixes to `jarvis-brain/audits/YYYY-MM-DD.md`; the brief carries one line. It changes nothing.
**When Terry replies "fix the audit" (all) or "fix 1, 3" (some):** open the newest file in `audits/`,
apply those fixes under `wiki/CURATION.md` rules (never SOUL.md or `daily/`), tick each `[ ]` → `[x]`,
commit with `scripts/brain-sync.sh`, and reply with what changed. Ask first if a fix would delete a page.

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

## Beads Issue Tracker

This project uses **bd (beads)** for issue tracking. Run `bd prime` to see full workflow context and commands.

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
