#!/usr/bin/env python3
"""The full list of a scholar's works, for a research lens, with what we already hold marked.

A lens is a plain-text file that captures how one scholar picks problems and judges evidence, built from
their published work (see jarvis-brain/workspaces/lenses/START-HERE.md). This is step one: the bibliography.

It reads `jarvis-brain/workspaces/lenses/<slug>/lens.toml` (the scholar's OpenAlex author ids), pulls every
work from OpenAlex, folds preprint and journal versions of the same title into one row, and marks each row:
  have   pdf   the licensed PDF and its text are already here (a fetcher manifest lists the DOI)
         text  the text is in the AI-absorption knowledge base
         meta  only title and abstract are in the knowledge base
  route  how a missing one can be fetched: open (a free legal copy), ebsco, wiley, tandf, jstor (MISQ before
         2010, by hand), or other (not covered yet)

Out: `jarvis-brain/raw/research/lenses/<slug>/works.jsonl` and a readable `WORKS.md` beside lens.toml.

    lens-works.py <slug|all>          the list (downloads nothing)
    lens-works.py <slug|all> queue    put the library papers at the front of the queues: for EBSCO one author
                                      search across every journal it carries; for a publisher one entry per
                                      journal with the exact years and the surname. The hourly job fetches
                                      them at its usual pace and caps. Safe to rerun.
    lens-works.py <slug|all> open     download the free legal copies (one at a time, 2 s apart) and put their
                                      text in raw/research/lenses/<slug>/fulltext/<openalex id>.md

    lens-works.py <slug|all> browser  the free copies that refuse a script, through the dedicated Chrome window
                                      (ebsco-fetch.py's, port 9333), 8-15 s apart; a site that shows a challenge
                                      page is left alone, never worked around

lens.toml: `name`, `openalex_authors`, and `first` (a regex on the first name, to drop namesakes in EBSCO's
author search). Conference abstracts, book reviews, datasets and non-English reprints are never fetched."""
import base64
import json
import re
import sys
import time
import tomllib
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

BRAIN = Path.home() / "code/jarvis-brain"
WS = BRAIN / "workspaces/lenses"
RAW = BRAIN / "raw/research/lenses"
KB = BRAIN / "raw/research/ai-absorption"
PDFS = Path.home() / "JARVIS-Research/licensed-pdfs"
CONF = Path.home() / ".config/jarvis"
UA = "jarvis-research-harvest/1.0"
SELECT = ("id,doi,title,publication_year,type,language,cited_by_count,authorships,primary_location,"
          "best_oa_location,locations,abstract_inverted_index")
OPEN_PDFS = Path.home() / "JARVIS-Research/open-pdfs/lenses"
WEB_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
SKIP_TYPES = {"conference-abstract", "book-review", "dataset", "erratum", "study-registration", "reference-entry",
              "paratext", "retraction"}
# The EBSCO fetcher's own names for these journals (RESEARCH-FETCHERS.md).
EBSCO_NAMES = {"AMR": "Academy of Management Review", "ISR": "Information Systems Research (INFORMS)",
               "OS": "Organization Science (INFORMS)", "MISQ": "MIS Quarterly", "AMJ": "Academy of Management Journal",
               "ASQ": "Administrative Science Quarterly", "AMA": "Academy of Management Annals",
               "HBR": "Harvard Business Review", "MS": "Management Science (INFORMS)"}
# Journals the EBSCO fetcher can get full text for (RESEARCH-FETCHERS.md), by ISSN.
EBSCO = {"0363-7425": "AMR", "1047-7047": "ISR", "1047-7039": "OS", "0276-7783": "MISQ", "0001-4273": "AMJ",
         "0001-8392": "ASQ", "1941-6520": "AMA", "0017-8012": "HBR", "0025-1909": "MS"}
RANK = {"article": 0, "review": 0, "book": 1, "book-chapter": 1, "preprint": 2}


def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=90) as f:
                return json.loads(f.read())
        except Exception as e:
            err = f"{e!r} {e.read()[:300]!r}" if hasattr(e, "read") else repr(e)
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"gave up: {err} {url[:120]}")


def abstract(inv):
    if not inv:
        return ""
    return " ".join(w for _, w in sorted((p, w) for w, ps in inv.items() for p in ps))


def norm_doi(d):
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", (d or "").strip().lower())


def norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def holdings():
    """What is already on this machine: DOIs with a licensed PDF, and knowledge-base rows by DOI and id."""
    pdf, meta, text = set(), {}, set()
    for m in PDFS.rglob("manifest.jsonl"):
        for line in m.open():
            rec = json.loads(line)
            if rec.get("status", "ok") != "ok":
                continue
            d = norm_doi(rec.get("doi"))
            if d:
                pdf.add(d)
            if "LENS" in m.parts:      # magazine pieces carry no DOI: match those by title
                pdf.add("t:" + norm_title(rec.get("title"))[:60])
    p = KB / "papers.jsonl"
    if p.exists():
        for line in p.open():
            r = json.loads(line)
            meta[norm_doi(r.get("doi")) or r["id"]] = r["id"]
            meta[r["id"]] = r["id"]
    if (KB / "fulltext").exists():
        text = {f.stem for f in (KB / "fulltext").glob("*.md")}
    return pdf, meta, text


def publisher_issns():
    f = CONF / "publishers.json"
    if not f.exists():
        return {}
    return {q["issn"]: pub for pub, qs in json.loads(f.read_text())["queues"].items() for q in qs}


def row(w):
    loc = w.get("primary_location") or {}
    src = loc.get("source") or {}
    oa = w.get("best_oa_location") or {}
    return {"id": w["id"].rsplit("/", 1)[-1], "doi": norm_doi(w.get("doi")), "title": w.get("title") or "",
            "year": w.get("publication_year"), "type": w.get("type"), "venue": src.get("display_name") or "",
            "issns": src.get("issn") or [], "cited_by": w.get("cited_by_count") or 0,
            "authors": [a["author"]["display_name"] for a in (w.get("authorships") or [])][:15],
            "language": w.get("language") or "",
            "oa_url": oa.get("pdf_url") or oa.get("landing_page_url") or "",
            "oa_pdfs": list(dict.fromkeys(l["pdf_url"] for l in [oa] + (w.get("locations") or [])
                                          if l.get("is_oa") and l.get("pdf_url"))),
            "oa_pages": list(dict.fromkeys(l["landing_page_url"] for l in [oa] + (w.get("locations") or [])
                                           if l.get("is_oa") and l.get("landing_page_url"))),
            "oa_license": oa.get("license") or "", "abstract": abstract(w.get("abstract_inverted_index"))}


def pull(author_ids):
    # Page numbers, not cursor: OpenAlex requires a key for cursor paging (2026-12); page= works to 10k rows.
    rows, page = [], 1
    flt = "author.id:" + "|".join(author_ids)
    while True:
        q = urllib.parse.urlencode({"filter": flt, "select": SELECT, "per-page": 200, "page": page})
        d = get(f"https://api.openalex.org/works?{q}")
        rows += [row(w) for w in d["results"]]
        if len(rows) >= d["meta"]["count"] or not d["results"]:
            return rows
        page += 1
        time.sleep(0.3)


def fold(rows):
    """One row per title. The journal version wins over the preprint; the others are kept as `versions`."""
    groups = {}
    for r in rows:
        groups.setdefault(norm_title(r["title"]) or r["id"], []).append(r)
    out = []
    for g in groups.values():
        g.sort(key=lambda r: (RANK.get(r["type"], 3), -r["cited_by"]))
        best = dict(g[0])
        best["cited_by"] = max(r["cited_by"] for r in g)
        best["versions"] = [{"id": r["id"], "doi": r["doi"], "venue": r["venue"], "year": r["year"],
                             "type": r["type"], "oa_url": r["oa_url"]} for r in g[1:]]
        if not best["oa_url"]:
            best["oa_url"] = next((r["oa_url"] for r in g if r["oa_url"]), "")
        best["oa_pdfs"] = list(dict.fromkeys(u for r in g for u in r["oa_pdfs"]))
        best["oa_pages"] = list(dict.fromkeys(u for r in g for u in r["oa_pages"]))
        if not best["abstract"]:
            best["abstract"] = next((r["abstract"] for r in g if r["abstract"]), "")
        out.append(best)
    return sorted(out, key=lambda r: -r["cited_by"])


def wanted(r):
    """Worth fetching: not an abstract, review, dataset or a reprint in another language."""
    return r["type"] not in SKIP_TYPES and r.get("language") in ("en", "")


