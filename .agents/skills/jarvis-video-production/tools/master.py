#!/usr/bin/env python3
"""master.py: stage 06 of the video workspace. Join the chapters into the finished video.

    python3 master.py <video-folder>

Reads  05_scene/chNN.mp4 (rendered by `scene.py render`), 02_take/cut.mp4, 03_words/words.json,
       05_scene/cues.json
Writes 06_render/master.mp4     the chapters' picture, joined, with the voice taken whole from cut.mp4
                                (one continuous audio track, so there is no click at chapter joins)
       06_render/captions.srt   for YouTube's caption track, 2 to 7 words a line
       06_render/DESCRIPTION.md chapters (YouTube timestamps) filled in; titles, description and
                                sources left for the stage's writer to fill from 01_script
Checks that every chapter is rendered and newer than its project, and that the master's length matches.
"""
import json, subprocess, sys
from pathlib import Path


def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def srt_time(t):
    h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s % 1) * 1000)):03d}"


def yt_time(t):
    m, s = divmod(int(t), 60); h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    v = Path(sys.argv[1]).expanduser().resolve()
    C = json.loads((v / "05_scene" / "cues.json").read_text())
    words = json.loads((v / "03_words" / "words.json").read_text())
    out = v / "06_render"; out.mkdir(exist_ok=True)
    parts = []
    for n, ch in enumerate(C["chapters"], 1):
        mp4, proj = v / "05_scene" / f"ch{n:02d}.mp4", v / "05_scene" / f"ch{n:02d}" / "index.html"
        if not mp4.exists():
            sys.exit(f"[master] chapter {n} not rendered: run `scene.py render`")
        if mp4.stat().st_mtime < proj.stat().st_mtime:
            sys.exit(f"[master] chapter {n} changed since it was rendered: render it again")
        want = ch["end"] - ch["start"]
        if abs(dur(mp4) - want) > 0.1:
            sys.exit(f"[master] chapter {n} is {dur(mp4):.2f} s, expected {want:.2f} s")
        parts.append(mp4)
    total = C["chapters"][-1]["end"]
    lst = out / "parts.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    master = out / "master.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-i", str(v / "02_take" / "cut.mp4"), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(master)],
                   check=True)
    lst.unlink()
    got = dur(master)
    if abs(got - total) > 0.2:
        sys.exit(f"[master] master is {got:.2f} s, expected {total:.2f} s")

    # captions: break after punctuation, at pauses, or at 7 words
    lines, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if len(cur) >= 7 or w["w"][-1:] in ".?!," or nxt is None or nxt["start"] - w["end"] > 0.4:
            if len(cur) >= 2 or nxt is None or nxt["start"] - w["end"] > 0.4:
                lines.append(cur); cur = []
    if cur:
        lines.append(cur)
    srt = []
    for k, ln in enumerate(lines, 1):
        end = min(ln[-1]["end"] + 0.2, lines[k][0]["start"] if k < len(lines) else ln[-1]["end"] + 0.2)
        srt.append(f"{k}\n{srt_time(ln[0]['start'])} --> {srt_time(end)}\n{' '.join(x['w'] for x in ln)}\n")
    (out / "captions.srt").write_text("\n".join(srt), encoding="utf-8")

    chapters = "\n".join(f"{yt_time(ch['start'])} {ch['title']}" for ch in C["chapters"])
    desc = out / "DESCRIPTION.md"
    if not desc.exists():
        desc.write_text(
            "# Description\n\n## Title options (Terry picks one)\n\n1. \n2. \n3. \n\n## Description\n\n\n\n"
            f"## Chapters\n\n{chapters}\n\n## Sources (from 01_script/facts.md)\n\n\n"
            "## Disclosure\n\n(If Runway or Codex visuals were used: \"Some reconstructions in this video are AI "
            "composites.\" Tick YouTube's altered or synthetic content box.)\n", encoding="utf-8")
        note = "written"
    else:
        note = "kept (already exists); chapters now:\n" + chapters
    print(f"[master] {master} ({yt_time(got)}, {len(parts)} chapters)")
    print(f"[master] {out / 'captions.srt'} ({len(lines)} lines)")
    print(f"[master] {desc} {note}")


if __name__ == "__main__":
    main()
