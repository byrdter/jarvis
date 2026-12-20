#!/usr/bin/env python3
"""Fetch journal PDFs from publisher sites (Wiley, Taylor & Francis) through the library's access.

EBSCO only links out to these publishers for journals like SMJ, JMS, JMIS and EJIS, so this goes to the
publisher itself, in the same dedicated, signed-in Chrome window that ebsco-fetch.py uses (port 9333).
The article list comes from Crossref's public API (no load on the publisher); the publisher serves only
the article page and its PDF, the way a reader clicks through. The library's single sign-in (OpenAthens)
carries over to the publisher, so there is no extra sign-in.

    python3 -P publisher-fetch.py fetch --publisher wiley --issn 0143-2095 --code SMJ --journal "Strategic Management Journal" --dry-run
    python3 -P publisher-fetch.py fetch --publisher tandf --issn 0742-1222 --code JMIS --journal "Journal of Management Information Systems" --limit 3
    python3 -P publisher-fetch.py run-queue --publisher wiley   # unattended: that publisher's queue, then text into the brain

Guardrails (the library's publisher licenses ban systematic downloading):
  * human pace: the article page, then its PDF, then a random 20-40 s pause; a daily cap per publisher
    (default 100 PDFs, counted apart from EBSCO's 150 and from each other publisher)
  * stops at once on a challenge page ("Just a moment...", "Verify you are human") or anything but a PDF;
    it never tries to get around a challenge. Messages Terry on Telegram once a day if it stops.

Config lives in ~/.config/jarvis/publishers.json, not in this public repo:
  {"openathens": "<library's OpenAthens domain, e.g. myuni.edu>",
   "queues": {"wiley": [{"issn": "0143-2095", "code": "SMJ", "journal": "Strategic Management Journal",
                         "years": "2018-2026", "match": "optional regex on title+abstract",
                         "author": "optional regex on the author names"}],
              "tandf": [...]}}
PDFs go to ~/JARVIS-Research/licensed-pdfs/<CODE>/, text to jarvis-brain/raw/research/journals/<CODE>/
(the same places and manifest format as ebsco-fetch.py, whose extractor this reuses).
"""
import argparse, datetime, fcntl, html, importlib.util, json, random, re, sys, time, tomllib, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("ebsco_fetch", HERE / "ebsco-fetch.py")
ef = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ef)  # shared: the Chrome window, log, Telegram notice, text extractor

CFG = Path.home() / ".config/jarvis/publishers.json"
# Each publisher is a folder in the research workspace with a source.toml: its site, the article page a reader
# opens, and the PDF link on that page. Add a publisher by adding a folder; no code change.
SOURCES = Path.home() / "code/jarvis-brain/workspaces/ai-absorption/pipelines/01-collect/sources"
PUBLISHERS = {}
for _f in sorted(SOURCES.glob("*/source.toml")):
    _s = tomllib.loads(_f.read_text(encoding="utf-8"))
    if _s.get("kind") == "publisher":
        PUBLISHERS[_f.parent.name] = {k: _s[k] for k in ("name", "home", "host", "page", "pdf")}
if not PUBLISHERS:
    sys.exit(f"No publisher folders in {SOURCES}: the research workspace is in the brain repo (pull it).")
PUB = next(iter(PUBLISHERS.values()))  # set from --publisher in main
CHALLENGE = re.compile(r"just a moment|verify you are human|unusual (traffic|activity)|are you a robot|captcha", re.I)
SKIP_TITLE = re.compile(r"^(issue information|erratum|errata|corrigendum|correction|retraction|editorial board|"
                        r"reviewers|thank you to our reviewers|masthead|table of contents)", re.I)


class Blocked(Exception):
    pass


class SignedOut(Exception):
    pass


def config():
    if not CFG.exists():
        sys.exit(f"Missing {CFG}: write {{\"openathens\": \"<your library's OpenAthens domain>\", \"queues\": {{}}}}")
    return json.loads(CFG.read_text())


def ledger_count(add=0):
    LEDGER = ef.PDFROOT / f"ledger-{PUB['key']}.json"
    today = datetime.date.today().isoformat()
    d = json.loads(LEDGER.read_text()) if LEDGER.exists() else {}
    d[today] = d.get(today, 0) + add
    if add:
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        LEDGER.write_text(json.dumps(d, indent=1))
    return d[today]


# ---------- the article list, from Crossref (public metadata; nothing touches the publisher) ----------