def mark(rows, pdf, meta, text, pubs, own=frozenset()):
    for r in rows:
        ids = [r["id"]] + [v["id"] for v in r["versions"]]
        dois = [d for d in [r["doi"]] + [v["doi"] for v in r["versions"]] if d]
        kb = next((meta[k] for k in dois + ids if k in meta), None)
        r["have"] = ("pdf" if any(d in pdf for d in dois) or "t:" + norm_title(r["title"])[:60] in pdf else
                     "text" if kb in text or any(i in text or i in own for i in ids) else
                     "meta" if kb else "")
        if r["have"] in ("pdf", "text"):
            r["route"] = ""
        # The library comes first where it reaches the journal: publishers refuse scripts on their "free" copies.
        elif any(i in EBSCO for i in r["issns"]) and not (r["oa_url"] and EBSCO.get(r["issns"][0]) == "MISQ" and (r["year"] or 0) < 2010):
            code = next(EBSCO[i] for i in r["issns"] if i in EBSCO)
            r["route"] = "jstor" if code == "MISQ" and (r["year"] or 0) < 2010 else "ebsco"
        elif any(i in pubs for i in r["issns"]):
            r["route"] = next(pubs[i] for i in r["issns"] if i in pubs)
        elif r["oa_url"]:
            r["route"] = "open"
        else:
            r["route"] = "other"
    return rows


def report(slug, name, rows):
    have, route = Counter(r["have"] or "none" for r in rows), Counter(r["route"] for r in rows if r["route"])
    kinds = Counter(r["type"] for r in rows)
    lines = [f"# {name}: works", "",
             f"> Made by `lens-works.py {slug}` from OpenAlex on {time.strftime('%Y-%m-%d')}. Data: "
             f"`raw/research/lenses/{slug}/works.jsonl`. Do not edit; run the script again.", "",
             f"**{len(rows)} works** (preprint and journal versions folded together). "
             + ", ".join(f"{n} {k}" for k, n in kinds.most_common(6)) + ".", "",
             "| Already here | Count |", "|---|---|",
             f"| Licensed PDF and text | {have['pdf']} |", f"| Text in the knowledge base | {have['text']} |",
             f"| Title and abstract only | {have['meta']} |", f"| Nothing yet | {have['none']} |", "",
             "| How the missing ones can be fetched | Count |", "|---|---|"]
    names = {"open": "A free legal copy (working paper, open access)", "ebsco": "EBSCO, through the library",
             "wiley": "Wiley, through the library", "tandf": "Taylor & Francis, through the library",
             "jstor": "JSTOR, by hand (MISQ before 2010)", "other": "Not covered by a fetcher yet"}
    lines += [f"| {names[k]} | {route[k]} |" for k in names if route[k]]
    venues = Counter(r["venue"] for r in rows if r["route"] == "other" and r["venue"])
    lines += ["", "**Where the uncovered ones were published:** "
              + "; ".join(f"{v} ({n})" for v, n in venues.most_common(15)) + ".", "",
              "## The 60 most cited", "", "| Year | Title | Where | Cited | Here | Fetch |", "|---|---|---|---|---|---|"]
    for r in rows[:60]:
        t = r["title"].replace("|", "/")[:110]
        lines.append(f"| {r['year']} | {t} | {r['venue'][:40]} | {r['cited_by']:,} | {r['have'] or '-'} | {r['route'] or '-'} |")
    (WS / slug / "WORKS.md").write_text("\n".join(lines) + "\n")


def works(slug):
    return [json.loads(l) for l in (RAW / slug / "works.jsonl").open()]


def queue(slug):
    """Queue entries tagged with the lens, ahead of the standing queue (they are small)."""
    conf = tomllib.loads((WS / slug / "lens.toml").read_text())
    surname = conf["name"].split()[-1]
    pubs, by = publisher_issns(), {}
    for r in works(slug):
        if not wanted(r) or r["route"] not in ("ebsco", "wiley", "tandf"):
            continue
        if r["route"] != "ebsco":
            by.setdefault((r["route"], next(i for i in r["issns"] if i in pubs)), set()).add(r["year"])
    years = lambda ys: ",".join(str(y) for y in sorted(ys))
    # EBSCO: one author search across every journal it carries, not journal by journal. Journals a publisher
    # queue covers are left to that queue; conference abstracts and trade-press reprints are left out.
    f = CONF / "ebsco.json"
    c = json.loads(f.read_text())
    skip = "|".join(["Proceedings", "Informationweek", "Wall Street Journal"]
                    + sorted({re.escape(q["journal"]) for qs in json.loads((CONF / "publishers.json").read_text())["queues"].values() for q in qs}))
    new = [{"author": surname, "first": conf.get("first", ""), "code": f"LENS/{slug}", "skip_sources": skip, "lens": slug}]
    c["queue"] = new + [q for q in c["queue"] if q.get("lens") != slug]
    f.write_text(json.dumps(c, indent=1) + "\n")
    f = CONF / "publishers.json"
    c = json.loads(f.read_text())
    n = 0
    for pub, qs in c["queues"].items():
        base = {q["issn"]: q for q in qs if not q.get("lens")}
        add = [{"issn": i, "code": base[i]["code"], "journal": base[i]["journal"], "years": years(ys),
                "author": surname, "lens": slug} for (route, i), ys in sorted(by.items()) if route == pub]
        c["queues"][pub] = add + [q for q in qs if q.get("lens") != slug]
        n += len(add)
    f.write_text(json.dumps(c, indent=1) + "\n")
    print(f"{slug}: 1 EBSCO author entry and {n} publisher queue entries "
          f"({sum(len(v) for v in by.values())} journal-years)")


