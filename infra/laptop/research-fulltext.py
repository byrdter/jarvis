#!/usr/bin/env python3
"""Open-access full texts for the AI-absorption research base.

Steps (run in order; each is safe to rerun):
  lookup    ask OpenAlex which AI papers in papers.jsonl are open access, and where their PDFs are
  download  fetch those PDFs into cold storage (one request at a time per host, polite delays)
  extract   turn each PDF into a text file in the brain (fulltext/<openalex id>.md)
  epmc      for papers still missing, take open-access full text from Europe PMC's API (health journals)
  gaps      recount the gap constructs in full text vs. abstracts -> FULLTEXT-GAPS.md

PDFs stay in Dropbox cold storage (jarvis-private); only the text goes into the brain.
Run with: python3 -P research-fulltext.py <step>   (-P keeps downloaded files off the import path)
"""
import collections, json, os, re, sys, threading, time, urllib.parse, urllib.request
from pathlib import Path

BASE = Path.home() / "code/jarvis-brain/raw/research/ai-absorption"
PAPERS = BASE / "papers.jsonl"
OA = BASE / "oa.jsonl"
TEXT = BASE / "fulltext"
PDFS = Path.home() / "Library/CloudStorage/Dropbox/jarvis-private/research/ai-absorption/oa-pdfs"
DL_LOG = PDFS.parent / "download-log.jsonl"
API_UA = "jarvis-research-harvest/1.0"
WEB_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"

# The constructs the hub page reports as gaps. Same intent as the abstract-level counts.
PROBES = {
    "IT infrastructure flexibility": r"infrastructure flexib|flexible (?:it |information technology |digital |data )?infrastructure|it infrastructure capabilit",
    "Enterprise architecture": r"enterprise architect",
    "AI readiness or maturity": r"(?:\bai\b|artificial intelligence) (?:readiness|maturity)|readiness for (?:\bai\b|artificial intelligence)|(?:\bai\b|artificial intelligence)[- ]ready",
    "Organizational culture (types)": r"organi[sz]ational culture|culture types?\b|clan culture|adhocracy|competing values",
    "Africa / Sub-Saharan Africa": r"\bafrica(?!n[- ]americans?)|sub-saharan",
    "Assimilation, absorption, post-adoption": r"(?<!data )assimilation|(?:technology|innovation|organi[sz]ational|it|ai) absorption|post-adoption|(?:technology|it|ai|system|use) infusion|routini[sz]ation",
}


def papers():
    return {p["id"]: p for p in map(json.loads, open(PAPERS))}


def lookup():
    ids = [i for i, p in papers().items() if p.get("ai")]
    with open(OA, "w") as out:
        for i in range(0, len(ids), 50):
            q = urllib.parse.urlencode({"filter": "openalex:" + "|".join(ids[i:i + 50]),
                                        "select": "id,open_access,best_oa_location,locations", "per_page": "50"}, safe=":|,")
            req = urllib.request.Request("https://api.openalex.org/works?" + q, headers={"User-Agent": API_UA})
            for w in json.load(urllib.request.urlopen(req, timeout=60))["results"]:
                pdfs = []
                for loc in [w.get("best_oa_location") or {}] + (w.get("locations") or []):
                    u = loc.get("pdf_url")
                    if u and (loc.get("is_oa") or loc is w.get("best_oa_location")) and u not in pdfs:
                        pdfs.append(u)
                oa = w.get("open_access") or {}
                out.write(json.dumps({"id": w["id"].rsplit("/", 1)[-1], "is_oa": oa.get("is_oa"),
                                      "status": oa.get("oa_status"), "oa_url": oa.get("oa_url"), "pdfs": pdfs}) + "\n")
            time.sleep(0.2)
    rows = [json.loads(l) for l in open(OA)]
    print(f"{len(rows)} AI papers, {sum(r['is_oa'] for r in rows)} open access, {sum(bool(r['pdfs']) for r in rows)} with a PDF link")


def download():
    PDFS.mkdir(parents=True, exist_ok=True)
    byhost = collections.defaultdict(list)
    for r in map(json.loads, open(OA)):
        if r["pdfs"]:
            byhost[urllib.parse.urlparse(r["pdfs"][0]).netloc].append(r)
    lock, log = threading.Lock(), open(DL_LOG, "a")

    def worker(host, items):
        for r in items:
            path = PDFS / f"{r['id']}.pdf"
            if path.exists():
                continue
            res = "fail"
            for u in r["pdfs"]:
                try:
                    req = urllib.request.Request(u, headers={"User-Agent": WEB_UA, "Accept": "application/pdf,*/*"})
                    with urllib.request.urlopen(req, timeout=60) as f:
                        data = f.read(40_000_000)
                    if data[:5] == b"%PDF-":
                        path.write_bytes(data)
                        res = "ok"
                        break
                    res = "notpdf"
                except Exception as e:
                    res = f"err:{type(e).__name__}:{getattr(e, 'code', '')}"
                time.sleep(1.5)
            with lock:
                log.write(json.dumps({"id": r["id"], "host": host, "res": res}) + "\n")
                log.flush()
            time.sleep(1.5)

    threads = [threading.Thread(target=worker, args=hi) for hi in byhost.items()]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print(f"{len(list(PDFS.glob('*.pdf')))} PDFs in {PDFS}")


def header(pid, p, source):
    return (f"# {p.get('title', pid)}\n\n{', '.join(p.get('authors', []))} ({p.get('year')}), "
            f"{p.get('journal')}. {p.get('doi')}\nOpenAlex {pid}; open-access copy via {source}; "
            f"nodes: {' '.join(p.get('nodes', []))}\n\n---\n\n")


