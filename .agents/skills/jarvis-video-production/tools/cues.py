#!/usr/bin/env python3
"""cues.py: stages 04 and 05 of the video workspace. Check the storyboard, then turn it into timings.

    python3 cues.py check <video-folder>   # 04: every quote found in the words, every cue well formed
    python3 cues.py build <video-folder>   # 05: writes 05_scene/cues.json (runs the check first)

Reads 04_cues/cues.md and 03_words/words.json. The cues.md format is in the workspace's
stages/04_cues/CONTEXT.md:

    music: calm-01 0.2

    ## 1 "On May 28th, 2025" VISUAL chapter: The Deadline
    The real Axios article ...

    ## 1.1 "half of all entry-level" CORNER [sfx: tick] +0.3
    Stat hero: 50% ...

A cue starts on the first word of its quote. `+0.3` / `-0.2` shifts it; `@12:04.5` pins it to a time.
Quotes are found in order: each one is searched for after the previous cue's quote.
`check` stops (exit 1) on any error and prints the closest words for a quote it cannot find.
"""
import argparse, difflib, json, re, sys
from pathlib import Path

LAYOUTS = ("CAM", "CORNER", "SPLIT", "VISUAL")
HEAD = re.compile(r'^##\s+(?P<id>\d+(?:\.\d+)*)\s+"(?P<q>[^"]+)"\s*(?P<rest>.*)$')


def norm(tok):
    t = tok.lower().replace("%", " percent").replace("$", "")
    t = re.sub(r"(?<=\d)\.(?=\d)", "point", t)
    t = re.sub(r"[^a-z0-9 ]", "", t)
    return t.split()


def tsec(s):
    p = s.split(":")
    return float(p[0]) * 60 + float(p[1]) if len(p) == 2 else float(p[0])


def fmt(t):
    m, s = divmod(t, 60)
    return f"{int(m)}:{s:04.1f}"


def parse(path):
    """Return (music, cues, errors). Each cue: id, quote, layout, chapter, sfx, shift, pin, desc, line."""
    music, cues, errors, cur = None, [], [], None
    for n, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = raw.rstrip()
        if line.startswith("music:"):
            parts = line[6:].split()
            music = {"track": parts[0] if parts else "", "volume": float(parts[1]) if len(parts) > 1 else 0.2}
            continue
        if line.startswith("##"):
            m = HEAD.match(line)
            if not m:
                errors.append(f'line {n}: a cue heading must look like  ## 3.2 "three to six words" CORNER')
                cur = None; continue
            rest = m["rest"]
            cue = {"id": m["id"], "quote": m["q"].strip(), "line": n, "layout": None, "chapter": None,
                   "sfx": None, "shift": 0.0, "pin": None, "desc": ""}
            sfx = re.search(r"\[sfx:\s*([^\]]+)\]", rest)
            if sfx:
                cue["sfx"] = sfx[1].strip(); rest = rest.replace(sfx[0], " ")
            ch = re.search(r"chapter:\s*(.+)$", rest)
            if ch:
                cue["chapter"] = ch[1].strip(); rest = rest[:ch.start()]
            for tok in rest.split():
                if tok.upper() in LAYOUTS:
                    cue["layout"] = tok.upper()
                elif re.fullmatch(r"[+-]\d+(\.\d+)?", tok):
                    cue["shift"] = float(tok)
                elif re.fullmatch(r"@\d+(:\d+(\.\d+)?)?(\.\d+)?", tok):
                    cue["pin"] = tsec(tok[1:])
                else:
                    errors.append(f"line {n}: cue {cue['id']}: don't understand \"{tok}\"")
            cues.append(cue); cur = cue
            continue
        if cur is not None and line.strip():
            cur["desc"] = (cur["desc"] + " " + line.strip()).strip()
    return music, cues, errors


def locate(cues, words, errors):
    """Find each quote in the words, in order. Sets cue['start'] (seconds)."""
    flat = []  # (normalized token, word index)
    for i, w in enumerate(words):
        for t in norm(w["w"]):
            flat.append((t, i))
    toks = [t for t, _ in flat]
    pos = 0
    for c in cues:
        q = norm(c["quote"])
        nq = len(q)
        if not 3 <= len(c["quote"].split()) <= 8:
            errors.append(f"cue {c['id']} (line {c['line']}): quote should be 3 to 6 words, has "
                          f"{len(c['quote'].split())}")
        hit = next((k for k in range(pos, len(toks) - nq + 1) if toks[k:k + nq] == q), None) if nq else None
        if hit is None:
            earlier = next((k for k in range(0, min(pos, len(toks) - nq + 1)) if toks[k:k + nq] == q), None)
            # closest words anywhere, to help fix the quote
            best, bk = 0.0, 0
            for k in range(0, max(1, len(toks) - nq + 1)):
                r = difflib.SequenceMatcher(None, q, toks[k:k + nq]).ratio()
                if r > best:
                    best, bk = r, k
            near = " ".join(words[flat[j][1]]["w"] for j in range(bk, min(bk + nq, len(flat))))
            near = " ".join(dict.fromkeys(near.split()))
            where = fmt(words[flat[bk][1]]["start"]) if flat else "?"
            why = "it is before the previous cue's quote (cues must be in order)" if earlier is not None \
                else "not found in the words"
            errors.append(f"cue {c['id']} (line {c['line']}): \"{c['quote']}\": {why}. Closest words: "
                          f"\"{near}\" at {where}")
            c["start"] = None
            continue
        w0 = words[flat[hit][1]]
        c["start"] = round(w0["start"] + c["shift"], 2) if c["pin"] is None else c["pin"]
        pos = hit + nq