def keep(slug, r, data, u):
    """Save a PDF and its text. Returns "ok", "notpdf" or "no-text" (a cover page, or a scan with no text layer)."""
    import pymupdf
    if data[:5] != b"%PDF-":
        return "notpdf"
    pdf = OPEN_PDFS / slug / f"{r['id']}.pdf"
    pdf.parent.mkdir(parents=True, exist_ok=True)
    pdf.write_bytes(data)
    body = re.sub(r"[ \t]+", " ", "\n".join(pg.get_text() for pg in pymupdf.open(pdf))).strip()
    if len(body) < 3000:
        return "no-text"
    out = RAW / slug / "fulltext" / f"{r['id']}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"# {r['title']}\n\n{'; '.join(r['authors'])} ({r['year']}). {r['venue']}. "
                   f"{'https://doi.org/' + r['doi'] if r['doi'] else ''}\nOpenAlex {r['id']}; open copy from "
                   f"{u}; license: {r['oa_license'] or 'not stated'}. Personal research use.\n\n"
                   f"**Abstract:** {r['abstract']}\n\n---\n\n{body}")
    return "ok"


def todo_open(slug):
    return [r for r in works(slug) if r["route"] == "open" and wanted(r)
            and not (RAW / slug / "fulltext" / f"{r['id']}.md").exists()]


def fetch_open(slug):
    log = (RAW / slug / "open-log.jsonl").open("a")
    res = Counter()
    for r in todo_open(slug):
        got = "no-pdf-link"
        for u in r["oa_pdfs"]:
            try:
                req = urllib.request.Request(u, headers={"User-Agent": WEB_UA, "Accept": "application/pdf,*/*"})
                with urllib.request.urlopen(req, timeout=60) as f:
                    got = keep(slug, r, f.read(40_000_000), u)
                if got == "ok":
                    break
            except Exception as e:
                got = f"err:{type(e).__name__}:{getattr(e, 'code', '')}"
            finally:
                time.sleep(2)
        res[got.split(":")[0]] += 1
        log.write(json.dumps({"id": r["id"], "res": got, "tried": len(r["oa_pdfs"])}) + "\n")
        log.flush()
    print(f"{slug} open copies this run: {dict(res)}; {len(list((RAW / slug / 'fulltext').glob('*.md')))} texts")


CHALLENGE = re.compile(r"just a moment|verify you are human|unusual (traffic|activity)|are you a robot|captcha", re.I)
# The PDF a page itself offers its readers: the citation_pdf_url tag first, then an obvious PDF link.
PDF_LINKS = """() => {
  const out = [], m = document.querySelector('meta[name="citation_pdf_url"]');
  if (m && m.content) out.push(m.content);
  for (const a of document.querySelectorAll('a[href*="/doi/pdf/"], a[href*="/doi/epdf/"], a[href$=".pdf"], a[href*=".pdf?"], a[href*="/download"]'))
    out.push(a.href.replace('/doi/epdf/', '/doi/pdf/'));
  return [...new Set(out)].slice(0, 4);
}"""


IN_PAGE = """async (u) => {
  const r = await fetch(u, {credentials: 'include'});
  const b = new Uint8Array(await r.arrayBuffer());
  let s = '';
  for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode.apply(null, b.subarray(i, i + 32768));
  return {status: r.status, b64: btoa(s)};
}"""


