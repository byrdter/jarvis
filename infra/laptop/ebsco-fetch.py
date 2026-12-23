#!/usr/bin/env python3
"""Fetch journal PDFs from the library's EBSCO (Business Source Premier etc.) for the research base.

Terry signs in once, by hand, in a dedicated Chrome window; this script does everything else through
that signed-in window: lists every article in a journal-year with EBSCO's own search API, downloads
each PDF with EBSCO's own download link, and writes a manifest. A rerun skips what it already has.

    python3 -P ebsco-fetch.py open                     # start the Chrome window; sign in there if asked
    python3 -P ebsco-fetch.py status                   # signed in?
    python3 -P ebsco-fetch.py fetch "Academy of Management Review" --code AMR --years 2018-2026
    python3 -P ebsco-fetch.py extract --code AMR       # PDFs -> text in the brain
    python3 -P ebsco-fetch.py run-queue                # unattended: every journal in the queue, then extract
                                                       # (hourly.sh calls this; it messages Terry on Telegram
                                                       #  once a day if the window is closed or signed out)

Guardrails (license: no systematic bulk downloading):
  * human pace: a random 12-30 s pause between PDFs, and a daily cap (default 150 PDFs, all journals)
  * stops at once if EBSCO returns anything but a PDF (signed out, CAPTCHA, "unusual activity");
    it never tries to get around a challenge. Sign in again and rerun.

Config lives in ~/.config/jarvis/ebsco.json, not in this public repo:
  {"opid": "<library EBSCO profile id>", "queue": [{"journal": "...", "code": "AMR", "years": "2018-2026",
             "and": "optional extra EBSCO query, e.g. TI artificial intelligence"}, ...]}
PDFs go to ~/JARVIS-Research/licensed-pdfs (not Dropbox: launchd jobs are denied Dropbox access). Needs: pip install playwright (uses the installed Google Chrome, no browser download).
"""
import argparse, datetime, fcntl, hashlib, json, random, re, subprocess, sys, time, urllib.request
from pathlib import Path

PORT = 9333
PROFILE = Path.home() / ".local/share/jarvis/ebsco-chrome"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PDFROOT = Path.home() / "JARVIS-Research/licensed-pdfs"
PAPERS = Path.home() / "code/jarvis-brain/raw/research/ai-absorption/papers.jsonl"
LOG = Path.home() / ".local/state/jarvis/ebsco.log"
TEXTROOT = Path.home() / "code/jarvis-brain/raw/research/journals"
LEDGER = PDFROOT / "ledger.json"
BASE = "https://research.ebsco.com"
HEADERS = {"content-type": "application/json", "accept": "application/json, text/plain, */*",
           "accept-language": "en-US,en;q=0.9", "x-eis-gateway-referrer-from-ui": "none", "txn-route": "true",
           "x-endpoint-name": "postSearch", "x-initiated-by": "typed-in", "referer": BASE + "/"}


CFG = Path.home() / ".config/jarvis/ebsco.json"


def config():
    if not CFG.exists():
        sys.exit(f"Missing {CFG}: write {{\"opid\": \"<your library's EBSCO profile id>\"}} (it's in the EBSCO URL after /c/).")
    return json.loads(CFG.read_text())


def opid():
    return config()["opid"]


def chrome_up():
    try:
        urllib.request.urlopen(f"http://localhost:{PORT}/json/version", timeout=2)
        return True
    except Exception:
        return False


def ensure_tab():
    """After Chrome restarts itself (an auto-update), the window can come back with no tab, and Playwright
    then can't attach ("Browser context management is not supported"). Give it a blank tab first."""
    try:
        if not json.load(urllib.request.urlopen(f"http://localhost:{PORT}/json/list", timeout=3)):
            urllib.request.urlopen(urllib.request.Request(f"http://localhost:{PORT}/json/new?about:blank", method="PUT"), timeout=5)
            time.sleep(2)
    except Exception:
        pass