def epmc():
    """Health papers: Europe PMC's official API serves open-access full text as XML (PMC's own site blocks scripts)."""
    import html
    TEXT.mkdir(exist_ok=True)
    have = {f.stem for f in TEXT.glob("*.md")} | {f.stem for f in PDFS.glob("*.pdf")}
    todo = [(i, p) for i, p in papers().items() if p.get("ai") and p.get("doi") and i not in have]
    n = 0
    for pid, p in todo:
        doi = p["doi"].replace("https://doi.org/", "")
        q = urllib.parse.urlencode({"query": f'DOI:"{doi}"', "format": "json", "resultType": "core"})
        try:
            req = urllib.request.Request("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + q, headers={"User-Agent": API_UA})
            hits = json.load(urllib.request.urlopen(req, timeout=60))["resultList"]["result"]
            hit = next((h for h in hits if h.get("pmcid") and h.get("isOpenAccess") == "Y" and h.get("inEPMC") == "Y"), None)
            if not hit:
                continue
            url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{hit['pmcid']}/fullTextXML"
            xml = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": API_UA}), timeout=60).read().decode("utf-8", "replace")
        except Exception:
            continue
        finally:
            time.sleep(0.3)
        xml = re.sub(r"<ref-list.*?</ref-list>", "", xml, flags=re.S)  # references removed at the source
        xml = re.sub(r"</(p|title|sec|caption|td|tr)>", "\n", xml)
        text = html.unescape(re.sub(r"<[^>]+>", " ", xml))
        text = re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n\n", text)).strip()
        if len(text) < 5000:
            continue
        (TEXT / f"{pid}.md").write_text(header(pid, p, f"Europe PMC {hit['pmcid']}") + text)
        n += 1
    print(f"Europe PMC: {n} new full texts from {len(todo)} papers checked")


def body(text):
    """Drop the reference list so a cited title can't count as the paper discussing a construct."""
    m = None
    for m in re.finditer(r"\n\s*(references|bibliography|literature cited)\s*\n", text, re.I):
        pass
    return text[:m.start()] if m and m.start() > len(text) * 0.4 else text


def extract():
    import fitz  # PyMuPDF
    TEXT.mkdir(exist_ok=True)
    meta, n = papers(), 0
    for pdf in sorted(PDFS.glob("*.pdf")):
        out = TEXT / f"{pdf.stem}.md"
        if out.exists():
            continue
        try:
            doc = fitz.open(pdf)
            if doc.page_count > 120:  # theses and whole proceedings, not articles
                continue
            text = "\n".join(page.get_text() for page in doc)
        except Exception:
            continue
        text = re.sub(r"[ \t]+", " ", text).strip()
        if len(text) < 5000:  # scanned images or a cover page only
            continue
        out.write_text(header(pdf.stem, meta.get(pdf.stem, {}), "open-access PDF") + text)
        n += 1
    print(f"extracted {n} new; {len(list(TEXT.glob('*.md')))} full texts in {TEXT}")


def gaps():
    meta = papers()
    files = sorted(TEXT.glob("*.md"))
    rows = []
    for name, rx in PROBES.items():
        r = re.compile(rx, re.I)
        abs_hits = sum(1 for p in meta.values() if p.get("ai") and r.search(f"{p['title']} {p.get('abstract') or ''}"))
        sub_abs, any_ft, deep_ft, deep_list = 0, 0, 0, []
        for f in files:
            p = meta.get(f.stem, {})
            if r.search(f"{p.get('title', '')} {p.get('abstract') or ''}"):
                sub_abs += 1
            k = len(r.findall(body(f.read_text().split("\n---\n", 1)[-1])))
            any_ft += k > 0
            if k >= 5:
                deep_ft += 1
                deep_list.append((k, p))
        rows.append((name, abs_hits, sub_abs, any_ft, deep_ft, sorted(deep_list, key=lambda x: -x[0])[:6]))
    n = len(files)
    lines = [
        "# Gap check on full text",
        "",
        f"The hub page's gap counts come from titles and abstracts of all 1,916 AI papers. This rechecks them on the "
        f"**{n} open-access AI papers we have in full** (`fulltext/`), reference lists removed so a cited title "
        "doesn't count. Generated by `infra/laptop/research-fulltext.py gaps`. The probes here are stricter than the "
        "hub page's abstract counts (they drop 'African American', 'data assimilation' and drug 'absorption'), so the "
        "first column can be lower than the hub's numbers.",
        "",
        f"| Construct | AI papers, title/abstract (all 1,916) | Same, within the {n} full texts | Full text mentions it at all | Full text discusses it (5+ mentions) |",
        "|---|---|---|---|---|",
    ]
    for name, a, sa, anyf, deep, _ in rows:
        lines.append(f"| {name} | {a} | {sa} | {anyf} ({anyf / n:.0%}) | {deep} ({deep / n:.0%}) |")
    lines += ["", "## Papers that discuss each construct in depth", ""]
    for name, *_, deep_list in rows:
        lines.append(f"**{name}**")
        lines += [f"- {k} mentions: {p.get('title')} ({p.get('journal')} {p.get('year')}) {p.get('doi')}" for k, p in deep_list] or ["- none"]
        lines.append("")
    (BASE / "FULLTEXT-GAPS.md").write_text("\n".join(lines))
    print("\n".join(lines[:16]))


if __name__ == "__main__":
    {"lookup": lookup, "download": download, "extract": extract, "epmc": epmc, "gaps": gaps}[sys.argv[1]]()
