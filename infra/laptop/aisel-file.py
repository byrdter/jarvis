#!/usr/bin/env python3
"""File AIS eLibrary conference papers (ICIS, AMCIS, ECIS, PACIS) that Terry downloaded by hand.

Terry clicks Download on aisel.aisnet.org; this script never downloads anything. It reads each PDF in a
folder, matches it to the conference catalog by title, and writes the text (never the PDF) to
raw/research/journals/AISEL/<id>.md in the brain, where evidence-cards.py finds it.

The catalog is raw/research/ai-absorption/icis/*.jsonl: titles and abstracts from the AIS eLibrary's public
metadata feed (OAI-PMH, https://aisel.aisnet.org/do/oai/, sets like publication:icis2026).

Usage:
  aisel-file.py <folder>        file every PDF under the folder (subfolders too); safe to run again
"""
import glob, json, os, re, sys, unicodedata
from difflib import SequenceMatcher

BRAIN = os.path.expanduser("~/code/jarvis-brain")
CATALOG = f"{BRAIN}/raw/research/ai-absorption/icis"
OUT = f"{BRAIN}/raw/research/journals/AISEL"
NAMES = {"icis": "ICIS", "amcis": "AMCIS", "ecis": "ECIS", "pacis": "PACIS"}


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def catalog():
    recs = []
    for f in glob.glob(f"{CATALOG}/*.jsonl"):
        for r in map(json.loads, open(f, encoding="utf-8")):
            sid = r["id"].split(":")[-1]                     # icis2026-1317
            m = re.match(r"([a-z]+)(\d{4})-", sid)
            if m:
                recs.append(dict(r, sid=sid, conf=NAMES.get(m.group(1), m.group(1).upper()), year=int(m.group(2))))
    return recs


def match(pdf_name, first_pages, recs):
    """The catalog record for a PDF: its title must open the file name or appear on the first pages."""
    stem = norm(os.path.splitext(pdf_name)[0])
    head = norm(first_pages)
    best, score = None, 0.0
    for r in recs:
        t = norm(r["title"])
        s = 1.0 if t in head else SequenceMatcher(None, stem, t[:len(stem)]).ratio() * 0.95
        if s > score:
            best, score = r, s
    return (best, score) if score >= 0.9 else (None, score)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    import fitz  # PyMuPDF
    recs = catalog()
    os.makedirs(OUT, exist_ok=True)
    filed = skipped = 0
    for pdf in sorted(glob.glob(os.path.join(sys.argv[1], "**", "*.pdf"), recursive=True)):
        name = os.path.basename(pdf)
        if os.path.getsize(pdf) == 0:
            print(f"EMPTY (download it again): {name}"); skipped += 1; continue
        try:
            pages = [pg.get_text() for pg in fitz.open(pdf)]
        except Exception as e:
            print(f"UNREADABLE ({e}): {name}"); skipped += 1; continue
        r, score = match(name, "\n".join(pages[:2]), recs)
        if not r:
            print(f"NO MATCH ({score:.2f}): {name}"); skipped += 1; continue
        text = "\n".join(pages).strip()
        if len(text) < 3000:
            print(f"NO TEXT (scanned? try ocr-pdf.py): {name}"); skipped += 1; continue
        authors = "; ".join(" ".join(reversed([x.strip() for x in a.split(",", 1)])) for a in r["authors"])
        outlet = f"{r['conf']} {r['year']} Proceedings"
        md = (f"# {r['title'].strip()}\n\n{authors} ({r['year']}). {outlet}. {r['url']}\n"
              f"Type: Conference paper. Track: {r.get('track', '')}. Copy downloaded by Terry from the AIS eLibrary; "
              f"personal research use only. AISeL id: {r['sid']}.\n\n**Abstract:** {r['abstract'].strip()}\n\n---\n\n{text}\n")
        open(f"{OUT}/{r['sid']}.md", "w", encoding="utf-8").write(md)
        print(f"{r['sid']}  {len(pages)} pages  {len(text):,} chars  {r['title'][:70]}")
        filed += 1
    print(f"\nFiled {filed}, skipped {skipped}. Text is in {OUT}")


if __name__ == "__main__":
    main()
