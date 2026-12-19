#!/usr/bin/env python3
"""scene.py: stage 05 of the video workspace. Build one HyperFrames project per chapter.

    python3 scene.py build  <video-folder>          # writes 05_scene/ch01/, ch02/, ...
    python3 scene.py render <video-folder> [--ch 2] [--quality draft]   # renders each to 05_scene/chNN.mp4
    python3 scene.py gate   <video-folder>          # determinism + frozen-frame gates -> 05_scene/gates.md

Each chapter project holds Terry's footage (its slice of 02_take/cut.mp4) and the frame from
components/oncam-frame (progress rail, chapter card, captions, camera box), with one graphic slot per
cue. A cue's graphic is its own file, 05_scene/graphics/<cue id>.html (e.g. graphics/2.3.html); a cue
without one shows a dashed "ghost" box with its description, so the storyboard can be reviewed before any
graphic is built. Rebuilding is always safe: scene.py writes only chNN/ folders, never graphics/.

A graphic file is markup for the slot, plus (optionally) a script defining
    window.cue_2_3 = function(tl, t0, t1, slot) { ... }       // t0/t1: the cue's start/end in the chapter
All of its motion goes on tl, between t0 and t1. The kit pieces (components/oncam-kit: Kit.folderTree,
Kit.screen, Kit.flow ...) are loaded into every chapter, so most graphic files are one call to a piece.
In a graphic file, {{start}}, {{end}} and {{dur}} become the cue's times in the chapter (a screen
recording needs them: <video class="clip" data-start="{{start}}" data-duration="{{dur}}" ...>).
Everything in 05_scene/assets/ is linked into each chapter's assets/ folder, so `assets/A03-page.png` works.
"""
import argparse, json, os, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent / "components" / "oncam-frame"
PIECES = HERE.parent / "components" / "oncam-kit"
GSAP = "https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"
FPS = 30


def caption_groups(words, t0, t1):
    """2 to 4 words per caption; break after punctuation, at a pause, or when a group runs long."""
    ws = [w for w in words if t0 <= w["start"] < t1]
    groups, cur = [], []
    for i, w in enumerate(ws):
        cur.append(w)
        nxt = ws[i + 1] if i + 1 < len(ws) else None
        brk = (len(cur) >= 4 or re.search(r"[.?!,;:]$", w["w"]) or nxt is None
               or nxt["start"] - w["end"] > 0.35 or w["end"] - cur[0]["start"] > 1.6)
        if brk and (len(cur) >= 2 or nxt is None or nxt["start"] - w["end"] > 0.35):
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    out = []
    for g in groups:
        s = g[0]["start"] - t0
        e = g[-1]["end"] - t0 + 0.15
        out.append({"s": round(max(0, s), 2), "e": round(e, 2),
                    "words": [{"w": w["w"], "t": round(w["start"] - t0, 2)} for w in g]})
    for a, b in zip(out, out[1:]):       # never two captions on screen at once
        a["e"] = min(a["e"], b["s"])
    return out


def link_media(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)                 # same disk: no copy
    except OSError:
        shutil.copy2(src, dst)


def kit_source():
    """The frame plus every kit piece, as one stylesheet and one script."""
    css = (KIT / "frame.css").read_text() + "\n" + (PIECES / "kit.css").read_text()
    js = "\n".join([(KIT / "frame.js").read_text(), (PIECES / "kit.js").read_text()] +
                   [p.read_text() for p in sorted((PIECES / "pieces").glob("*.js"))])
    return css, js


def fill_times(fragment, start, end):
    """{{start}}, {{end}}, {{dur}} in a graphic file: the cue's times in its chapter."""
    for k, val in (("start", start), ("end", end), ("dur", round(end - start, 2))):
        fragment = fragment.replace("{{" + k + "}}", str(val))
    return fragment


FOOTAGE = ('<video id="footage" class="clip" src="assets/cut.mp4" data-start="0" data-duration="{dur}" '
           'data-media-start="{mstart}" data-volume="1" data-has-audio="true" playsinline></video>')


def page(title, dur, slots, F, cam):
    """One chapter's index.html. `cam` is what sits in the camera box (the footage tag, or a stand-in)."""
    css, js = kit_source()
    return PAGE.format(title=esc(title), gsap=GSAP, css=css, js=js, dur=dur, cam=cam,
                       slots="\n".join(slots), F=json.dumps(F))