def page(p):
    """The signed-in EBSCO tab in the dedicated window (opens one if needed)."""
    if not chrome_up():
        sys.exit("The EBSCO Chrome window isn't running. Run: ebsco-fetch.py open")
    ensure_tab()
    browser = p.chromium.connect_over_cdp(f"http://localhost:{PORT}")
    ctx = browser.contexts[0]
    pages = [pg for pg in ctx.pages if "ebsco.com" in pg.url] or ctx.pages
    return pages[-1] if pages else ctx.new_page()


def signed_in(pg):
    pg.goto(f"{BASE}/c/{opid()}/search", wait_until="domcontentloaded")
    pg.wait_for_timeout(3000)
    if "Welcome, Guest" in pg.inner_text("body"):
        return False
    # The page can still show the library's name after the session has expired, while every search is refused
    # (401). So ask for one result: only a search that works counts as signed in.
    try:
        search(pg, "JN \"MIS Quarterly\" AND DT 2020*", "buh", 0, count=1)
    except Blocked:
        return False
    return True


def try_sign_in(pg):
    """An expired session usually needs one click and no password: the library's single sign-on is still good, so
    "Sign in to your institution" at the top of the page signs the window back in. Click it once (Terry's OK,
    2026-12-22). Never types anything: if a password or code field shows up, leave it for Terry."""
    try:
        link = pg.get_by_text(re.compile(r"sign in to your institution|institutional sign.?in", re.I)).first
        if not link.count():
            tops = [t.strip() for t in pg.locator("header a, header button, [role=banner] a, [role=banner] button").all_inner_texts() if t.strip()]
            log(f"sign-in: no 'Sign in to your institution' link found; top of page offers: {tops[:12]}")
            return False
        link.click(timeout=10000)
        pg.wait_for_timeout(15000)
        if pg.locator("input[type=password]:visible, input[autocomplete=one-time-code]:visible").count():
            log(f"sign-in: the library asked for a password or code at {pg.url[:80]}; left for Terry")
            return False
    except Exception as e:
        log(f"sign-in: click failed ({str(e)[:120]})")
        return False
    ok = signed_in(pg)
    log("sign-in: one click signed the window back in" if ok else f"sign-in: clicked, still not signed in (now at {pg.url[:80]})")
    return ok