def fetch_browser(slug, limit=0):
    """The free copies that refuse a script, through the dedicated Chrome window, the way a reader gets them:
    open the paper's page, take the PDF the page itself offers, fetch it in the same session. Human pace
    (8-15 s between papers). A site that shows a challenge page, or refuses three times running, is left
    alone for the rest of the run; nothing here tries to get past a challenge."""
    import importlib.util
    import random
    from playwright.sync_api import sync_playwright
    spec = importlib.util.spec_from_file_location("ebsco_fetch", Path(__file__).resolve().parent / "ebsco-fetch.py")
    ef = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ef)
    if not ef.chrome_up():
        sys.exit("The library Chrome window isn't running. Run: ebsco-fetch.py open")
    ef.ensure_tab()
    log = (RAW / slug / "open-log.jsonl").open("a")
    res, refused, off = Counter(), Counter(), set()
    host = lambda u: urllib.parse.urlparse(u).netloc

    def pdf_from(pg, u):
        """(status, bytes): the PDF behind one page, or why not."""
        if host(u) in off:
            return "site-off", b""
        if re.search(r"\.pdf($|\?)|/pdf/|viewcontent\.cgi|/bitstream/", u):   # a file, not a page: no navigation
            links, ref = [u], None
        else:
            r0 = pg.goto(u, wait_until="domcontentloaded", timeout=45000)
            pg.wait_for_timeout(random.uniform(3000, 5000))
            h = host(pg.url)
            if h in off:
                return "site-off", b""
            if CHALLENGE.search(pg.title()) or CHALLENGE.search(pg.inner_text("body")[:2000]):
                off.add(h)
                return "challenge", b""
            if r0 and r0.status in (401, 403, 429):
                refused[h] += 1
                if refused[h] >= 3:
                    off.add(h)
                return f"refused:{r0.status}", b""
            links, ref = pg.evaluate(PDF_LINKS), pg.url
            if not links:
                return "no-pdf-on-page", b""
        got = "notpdf"
        for link in links[:2]:
            if host(link) in off:
                continue
            if ref and host(link) == host(ref):    # the page's own browser fetches it, as a click would
                d = pg.evaluate(IN_PAGE, link)
                status, data, final = d["status"], base64.b64decode(d["b64"]), link
            else:
                resp = pg.request.get(link, headers={"referer": ref} if ref else {}, timeout=60000)
                status, data, final = resp.status, resp.body(), resp.url
            if data[:5] == b"%PDF-":
                return "ok", data
            if CHALLENGE.search(data[:4000].decode("latin-1")):
                off.add(host(final))
                return "challenge", b""
            got = f"refused:{status}" if status in (401, 403, 429) else "notpdf"
            time.sleep(random.uniform(2, 4))
        return got, b""

    with sync_playwright() as p:
        pg = p.chromium.connect_over_cdp(f"http://localhost:{ef.PORT}").contexts[0].new_page()
        for r in todo_open(slug)[:limit or None]:
            # Repository and working-paper pages first, then the publisher's page, then bare file links.
            urls = r.get("oa_pages", []) + ([r["oa_url"]] if r["oa_url"] else []) + r["oa_pdfs"]
            got, used = "no-link", ""
            for u in list(dict.fromkeys(urls))[:4]:
                try:
                    used = u
                    got, data = pdf_from(pg, u)
                    if got == "ok":
                        got = keep(slug, r, data, u)
                    if got == "ok":
                        break
                except Exception as e:
                    got = f"err:{type(e).__name__}"
                time.sleep(random.uniform(3, 6))
            res[got.split(":")[0]] += 1
            log.write(json.dumps({"id": r["id"], "res": got, "via": "browser", "url": used}) + "\n")
            log.flush()
            time.sleep(random.uniform(8, 15))
        pg.close()
    print(f"{slug} through the browser: {dict(res)}; sites left alone: {sorted(off) or 'none'}; "
          f"{len(list((RAW / slug / 'fulltext').glob('*.md')))} texts")


def run(slug):
    conf = tomllib.loads((WS / slug / "lens.toml").read_text())
    own = frozenset(f.stem for f in (RAW / slug / "fulltext").glob("*.md"))
    rows = mark(fold(pull(conf["openalex_authors"])), *holdings(), publisher_issns(), own)
    out = RAW / slug
    out.mkdir(parents=True, exist_ok=True)
    (out / "works.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    report(slug, conf["name"], rows)
    have, route = Counter(r["have"] or "none" for r in rows), Counter(r["route"] or "have" for r in rows)
    print(f"{slug}: {len(rows)} works | here: {dict(have)} | fetch: {dict(route)}")


def main():
    if len(sys.argv) not in (2, 3) or sys.argv[2:] not in ([], ["queue"], ["open"], ["browser"]):
        sys.exit(__doc__)
    step = {"queue": queue, "open": fetch_open, "browser": fetch_browser}.get((sys.argv[2:] or [""])[0], run)
    slugs = sorted(p.parent.name for p in WS.glob("*/lens.toml")) if sys.argv[1] == "all" else [sys.argv[1]]
    for s in slugs:
        step(s)


if __name__ == "__main__":
    main()
