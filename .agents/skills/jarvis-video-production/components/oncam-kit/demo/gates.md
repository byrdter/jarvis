# oncam-kit demo gates

Run by `build-demo.py --gate`. Result: all pass.

| piece | scene-validator --frames | hyperframes layout | motion-scan | deadspace-scan |
|---|---|---|---|---|
| folder-tree | PASS | PASS | PASS | PASS |
| screen | PASS | PASS | PASS | PASS |
| screen-recording | PASS | PASS | PASS | PASS |
| card | PASS | PASS | PASS | PASS |
| before-after | PASS | PASS | PASS | PASS |
| list-tracker | PASS | PASS | PASS | PASS |
| flow | PASS | PASS | PASS | PASS |
| chips | PASS | PASS | PASS | PASS |
| strike | PASS | PASS | PASS | PASS |
| timeline | PASS | PASS | PASS | PASS |
| dot-grid | PASS | PASS | PASS | PASS |
| ghosts | PASS | PASS | PASS | PASS |

## folder-tree

```
scene-validator: VALIDATING 1 scenes in demo


🎬 folder-tree
  ·  composition duration = 20.20s
  ✓  video-backed scene — 17.80s GSAP gap covered by full-length video
  ✓  root/audio data-duration matches comp (1 checked)
  ✓  folder-tree clean ✨

═══ SUMMARY ═══
ALL CLEAN — 1 scenes, 0 issues.

layout: 0 errors, 6 warnings
  info panel_out_of_canvas div.stripes @0.25: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.05: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.05: Text extends outside the composition canvas.
  info panel_out_of_canvas div.stripes @2.05: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.075: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.075: Text extends outside the composition canvas.

motion-scan: demo/scenes/folder-tree/renders/folder-tree.mp4   20.2s

  PASS  density    41 events  121.8/min   (weak 55.0 · good 65.0 · strong 56.8)   ambient baseline 0.21
  PASS  static    longest   1.8s at t=18.1s   (floor 5.0s)
  PASS  blank     no dead/blank stretches
  PASS  bed       luma  27.2  texture(stddev)  24.5   (need mean>=20.0, stddev>=12.0)

  all checks pass

deadspace-scan: ✓ folder-tree.mp4: no black/blown frames
```

## screen

```
scene-validator: VALIDATING 1 scenes in demo


🎬 screen
  ·  composition duration = 19.70s
  ✓  video-backed scene — 17.30s GSAP gap covered by full-length video
  ✓  root/audio data-duration matches comp (1 checked)
  ✓  screen clean ✨

═══ SUMMARY ═══
ALL CLEAN — 1 scenes, 0 issues.

layout: 0 errors, 14 warnings
  warning container_overflow div.page @2.1: Element extends outside a clipping layout container.
  warning container_overflow div.page @2.35: Element extends outside a clipping layout container.
  warning container_overflow div.page @9.61: Element extends outside a clipping layout container.
  warning container_overflow div.page @9.64: Element extends outside a clipping layout container.
  info canvas_covered #bg @0: An opaque element covers the canvas above every other visible clip, so the frame shows only it.
  info panel_out_of_canvas div.stripes @0.25: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.05: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.05: Text extends outside the composition canvas.
  info panel_out_of_canvas div.stripes @2.05: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.075: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.075: Text extends outside the composition canvas.
  info container_overflow div.page @8.835: Element extends outside a clipping layout container.

motion-scan: demo/scenes/screen/renders/screen.mp4   19.7s

  PASS  density    39 events  118.8/min   (weak 55.0 · good 65.0 · strong 56.8)   ambient baseline 0.87
  PASS  static    longest   1.8s at t=17.6s   (floor 5.0s)
  PASS  blank     no dead/blank stretches
  PASS  bed       luma 146.1  texture(stddev) 113.0   (need mean>=20.0, stddev>=12.0)

  all checks pass

deadspace-scan: ✓ screen.mp4: no black/blown frames
```

## screen-recording