def crossref(issn, year):
    """Every journal article Crossref lists for this ISSN and year (online or print date)."""
    items, cursor = [], "*"
    while True:
        q = urllib.parse.urlencode({
            "filter": f"from-pub-date:{year}-01-01,until-pub-date:{year}-12-31,type:journal-article",
            "rows": 500, "cursor": cursor,
            "select": "DOI,title,author,issued,volume,issue,page,abstract,subject,container-title"})
        req = urllib.request.Request(f"https://api.crossref.org/journals/{issn}/works?{q}",
                                     headers={"User-Agent": "jarvis-research/1.0 (personal research index)"})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    msg = json.load(r)["message"]
                break
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(10 * (attempt + 1))
        items += msg["items"]
        if not msg["items"] or len(items) >= msg["total-results"]:
            return items
        cursor = msg["next-cursor"]
        time.sleep(1)


def record(it, journal, code):
    parts = (it.get("issued") or {}).get("date-parts") or [[None]]
    date = "-".join(f"{x:02d}" if i else str(x) for i, x in enumerate(parts[0]) if x) or ""
    abstract = html.unescape(re.sub(r"<[^>]+>", " ", it.get("abstract") or ""))
    abstract = re.sub(r"\s+", " ", abstract).strip()
    abstract = re.sub(r"^(Abstract|Research Summary|Research summary)\s*:?\s*", "", abstract)
    return {"doi": it["DOI"].lower(), "journal": journal, "code": code, "date": date,
            "volume": it.get("volume"), "issue": it.get("issue"), "pages": it.get("page") or "",
            "doc_type": "Article", "title": re.sub(r"\s+", " ", (it.get("title") or [""])[0]).strip(),
            "authors": [" ".join(x for x in (a.get("given"), a.get("family")) if x) or a.get("name", "")
                        for a in it.get("author") or []],
            "abstract": abstract, "subjects": it.get("subject") or [], "via": PUB["name"]}


# ---------- the publisher, in the signed-in window ----------

def pub_page(p):
    if not ef.chrome_up():
        raise SignedOut("the library Chrome window is closed")
    ef.ensure_tab()
    ctx = p.chromium.connect_over_cdp(f"http://localhost:{ef.PORT}").contexts[0]
    pages = [pg for pg in ctx.pages if PUB["host"] in pg.url]
    return pages[-1] if pages else ctx.new_page()


def check(pg):
    title = pg.title()
    if CHALLENGE.search(title) or CHALLENGE.search(pg.inner_text("body")[:2000]):
        raise Blocked(f"a challenge page at {pg.url[:80]} ({title[:60]})")


def sign_in(pg, oa_domain, doi):
    """Route through the library's OpenAthens redirector, which hands the publisher the library's sign-in."""
    target = urllib.parse.quote(PUB["home"] + PUB["page"].format(doi=doi), safe="")
    pg.goto(f"https://go.openathens.net/redirector/{oa_domain}?url={target}", wait_until="domcontentloaded")
    pg.wait_for_timeout(6000)
    if PUB["host"] not in urllib.parse.urlparse(pg.url).netloc:
        raise SignedOut("the library sign-in has expired (OpenAthens sent the window to a login page)")
    check(pg)


def get_pdf(pg, doi):
    """Open the article page as a reader would, then fetch its PDF with the window's own session."""
    pg.goto(PUB["home"] + PUB["page"].format(doi=doi), wait_until="domcontentloaded")
    pg.wait_for_timeout(random.uniform(2500, 5000))
    check(pg)
    origin = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(pg.url))
    r = pg.request.get(origin + PUB["pdf"].format(doi=doi), headers={"referer": pg.url})
    body = r.body()
    if r.status == 200 and body[:5] == b"%PDF-":
        return body
    if b"Just a moment" in body[:3000] or CHALLENGE.search(body[:3000].decode("latin-1")):
        raise Blocked(f"{PUB['name']} sent a challenge page instead of the PDF for {doi}")
    return None  # not entitled (or no PDF): caller re-routes through the sign-in once


