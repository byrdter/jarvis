# Byrddynasty video skill: start here

This folder makes **faceless Byrddynasty videos** (and KeyAdvances). This file only routes: find the row
for the task, read that file, and nothing else. The full operator guide is `SKILL.md`; the standing rules
are `CHANNEL-RULES.md` (read it before any video work).

**Not this folder:** Terry's own **on-camera** videos are made in `~/code/jarvis-brain/workspaces/video/`
(start at its `AGENTS.md`). The tools `new-video.py`, `make-record.py`, `words.py`, `cues.py`, `stills.py`,
`scene.py`, `master.py` and `capture-page.py` in `tools/` belong to that workspace, and so do the components
`components/oncam-frame` (the frame) and `components/oncam-kit` (the graphic pieces; its `README.md` lists them,
`build-demo.py --all` tests them).

## Where to go

| The task | Read or run |
|---|---|
| Standing rules: faceless, ~8 minutes, "we" voice, the pinned HyperFrames CLI version | `CHANNEL-RULES.md` (the CLI pin line is the one source of truth; `tools/check-cli-pin.py` checks it) |
| The whole run, take to finished master, in order | `PIPELINE.md` |
| Is there demand for this title? | `tools/demand-probe.py`; more in `knowledge/RETENTION-AND-HOOKS.md` §7 |
| Study a competitor's proven video | `tools/outlier-scan.py`, then `tools/teardown.py` and `tools/shot-census.py` |
| Research and write the script | `SCRIPTING.md`; `tools/research-topic.py`, `tools/scaffold-script.py` |
| The opening, hooks, retention | `knowledge/RETENTION-AND-HOOKS.md` |
| Story structure; check the narration draft before recording | `knowledge/NARRATIVE-STRUCTURE.md`; `tools/narrative-measure.py` |
| A beat names or shows a living public figure | `knowledge/CELEBRITY-USE-CHECKLIST.md` (before scripting or sourcing it) |
| Find real footage for a beat | `knowledge/FOOTAGE-SOURCING.md`; `tools/archival-search.py`, `tools/bed-source.py` |
| How a scene should look | `knowledge/CONDUIT-VISUAL-SYSTEM.md`, `knowledge/HYPERFRAMES-TECHNIQUE-PALETTE.md`, `knowledge/TEXT-CONTAINER-PALETTE.md` |
| Citation cards | `knowledge/CITATION-CARD-FORMAT.md`; document capture: `cli-tools/make-citation-card.py` (engine root); source blocks capture: `tools/make-pullquote-card.py` |
| Split a recorded take into scenes | `tools/split-heygen.py` (PIPELINE Step 1) |
| Pin animation to the narration | `tools/cue.py`, `tools/reanchor.py` |
| HyperFrames build gotchas | `knowledge/HYPERFRAMES-LESSONS.md` |
| The determinism gate (every scene must pass it before Terry sees it) | `tools/scene-validator.py <project>/hyperframes-v3 --frames`; it is one of the four checks in the next row |
| **Check a scene before Terry sees it** | all of: `tools/scene-validator.py --frames` (determinism, static holds, white frames); `hyperframes layout <scene> --at-transitions --json` (text overlap, must be 0 errors); `tools/motion-scan.py` (motion density and moving bed); `tools/deadspace-scan.py` (black or blown-out frames) |
| Assemble the master | `tools/assemble-master-concat.py` (hard cuts; the standard). `tools/assemble-master.py` is the retired avatar path |
| Before publishing | `tools/prepublish-check.py`; `references/QC-PASS.md` |
| A channel's profile (scope, cadence, Shorts policy) | `references/channel-profiles/` |
| Past decisions and channel studies | `knowledge/` (teardowns are named `*-CHANNEL-TEARDOWN.md`; decisions `DECISION-RECORD-*.md`) |
| Claude token use and cost across sessions | `tools/usage-audit.py`, `tools/usage-cost.py` |

## Rules for this folder

- A rule lives in one file; other files point to it. Don't restate the CLI version anywhere else.
- A check that isn't a runnable script doesn't count as a check: run the tools above, don't judge by eye.
- When you add a tool or a knowledge file, add its row here.
