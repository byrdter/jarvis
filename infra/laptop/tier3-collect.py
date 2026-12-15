#!/usr/bin/env python3
"""Tier 3 evidence: evaluations of digital and AI programs in developing countries, from openly licensed sources.

Journal texts from the library are internal-only. This collector finds evaluation evidence whose license
allows commercial use (CC BY, CC BY-SA, CC0, public domain), so cards made from it can go into paid
proposal work with attribution.

Sources (checked 2026-12-15):
  World Bank   the Documents & Reports API (search.worldbank.org/api/v3/wds, official, no key): Policy
               Research Working Papers and impact evaluations. Text from the Bank's own .txt rendering.
  OpenAlex     CC BY / CC0 evaluations from any publisher, found by topic searches.
  License      always read from OpenAlex's location records (e.g. the World Bank's Open Knowledge
               Repository lists PRWPs as cc-by), never assumed. No commercial license found = not collected.
  Not used     3ie's portal (its terms bar commercial use of 3ie material; API undocumented), J-PAL (no
               license stated), IEG's site (Cloudflare challenge). Studies they index are found through
               OpenAlex instead, where the publisher's license applies.

Screening, cheapest first: keyword rules (an evaluation method, a digital/AI intervention, a developing
country), then a short Claude screen of each abstract, then full text for the survivors only.

    tier3-collect.py discover            candidates -> tier3/candidates.jsonl
    tier3-collect.py screen              Claude scores abstracts (relevance, rigor) -> same file
    tier3-collect.py fetch [--top 40]    full text for the best-scored -> tier3/fulltext, papers.jsonl
    tier3-collect.py status
Then make cards with evidence-cards.py (it reads tier3/papers.jsonl too).
"""
import argparse, html, json, os, re, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path

BASE = Path.home() / "code/jarvis-brain/raw/research/tier3"
CAND, PAPERS, TEXT = BASE / "candidates.jsonl", BASE / "papers.jsonl", BASE / "fulltext"
API_UA = "jarvis-research-harvest/1.0"
WEB_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
COMMERCIAL = {"cc-by": "cc_by", "cc-by-sa": "cc_by_sa", "cc0": "cc0", "public-domain": "public_domain"}

# What a development funder asks about: digital and AI interventions, and the public systems behind them.
TOPICS = [
    "digital government services", "e-government", "digital identification", "mobile money",
    "digital financial services", "computer-assisted learning", "education technology", "SMS reminders",
    "mobile health", "telemedicine", "digital agricultural extension", "artificial intelligence",
    "machine learning targeting", "chatbot", "internet access", "broadband", "digital skills training",
    "e-procurement", "digital tax administration", "information and communication technology higher education",
    "digital public infrastructure", "mobile phones",
]
METHOD = re.compile(r"randomi[sz]ed|\brct\b|field experiment|impact evaluation|quasi-experiment|"
                    r"difference-in-difference|regression discontinuity|instrumental variable|"
                    r"propensity score|natural experiment|event study|synthetic control|systematic review|meta-analys", re.I)
TECH = re.compile(r"digital|mobile|\bsms\b|text message|internet|broadband|\bict\b|online|computer|software|"
                  r"artificial intelligence|machine learning|\bai\b|algorithm|chatbot|e-government|biometric|"
                  r"telemedicine|tablet|smartphone|platform|electronic", re.I)
LMIC = re.compile(r"africa|developing countr|low-income countr|middle-income countr|\blmics?\b|global south|"
                  r"kenya|nigeria|ghana|uganda|tanzania|rwanda|ethiopia|cameroon|senegal|malawi|zambia|zimbabwe|"
                  r"mozambique|niger\b|mali\b|burkina|sierra leone|liberia|côte d|cote d|benin|togo|madagascar|"
                  r"south africa|egypt|morocco|tunisia|india|bangladesh|pakistan|nepal|sri lanka|indonesia|"
                  r"philippines|vietnam|cambodia|myanmar|afghanistan|haiti|guatemala|honduras|nicaragua|peru|"
                  r"colombia|bolivia|ecuador|paraguay|brazil|mexico|latin america|el salvador|dominican", re.I)


def get(url, ua=API_UA, accept="application/json", tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": accept})
            with urllib.request.urlopen(req, timeout=90) as f:
                return f.read(40_000_000)
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                time.sleep(15 * (i + 1)); continue
            raise
        except Exception:
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"gave up: {url[:120]}")


def abstract(inv):
    if not inv:
        return ""
    pos = sorted((p, w) for w, ps in inv.items() for p in ps)
    return " ".join(w for _, w in pos)


def load(path):
    return {r["id"]: r for r in map(json.loads, open(path))} if path.exists() else {}


def save(path, rows):
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    tmp.replace(path)


# ───────────────────────────── discover ─────────────────────────────
OA_SELECT = "id,doi,title,publication_year,type,cited_by_count,authorships,primary_location,locations,abstract_inverted_index"