```
scene-validator: VALIDATING 1 scenes in demo


🎬 screen-recording
  ·  composition duration = 16.60s
  ✓  video-backed scene — 14.20s GSAP gap covered by full-length video
  ✓  root/audio data-duration matches comp (1 checked)
  ✓  screen-recording clean ✨

═══ SUMMARY ═══
ALL CLEAN — 1 scenes, 0 issues.

layout: 0 errors, 6 warnings
  info panel_out_of_canvas div.stripes @0.25: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.05: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.05: Text extends outside the composition canvas.
  info panel_out_of_canvas div.stripes @2.05: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.075: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.075: Text extends outside the composition canvas.

motion-scan: demo/scenes/screen-recording/renders/screen-recording.mp4   16.6s

  PASS  density    37 events  133.7/min   (weak 55.0 · good 65.0 · strong 56.8)   ambient baseline 21.66
  PASS  static    longest   1.3s at t=0.5s   (floor 5.0s)
  PASS  blank     no dead/blank stretches
  PASS  bed       luma  67.2  texture(stddev)  64.5   (need mean>=20.0, stddev>=12.0)

  all checks pass

deadspace-scan: ✓ screen-recording.mp4: no black/blown frames
```

## card

```
scene-validator: VALIDATING 1 scenes in demo


🎬 card
  ·  composition duration = 14.50s
  ✓  video-backed scene — 12.10s GSAP gap covered by full-length video
  ✓  root/audio data-duration matches comp (1 checked)
  ✓  card clean ✨

═══ SUMMARY ═══
ALL CLEAN — 1 scenes, 0 issues.

layout: 0 errors, 9 warnings
  warning container_overflow div.page @2.1: Element extends outside a clipping layout container.
  warning container_overflow div.page @2.2: Element extends outside a clipping layout container.
  warning container_overflow div.page @2.35: Element extends outside a clipping layout container.
  info panel_out_of_canvas div.stripes @0.25: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.05: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.05: Text extends outside the composition canvas.
  info panel_out_of_canvas div.stripes @2.05: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.075: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.075: Text extends outside the composition canvas.

motion-scan: demo/scenes/card/renders/card.mp4   14.5s

  PASS  density    25 events  103.4/min   (weak 55.0 · good 65.0 · strong 56.8)   ambient baseline 0.14
  PASS  static    longest   1.9s at t=12.3s   (floor 5.0s)
  PASS  blank     no dead/blank stretches
  PASS  bed       luma  77.3  texture(stddev)  79.6   (need mean>=20.0, stddev>=12.0)

  all checks pass

deadspace-scan: ✓ card.mp4: no black/blown frames
```

## before-after

```
scene-validator: VALIDATING 1 scenes in demo


🎬 before-after
  ·  composition duration = 19.10s
  ✓  video-backed scene — 16.70s GSAP gap covered by full-length video
  ✓  root/audio data-duration matches comp (1 checked)
  ✓  before-after clean ✨

═══ SUMMARY ═══
ALL CLEAN — 1 scenes, 0 issues.

layout: 0 errors, 7 warnings
  info canvas_covered #bg @0: An opaque element covers the canvas above every other visible clip, so the frame shows only it.
  info panel_out_of_canvas div.stripes @0.25: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.05: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.05: Text extends outside the composition canvas.
  info panel_out_of_canvas div.stripes @2.05: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.075: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.075: Text extends outside the composition canvas.

motion-scan: demo/scenes/before-after/renders/before-after.mp4   19.1s

  PASS  density    42 events  131.9/min   (weak 55.0 · good 65.0 · strong 56.8)   ambient baseline 0.36
  PASS  static    longest   1.8s at t=17.0s   (floor 5.0s)
  PASS  blank     no dead/blank stretches
  PASS  bed       luma  29.4  texture(stddev)  24.1   (need mean>=20.0, stddev>=12.0)

  all checks pass

deadspace-scan: ✓ before-after.mp4: no black/blown frames
```

## list-tracker

```
scene-validator: VALIDATING 1 scenes in demo


🎬 list-tracker
  ·  composition duration = 17.30s
  ✓  video-backed scene — 14.90s GSAP gap covered by full-length video
  ✓  root/audio data-duration matches comp (1 checked)
  ✓  list-tracker clean ✨

═══ SUMMARY ═══
ALL CLEAN — 1 scenes, 0 issues.

layout: 0 errors, 6 warnings
  info panel_out_of_canvas div.stripes @0.25: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.05: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.05: Text extends outside the composition canvas.
  info panel_out_of_canvas div.stripes @2.05: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.075: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.075: Text extends outside the composition canvas.

motion-scan: demo/scenes/list-tracker/renders/list-tracker.mp4   17.3s

  PASS  density    32 events  111.0/min   (weak 55.0 · good 65.0 · strong 56.8)   ambient baseline 1.35
  PASS  static    longest   1.6s at t=0.4s   (floor 5.0s)
  PASS  blank     no dead/blank stretches
  PASS  bed       luma  37.7  texture(stddev)  27.5   (need mean>=20.0, stddev>=12.0)

  all checks pass

deadspace-scan: ✓ list-tracker.mp4: no black/blown frames
```

