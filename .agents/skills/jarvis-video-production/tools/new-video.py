#!/usr/bin/env python3
"""Start a video in the on-camera video workspace: copy videos/_template/ to videos/<slug>/.

Usage: python3 new-video.py <slug> "<working title>" [--workspace DIR]
Fills STATUS.md's title, slug and start date. Refuses if the folder already exists.
"""
import argparse, datetime, re, shutil, sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("slug"); ap.add_argument("title")
ap.add_argument("--workspace", default=str(Path.home() / "code/jarvis-brain/workspaces/video"))
a = ap.parse_args()
if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.slug):
    sys.exit("slug: lowercase words joined by hyphens, e.g. ai-first-job")
vids = Path(a.workspace).expanduser() / "videos"
dst = vids / a.slug
if dst.exists():
    sys.exit(f"{dst} already exists")
shutil.copytree(vids / "_template", dst)
for keep in [p for p in dst.rglob("*") if p.is_dir() and not any(p.iterdir())]:
    (keep / ".gitkeep").touch()
st = dst / "STATUS.md"
st.write_text(st.read_text().replace("<title>", a.title).replace("<slug>", a.slug)
              .replace("<date>", datetime.date.today().isoformat(), 1))
print(f"[new-video] made {dst}")
