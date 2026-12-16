# Video channel rules

> Moved here from the engine's CLAUDE.md on 2026-12-16, word for word, when CLAUDE.md became a short router.
> Read this before ANY video work. `tools/check-cli-pin.py` reads the HyperFrames pin from this file.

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