def check(video, quiet=False):
    v = Path(video).expanduser().resolve()
    cm, wj = v / "04_cues" / "cues.md", v / "03_words" / "words.json"
    for p in (cm, wj):
        if not p.exists():
            sys.exit(f"[cues] missing {p}")
    words = json.loads(wj.read_text())
    music, cues, errors = parse(cm)
    warnings = []
    if not cues:
        errors.append("no cues found")
    seen, top = set(), None
    for c in cues:
        if c["id"] in seen:
            errors.append(f"cue {c['id']} (line {c['line']}): id used twice")
        seen.add(c["id"])
        if not c["layout"]:
            errors.append(f"cue {c['id']} (line {c['line']}): no layout (CAM, CORNER, SPLIT or VISUAL)")
        if "." not in c["id"]:
            top = c["id"]
            if not c["chapter"]:
                errors.append(f"cue {c['id']} (line {c['line']}): a top-level cue starts a chapter and needs "
                              f"'chapter: Title'")
        elif top is None or c["id"].split(".")[0] != top:
            errors.append(f"cue {c['id']} (line {c['line']}): sub-cue outside its chapter {c['id'].split('.')[0]}")
        if not c["desc"]:
            warnings.append(f"cue {c['id']}: no description of what's on screen")
    if cues and "." in cues[0]["id"]:
        errors.append("the first cue must be a top-level cue (it starts chapter 1)")
    locate(cues, words, errors)
    total = round(words[-1]["end"] + 1.0, 2) if words else 0
    media = v / "02_take" / "cut.mp4"
    if media.exists():   # never past the end of the recording
        import subprocess
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                            str(media)], capture_output=True, text=True)
        try:
            total = min(total, round(float(r.stdout.strip()) - 0.05, 2))
        except ValueError:
            pass
    found = [c for c in cues if c["start"] is not None]
    for a, b in zip(found, found[1:]):
        if b["start"] < a["start"]:
            errors.append(f"cue {b['id']} starts before cue {a['id']} (check shifts and pins)")
    for i, c in enumerate(found):
        c["end"] = found[i + 1]["start"] if i + 1 < len(found) else total
        dur = c["end"] - c["start"]
        if c["layout"] != "CAM" and dur > 8.5:
            warnings.append(f"cue {c['id']} at {fmt(c['start'])}: a graphic held {dur:.0f} s (aim for a new "
                            f"beat every 3 to 8 s)")
        if dur < 1.0:
            warnings.append(f"cue {c['id']} at {fmt(c['start'])}: only {dur:.1f} s long")
    if not quiet:
        for e in errors:
            print("ERROR  " + e)
        for w in warnings:
            print("warn   " + w)
        if found:
            share = {}
            for c in found:
                share[c["layout"]] = share.get(c["layout"], 0) + c["end"] - c["start"]
            tot = sum(share.values()) or 1
            print(f"[cues] {len(cues)} cues, {sum('.' not in c['id'] for c in cues)} chapters, {fmt(total)} long; "
                  + ", ".join(f"{k} {v / tot:.0%}" for k, v in sorted(share.items())))
        print("[cues] check " + ("FAILED" if errors else "passed"))
    return music, cues, errors, total


def build(video):
    music, cues, errors, total = check(video)
    if errors:
        sys.exit(1)
    chapters = []
    for c in cues:
        if "." not in c["id"]:
            chapters.append({"id": c["id"], "title": c["chapter"], "start": c["start"]})
    if chapters:
        chapters[0]["start"] = 0.0   # the video starts at 0, even if the first cue starts a moment later
    for i, ch in enumerate(chapters):
        ch["end"] = chapters[i + 1]["start"] if i + 1 < len(chapters) else total
    out = {"music": music, "total": total, "chapters": chapters,
           "cues": [{k: c[k] for k in ("id", "quote", "layout", "start", "end", "sfx", "desc")}
                    | {"chapter": c["id"].split(".")[0]} for c in cues]}
    dest = Path(video).expanduser() / "05_scene" / "cues.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"[cues] wrote {dest}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["check", "build"])
    ap.add_argument("video", help="the video's folder (videos/<slug>)")
    a = ap.parse_args()
    if a.command == "check":
        sys.exit(1 if check(a.video)[2] else 0)
    build(a.video)


if __name__ == "__main__":
    main()
