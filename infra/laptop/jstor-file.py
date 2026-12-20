#!/usr/bin/env python3
"""File JSTOR PDFs that Terry downloaded by hand. JSTOR's terms forbid scripted downloads, so Terry clicks
Download on each article; this finds each one in ~/Downloads (any file name: JSTOR's cover page carries the
"Stable URL .../stable/<id>", which is what's matched) and moves it into the
journal folder under the same naming as the EBSCO fetcher, records it in the manifest and extracts the text.

    python3 -P jstor-file.py page     # writes the click list (HTML) and prints its path
    python3 -P jstor-file.py file [folder ...]   # files whatever has arrived (default ~/Downloads); safe to rerun
List: ~/.config/jarvis/misq-jstor.json (year, vol, iss, page, pages, section, title, authors, doi, jstor_id).
"""
import importlib.util, json, re, shutil, sys
from pathlib import Path

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("ef", HERE / "ebsco-fetch.py")
ef = importlib.util.module_from_spec(spec); spec.loader.exec_module(ef)
LIST = Path.home() / ".config/jarvis/misq-jstor.json"
CODE, DEST, JOURNAL = "MISQ", "TheoryPapers", "MIS Quarterly"
DL = Path.home() / "Downloads"

def items():
    return json.loads(LIST.read_text())

def target(r):
    return ef.PDFROOT / CODE / DEST / f"{r['year']}_{r['vol']}-{r['iss']}_{r['page']}_{ef.slug(r['title'])}.pdf"

def page():
    out = ef.PDFROOT / CODE / DEST / "jstor-to-download.html"
    rows = "".join(
        f"<li{' class=done' if target(r).exists() else ''}><a href='https://www.jstor.org/stable/{r['jstor_id']}' target='_blank'>"
        f"{r['year']}: {r['title']}</a> <small>({r['section']})</small></li>" for r in items())
    out.write_text("<!DOCTYPE html><meta charset=utf-8><title>MISQ papers to download from JSTOR</title>"
                   "<style>body{font:17px system-ui;max-width:900px;margin:2em auto}li{margin:.5em 0}.done{opacity:.4;text-decoration:line-through}</style>"
                   "<h1>MISQ papers to download from JSTOR</h1><p>Open each link, click <b>Download</b>, then tell JARVIS "
                   "\"file the JSTOR papers\". Crossed-out ones are already filed.</p><ol>" + rows + "</ol>")
    print(out)

def stable_id(pdf):
    import fitz
    try:
        m = re.search(r"jstor\.org/stable/(\d+)", fitz.open(pdf)[0].get_text())
    except Exception:
        return None
    return m and m.group(1)


def file():
    folders = [Path(a).expanduser() for a in sys.argv[2:]] or [DL]
    found = {}
    for d in folders:
        for pdf in d.glob("*.pdf"):
            jid = stable_id(pdf)
            if jid:
                found[jid] = pdf
    man = ef.PDFROOT / CODE / "manifest.jsonl"
    have = {json.loads(l).get("ebsco_id") for l in open(man)} if man.exists() else set()
    n = 0
    for r in items():
        key = f"jstor:{r['jstor_id']}"
        src = found.get(r["jstor_id"])
        if key in have or not src:
            continue
        if src.read_bytes()[:5] != b"%PDF-":
            print("not a PDF, skipped:", src); continue
        f = target(r); f.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), f)
        rec = {"ebsco_id": key, "doi": r["doi"], "journal": JOURNAL, "code": CODE, "date": f"{r['year']}0101",
               "volume": str(r["vol"]), "issue": str(r["iss"]), "pages": r.get("pages") or r["page"], "doc_type": r["section"],
               "title": r["title"], "authors": r.get("authors", []), "abstract": "", "subjects": [], "via": "JSTOR",
               "status": "ok", "file": str(f.relative_to(ef.PDFROOT))}
        with open(man, "a") as m:
            m.write(json.dumps(rec) + "\n")
        n += 1; print("filed", f.name)
    left = sum(not target(r).exists() for r in items())
    print(f"{n} filed now; {left} still to download")
    if n:
        ef.extract(CODE)
    page()

if __name__ == "__main__":
    {"page": page, "file": file}[sys.argv[1] if len(sys.argv) > 1 else "file"]()
