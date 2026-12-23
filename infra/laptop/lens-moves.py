#!/usr/bin/env python3
"""Move cards for a research lens: which held works still need one, and where each text is.

A move card is one page per work: the puzzle, why it was worth asking, the design, the evidence standard
and the leap (jarvis-brain/workspaces/lenses/MOVE-CARD.md is the template and the rules). A model writes
the cards; this script only says what to read and where to write, and checks the result.

  lens-moves.py <slug> todo [--top N]   held works without a card, most cited first, as JSON lines:
                                        id, year, cited_by, title, venue, text (file to read), card (file to write)
  lens-moves.py <slug> status           counts: held, held back for the test, cards written, still to do
  lens-moves.py <slug> check            cards that miss a required heading or have no page/section pointers
                                        (a `## Skipped` card is fine as it is)
  lens-moves.py <slug> talk-todo        transcripts without a talk note, longest first, as JSON lines:
                                        id, title, channel, minutes, words, url, text, note
  lens-moves.py <slug> talk-status      counts: transcripts, notes written, still to do
  lens-moves.py <slug> talk-check       notes that miss a heading, or whose anchors ("exact words") are not
                                        in the transcript (template: workspaces/lenses/TALK-NOTE.md)
  lens-moves.py <slug> lens-check       <slug>/LENS.md: bullets with no citation, citations that are not a card
                                        ([1989-W123]) or a talk note ([t:<video id>]), held-back works cited,
                                        missing headings (format: workspaces/lenses/LENS-FORMAT.md)

Left out of `todo`: works listed under `holdout` in lens.toml (kept unseen for the stage 5 test), works
under `moves_skip`, and texts shorter than 6,000 characters (letters, one-page notes).
Text is found three ways: the fetchers' manifests (DOI or title -> raw/research/journals/<code>/<file>.md),
the lens's own open copies (raw/research/lenses/<slug>/fulltext/<id>.md), and the knowledge base."""
import importlib.util
import json
import re
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("lw", HERE / "lens-works.py")
lw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lw)

JOURNALS = lw.BRAIN / "raw/research/journals"
MIN_CHARS = 6000
HEADS = ["## Puzzle", "## Why it was worth asking", "## Design", "## Evidence standard", "## The leap",
         "## Moves"]


def texts():
    """DOI or 't:<title>' -> text file, from every fetcher manifest (longest text wins on a tie)."""
    out = {}
    for m in lw.PDFS.rglob("manifest.jsonl"):
        for line in m.open():
            rec = json.loads(line)
            if rec.get("status", "ok") != "ok" or not rec.get("file"):
                continue
            f = JOURNALS / rec.get("code", m.parent.relative_to(lw.PDFS).as_posix()) / (Path(rec["file"]).stem + ".md")
            if not f.exists():
                continue
            for k in (lw.norm_doi(rec.get("doi")), "t:" + lw.norm_title(rec.get("title"))[:60]):
                if k and k != "t:" and (k not in out or f.stat().st_size > out[k].stat().st_size):
                    out[k] = f
    return out


def find(slug, r, tx, kb):
    own = lw.RAW / slug / "fulltext" / f"{r['id']}.md"
    if own.exists():
        return own
    dois = [lw.norm_doi(r.get("doi"))] + [lw.norm_doi(v.get("doi")) for v in r.get("versions") or [] if isinstance(v, dict)]
    for k in [d for d in dois if d] + ["t:" + lw.norm_title(r["title"])[:60]]:
        if k in tx:
            return tx[k]
    for d in [d for d in dois if d] + [r["id"]]:
        f = lw.KB / "fulltext" / f"{kb.get(d, '')}.md"
        if kb.get(d) and f.exists():
            return f
    return None


def rows(slug):
    conf = tomllib.loads((lw.WS / slug / "lens.toml").read_text())
    hold, skip = set(conf.get("holdout", [])), set(conf.get("moves_skip", []))
    tx, (_, kb, _) = texts(), lw.holdings()
    out = []
    for line in (lw.RAW / slug / "works.jsonl").open():
        r = json.loads(line)
        if r.get("have") not in ("pdf", "text"):
            continue
        f = find(slug, r, tx, kb)
        r["text"] = str(f) if f else ""
        r["card"] = str(lw.WS / slug / "moves" / f"{r['year']}-{r['id']}.md")
        r["state"] = ("holdout" if r["id"] in hold else "skip" if r["id"] in skip else "no-text" if not f else
                      "short" if f.stat().st_size < MIN_CHARS else "done" if Path(r["card"]).exists() else "todo")
        out.append(r)
    return sorted(out, key=lambda r: -r["cited_by"])


TALK_HEADS = ["## Ground covered", "## How they pick problems", "## How they judge evidence",
              "## Working habits", "## Doubts, changes of mind, disagreements", "## Our reading"]


def flat(s):
    """Lowercase letters and digits only, so line wraps, curly quotes and punctuation do not break a match."""
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def talks(slug):
    meta = {}
    f = lw.RAW / slug / "talks.jsonl"
    for line in f.open() if f.exists() else []:
        r = json.loads(line)
        meta[r["id"]] = r
    out = []
    for t in sorted((lw.RAW / slug / "talks").glob("*.md")):
        r = dict(meta.get(t.stem, {"title": t.stem}), id=t.stem, text=str(t), words=len(t.read_text().split()),
                 note=str(lw.WS / slug / "talk-notes" / f"{t.stem}.md"))
        out.append(r)
    return sorted(out, key=lambda r: -r["words"])


