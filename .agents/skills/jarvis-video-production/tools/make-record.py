#!/usr/bin/env python3
"""Write the teleprompter sheet 01_script/record.md from 01_script/script.md.

Usage: python3 make-record.py <video folder>
One sentence per numbered line, as **[001]**  sentence (the form assemble-takes.py reads).
Sentences under 6 words ride with the one before. `> idea:` lines are skipped. `> Terry: ...`
lines become a writing prompt: Terry writes his own words there as **[901]**  ... lines before
recording, or they get cut at stage 02. Lines already numbered 9xx in an existing record.md are kept.
"""
import re, sys
from pathlib import Path

MIN = 6
ABBR = r"(?:U\.S|Mr|Mrs|Ms|Dr|St|E\. P|vs|etc|No|Jr|Inc)"

def sentences(text):
    t = re.sub(rf"\b({ABBR})\.", lambda m: m.group(1).replace(".", "§") + "§", text)
    t = re.sub(r'([.?!]["”’)]?)\s+(?=["“A-Z0-9(])', lambda m: m.group(1) + "\x00", t)
    return [p.replace("§", ".").strip() for p in t.split("\x00") if p.strip()]

def merge_short(ss):
    out = []
    for s in ss:
        if out and len(s.split()) < MIN: out[-1] += " " + s
        else: out.append(s)
    if len(out) > 1 and len(out[0].split()) < MIN:
        out[1] = out[0] + " " + out[1]; out.pop(0)
    return out

v = Path(sys.argv[1]).expanduser().resolve()
src, dst = v / "01_script/script.md", v / "01_script/record.md"
own = {}
if dst.exists():   # keep Terry's 9xx lines, keyed by the prompt they follow
    cur = None
    for line in dst.read_text().splitlines():
        if line.startswith("✍️"): cur = line; own[cur] = []
        elif cur and re.match(r"\*\*\[9\d\d\]\*\*", line): own[cur].append(line)
        elif line.startswith("**[") or line.startswith("## "): cur = None
title = "untitled"
L, n, words = [], 0, 0
para = []

def flush():
    global n, words, para
    text = " ".join(para).strip(); para = []
    if not text: return
    text = re.sub(r"[*_`]", "", text)
    for s in merge_short(sentences(text)):
        n += 1; words += len(s.split())
        L.extend([f"**[{n:03d}]**  {s}", ""])

for line in src.read_text().splitlines():
    s = line.strip()
    if s.startswith("# "): title = s[2:]; continue
    if s.startswith("## "):
        flush(); L.extend(["", s, ""]); continue
    if s.startswith(">"):
        flush()
        m = re.match(r">\s*Terry:\s*(.*)", s)
        if m:
            p = f"✍️ *Your line: {m.group(1)}*"
            L.extend([p, *own.get(p, []), ""])
        continue
    if not s or s.startswith("#") or s.startswith("<!--") or s == "---":
        flush(); continue
    para.append(s)
flush()
head = [f"# Recording sheet: {title}", "",
        f"{n} lines, about {words} words, about {words/150:.0f} minutes at 150 words a minute.", "",
        "**How to record:** read each numbered line. If you stumble, pause two seconds and say the whole "
        "numbered line again from its first word. The last complete take of each line is kept.", "",
        "**Your own lines:** at each ✍️, write your exact words before recording as **[901]**, **[902]** ... "
        "(two spaces after the bracket). Anything not written here gets cut.", ""]
dst.write_text("\n".join(head + L).rstrip() + "\n")
print(f"[make-record] {n} lines, {words} words -> {dst}")