## flow

```
scene-validator: VALIDATING 1 scenes in demo


🎬 flow
  ·  composition duration = 17.20s
  ✓  video-backed scene — 14.80s GSAP gap covered by full-length video
  ✓  root/audio data-duration matches comp (1 checked)
  ✓  flow clean ✨

═══ SUMMARY ═══
ALL CLEAN — 1 scenes, 0 issues.

layout: 0 errors, 7 warnings
  info canvas_covered #bg @0: An opaque element covers the canvas above every other visible clip, so the frame shows only it.
  info panel_out_of_canvas div.stripes @0.25: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.05: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.05: Text extends outside the composition canvas.
  info panel_out_of_canvas div.stripes @2.05: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.075: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.075: Text extends outside the composition canvas.

motion-scan: demo/scenes/flow/renders/flow.mp4   17.2s

  PASS  density    35 events  122.1/min   (weak 55.0 · good 65.0 · strong 56.8)   ambient baseline 2.96
  PASS  static    longest   1.4s at t=0.4s   (floor 5.0s)
  PASS  blank     no dead/blank stretches
  PASS  bed       luma  26.3  texture(stddev)  23.3   (need mean>=20.0, stddev>=12.0)

  all checks pass

deadspace-scan: ✓ flow.mp4: no black/blown frames
```

## chips

```
scene-validator: VALIDATING 1 scenes in demo


🎬 chips
  ·  composition duration = 15.20s
  ✓  video-backed scene — 12.80s GSAP gap covered by full-length video
  ✓  root/audio data-duration matches comp (1 checked)
  ✓  chips clean ✨

═══ SUMMARY ═══
ALL CLEAN — 1 scenes, 0 issues.

layout: 0 errors, 6 warnings
  info panel_out_of_canvas div.stripes @0.25: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.05: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.05: Text extends outside the composition canvas.
  info panel_out_of_canvas div.stripes @2.05: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.075: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.075: Text extends outside the composition canvas.

motion-scan: demo/scenes/chips/renders/chips.mp4   15.2s

  PASS  density    30 events  118.4/min   (weak 55.0 · good 65.0 · strong 56.8)   ambient baseline 0.54
  PASS  static    longest   1.8s at t=13.1s   (floor 5.0s)
  PASS  blank     no dead/blank stretches
  PASS  bed       luma  27.3  texture(stddev)  24.0   (need mean>=20.0, stddev>=12.0)

  all checks pass

deadspace-scan: ✓ chips.mp4: no black/blown frames
```

## strike

```
scene-validator: VALIDATING 1 scenes in demo


🎬 strike
  ·  composition duration = 16.60s
  ✓  video-backed scene — 14.20s GSAP gap covered by full-length video
  ✓  root/audio data-duration matches comp (1 checked)
  ✓  strike clean ✨

═══ SUMMARY ═══
ALL CLEAN — 1 scenes, 0 issues.

layout: 0 errors, 6 warnings
  info panel_out_of_canvas div.stripes @0.25: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.05: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.05: Text extends outside the composition canvas.
  info panel_out_of_canvas div.stripes @2.05: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.075: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.075: Text extends outside the composition canvas.

motion-scan: demo/scenes/strike/renders/strike.mp4   16.6s

  PASS  density    34 events  122.9/min   (weak 55.0 · good 65.0 · strong 56.8)   ambient baseline 0.84
  PASS  static    longest   1.9s at t=14.4s   (floor 5.0s)
  PASS  blank     no dead/blank stretches
  PASS  bed       luma  37.1  texture(stddev)  24.9   (need mean>=20.0, stddev>=12.0)

  all checks pass

deadspace-scan: ✓ strike.mp4: no black/blown frames
```