def talk_main(slug, cmd):
    rs = talks(slug)
    todo = [r for r in rs if not Path(r["note"]).exists()]
    if cmd == "talk-todo":
        for r in todo:
            print(json.dumps({k: r.get(k, "") for k in ("id", "title", "channel", "minutes", "words", "url", "text", "note")}))
    elif cmd == "talk-status":
        print(f"{slug}: {len(rs)} transcripts | notes {len(rs) - len(todo)}, todo {len(todo)}")
    else:
        bad = 0
        for r in rs:
            if r in todo:
                continue
            t = Path(r["note"]).read_text()
            if "## Skipped" in t:
                continue
            src = flat(Path(r["text"]).read_text())
            anchors = re.findall(r'\(["\u201c]([^"\u201d]{12,})["\u201d]\)', t)
            lost = [a for a in anchors if flat(a) not in src]
            miss = [h for h in TALK_HEADS if h not in t]
            if miss or len(anchors) < 5 or lost:
                bad += 1
                print(f"  {Path(r['note']).name}: missing {miss or 'nothing'}; {len(anchors)} anchors, {len(lost)} not in transcript")
                for a in lost:
                    print(f"      not found: {a[:90]}")
        print(f"{slug}: {bad} talk notes need work")


LENS_HEADS = ["## In one paragraph", "## How they pick problems", "## How they frame the puzzle",
              "## Design and data", "## Evidence standard", "## The leap", "## What they reject or distrust",
              "## Working habits", "## How the thinking changed", "## Where a critic pushes",
              "## Questions this lens asks of a new idea", "## Gaps"]


def lens_check(slug):
    f = lw.WS / slug / "LENS.md"
    if not f.exists():
        sys.exit(f"{slug}: no LENS.md yet")
    t = f.read_text()
    hold = set(tomllib.loads((lw.WS / slug / "lens.toml").read_text()).get("holdout", []))
    cards = {p.stem for p in (lw.WS / slug / "moves").glob("*.md")}
    notes = {p.stem for p in (lw.WS / slug / "talk-notes").glob("*.md")}
    bad, used, head = [], set(), ""
    for i, line in enumerate(t.splitlines(), 1):
        if line.startswith("## "):
            head = line.strip()
        cites = re.findall(r"\[(t:[\w-]+|\d{4}-W\d+)\]", line)
        for c in cites:
            used.add(c)
            if c.startswith("t:"):
                if c[2:] not in notes:
                    bad.append(f"line {i}: no talk note {c}")
            elif c not in cards:
                bad.append(f"line {i}: no move card {c}")
            elif c.split("-")[1] in hold:
                bad.append(f"line {i}: held-back work cited {c}")
        if line.lstrip().startswith(("- ", "* ")) and not cites and head not in ("## Gaps", "## In one paragraph"):
            bad.append(f"line {i}: bullet with no citation: {line.strip()[:70]}")
        if re.search(r"\bwould (say|think|argue|believe|ask|want|reject)\b", line):
            bad.append(f"line {i}: predicts the scholar: {line.strip()[:70]}")
    bad += [f"missing heading {h}" for h in LENS_HEADS if h not in t]
    for b in bad:
        print("  " + b)
    nc, nt = len([u for u in used if not u.startswith("t:")]), len([u for u in used if u.startswith("t:")])
    print(f"{slug}: {len(t.split())} words, cites {nc} of {len(cards)} cards and {nt} of {len(notes)} talk notes; "
          f"{len(bad)} problems")


def main():
    cmds = ("todo", "status", "check", "talk-todo", "talk-status", "talk-check", "lens-check")
    if len(sys.argv) < 3 or sys.argv[2] not in cmds:
        sys.exit(__doc__)
    slug, cmd = sys.argv[1], sys.argv[2]
    if cmd == "lens-check":
        return lens_check(slug)
    if cmd.startswith("talk-"):
        return talk_main(slug, cmd)
    rs = rows(slug)
    if cmd == "todo":
        top = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else len(rs)
        for r in [r for r in rs if r["state"] == "todo"][:top]:
            print(json.dumps({k: r[k] for k in ("id", "year", "cited_by", "title", "venue", "text", "card")}))
    elif cmd == "status":
        n = {}
        for r in rs:
            n[r["state"]] = n.get(r["state"], 0) + 1
        print(f"{slug}: {len(rs)} held | " + ", ".join(f"{k} {v}" for k, v in sorted(n.items())))
        for r in rs:
            if r["state"] == "no-text":
                print(f"  no text found: {r['year']} {r['title'][:80]}")
    else:
        bad = 0
        for r in rs:
            if r["state"] != "done":
                continue
            t = Path(r["card"]).read_text()
            if "## Skipped" in t:
                continue
            miss = [h for h in HEADS if h not in t]
            ptrs = len(re.findall(r"\((?:p\.|pp\.|sec\.|§|Table|Figure|abstract|intro|discussion|conclusion)[^)]*\)", t, re.I))
            if miss or ptrs < 5:
                bad += 1
                print(f"  {Path(r['card']).name}: missing {miss or 'nothing'}; {ptrs} pointers")
        print(f"{slug}: {bad} cards need work")


if __name__ == "__main__":
    main()