def build(video):
    v = Path(video).expanduser().resolve()
    cj, wj, media = v / "05_scene" / "cues.json", v / "03_words" / "words.json", v / "02_take" / "cut.mp4"
    for p in (cj, wj, media):
        if not p.exists():
            sys.exit(f"[scene] missing {p} (cues.json comes from `cues.py build`)")
    C, words = json.loads(cj.read_text()), json.loads(wj.read_text())
    gdir = v / "05_scene" / "graphics"
    adir = v / "05_scene" / "assets"
    chapters = [{"id": c["id"], "title": c["title"]} for c in C["chapters"]]
    built = []
    for n, ch in enumerate(C["chapters"]):
        t0, t1 = ch["start"], ch["end"]
        dur = round(t1 - t0, 2)
        cues = [c for c in C["cues"] if c["chapter"] == ch["id"]]
        rel = [{"id": c["id"], "layout": c["layout"], "start": round(c["start"] - t0, 2),
                "end": round(c["end"] - t0, 2), "desc": c["desc"]} for c in cues]
        slots, have = [], 0
        for c in cues:
            sid = c["id"].replace(".", "-")
            frag = gdir / f"{c['id']}.html"
            if frag.exists():
                inner = fill_times(frag.read_text(encoding="utf-8"), round(c["start"] - t0, 2), round(c["end"] - t0, 2))
                have += 1
            elif c["layout"] == "CAM":
                continue                    # CAM with no graphic: just Terry
            else:
                inner = (f'<div class="ghost"><div class="k">cue {c["id"]} · {c["layout"]} · graphic not built</div>'
                         f'<div class="d">{esc(c["desc"])}</div></div>')
            slots.append(f'<div class="slot" id="slot-{sid}">{inner}</div>')
        F = {"chapters": chapters, "now": n, "dur": dur, "cues": rel, "caps": caption_groups(words, t0, t1)}
        d = v / "05_scene" / f"ch{n + 1:02d}"
        d.mkdir(parents=True, exist_ok=True)
        link_media(media, d / "assets" / "cut.mp4")
        for a in sorted(adir.glob("*")) if adir.is_dir() else []:
            if a.is_file() and not a.name.startswith("."):
                link_media(a, d / "assets" / a.name)
        write_if_changed(d / "hyperframes.json", json.dumps({"width": 1920, "height": 1080, "fps": FPS, "duration": dur}))
        changed = write_if_changed(d / "index.html", page(
            f'{ch["id"]} · {ch["title"]}', dur, slots, F, FOOTAGE.format(dur=dur, mstart=t0)))
        built.append(d)
        print(f"[scene] ch{n + 1:02d} {ch['title']!r}: {dur:.1f} s, {len(cues)} cues, {have} graphics built, "
              f"{len(F['caps'])} captions" + ("" if changed else " (unchanged)"))
    return built


def write_if_changed(path, text):
    """Rewrite only when the content differs, so an unchanged chapter keeps its render."""
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.write_text(text, encoding="utf-8")
    return True


def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8" />
<title>{title}</title>
<script src="{gsap}"></script>
<!-- Built by tools/scene.py from 05_scene/cues.json. Do not edit: change cues.md or graphics/, rebuild. -->
<style>
{css}
</style></head>
<body>
<div id="root" class="clip" data-composition-id="root" data-width="1920" data-height="1080" data-start="0" data-duration="{dur}">
  <div id="bg"><div class="dots"></div><div class="vig"></div></div>
  <div id="cam">{cam}</div>
  <div id="cam-label">Terry Byrd</div>
{slots}
  <div id="rail"></div>
  <div id="caps"></div>
  <div id="card"><div class="stripes"></div><div class="disc"></div><div class="num"></div><div class="title"></div></div>
</div>
<script>
{js}
</script>
<script>
const tl = gsap.timeline({{paused:true}});
window.__timelines = window.__timelines || {{}};
window.__timelines["root"] = tl;
window.KIT_F = {F};          // the kit reads the chapter's words from here (Kit.clock)
mountFrame(tl, window.KIT_F);
</script>
</body></html>
"""


def render(video, only=None, quality="looks"):
    v = Path(video).expanduser().resolve()
    chs = sorted((v / "05_scene").glob("ch[0-9][0-9]"))
    if not chs:
        sys.exit("[scene] nothing built yet: run `scene.py build` first")
    for d in chs:
        if only and d.name != f"ch{int(only):02d}":
            continue
        out = v / "05_scene" / f"{d.name}.mp4"
        print(f"[scene] rendering {d.name} -> {out.name}")
        r = subprocess.run(["hyperframes", "render", str(d), "-o", str(out), "-q", quality, "--quiet"])
        if r.returncode:
            sys.exit(f"[scene] render failed for {d.name}")


def gate(video):
    """Run the determinism gate on every chapter project and the frozen-frame gate on every render.
    Writes 05_scene/gates.md; exit 1 if anything fails."""
    import tempfile, re as _re
    v = Path(video).expanduser().resolve()
    chs = sorted((v / "05_scene").glob("ch[0-9][0-9]"))
    if not chs:
        sys.exit("[scene] nothing built yet")
    strip = lambda t: _re.sub(r"\x1b\[[0-9;]*m", "", t)
    report, bad = ["# Gates", ""], False
    with tempfile.TemporaryDirectory() as td:       # scene-validator looks for <dir>/scenes/*
        (Path(td) / "scenes").mkdir()
        for d in chs:
            (Path(td) / "scenes" / d.name).symlink_to(d)
        r = subprocess.run([sys.executable, str(HERE / "scene-validator.py"), td], capture_output=True, text=True)
        out = strip(r.stdout + r.stderr)
        ok = r.returncode == 0 and "ALL CLEAN" in out
        bad |= not ok
        report += ["## Determinism (scene-validator.py)", "", "PASS" if ok else "FAIL", "", "```", out.strip()[-3000:], "```", ""]
    report += ["## Frozen frames (motion-scan.py)", ""]
    for d in chs:
        mp4 = v / "05_scene" / f"{d.name}.mp4"
        if not mp4.exists():
            report.append(f"- {d.name}: not rendered yet"); bad = True; continue
        r = subprocess.run([sys.executable, str(HERE / "motion-scan.py"), str(mp4)], capture_output=True, text=True)
        out = strip(r.stdout + r.stderr)
        ok = "all checks pass" in out
        bad |= not ok
        report.append(f"- {d.name}: {'PASS' if ok else 'FAIL'}")
        if not ok:
            report += ["```", out.strip()[-1500:], "```"]
    (v / "05_scene" / "gates.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"[scene] gates {'FAILED' if bad else 'passed'}: {v / '05_scene' / 'gates.md'}")
    if bad:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["build", "render", "gate"])
    ap.add_argument("video")
    ap.add_argument("--ch", help="render one chapter only (its number)")
    ap.add_argument("--quality", default="looks", help="draft for quick checks; looks (default) for the master")
    a = ap.parse_args()
    if a.command == "build":
        build(a.video)
    elif a.command == "gate":
        gate(a.video)
    else:
        render(a.video, a.ch, a.quality)


if __name__ == "__main__":
    main()
