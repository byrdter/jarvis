#!/usr/bin/env python3
"""Harvest top-journal papers from OpenAlex and tag them against a research ontology.

Built for the AI absorption research program (2026-12-13). The ontology and the output live in the
private brain repo; this script holds no research content, only the plumbing.

    python3 research-harvest.py ONTOLOGY.yaml OUTDIR [--from 2018] [--to 2026] [--dry-run]

Writes OUTDIR/papers.jsonl (one tagged paper per line) and OUTDIR/harvest-log.md (what was
fetched, counts, cost). Re-running replaces papers.jsonl, so it is safe to schedule.

Journal tiers:
  full    every article in the window is fetched and tagged (core IS and management journals)
  ai      only articles whose title/abstract mention AI (big general journals, practitioner outlets)
  domain  AI articles from sector journals (health, government) that are also about adoption,
          implementation, absorption or organizing, so pure model-building papers are dropped
No API key or email is sent: OpenAlex's shared free budget is used (about $0.001 per page).
"""
import json, re, sys, time, urllib.parse, urllib.request
from datetime import date
from pathlib import Path

import yaml

JOURNALS = [  # (OpenAlex source id, short name, tier)
    ("S57293258", "MISQ", "full"), ("S202812398", "ISR", "full"), ("S9954729", "JMIS", "full"),
    ("S30879505", "JAIS", "full"), ("S116712389", "EJIS", "full"), ("S6144335", "JSIS", "full"),
    ("S48312676", "MISQE", "full"),
    ("S117778295", "AMJ", "full"), ("S46763546", "AMR", "full"), ("S143668711", "ASQ", "full"),
    ("S206124708", "OS", "full"), ("S102949365", "SMJ", "full"),
    ("S33323087", "MgmtSci", "ai"), ("S9731383", "ResPolicy", "ai"),
    ("S41416626", "HBR", "ai"), ("S196034224", "SMR", "ai"),
    ("S4210185023", "HealthAffairs", "domain"), ("S129839026", "JAMIA", "domain"),
    ("S201710173", "GIQ", "domain"), ("S76877748", "PAR", "domain"),
]
AI_SEARCH = ('"artificial intelligence" OR "machine learning" OR "generative AI" OR "large language model" '
             'OR algorithm OR algorithmic OR automation OR robot OR chatbot OR ChatGPT OR "deep learning"')
SKIP_TITLES = re.compile(r"^(editorial|erratum|corrigendum|issue information|front matter|back matter|"
                         r"reviewer|acknowledg|table of contents|call for papers|in this issue|from the editor)", re.I)
API = "https://api.openalex.org/works"
# Organizational nodes a domain-journal paper must hit (lifecycle, managerial capacities, mechanisms, human–AI).
ORG_NODES = {"A1", "A2", "A3", "A4", "A5", "C2", "C5", "C6", "C7", "C8", "D1", "D2", "D3", "D4", "D5", "F1", "F4"}
SELECT = "id,doi,title,publication_year,type,cited_by_count,authorships,primary_location,abstract_inverted_index"


def abstract(inv):
    if not inv:
        return ""
    pos = [(i, w) for w, idx in inv.items() for i in idx]
    return " ".join(w for _, w in sorted(pos))


def fetch(source, tier, y0, y1, log):
    flt = f"primary_location.source.id:{source},publication_year:{y0}-{y1},type:article|review"
    # Page numbers, not cursor: OpenAlex requires a key for cursor paging (2026-12), page= works to 10k rows.
    params = {"filter": flt, "select": SELECT, "per_page": "200", "page": 1}
    if tier in ("ai", "domain"):
        params["search"] = AI_SEARCH
    out, cost = [], 0.0
    while True:
        url = API + "?" + urllib.parse.urlencode(params, safe=":|*,-")
        for attempt in range(4):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "jarvis-research-harvest/1.0"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    d = json.load(r)
                break
            except Exception as e:  # rate limit or network blip
                if attempt == 3:
                    raise
                time.sleep(5 * (attempt + 1))
        cost += float(d["meta"].get("cost_usd") or 0)
        out += d["results"]
        if len(d["results"]) < 200 or len(out) >= d["meta"].get("count", 0):
            break
        params["page"] += 1
        time.sleep(0.3)
    return out, cost


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = sys.argv[1:]
    y0 = int(opts[opts.index("--from") + 1]) if "--from" in opts else 2018
    y1 = int(opts[opts.index("--to") + 1]) if "--to" in opts else date.today().year
    onto, outdir = Path(args[0]), Path(args[1])
    o = yaml.safe_load(onto.read_text())
    nodes = [(n["id"], n["label"], re.compile("|".join(n["keywords"]))) for f in o["facets"].values() for n in f["nodes"]]
    ai_rx = re.compile(o["ai_filter"])
    journals = JOURNALS[:2] if "--dry-run" in opts else JOURNALS

    papers, log, total_cost = [], [], 0.0
    for sid, name, tier in journals:
        works, cost = fetch(sid, tier, y0, y1, log)
        total_cost += cost
        kept = 0
        for w in works:
            title = (w.get("title") or "").strip()
            if not title or SKIP_TITLES.search(title):
                continue
            abs_ = abstract(w.get("abstract_inverted_index"))
            text = (title + " " + abs_).lower()
            tags = [nid for nid, _, rx in nodes if rx.search(text)]
            is_ai = bool(ai_rx.search(text))
            # keep: anything AI-related, or a non-AI paper that hits a lifecycle/capacity/mechanism node
            core = [t for t in tags if t[0] in "ACDF"]
            if not (is_ai or core):
                continue
            if tier == "domain" and not (is_ai and set(tags) & ORG_NODES):
                continue
            kept += 1
            papers.append({
                "id": w["id"].rsplit("/", 1)[-1], "doi": w.get("doi"), "journal": name, "year": w.get("publication_year"),
                "title": title, "authors": [a["author"]["display_name"] for a in (w.get("authorships") or [])][:8],
                "cited_by": w.get("cited_by_count", 0), "ai": is_ai, "nodes": tags, "abstract": abs_,
            })
        log.append(f"| {name} | {tier} | {len(works)} | {kept} | ${cost:.4f} |")
        print(f"{name:14} {tier:4} fetched {len(works):5}  kept {kept:5}", flush=True)

    outdir.mkdir(parents=True, exist_ok=True)
    with (outdir / "papers.jsonl").open("w") as f:
        for p in sorted(papers, key=lambda p: (-p["year"], -p["cited_by"])):
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    (outdir / "harvest-log.md").write_text(
        f"# Harvest log\n\nRun {date.today()} · window {y0}–{y1} · ontology `{onto.name}` · "
        f"{len(papers)} papers kept · OpenAlex cost ${total_cost:.4f}\n\n"
        "| Journal | Tier | Fetched | Kept | Cost |\n|---|---|---|---|---|\n" + "\n".join(log) + "\n")
    print(f"kept {len(papers)} papers, cost ${total_cost:.4f}")


if __name__ == "__main__":
    main()