def oa_record(w, origin, extra=None):
    """A candidate row from an OpenAlex work, or None if no location carries a commercial-use license."""
    lic_loc = next((l for l in w.get("locations") or [] if l.get("license") in COMMERCIAL), None)
    if not lic_loc:
        return None
    src = (w.get("primary_location") or {}).get("source") or {}
    r = {"id": w["id"].rsplit("/", 1)[-1], "doi": w.get("doi"), "title": w.get("title") or "",
         "year": w.get("publication_year"), "journal": src.get("display_name") or "",
         "authors": [a["author"]["display_name"] for a in (w.get("authorships") or [])][:12],
         "cited_by": w.get("cited_by_count"), "type": w.get("type"),
         "abstract": abstract(w.get("abstract_inverted_index")),
         "license": COMMERCIAL[lic_loc["license"]],
         "license_source": ((lic_loc.get("source") or {}).get("display_name") or lic_loc.get("landing_page_url")),
         "pdf_url": lic_loc.get("pdf_url"), "origin": origin}
    r.update(extra or {})
    return r


def passes_rules(r):
    t = f"{r['title']} {r['abstract']}"
    return bool(METHOD.search(t) and TECH.search(t) and LMIC.search(t))


def discover_worldbank(seen, out):
    n = 0
    for topic in TOPICS:
        q = urllib.parse.urlencode({"format": "json", "qterm": topic, "rows": 100, "strdate": "2012-01-01",
                                    "enddate": "2030-12-31", "docty_exact": "Policy Research Working Paper"})
        d = json.loads(get(f"https://search.worldbank.org/api/v3/wds?{q}"))
        for k, v in d.get("documents", {}).items():
            if k == "facets":
                continue
            # many records omit the DOI; PRWP DOIs follow the report number (WPS10967 -> 10.1596/1813-9450-10967)
            wps = re.match(r"WPS\s*(\d+)", v.get("repnb") or "")
            doi = (v.get("dois") or "").split(";")[0].strip() or (f"10.1596/1813-9450-{wps.group(1)}" if wps else "")
            if not doi:
                continue
            ab = html.unescape((v.get("abstracts") or {}).get("cdata!", ""))
            if not passes_rules({"title": v.get("display_title", ""), "abstract": ab + " " + v.get("count", "")}):
                continue
            try:
                w = json.loads(get(f"https://api.openalex.org/works/doi:{doi}?select={OA_SELECT}"))
            except Exception:
                continue
            time.sleep(0.5)
            r = oa_record(w, "worldbank", {"txt_url": v.get("txturl"), "wb_series": v.get("colti"),
                                           "country": v.get("count")})
            if r and r["id"] not in seen:
                r["abstract"] = r["abstract"] or ab
                seen.add(r["id"]); out.append(r); n += 1
        time.sleep(2)
    print(f"World Bank: {n} new candidates with a commercial license")


def discover_openalex(seen, out):
    n = 0
    lic = "|".join(COMMERCIAL)
    for topic in TOPICS:
        for method in ["randomized", "impact evaluation"]:
            q = urllib.parse.urlencode({"search": f"{topic} {method} developing countries", "per_page": 50,
                                        "filter": f"publication_year:>2011,locations.license:{lic},"
                                                  f"type:article|preprint|report",
                                        "select": OA_SELECT})
            d = json.loads(get(f"https://api.openalex.org/works?{q}"))
            for w in d["results"]:
                r = oa_record(w, "openalex")
                if r and r["id"] not in seen and passes_rules(r):
                    seen.add(r["id"]); out.append(r); n += 1
            time.sleep(2)
    print(f"OpenAlex: {n} new candidates with a commercial license")


def discover(_):
    BASE.mkdir(parents=True, exist_ok=True)
    old = load(CAND)
    seen, new = set(old), []
    discover_worldbank(seen, new)
    discover_openalex(seen, new)
    save(CAND, list(old.values()) + new)
    print(f"{len(old) + len(new)} candidates in {CAND}")


# ───────────────────────────── screen ─────────────────────────────
SCREEN_SCHEMA = {"type": "object", "properties": {"items": {"type": "array", "items": {"type": "object", "properties": {
    "id": {"type": "string"}, "relevance": {"type": "integer", "minimum": 0, "maximum": 3},
    "rigor": {"type": "integer", "minimum": 0, "maximum": 3}, "venue_ok": {"type": "boolean"},
    "why": {"type": "string"}}, "required": ["id", "relevance", "rigor", "venue_ok", "why"]}}}, "required": ["items"]}
SCREEN_PROMPT = """You screen studies for a grant writer who builds evidence-backed proposals for digital and AI
programs in developing countries (e-government, digital ID, digital finance, edtech, digital health, digital
agriculture, AI in public services, ICT in universities). Score each study from its title and abstract.

relevance 0-3: 3 = an evaluation of a digital/AI intervention or system in a low- or middle-income country whose
result a proposal could cite; 2 = useful but indirect (a related setting, a mechanism, a review); 1 = marginal;
0 = off topic (clinical device studies, pure engineering, high-income only).
rigor 0-3: 3 = randomized trial, strong quasi-experiment or a systematic review/meta-analysis; 2 = credible
observational design with a comparison group; 1 = descriptive survey or case; 0 = opinion or unclear.
venue_ok: false if the outlet looks predatory or unrefereed-low-quality (World Bank and NBER working papers are fine).
why: at most 15 words. American English. Return JSON only.

STUDIES:
"""


