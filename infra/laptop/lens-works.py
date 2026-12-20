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
Nothing is downloaded here.

Usage: lens-works.py <slug> | all"""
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
SELECT = ("id,doi,title,publication_year,type,cited_by_count,authorships,primary_location,"
          "best_oa_location,open_access,abstract_inverted_index")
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
            d = norm_doi(json.loads(line).get("doi"))
            if d:
                pdf.add(d)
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
            "oa_url": oa.get("pdf_url") or oa.get("landing_page_url") or "",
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
        if not best["abstract"]:
            best["abstract"] = next((r["abstract"] for r in g if r["abstract"]), "")
        out.append(best)
    return sorted(out, key=lambda r: -r["cited_by"])


def mark(rows, pdf, meta, text, pubs):
    for r in rows:
        ids = [r["id"]] + [v["id"] for v in r["versions"]]
        dois = [d for d in [r["doi"]] + [v["doi"] for v in r["versions"]] if d]
        kb = next((meta[k] for k in dois + ids if k in meta), None)
        r["have"] = ("pdf" if any(d in pdf for d in dois) else
                     "text" if kb in text or any(i in text for i in ids) else
                     "meta" if kb else "")
        if r["have"] in ("pdf", "text"):
            r["route"] = ""
        elif r["oa_url"]:
            r["route"] = "open"
        elif any(i in EBSCO for i in r["issns"]):
            code = next(EBSCO[i] for i in r["issns"] if i in EBSCO)
            r["route"] = "jstor" if code == "MISQ" and (r["year"] or 0) < 2010 else "ebsco"
        elif any(i in pubs for i in r["issns"]):
            r["route"] = next(pubs[i] for i in r["issns"] if i in pubs)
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


def run(slug):
    conf = tomllib.loads((WS / slug / "lens.toml").read_text())
    rows = mark(fold(pull(conf["openalex_authors"])), *holdings(), publisher_issns())
    out = RAW / slug
    out.mkdir(parents=True, exist_ok=True)
    (out / "works.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    report(slug, conf["name"], rows)
    have, route = Counter(r["have"] or "none" for r in rows), Counter(r["route"] or "have" for r in rows)
    print(f"{slug}: {len(rows)} works | here: {dict(have)} | fetch: {dict(route)}")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    slugs = sorted(p.parent.name for p in WS.glob("*/lens.toml")) if sys.argv[1] == "all" else [sys.argv[1]]
    for s in slugs:
        run(s)


if __name__ == "__main__":
    main()
