# oncam-frame: the frame for Terry's on-camera videos

The pieces on (almost) every shot, built once and reused by every video:

| Piece | What it does |
|---|---|
| camera box | Terry's footage; moves between four layouts at each cue: CAM (full frame), CORNER (512×288 box, lower right, labeled TERRY BYRD), SPLIT (left 760 px), VISUAL (hidden) |
| progress rail | top left: one dot per chapter (done, current in gold, to come) and the chapter name; hidden on CAM shots |
| chapter card | full-frame wipe at the start of each chapter: striped gold panel, big number, title; off screen by 2.1 s. Nothing appears underneath it: the rail, the camera label and a chapter's first graphic wait until it has left (2026-12-19) |
| captions | 2 to 4 words at a time, the word being spoken in gold, never two on screen at once; they stay on top of the chapter card |
| graphic slot | one per cue, placed by layout; holds the cue's graphic (`05_scene/graphics/<id>.html`) or a dashed ghost box with the storyboard's description |

Files: `frame.css` (the look: colors from `jarvis-brain/workspaces/video/_shared/look.md`, still a draft),
`frame.js` (`mountFrame(tl, F)`; every motion on the registered `tl`). `tools/scene.py` inlines both into
one HyperFrames project per chapter, together with the graphic pieces in `../oncam-kit`; nothing here is
edited per video.

**Tested 2026-12-17** on a 3-minute real clip: `hyperframes check` clean apart from caption "line_unread"
warnings (those rules are for text a viewer has to read; captions follow speech they hear),
scene-validator clean, motion-scan pass, 62 s of chapter rendered in 19 s (draft quality).
