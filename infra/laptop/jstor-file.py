#!/usr/bin/env python3
"""File JSTOR PDFs that Terry downloaded by hand. JSTOR's terms forbid scripted downloads, so Terry clicks
Download on each article; this finds each one in ~/Downloads (any file name: JSTOR's cover page carries the
"Stable URL .../stable/<id>", which is what's matched) and moves it into the
journal folder under the same naming as the EBSCO fetcher, records it in the manifest and extracts the text.

    python3 -P jstor-file.py page     # writes the click list (HTML) and prints its path
    python3 -P jstor-file.py file [folder ...]   # files whatever has arrived (default ~/Downloads); safe to rerun
List: ~/.config/jarvis/misq-jstor.json (year, vol, iss, page, pages, section, title, authors, doi, jstor_id).

Another list: add `--list <name>` (reads ~/.config/jarvis/<name>.json) to either command. Its papers can come from
several journals and from publishers as well as JSTOR: each item also carries `code` and `journal`, and
`jstor_id` is optional, and `url` overrides the DOI link (for example a JSTOR title search when the id is unknown). A PDF with no JSTOR id is matched by the paper's title on its first two pages. These
are filed like the fetchers do, in <CODE>/<year>/, and the click list goes to by-hand/<name>.html.
"""
import importlib.util, json, re, shutil, sys
from pathlib import Path

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("ef", HERE / "ebsco-fetch.py")
ef = importlib.util.module_from_spec(spec); spec.loader.exec_module(ef)
LIST = Path.home() / ".config/jarvis/misq-jstor.json"
CODE, DEST, JOURNAL = "MISQ", "TheoryPapers", "MIS Quarterly"
DL = Path.home() / "Downloads"
NAME = ""
if "--list" in sys.argv:
    i = sys.argv.index("--list")
    NAME = sys.argv[i + 1]
    del sys.argv[i:i + 2]
    LIST = Path.home() / f".config/jarvis/{NAME}.json"


def norm(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())


def items():
    return json.loads(LIST.read_text())

def target(r):
    if NAME:
        return ef.PDFROOT / r["code"] / str(r["year"]) / f"{r['vol']}-{r['iss']}_{r['page']}_{ef.slug(r['title'])}.pdf"
    return ef.PDFROOT / CODE / DEST / f"{r['year']}_{r['vol']}-{r['iss']}_{r['page']}_{ef.slug(r['title'])}.pdf"

def link(r):
    if r.get("jstor_id"):
        return f"https://www.jstor.org/stable/{r['jstor_id']}"
    return r.get("url") or f"https://doi.org/{r['doi']}"


def key(r):
    return f"jstor:{r['jstor_id']}" if r.get("jstor_id") else f"hand:{r.get('doi') or norm(r['title'])[:60]}"


def filed():
    """Manifest keys already filed; for a --list, across every journal code its items name."""
    out = set()
    for code in ({r["code"] for r in items()} if NAME else {CODE}):
        man = ef.PDFROOT / code / "manifest.jsonl"
        if man.exists():
            out |= {json.loads(l).get("ebsco_id") for l in open(man)}
    return out


def page():
    done = filed()
    if NAME:
        out = ef.PDFROOT / "by-hand" / f"{NAME}.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        rows = "".join(
            f"<li{' class=done' if key(r) in done else ''}><a href='{link(r)}' target='_blank'>{r['year']}: {r['title']}</a> "
            f"<small>({r['journal']}; {'JSTOR' if r.get('jstor_id') else r.get('section') or ('JSTOR search' if 'jstor.org' in r.get('url', '') else 'publisher site')})</small></li>" for r in items())
        out.write_text("<!DOCTYPE html><meta charset=utf-8><title>Papers to download by hand</title>"
                       "<style>body{font:17px system-ui;max-width:900px;margin:2em auto}li{margin:.5em 0}.done{opacity:.4;text-decoration:line-through}</style>"
                       f"<h1>Papers to download by hand: {NAME}</h1><p>Open each link, download the PDF to Downloads, then tell JARVIS "
                       "\"file the papers I downloaded\". Crossed-out ones are already filed.</p><ol>" + rows + "</ol>")
        print(out)
        return
    out = ef.PDFROOT / CODE / DEST / "jstor-to-download.html"
    rows = "".join(
        f"<li{' class=done' if 'jstor:' + r['jstor_id'] in done else ''}><a href='https://www.jstor.org/stable/{r['jstor_id']}' target='_blank'>"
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


def file_list():
    """--list: papers from several journals, matched by JSTOR id or by title on the PDF's first two pages."""
    import fitz
    folders = [Path(a).expanduser() for a in sys.argv[2:]] or [DL]
    texts = {}
    for d in folders:
        for pdf in d.glob("*.pdf"):
            try:
                doc = fitz.open(pdf)
                texts[pdf] = "".join(doc[i].get_text() for i in range(min(2, len(doc))))
            except Exception:
                pass
    n, codes = 0, set()
    for r in items():
        k = key(r)
        man = ef.PDFROOT / r["code"] / "manifest.jsonl"
        have = {json.loads(l).get("ebsco_id") for l in open(man)} if man.exists() else set()
        if k in have or target(r).exists():
            continue
        want = norm(r["title"])[:45]
        src = next((p for p, t in texts.items() if (r.get("jstor_id") and f"stable/{r['jstor_id']}" in t) or want in norm(t)), None)
        if not src:
            continue
        if src.read_bytes()[:5] != b"%PDF-":
            print("not a PDF, skipped:", src); continue
        f = target(r); f.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), f); texts.pop(src)
        rec = {"ebsco_id": k, "doi": r["doi"], "journal": r["journal"], "code": r["code"], "date": f"{r['year']}0101",
               "volume": str(r["vol"]), "issue": str(r["iss"]), "pages": r.get("pages") or r["page"], "doc_type": "Article",
               "title": r["title"], "authors": r.get("authors", []), "abstract": "", "subjects": [],
               "via": "JSTOR" if r.get("jstor_id") else "by hand", "status": "ok", "file": str(f.relative_to(ef.PDFROOT))}
        with open(man, "a") as m:
            m.write(json.dumps(rec) + "\n")
        n += 1; codes.add(r["code"]); print("filed", f.name)
    done = filed()
    print(f"{n} filed now; {sum(key(r) not in done for r in items())} still to download")
    for c in sorted(codes):
        ef.extract(c)
    page()


def file():
    if NAME:
        return file_list()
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
        k = key(r)
        src = found.get(r["jstor_id"])
        if k in have or not src:
            continue
        if src.read_bytes()[:5] != b"%PDF-":
            print("not a PDF, skipped:", src); continue
        f = target(r); f.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), f)
        rec = {"ebsco_id": k, "doi": r["doi"], "journal": JOURNAL, "code": CODE, "date": f"{r['year']}0101",
               "volume": str(r["vol"]), "issue": str(r["iss"]), "pages": r.get("pages") or r["page"], "doc_type": r["section"],
               "title": r["title"], "authors": r.get("authors", []), "abstract": "", "subjects": [], "via": "JSTOR",
               "status": "ok", "file": str(f.relative_to(ef.PDFROOT))}
        with open(man, "a") as m:
            m.write(json.dumps(rec) + "\n")
        n += 1; print("filed", f.name)
    have = filed()
    left = sum(f"jstor:{r['jstor_id']}" not in have for r in items())
    print(f"{n} filed now; {left} still to download")
    if n:
        ef.extract(CODE)
    page()

if __name__ == "__main__":
    {"page": page, "file": file}[sys.argv[1] if len(sys.argv) > 1 else "file"]()
