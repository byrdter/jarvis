#!/usr/bin/env python3
"""Turn a research harvest (papers.jsonl) into a reading list and a coverage map.

    python3 research-report.py ONTOLOGY.yaml DIR

Reads DIR/papers.jsonl (from research-harvest.py), writes DIR/READING-LIST.md and DIR/COVERAGE.md.
Both are regenerated in full on every run.
"""
import json, sys
from collections import Counter
from pathlib import Path

import yaml


def cite(p):
    who = p["authors"][0].split()[-1] if p["authors"] else "Anon"
    etal = " et al." if len(p["authors"]) > 1 else ""
    link = p["doi"] or f"https://openalex.org/{p['id']}"
    return f"{who}{etal} ({p['year']}), *{p['title']}*, {p['journal']}. [{p['cited_by']} cites]({link})"


def main():
    onto, d = Path(sys.argv[1]), Path(sys.argv[2])
    o = yaml.safe_load(onto.read_text())
    nodes = [(fk, f["label"], n) for fk, f in o["facets"].items() for n in f["nodes"]]
    ps = [json.loads(l) for l in (d / "papers.jsonl").open()]
    ai = [p for p in ps if p["ai"]]
    years = sorted({p["year"] for p in ps})

    # ---- coverage map
    rows = []
    for fk, flabel, n in nodes:
        hits = [p for p in ai if n["id"] in p["nodes"]]
        early = sum(1 for p in hits if p["year"] <= 2021)
        late = sum(1 for p in hits if p["year"] >= 2023)
        rows.append((n["id"], n["label"], n.get("corpus_docs", 0), len(hits), early, late))
    cov = [f"# Coverage map: Terry's legacy corpus vs. AI research since {years[0]}\n",
           f"{len(ps)} papers harvested ({len(ai)} about AI) from {len({p['journal'] for p in ps})} journals, "
           f"{years[0]}–{years[-1]}. *Legacy* = documents in Terry's own folders hitting the node (title/abstract). "
           "*AI papers* = harvested AI papers tagged to the node. *Growth* = 2023+ count ÷ ≤2021 count.\n",
           "| Node | Concept | Legacy | AI papers | ≤2021 | 2023+ | Growth |", "|---|---|---|---|---|---|---|"]
    for nid, lab, leg, n, e, l in rows:
        g = f"{l / e:.1f}×" if e else ("new" if l else "–")
        cov.append(f"| {nid} | {lab} | {leg} | {n} | {e} | {l} | {g} |")
    jc = Counter(p["journal"] for p in ai)
    cov += ["\n## AI papers by journal\n", " · ".join(f"{j} {c}" for j, c in jc.most_common()),
            "\n## AI papers by year\n", " · ".join(f"{y}: {c}" for y, c in sorted(Counter(p['year'] for p in ai).items()))]
    (d / "COVERAGE.md").write_text("\n".join(cov) + "\n")

    # ---- reading list
    rl = [f"# Reading list by ontology node\n",
          f"For each node: the five most-cited AI papers since {years[0]}, then the five newest (2025+). "
          "Generated from `papers.jsonl`; citation counts are OpenAlex's on the harvest date. "
          "Core IS/management journals first; sector journals (JAMIA, GIQ, PAR, Health Affairs) fill in.\n"]
    last = None
    for fk, flabel, n in nodes:
        if fk.startswith("H"):
            continue
        if fk != last:
            rl.append(f"\n## {flabel}\n"); last = fk
        hits = [p for p in ai if n["id"] in p["nodes"]]
        rl.append(f"\n### {n['id']} · {n['label']} ({len(hits)} AI papers)\n")
        top = sorted(hits, key=lambda p: -p["cited_by"])[:5]
        new = [p for p in sorted(hits, key=lambda p: (-p["year"], -p["cited_by"])) if p["year"] >= 2025 and p not in top][:5]
        rl += ["**Most cited**"] + [f"- {cite(p)}" for p in top]
        if new:
            rl += ["", "**Newest**"] + [f"- {cite(p)}" for p in new]
    (d / "READING-LIST.md").write_text("\n".join(rl) + "\n")
    print(f"wrote COVERAGE.md and READING-LIST.md for {len(ai)} AI papers")


if __name__ == "__main__":
    main()