def screen(a):
    rows = load(CAND)
    todo = [r for r in rows.values() if "screen" not in r][: a.limit]
    env = dict(os.environ, CLAUDE_INVOKED_BY="tier3-collect")
    for i in range(0, len(todo), 25):
        batch = todo[i:i + 25]
        text = "\n\n".join(f"[{r['id']}] {r['title']} ({r['journal']}, {r['year']})\n{r['abstract'][:1800]}" for r in batch)
        p = subprocess.run(["claude", "-p", "--model", a.model, "--tools", "", "--strict-mcp-config",
                            "--no-session-persistence", "--json-schema", json.dumps(SCREEN_SCHEMA),
                            "--output-format", "json"], input=SCREEN_PROMPT + text, capture_output=True,
                           text=True, env=env, timeout=600, cwd=str(BASE))
        try:
            items = json.loads(p.stdout)["structured_output"]["items"]
        except Exception:
            print(f"batch {i // 25}: screen failed: {(p.stdout or p.stderr)[-300:]}"); continue
        for it in items:
            if it["id"] in rows:
                rows[it["id"]]["screen"] = {k: it[k] for k in ("relevance", "rigor", "venue_ok", "why")}
        save(CAND, list(rows.values()))
        print(f"screened {min(i + 25, len(todo))}/{len(todo)}")


# ───────────────────────────── fetch ─────────────────────────────
def score(r):
    s = r.get("screen") or {}
    return (s.get("relevance", 0) * 2 + s.get("rigor", 0), r.get("cited_by") or 0)


def text_of(r):
    """Full text from the World Bank's text rendering, or the licensed location's PDF."""
    if r.get("txt_url"):
        t = get(r["txt_url"].replace("http://", "https://"), WEB_UA, "text/plain,*/*").decode("utf-8", "replace")
        if len(t) > 15000 and "<html" not in t[:500].lower():
            return t, "World Bank text"
    if r.get("pdf_url"):
        data = get(r["pdf_url"], WEB_UA, "application/pdf,*/*")
        if data[:5] != b"%PDF-":
            return None, "not a PDF (login or challenge page?)"
        import fitz  # PyMuPDF
        doc = fitz.open(stream=data, filetype="pdf")
        if doc.page_count > 150:
            return None, "over 150 pages"
        return "\n".join(pg.get_text() for pg in doc), "open-access PDF"
    return None, "no text link"


def fetch(a):
    TEXT.mkdir(parents=True, exist_ok=True)
    rows, papers = load(CAND), load(PAPERS)
    best = sorted((r for r in rows.values() if (r.get("screen") or {}).get("relevance", 0) >= 2
                   and (r.get("screen") or {}).get("venue_ok")), key=score, reverse=True)
    got = 0
    for r in best:
        if got >= a.top:
            break
        if r["id"] in papers or r.get("fetch_failed"):
            continue
        try:
            t, how = text_of(r)
        except Exception as e:
            t, how = None, f"error {type(e).__name__}"
        if not t or len(t) < 15000:   # shorter is a checklist, abstract or cover page, not the paper
            r["fetch_failed"] = how; print(f"{r['id']}: skipped ({how})"); continue
        t = re.sub(r"[ \t]+", " ", t).strip()
        head = (f"# {r['title']}\n\n{', '.join(r['authors'])} ({r['year']}), {r['journal']}. {r['doi']}\n"
                f"OpenAlex {r['id']}; license {r['license']} (per {r['license_source']}); text via {how}\n\n---\n\n")
        (TEXT / f"{r['id']}.md").write_text(head + t)
        papers[r["id"]] = {k: r[k] for k in ("id", "doi", "title", "year", "journal", "authors", "cited_by",
                                               "abstract", "license", "license_source", "origin")}
        papers[r["id"]]["screen"] = r["screen"]
        got += 1
        print(f"{r['id']}: {how}, {len(t) // 1000}k chars, {r['license']}: {r['title'][:70]}")
        time.sleep(4)
    save(CAND, list(rows.values())); save(PAPERS, list(papers.values()))
    print(f"{got} new full texts; {len(papers)} papers in {PAPERS}")


def status(_):
    rows, papers = load(CAND), load(PAPERS)
    sc = [r for r in rows.values() if "screen" in r]
    keep = [r for r in sc if r["screen"]["relevance"] >= 2 and r["screen"]["venue_ok"]]
    print(f"candidates {len(rows)} (World Bank {sum(r['origin'] == 'worldbank' for r in rows.values())}), "
          f"screened {len(sc)}, worth fetching {len(keep)}, full texts {len(papers)}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("discover")
    s = sub.add_parser("screen"); s.add_argument("--model", default="sonnet"); s.add_argument("--limit", type=int, default=2000)
    f = sub.add_parser("fetch"); f.add_argument("--top", type=int, default=40)
    sub.add_parser("status")
    a = ap.parse_args()
    {"discover": discover, "screen": screen, "fetch": fetch, "status": status}[a.cmd](a)


if __name__ == "__main__":
    main()