## timeline

```
scene-validator: VALIDATING 1 scenes in demo


🎬 timeline
  ·  composition duration = 17.90s
  ✓  video-backed scene — 15.50s GSAP gap covered by full-length video
  ✓  root/audio data-duration matches comp (1 checked)
  ✓  timeline clean ✨

═══ SUMMARY ═══
ALL CLEAN — 1 scenes, 0 issues.

layout: 0 errors, 7 warnings
  info canvas_covered #bg @0: An opaque element covers the canvas above every other visible clip, so the frame shows only it.
  info panel_out_of_canvas div.stripes @0.25: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.05: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.05: Text extends outside the composition canvas.
  info panel_out_of_canvas div.stripes @2.05: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.075: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.075: Text extends outside the composition canvas.

motion-scan: demo/scenes/timeline/renders/timeline.mp4   17.9s

  PASS  density    36 events  120.7/min   (weak 55.0 · good 65.0 · strong 56.8)   ambient baseline 0.24
  PASS  static    longest   1.8s at t=15.8s   (floor 5.0s)
  PASS  blank     no dead/blank stretches
  PASS  bed       luma  24.8  texture(stddev)  24.5   (need mean>=20.0, stddev>=12.0)

  all checks pass

deadspace-scan: ✓ timeline.mp4: no black/blown frames
```

## dot-grid

```
scene-validator: VALIDATING 1 scenes in demo


🎬 dot-grid
  ·  composition duration = 20.00s
  ✓  video-backed scene — 17.60s GSAP gap covered by full-length video
  ✓  root/audio data-duration matches comp (1 checked)
  ✓  dot-grid clean ✨

═══ SUMMARY ═══
ALL CLEAN — 1 scenes, 0 issues.

layout: 0 errors, 6 warnings
  info panel_out_of_canvas div.stripes @0.25: Painted panel extends outside the composition canvas.
  info canvas_overflow #card > div:nth-of-type(3) @2.05: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.05: Text extends outside the composition canvas.
  info panel_out_of_canvas div.stripes @2.05: Painted panel extends outside the composition canvas.
  info canvas_overflow #card > div:nth-of-type(3) @2.075: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.075: Text extends outside the composition canvas.

motion-scan: demo/scenes/dot-grid/renders/dot-grid.mp4   20.0s

  PASS  density    41 events  123.0/min   (weak 55.0 · good 65.0 · strong 56.8)   ambient baseline 0.46
  PASS  static    longest   1.3s at t=0.5s   (floor 5.0s)
  PASS  blank     no dead/blank stretches
  PASS  bed       luma  29.0  texture(stddev)  28.2   (need mean>=20.0, stddev>=12.0)

  all checks pass

deadspace-scan: ✓ dot-grid.mp4: no black/blown frames
```

## ghosts

```
scene-validator: VALIDATING 1 scenes in demo


🎬 ghosts
  ·  composition duration = 15.60s
  ✓  video-backed scene — 13.20s GSAP gap covered by full-length video
  ✓  root/audio data-duration matches comp (1 checked)
  ✓  ghosts clean ✨

═══ SUMMARY ═══
ALL CLEAN — 1 scenes, 0 issues.

layout: 0 errors, 7 warnings
  info canvas_covered #bg @0: An opaque element covers the canvas above every other visible clip, so the frame shows only it.
  info panel_out_of_canvas div.stripes @0.25: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.05: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.05: Text extends outside the composition canvas.
  info panel_out_of_canvas div.stripes @2.05: Painted panel extends outside the composition canvas.
  info canvas_overflow div.num @2.075: Text extends outside the composition canvas.
  info canvas_overflow div.title @2.075: Text extends outside the composition canvas.

motion-scan: demo/scenes/ghosts/renders/ghosts.mp4   15.6s

  PASS  density    25 events   96.2/min   (weak 55.0 · good 65.0 · strong 56.8)   ambient baseline 0.32
  PASS  static    longest   1.4s at t=0.4s   (floor 5.0s)
  PASS  blank     no dead/blank stretches
  PASS  bed       luma  28.8  texture(stddev)  24.2   (need mean>=20.0, stddev>=12.0)

  all checks pass

deadspace-scan: ✓ ghosts.mp4: no black/blown frames
```

