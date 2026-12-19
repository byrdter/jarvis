# oncam-kit: the graphic pieces for Terry's on-camera videos

The reusable graphics a storyboard (`04_cues/cues.md`) can call for, built once. The frame around them
(rail, chapter card, captions, camera box) is `../oncam-frame`. The list Terry and the storyboard use is
`jarvis-brain/workspaces/video/_shared/kit.md`; the look is `_shared/look.md` (navy, cream, gold: still a draft).

**See every piece on one page:** `demo/contact-sheet.jpg` (made by `build-demo.py --sheet`; pictures are not
kept in git, so run it once on a new machine).

## The pieces

| Piece (kit.md name) | Call | Example |
|---|---|---|
| folder tree | `Kit.folderTree` | `examples/folder-tree.html` |
| screen + outline + chip (a still capture, or a screen recording) | `Kit.screen` | `examples/screen.html`, `examples/screen-recording.html` |
| card over dimmed screen | `Kit.card` (after a `Kit.screen` in the same slot) | `examples/card.html` |
| before / after split (also "versus": two lists side by side) | `Kit.beforeAfter` | `examples/before-after.html` |
| numbered list tracker (also a ticking checklist) | `Kit.listTracker` | `examples/list-tracker.html` |
| flow diagram with a moving packet (also a loop) | `Kit.flow` | `examples/flow.html` |
| chip pills | `Kit.chips` (beside another piece in the same slot) | `examples/chips.html` |
| strike-through | `Kit.strike` | `examples/strike.html` |
| timeline | `Kit.timeline` | `examples/timeline.html` |
| dot grid | `Kit.dotGrid` | `examples/dot-grid.html` |
| ghost placeholders | `Kit.ghosts` | `examples/ghosts.html` |

Each piece's options are written at the top of its file in `pieces/`.

## Using a piece in a video

A cue's graphic is one file, `05_scene/graphics/<cue id>.html`. With the kit it is one call (copy an example):

```html
<script>
window.cue_2_3 = function(tl, t0, t1, slot){
  Kit.listTracker(tl, t0, t1, slot, {
    title: 'Three checks',
    items: [{text:'Claude extracts the claim', on:'first'},
            {text:'Code checks quotes and numbers', on:'second'}]
  });
};
</script>
```

`tools/scene.py build` loads `kit.css`, `kit.js` and every `pieces/*.js` into each chapter, so nothing is
copied per video. A piece fills its slot, whatever the layout (CORNER 1220×770, SPLIT 1020×780, VISUAL 1760×780).
Two pieces can share a slot (screen + card, tree + chips).

**Timing comes from the words.** Every item takes `on`:

| `on` | The item appears |
|---|---|
| `'the door'` | on the first of those spoken words in this cue (taken from `words.json`, so a re-cut moves it) |
| `2.4` | 2.4 seconds after the cue starts |
| left out | spread evenly across the cue |

Spoken words that are not found print `[kit] spoken words not found` in the browser console and the item falls
back to the even spread: copy the words exactly from `03_words/transcript.md`, as you do for a cue's quote.

**A real screen is never redrawn.** `Kit.screen` shows the capture itself and only draws over it. Get the
capture and the outline's place from a measurement, not by eye:

```bash
python3 ../../tools/capture-page.py https://arxiv.org/abs/1706.03762 05_scene/assets/A03-arxiv.png --select title=h1.title
```

It writes the picture and a `.json` with `size` and `rects` to paste into the call. Put a chip where it covers
nothing the viewer needs to read (`chipAt`).

## Rules the pieces keep

- All motion is on the chapter's timeline `tl`, between the cue's start and end.
- No text under 28 px; with few rows the type grows instead of leaving the slot empty. If a list does not fit,
  cut rows; do not shrink type.
- One thing appears at a time, on the word that names it. The current item is gold; finished ones turn teal.
- Anything held gets a small loop (a glow or a pulsing dot), so no frame sits frozen for 5 s.
- Red is only for something wrong or rejected (`Kit.strike`, a flipped cell in `Kit.dotGrid`).

## After any edit

```bash
python3 build-demo.py --all        # build, render one at a time, run the gates, make the contact sheet
```

`demo/gates.md` holds the result. The four gates are the ones the skill's `AGENTS.md` lists under "Check a scene
before Terry sees it". Then **look at `demo/contact-sheet.jpg`**: the gates cannot tell whether an outline is on
the right line or a chip is covering the text (the first build passed every gate with a chip over the abstract).

**Tested 2026-12-19** (HyperFrames 0.9.64): all 12 demos pass all four gates. Layout: 0 errors each. Motion:
96 to 134 change-events a minute, longest still stretch 1.9 s. A two-cue chapter built by the real
`scene.py build` with kit graphics also rendered and passed `scene.py gate`.

What the demos do not prove:
- They have no real footage (the camera box is a still stand-in) and their word timings are made up. The motion
  numbers include the captions, as every real shot does.
- `screen-recording` plays a generated test pattern; no real screen recording has been through it yet.
- Nothing here has been seen by Terry. The look is still his to approve.