def launch_window():
    """Start the dedicated EBSCO Chrome window if it isn't running. True once it answers."""
    if chrome_up():
        return True
    PROFILE.mkdir(parents=True, exist_ok=True)
    subprocess.Popen([CHROME, f"--user-data-dir={PROFILE}", f"--remote-debugging-port={PORT}",
                      "--no-first-run", "--no-default-browser-check", f"{BASE}/c/{opid()}/search"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(15):
        time.sleep(2)
        if chrome_up():
            return True
    return False


def cmd_open(_):
    launch_window()
    cmd_status(None)


def cmd_status(_):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        ok = signed_in(page(p))
    print("Signed in." if ok else "Not signed in: click 'Sign in to your institution' in the EBSCO window, then rerun.")
    return ok


def search(pg, q, db, offset, count=50):
    body = {"advancedSearchStrategy": "NONE", "query": q, "autoCorrect": False, "profileIdentifier": opid(),
            "expanders": [], "filters": [{"id": "FT1", "values": ["true"]}, {"id": "databases", "values": [db], "type": "FACET"}],
            "searchMode": "all", "sort": "relevance", "isNovelistEnabled": False, "includePlacards": False,
            "offset": offset, "count": count, "highlightTag": "mark", "userDirectAction": True}
    r = pg.request.post(f"{BASE}/api/search/v1/search?applyAllLimiters=true&includeSavedItems=false"
                        "&excludeLinkValidation=true&includeHbrRestrictedLinks=true&useV3CoverArt=true",
                        data=json.dumps(body), headers=HEADERS)
    if r.status in (401, 403):
        raise Blocked(f"EBSCO refused the search ({r.status}): the library sign-in has expired")
    if not r.ok:
        sys.exit(f"Search failed ({r.status}): {r.text()[:200]}")
    return r.json()["search"]


def year_items(pg, journal, db, year, extra=""):
    q = f'JN "{journal}" AND DT {year}* NOT PM AOP' + (f" AND ({extra})" if extra else "")
    items, off = [], 0
    while True:
        s = search(pg, q, db, off)
        items += s["items"]
        off += 50
        if off >= s["totalItems"] or not s["items"]:
            return items
        time.sleep(random.uniform(3, 6))


def clean(s):
    return re.sub(r"</?mark>", "", s or "")


def slug(title, n=60):
    return re.sub(r"[^a-z0-9]+", "-", clean(title).lower()).strip("-")[:n]


def pdf_link(it):
    for l in it["links"].get("downloadLinks") or []:
        if l.get("type") == "pdf" and not l.get("restricted"):
            return BASE + l["url"]


def ledger_count(add=0):
    today = datetime.date.today().isoformat()
    d = json.loads(LEDGER.read_text()) if LEDGER.exists() else {}
    d[today] = d.get(today, 0) + add
    if add:
        LEDGER.write_text(json.dumps(d, indent=1))
    return d[today]


class Blocked(Exception):
    pass


def year_list(years):
    """ "2018-2026", or single years and ranges with commas: "1989,1991,2001-2003" (one scholar's papers)."""
    out = []
    for part in str(years).split(","):
        y0, _, y1 = part.strip().partition("-")
        out += range(int(y0), int(y1 or y0) + 1)
    return out


def fetch_journal(pg, journal, code, years, db="buh", types="", max_per_day=150, delay="12-30", dry_run=False, extra="",
                  only="", dest=""):
    """Returns "done" or "cap"; raises Blocked if EBSCO stops serving PDFs.
    only: a JSON file listing "volume/issue/firstpage" keys; fetch just those articles (e.g. MISQ's theory papers).
    dest: put the PDFs flat in <CODE>/<dest>/ as year_vol-issue_page_title.pdf instead of <CODE>/<year>/."""
    keys = set(json.loads(Path(only).expanduser().read_text())) if only else None
    out = PDFROOT / code
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / "manifest.jsonl"
    have = {json.loads(l)["ebsco_id"] for l in open(manifest)} if manifest.exists() else set()
    lo, hi = (float(x) for x in delay.split("-"))
    for year in year_list(years):
        items = year_items(pg, journal, db, year, extra)
        todo = [it for it in items if it["id"] not in have and (not types or set(it.get("docTypes") or []) & set(types.split(",")))
                and (keys is None or f"{it.get('volume')}/{it.get('issue')}/{it.get('pageStart')}" in keys)]
        log(f"{code} {year}: {len(items)} items, {len(todo)} to fetch")
        for it in todo:
            if not dry_run and ledger_count() >= max_per_day:
                log(f"Daily cap of {max_per_day} PDFs reached; the next run resumes where this stopped.")
                return "cap"
            url = pdf_link(it)
            rec = {"ebsco_id": it["id"], "an": it.get("an"), "doi": it.get("doi"), "journal": journal, "code": code,
                   "date": it.get("publicationDate"), "volume": it.get("volume"), "issue": it.get("issue"),
                   "pages": f"{it.get('pageStart')}-{it.get('pageEnd')}", "doc_type": (it.get("docTypes") or [""])[0],
                   "title": clean(it["title"]["value"]), "authors": [c["name"] for c in it.get("contributors") or []],
                   "abstract": clean((it.get("abstract") or {}).get("value")),
                   "subjects": [clean(s["name"]["value"]) for s in it.get("subjects") or []]}
            if dry_run:
                print("  would fetch:", rec["title"][:90])
                continue
            if not url:
                rec["status"] = "no-pdf"
            else:
                r = pg.request.get(url, headers={"accept": "application/json, text/plain, */*", "accept-language": "en-US,en;q=0.9"})
                body = r.body()
                if r.status != 200 or body[:5] != b"%PDF-":
                    raise Blocked(f"EBSCO sent {r.status} {r.headers.get('content-type')} instead of a PDF")
                f = (out / dest / f"{year}_{rec['volume']}-{rec['issue']}_{it.get('pageStart') or 'x'}_{slug(rec['title'])}.pdf" if dest
                     else out / str(year) / f"{rec['volume']}-{rec['issue']}_{it.get('pageStart') or 'x'}_{slug(rec['title'])}.pdf")
                f.parent.mkdir(exist_ok=True)
                f.write_bytes(body)
                rec.update(status="ok", file=str(f.relative_to(PDFROOT)))
                ledger_count(1)
                log(f"  ok {code} {rec['date']} {rec['title'][:80]}")
            with open(manifest, "a") as m:
                m.write(json.dumps(rec) + "\n")
            have.add(it["id"])
            time.sleep(random.uniform(lo, hi))
    return "done"


def fetch_author(pg, q, max_per_day=150, delay="12-30", dry_run=False):
    """One scholar's papers across every journal EBSCO carries, from a single author search (a research lens:
    jarvis-brain/workspaces/lenses). q: {"author": surname, "first": regex on the first name (drops namesakes),
    "code": folder under the PDF root, "skip_sources": regex on the journal name (e.g. ones a publisher queue
    covers)}. Skips anything another manifest already has by DOI. Returns "done" or "cap"; raises Blocked."""
    code = q["code"]
    out = PDFROOT / code
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / "manifest.jsonl"
    have = {json.loads(l)["ebsco_id"] for l in open(manifest)} if manifest.exists() else set()
    held = {(json.loads(l).get("doi") or "").lower() for m in PDFROOT.rglob("manifest.jsonl") if m != manifest for l in open(m)}
    who = re.compile(rf"{q['author']},\s*(?:{q.get('first', '')})|(?:{q.get('first', '')})\S*\s+(?:\S+\s+)?{q['author']}", re.I)
    skip = re.compile(q["skip_sources"], re.I) if q.get("skip_sources") else None
    lo, hi = (float(x) for x in delay.split("-"))
    items, off = [], 0
    while True:
        s = search(pg, f"AU {q['author']}", q.get("db", "buh"), off)
        items += s["items"]
        off += 50
        if off >= s["totalItems"] or not s["items"]:
            break
        time.sleep(random.uniform(3, 6))
    todo = [it for it in items if it["id"] not in have
            and any(who.search(clean(c["name"])) for c in it.get("contributors") or [])
            and not (skip and skip.search(clean(it.get("source") or "")))
            and not (it.get("doi") and it["doi"].lower() in held)]
    log(f"{code}: {len(items)} items for AU {q['author']}, {len(todo)} to fetch")
    for it in todo:
        if not dry_run and ledger_count() >= max_per_day:
            log(f"Daily cap of {max_per_day} PDFs reached; the next run resumes where this stopped.")
            return "cap"
        url = pdf_link(it)
        year = (it.get("publicationDate") or "0000")[:4]
        rec = {"ebsco_id": it["id"], "an": it.get("an"), "doi": it.get("doi"), "journal": clean(it.get("source")).replace("&amp;", "&"),
               "code": code, "date": it.get("publicationDate"), "volume": it.get("volume"), "issue": it.get("issue"),
               "pages": f"{it.get('pageStart')}-{it.get('pageEnd')}", "doc_type": (it.get("docTypes") or [""])[0],
               "title": clean(it["title"]["value"]), "authors": [clean(c["name"]) for c in it.get("contributors") or []],
               "abstract": clean((it.get("abstract") or {}).get("value")),
               "subjects": [clean(s["name"]["value"]) for s in it.get("subjects") or []]}
        if dry_run:
            print(f"  would fetch: {year} {rec['journal'][:34]:34} {'pdf ' if url else 'NO PDF '}{rec['title'][:70]}")
            continue
        if not url:
            rec["status"] = "no-pdf"
        else:
            r = pg.request.get(url, headers={"accept": "application/json, text/plain, */*", "accept-language": "en-US,en;q=0.9"})
            body = r.body()
            if r.status != 200 or body[:5] != b"%PDF-":
                raise Blocked(f"EBSCO sent {r.status} {r.headers.get('content-type')} instead of a PDF")
            f = out / f"{year}_{slug(rec['journal'], 24)}_{it.get('pageStart') or 'x'}_{slug(rec['title'])}.pdf"
            f.write_bytes(body)
            rec.update(status="ok", file=str(f.relative_to(PDFROOT)))
            ledger_count(1)
            log(f"  ok {code} {rec['date']} {rec['title'][:80]}")
            time.sleep(random.uniform(lo, hi))
        with open(manifest, "a") as m:
            m.write(json.dumps(rec) + "\n")
        have.add(it["id"])
    return "done"


def log(msg):
    line = f"{datetime.datetime.now():%F %T} {msg}"
    print(line, flush=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as fh:
        fh.write(line + "\n")


def notify_once(msg, clear=False):
    """Telegram via the server's bot (the token lives only there), at most once a day per message kind.
    clear=True sends nothing: it forgets that this message went out today."""
    flag = LOG.parent / f"ebsco-notified-{datetime.date.today()}-{hashlib.sha1(msg.encode()).hexdigest()[:8]}"
    if clear:
        return flag.unlink(missing_ok=True)
    if flag.exists():
        return
    py = "import sys; sys.path.insert(0, '/root/bin/jarvis-jobs'); sys.path.insert(0, __import__('os').path.expanduser('~/bin/jarvis-jobs')); import jarvis_jobs; jarvis_jobs.tg_send(sys.stdin.read())"
    try:
        subprocess.run(["ssh", "-o", "ConnectTimeout=10", "jarvis-server", f'python3 -c "{py}"'],
                       input=msg, text=True, timeout=60, check=True, capture_output=True)
        flag.touch()
        log("notified Terry: " + msg)
    except Exception as e:
        log(f"could not notify ({e}): {msg}")


def cmd_fetch(a):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        pg = page(p)
        if not signed_in(pg):
            sys.exit("Not signed in: click 'Sign in to your institution' in the EBSCO window, then rerun.")
        try:
            fetch_journal(pg, a.journal, a.code, a.years, a.db, a.types, a.max_per_day, a.delay, a.dry_run, a.extra)
        except Blocked as e:
            sys.exit(f"Stopped: {e} (signed out, or a challenge page). Check the EBSCO window, sign in, and rerun.")
    print(f"Done; {ledger_count()} PDFs today.")


def cmd_author(a):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        pg = page(p)
        if not signed_in(pg):
            sys.exit("Not signed in: click 'Sign in to your institution' in the EBSCO window, then rerun.")
        fetch_author(pg, {"author": a.author, "first": a.first, "code": a.code, "skip_sources": a.skip_sources},
                     dry_run=a.dry_run)
    print(f"Done; {ledger_count()} PDFs today.")


def cmd_run_queue(a):
    lock = open(LOG.parent / "ebsco.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return log("run-queue: another run is still going; skipping")
    queue = config().get("queue", [])
    if not queue:
        return
    if not chrome_up():
        # Closed window: reopen it ourselves (Terry, 2026-12-23); the one-click sign-in below does the rest.
        log("run-queue: EBSCO window was closed; reopening it")
        if not launch_window():
            return notify_once("Library downloads are paused: the EBSCO window is closed and wouldn't reopen. Ask JARVIS to \"open EBSCO\", then sign in to the library there.")
        time.sleep(8)  # let the search page load before checking the sign-in
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        pg = page(p)
        expired = "Library downloads are paused: the library sign-in in the EBSCO window has expired. Click \"Sign in to your institution\" there; the next hourly run picks up."
        if not signed_in(pg) and not try_sign_in(pg):
            return notify_once(expired)
        notify_once(expired, clear=True)  # signed in again: a second expiry the same day alerts again
        try:
            for q in queue:
                if q.get("author"):
                    if fetch_author(pg, q, a.max_per_day) == "cap":
                        break
                    continue
                if fetch_journal(pg, q["journal"], q["code"], q.get("years", "2018-2026"), q.get("db", "buh"),
                                 q.get("types", ""), a.max_per_day, extra=q.get("and", ""),
                                 only=q.get("only", ""), dest=q.get("dest", "")) == "cap":
                    break
        except Blocked as e:
            notify_once(f"Library downloads stopped: {e}. Probably signed out or a challenge page; check the EBSCO window.")
    for q in queue:
        if (PDFROOT / q["code"] / "manifest.jsonl").exists():
            extract(q["code"])


def cmd_extract(a):
    extract(a.code)


def extract(code):
    import fitz  # PyMuPDF
    src = PDFROOT / code
    dst = TEXTROOT / code
    nodes = {}
    if PAPERS.exists():  # ontology tags from the research base, matched by DOI
        for p in map(json.loads, open(PAPERS)):
            if p.get("doi"):
                nodes[p["doi"].lower().replace("https://doi.org/", "")] = p.get("nodes", [])
    dst.mkdir(parents=True, exist_ok=True)
    n = 0
    for rec in map(json.loads, open(src / "manifest.jsonl")):
        if rec.get("status") != "ok":
            continue
        out = dst / (Path(rec["file"]).stem + ".md")
        if out.exists():
            continue
        try:
            text = "\n".join(pg.get_text() for pg in fitz.open(PDFROOT / rec["file"]))
        except Exception as e:
            print("skip", rec["file"], e)
            continue
        text = re.sub(r"[ \t]+", " ", text).strip()
        head = (f"# {rec['title']}\n\n{'; '.join(rec['authors'])} ({(rec['date'] or '')[:4]}). {rec['journal']} "
                f"{rec['volume']}({rec['issue']}): {rec['pages']}. https://doi.org/{rec['doi']}\n"
                f"Type: {rec['doc_type']}. Subjects: {', '.join(rec['subjects'])}. Licensed copy via the library ({rec.get('via', 'EBSCO')}); "
                f"personal research use only. Ontology nodes: {' '.join(nodes.get((rec['doi'] or '').lower(), [])) or 'untagged'}.\n\n**Abstract:** {rec['abstract']}\n\n---\n\n")
        out.write_text(head + text)
        n += 1
    log(f"extract {code}: {n} new; {len(list(dst.glob('*.md')))} texts in {dst}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("open")
    sub.add_parser("status")
    f = sub.add_parser("fetch")
    f.add_argument("journal", help='exact journal name as EBSCO lists it, e.g. "Academy of Management Review"')
    f.add_argument("--code", required=True, help="short folder name, e.g. AMR")
    f.add_argument("--years", default="2018-2026")
    f.add_argument("--db", default="buh", help="EBSCO database code (buh = Business Source Premier)")
    f.add_argument("--types", default="", help="only these document types, comma-separated (e.g. Article)")
    f.add_argument("--max-per-day", type=int, default=150)
    f.add_argument("--delay", default="12-30", help="seconds between PDFs, min-max")
    f.add_argument("--and", dest="extra", default="", help="extra EBSCO query to narrow the journal")
    f.add_argument("--dry-run", action="store_true")
    e = sub.add_parser("extract")
    e.add_argument("--code", required=True)
    au = sub.add_parser("author", help="one scholar across all journals; see fetch_author")
    au.add_argument("author")
    au.add_argument("--first", default="")
    au.add_argument("--code", required=True)
    au.add_argument("--skip-sources", default="")
    au.add_argument("--dry-run", action="store_true")
    r = sub.add_parser("run-queue")
    r.add_argument("--max-per-day", type=int, default=150)
    a = ap.parse_args()
    {"open": cmd_open, "status": cmd_status, "fetch": cmd_fetch, "extract": cmd_extract, "run-queue": cmd_run_queue,
     "author": cmd_author}[a.cmd](a)