def fetch_journal(pg, oa_domain, q, max_per_day=100, delay="20-40", dry_run=False, limit=0):
    """Returns "done" or "cap"; raises Blocked / SignedOut."""
    code, journal = q["code"], q["journal"]
    match = re.compile(q["match"], re.I) if q.get("match") else None
    author = re.compile(q["author"], re.I) if q.get("author") else None
    out = ef.PDFROOT / code
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / "manifest.jsonl"
    have = {json.loads(l)["doi"] for l in open(manifest)} if manifest.exists() else set()
    lo, hi = (float(x) for x in delay.split("-"))
    got, signed = 0, False
    for year in ef.year_list(q.get("years", "2018-2026")):
        recs = [record(it, journal, code) for it in crossref(q["issn"], year)]
        todo = [r for r in recs if r["doi"] not in have and r["title"] and not SKIP_TITLE.search(r["title"])
                and (not match or match.search(r["title"] + " " + r["abstract"]))
                and (not author or author.search("; ".join(r["authors"])))]
        ef.log(f"{PUB['key']} {code} {year}: {len(recs)} in Crossref, {len(todo)} to fetch")
        for rec in todo:
            if dry_run:
                print("  would fetch:", rec["date"], rec["title"][:90])
                continue
            if limit and got >= limit:
                return "cap"
            if ledger_count() >= max_per_day:
                ef.log(f"{PUB['key']}: daily cap of {max_per_day} PDFs reached; the next run resumes here.")
                return "cap"
            if not signed:
                sign_in(pg, oa_domain, rec["doi"])
                signed = True
            body = get_pdf(pg, rec["doi"])
            if body is None:  # session lapsed? route through the library sign-in once and retry
                sign_in(pg, oa_domain, rec["doi"])
                body = get_pdf(pg, rec["doi"])
            if body is None:
                rec["status"] = "no-access"
                ef.log(f"  no access {code} {rec['doi']} {rec['title'][:70]}")
            else:
                f = out / rec["date"][:4] / f"{rec['volume'] or 'ev'}-{rec['issue'] or 'x'}_{(rec['pages'] or 'x').split('-')[0]}_{ef.slug(rec['title'])}.pdf"
                f.parent.mkdir(exist_ok=True)
                f.write_bytes(body)
                rec.update(status="ok", file=str(f.relative_to(ef.PDFROOT)))
                ledger_count(1)
                got += 1
                ef.log(f"  ok {code} {rec['date']} {rec['title'][:80]}")
            with open(manifest, "a") as m:
                m.write(json.dumps(rec) + "\n")
            have.add(rec["doi"])
            time.sleep(random.uniform(lo, hi))
    return "done"


def cmd_fetch(a):
    from playwright.sync_api import sync_playwright
    q = {"issn": a.issn, "code": a.code, "journal": a.journal, "years": a.years, "match": a.match}
    with sync_playwright() as p:
        try:
            pg = None if a.dry_run else pub_page(p)
            fetch_journal(pg, config()["openathens"], q, a.max_per_day, a.delay, a.dry_run, a.limit)
        except (Blocked, SignedOut) as e:
            sys.exit(f"Stopped: {e}. Check the library window (ebsco-fetch.py open), sign in if asked, and rerun.")
    if not a.dry_run:
        ef.extract(a.code)
        print(f"Done; {ledger_count()} {PUB['name']} PDFs today.")


def cmd_run_queue(a):
    lock = open(ef.LOG.parent / f"{PUB['key']}.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return ef.log(f"{PUB['key']} run-queue: another run is still going; skipping")
    cfg = config()
    queue = cfg.get("queues", {}).get(PUB["key"], [])
    if not queue or ledger_count() >= a.max_per_day:
        return
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try:
            pg = pub_page(p)
            for q in queue:
                if fetch_journal(pg, cfg["openathens"], q, a.max_per_day) == "cap":
                    break
        except SignedOut as e:
            ef.notify_once(f"{PUB['name']} downloads are paused: {e}. Ask JARVIS to \"open EBSCO\" and sign in to the library there; {PUB['name']} uses the same sign-in.")
        except Blocked as e:
            ef.notify_once(f"{PUB['name']} downloads stopped: {e}. Nothing was forced; they resume on the next hourly run, or tell JARVIS to pause them.")
    for q in queue:
        if (ef.PDFROOT / q["code"] / "manifest.jsonl").exists():
            ef.extract(q["code"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--publisher", required=True, choices=sorted(PUBLISHERS))
    f.add_argument("--issn", required=True)
    f.add_argument("--code", required=True, help="short folder name, e.g. SMJ")
    f.add_argument("--journal", required=True, help="journal name for the text headers")
    f.add_argument("--years", default="2018-2026")
    f.add_argument("--match", default="", help="only papers whose title+abstract match this regex")
    f.add_argument("--max-per-day", type=int, default=100)
    f.add_argument("--delay", default="20-40", help="seconds between PDFs, min-max")
    f.add_argument("--limit", type=int, default=0, help="stop after this many PDFs (for a test)")
    f.add_argument("--dry-run", action="store_true")
    r = sub.add_parser("run-queue")
    r.add_argument("--publisher", required=True, choices=sorted(PUBLISHERS))
    r.add_argument("--max-per-day", type=int, default=100)
    a = ap.parse_args()
    PUB = dict(PUBLISHERS[a.publisher], key=a.publisher)
    {"fetch": cmd_fetch, "run-queue": cmd_run_queue}[a.cmd](a)
