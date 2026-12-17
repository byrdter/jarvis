#!/usr/bin/env python3
"""stills.py: stage 05 of the video workspace. One frame per cue, a review sheet per chapter.

    python3 stills.py <video-folder> [--ch 2]

Takes each cue's frame 0.8 s after it starts (when its graphic has settled) and lays the frames out in
05_scene/stills/chNN.jpg, each labeled with the cue, its layout, its time in the video and what the
storyboard says should be on screen, so Terry can review a chapter without playing it.
Frames come from the rendered chapter (05_scene/chNN.mp4) when it exists and is newer than the
chapter's index.html; otherwise straight from the HyperFrames project (`hyperframes snapshot`).
"""
import argparse, json, subprocess, sys, tempfile, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

TW, TH, COLS = 640, 360, 3
SETTLE = 0.8


def font(size, bold=False):
    for f in (["/System/Library/Fonts/Supplemental/Arial Bold.ttf"] if bold else []) + \
             ["/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"]:
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def fmt(t):
    m, s = divmod(t, 60)
    return f"{int(m)}:{s:04.1f}"


def grab_from_mp4(mp4, times, outdir):
    paths = []
    for i, t in enumerate(times):
        p = outdir / f"{i:03d}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(mp4), "-frames:v", "1",
                        "-vf", f"scale={TW}:{TH}", str(p)], check=True)
        paths.append(p)
    return paths


def grab_from_project(proj, times, outdir):
    r = subprocess.run(["hyperframes", "snapshot", str(proj), "--at", ",".join(f"{t:.2f}" for t in times),
                        "--no-end", "--keep", "-o", str(outdir)], capture_output=True, text=True)
    if r.returncode:
        sys.exit("[stills] snapshot failed:\n" + r.stderr[-1500:])
    paths = []
    for t in times:
        name = f"at-{('%.3f' % t).rstrip('0').rstrip('.')}s.png"
        p = outdir / name
        if not p.exists():
            cands = sorted(outdir.glob("at-*.png"), key=lambda q: abs(float(q.stem[3:-1]) - t))
            p = cands[0]
        paths.append(p)
    return paths


def sheet(chapter, cues, frames, dest):
    lab = font(22, True); body = font(19)
    lines_per = 3
    cell_h = TH + 40 + lines_per * 24 + 16
    rows = (len(cues) + COLS - 1) // COLS
    W = COLS * TW + (COLS + 1) * 16
    H = 70 + rows * (cell_h + 16)
    img = Image.new("RGB", (W, H), (15, 26, 43))
    d = ImageDraw.Draw(img)
    d.text((16, 20), f"Chapter {chapter['id']} · {chapter['title']}   ({fmt(chapter['start'])} to {fmt(chapter['end'])})",
           font=font(30, True), fill=(243, 234, 216))
    for i, (c, f) in enumerate(zip(cues, frames)):
        x = 16 + (i % COLS) * (TW + 16); y = 70 + (i // COLS) * (cell_h + 16)
        im = Image.open(f).convert("RGB").resize((TW, TH))
        img.paste(im, (x, y))
        d.text((x, y + TH + 8), f"{c['id']}  {c['layout']}  {fmt(c['start'])}", font=lab, fill=(224, 164, 58))
        desc = textwrap.wrap(c["desc"] or "(no description)", 62)[:lines_per]
        for k, line in enumerate(desc):
            d.text((x, y + TH + 40 + k * 24), line, font=body, fill=(243, 234, 216))
    img.save(dest, quality=88)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video"); ap.add_argument("--ch")
    a = ap.parse_args()
    v = Path(a.video).expanduser().resolve()
    C = json.loads((v / "05_scene" / "cues.json").read_text())
    out = v / "05_scene" / "stills"; out.mkdir(parents=True, exist_ok=True)
    for n, ch in enumerate(C["chapters"], 1):
        if a.ch and int(a.ch) != n:
            continue
        proj = v / "05_scene" / f"ch{n:02d}"
        if not proj.exists():
            sys.exit(f"[stills] {proj} not built: run `scene.py build` first")
        cues = [c for c in C["cues"] if c["chapter"] == ch["id"]]
        times = [round(min(c["start"] + (2.3 if "." not in c["id"] else SETTLE), c["end"] - 0.1) - ch["start"], 2)
                 for c in cues]   # a chapter's first cue: after the chapter card has left
        mp4 = v / "05_scene" / f"ch{n:02d}.mp4"
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            if mp4.exists() and mp4.stat().st_mtime > (proj / "index.html").stat().st_mtime:
                frames, src = grab_from_mp4(mp4, times, td), "render"
            else:
                frames, src = grab_from_project(proj, times, td), "project"
            dest = out / f"ch{n:02d}.jpg"
            sheet(ch, cues, frames, dest)
        print(f"[stills] {dest} ({len(cues)} cues, frames from the {src})")


if __name__ == "__main__":
    main()
