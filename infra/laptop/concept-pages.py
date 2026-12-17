#!/usr/bin/env python3
"""Concept pages: one page per ontology construct, written for a human learner from the evidence cards.

The learning layer of the research workspace (jarvis-brain/workspaces/ai-absorption/pipelines/05-concepts).
A model writes each page from the construct's ontology entry and its cards only; this script never trusts
that output:
  - every card ID the page cites must be one of the cards it was given
  - every paragraph or bullet in the evidence sections must cite at least one card
  - the Sources table, header facts and license note are written by the script, not the model
Then a second model family (Codex) reads the page against the same material and flags sentences that say
more than their cards (`check`). Its verdicts are never applied automatically.

Usage:
  concept-pages.py build <ID>... | --all [--model opus] [--jobs 3]   write library/concepts/<ID>-<slug>.md
  concept-pages.py check <ID>... | --all [--model gpt-5.6-terra]     Codex audit -> concepts/.checks/, CHECKS.md
  concept-pages.py revise <ID>... | --all [--model opus]           Claude fixes or answers each Codex flag
  concept-pages.py index                                             rebuild library/concepts/README.md

Prompts and the page format live in the workspace (05-concepts/prompt.md, check-prompt.md, version.yaml).
Pages are internal: cards made from library journal texts are paraphrased, never quoted.
"""
import argparse, concurrent.futures, datetime, glob, importlib.util, json, os, re, subprocess, sys, tempfile

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("evidence_cards", f"{HERE}/evidence-cards.py")
ec = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ec)   # shared: ontology, paper index, card folder, workspace reader

STAGE = "pipelines/05-concepts"
OUT = f"{ec.WS}/library/concepts"
BUNDLES, CHECKS = f"{OUT}/.bundles", f"{OUT}/.checks"
PROMPT = ec.ws_text(f"{STAGE}/prompt.md")
CHECK_PROMPT = ec.ws_text(f"{STAGE}/check-prompt.md")
REVISE_PROMPT = ec.ws_text(f"{STAGE}/revise-prompt.md")
PROMPT_VERSION = yaml.safe_load(ec.ws_text(f"{STAGE}/version.yaml"))["version"]
COVERAGE = f"{ec.RES}/ai-absorption/COVERAGE.md"
MAX_CARDS = 60          # all primary cards, then the strongest secondary cards up to this many
RANK = {"high": 0, "medium": 1, "exploratory": 2, "unverified": 3}
CITE = re.compile(r"\[((?:W\d+-F\d+)(?:\s*[,;]\s*W\d+-F\d+)*)\]")
CARD_ID = re.compile(r"W\d+-F\d+")
REL_CARDS = "../../../../raw/research/evidence-cards"   # from workspaces/ai-absorption/library/concepts


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:50]


def facets():
    o = yaml.safe_load(open(ec.ONTO))
    out = {}
    for f in o["facets"].values():
        for n in f["nodes"]:
            out[n["id"]] = (n, f["label"])
    return out


def coverage():
    rows = {}
    if os.path.exists(COVERAGE):
        for line in open(COVERAGE):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) == 7 and re.fullmatch(r"[A-H]\d", c[0]):
                rows[c[0]] = dict(zip(["node", "label", "legacy", "ai", "early", "recent", "growth"], c))
    return rows


def load_cards():
    cards = {}
    for f in sorted(glob.glob(f"{ec.CARDS}/*-F*.md")):
        txt = open(f).read()
        parts = txt.split("---\n", 2)
        meta = yaml.safe_load(parts[1])
        body = parts[2].split("## Source passage")[0]   # the verbatim quote never leaves the card
        secs = dict(re.findall(r"## ([^\n]+)\n(.*?)(?=\n## |\Z)", body, re.S))
        cards[meta["card_id"]] = (meta, {k: v.strip() for k, v in secs.items()})
    return cards


def node_cards(nid, cards):
    prim = [c for c, (m, _) in cards.items() if m.get("primary_node") == nid]
    sec = [c for c, (m, _) in cards.items() if nid in (m.get("ontology_nodes") or []) and c not in prim]
    sec.sort(key=lambda c: (RANK.get(cards[c][0].get("confidence"), 9), c))
    return prim, sec[:max(0, MAX_CARDS - len(prim))], len(sec)


def bundle(nid, nodes, cards, cov):
    n, facet = nodes[nid]
    prim, sec, nsec = node_cards(nid, cards)
    q = "\n".join(f"  - {x}" for x in n.get("questions", []))
    c = cov.get(nid)
    lines = [f"CONSTRUCT {nid}: {n['label']}", f"Facet: {facet}", f"Definition: {n.get('definition', '')}",
             f"Legacy works: {'; '.join(n.get('legacy', []))}", f"AI translation: {n.get('ai_translation', '')}",
             f"Research questions:\n{q}"]
    if c:
        lines.append(f"Research volume: {c['legacy']} documents in Terry's legacy corpus; {c['ai']} AI papers "
                     f"2018-2026 in the 20 core journals ({c['early']} up to 2021, {c['recent']} since 2023).")
    lines.append(f"\nEVIDENCE CARDS: {len(prim)} PRIMARY, {len(sec)} SECONDARY"
                 + (f" (the strongest {len(sec)} of {nsec})" if nsec > len(sec) else ""))
    for tag, ids in (("PRIMARY", prim), ("SECONDARY", sec)):
        for cid in ids:
            m, s = cards[cid]
            p = m.get("paper", {})
            lines += ["", f"### [{cid}] {tag}",
                      f"confidence: {m.get('confidence')}; design: {m.get('design')}; claim type: {m.get('claim_type')}; "
                      f"direction: {m.get('effect_direction')}",
                      f"Paper: {p.get('title')} ({p.get('year')}, {p.get('outlet')})",
                      f"Sample: {m.get('sample') or 'none'}. Setting: {m.get('setting') or 'not stated'}. "
                      f"Geographies: {', '.join(m.get('geographies') or []) or 'not reported'}"]
            if m.get("effect_size"):
                lines.append(f"Effect size: {m['effect_size']}")
            for k in ("Claim", "Mechanism", "Boundary conditions", "Failure modes"):
                if s.get(k):
                    lines.append(f"{k}: {s[k]}")
    return "\n".join(lines) + "\n", prim, sec


def verify(body, given):
    cited = set()
    for grp in CITE.findall(body):
        cited |= set(CARD_ID.findall(grp))
    unknown = sorted(cited - set(given))
    uncited = []
    for sec in ("What the evidence says", "Where it stops"):
        m = re.search(rf"## {sec}\n(.*?)(?=\n## |\Z)", body, re.S)
        if not m:
            uncited.append(f"(section missing: {sec})"); continue
        blocks = [b.strip() for b in re.split(r"\n\s*\n|\n(?=- )", m.group(1)) if b.strip()]
        for i, b in enumerate(blocks):
            if b.startswith("#") or (sec == "What the evidence says" and i == 0):
                continue   # subheadings, and the opening sentence on how much evidence there is
            if re.search(r"among the cards given|\bno card\b|none of the cards|the cards? (given )?(reports?|offers?|says?) no", b, re.I):
                continue   # a statement about the evidence set itself (the prompt allows these uncited)
            if not CITE.search(b):
                uncited.append(b[:90])
    missing = [h for h in ("In plain words", "Where it came from", "What the evidence says", "Where it stops",
                           "What's still open", "Test yourself") if f"## {h}" not in body]
    return sorted(cited), unknown, uncited, missing


def page_path(nid, nodes):
    return f"{OUT}/{nid}-{slugify(nodes[nid][0]['label'])}.md"


def build_one(nid, nodes, cards, cov, model):
    text, prim, sec = bundle(nid, nodes, cards, cov)
    os.makedirs(BUNDLES, exist_ok=True)
    open(f"{BUNDLES}/{nid}.md", "w").write(text)
    if not prim and not sec:
        body = ("## In plain words\n" + nodes[nid][0].get("definition", "") +
                "\n\n## What the evidence says\nNo evidence cards are tagged to this construct yet. That is itself "
                "a finding: it marks a gap in what we have read, and possibly in the research.\n")
        cited, unknown, uncited, missing = [], [], [], []
    else:
        env = dict(os.environ, CLAUDE_INVOKED_BY="concept-pages")
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run(["claude", "-p", "--model", model, "--tools", "", "--strict-mcp-config",
                                "--no-session-persistence", "--output-format", "json"],
                               input=PROMPT + text, capture_output=True, text=True, cwd=tmp, env=env, timeout=1200)
        try:
            body = json.loads(r.stdout)["result"].strip()
        except Exception:
            return f"{nid}: model failed: {(r.stdout or r.stderr)[-300:]}"
        body = body[body.find("## In plain words"):] if "## In plain words" in body else body
        cited, unknown, uncited, missing = verify(body, prim + sec)
    n, facet = nodes[nid]
    c = cov.get(nid, {})
    internal = any(not cards[x][0].get("commercial_eligible") for x in cited)
    meta = {"construct": nid, "label": n["label"], "facet": facet,
            "built": datetime.date.today().isoformat(), "by": f"claude-{model}", "prompt_version": PROMPT_VERSION,
            "cards_given": {"primary": len(prim), "secondary": len(sec)}, "cards_cited": len(cited),
            "use": "internal_only" if internal else "commercial_ok_with_attribution",
            "checks": {"unknown_card_ids": unknown, "uncited_passages": uncited, "missing_sections": missing},
            "human_checked": False}
    head = (f"---\n{yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, width=110)}---\n\n"
            f"# {nid} · {n['label']}\n\n"
            f"*{facet}. Cites {len(cited)} of the {len(prim) + len(sec)} evidence cards it was given" +
            (f"; {c.get('ai', '?')} AI papers on this construct in the core journals since 2018, "
             f"{c.get('legacy', '?')} documents in Terry's own corpus" if c else "") + ".*\n\n")
    if internal:
        head += ("> Internal: some of the evidence comes from library-licensed papers. Paraphrase only; "
                 "don't quote this page in paid work without checking each card's license.\n\n")
    if unknown or uncited or missing:
        head += ("> **Script check found problems** (see `checks` above). Read with care until they're fixed.\n\n")
    src = ["", "## Sources", "", "| Card | Paper | Design | Confidence | Paid use |", "|---|---|---|---|---|"]
    for x in cited:
        m = cards[x][0]; p = m.get("paper", {})
        src.append(f"| [{x}]({REL_CARDS}/{x}.md) | {p.get('title', '')} ({p.get('year')}) | "
                   f"{m.get('design')} | {m.get('confidence')} | {'yes' if m.get('commercial_eligible') else 'no'} |")
    open(page_path(nid, nodes), "w").write(head + body + "\n" + "\n".join(src) + "\n")
    flag = "" if not (unknown or uncited or missing) else f"  PROBLEMS: unknown {unknown}, uncited {len(uncited)}, missing {missing}"
    return f"{nid}: {len(cited)} cards cited of {len(prim) + len(sec)}{flag}"


XSCHEMA = {"type": "object", "additionalProperties": False, "properties": {
    "problems": {"type": "array", "items": {"type": "object", "additionalProperties": False, "properties": {
        "sentence_start": {"type": "string"},
        "verdict": {"type": "string", "enum": ["overstated", "not_supported", "uncited", "outside_material"]},
        "note": {"type": "string"}}, "required": ["sentence_start", "verdict", "note"]}},
    "overall": {"type": "string", "enum": ["agree", "minor_issues", "disagree"]}},
    "required": ["problems", "overall"]}


def check_one(nid, nodes, model):
    page, bnd = page_path(nid, nodes), f"{BUNDLES}/{nid}.md"
    if not (os.path.exists(page) and os.path.exists(bnd)):
        return f"{nid}: no page yet (build it first)"
    os.makedirs(CHECKS, exist_ok=True)
    schema, out = f"{CHECKS}/.schema.json", f"{CHECKS}/.last-{nid}.json"
    json.dump(XSCHEMA, open(schema, "w"))
    r = subprocess.run(["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--ephemeral",
                        "-m", model, "--output-schema", schema, "-o", out, "-"],
                       input=CHECK_PROMPT.format(page=page, bundle=bnd), capture_output=True, text=True,
                       timeout=1500, cwd=OUT)
    try:
        v = json.load(open(out)); os.remove(out)
    except Exception:
        return f"{nid}: codex failed: {(r.stderr or r.stdout)[-300:]}"
    v.update(construct=nid, by=f"codex-{model}", date=datetime.date.today().isoformat())
    json.dump(v, open(f"{CHECKS}/{nid}.json", "w"), indent=1)
    return f"{nid}: {v['overall']}, {len(v['problems'])} problems"

RSCHEMA = {"type": "object", "properties": {
    "body": {"type": "string"},
    "decisions": {"type": "array", "items": {"type": "object", "properties": {
        "sentence_start": {"type": "string"}, "action": {"type": "string", "enum": ["fixed", "kept"]},
        "reason": {"type": "string"}}, "required": ["sentence_start", "action", "reason"]}}},
    "required": ["body", "decisions"]}


def revise_one(nid, nodes, model):
    page, bnd, xf = page_path(nid, nodes), f"{BUNDLES}/{nid}.md", f"{CHECKS}/{nid}.json"
    if not (os.path.exists(page) and os.path.exists(xf)):
        return f"{nid}: needs a page and a Codex check first"
    v = json.load(open(xf))
    if not v["problems"]:
        return f"{nid}: nothing flagged"
    txt = open(page).read()
    head, rest = txt.split("## In plain words", 1)
    body, sources = ("## In plain words" + rest).split("\n## Sources\n", 1)
    flags = "\n".join(f"{i + 1}. [{p['verdict']}] \"{p['sentence_start']}...\" {p['note']}" for i, p in enumerate(v["problems"]))
    prompt = (REVISE_PROMPT.replace("{flags}", flags).replace("{page}", body)
              .replace("{bundle}", open(bnd).read()))
    env = dict(os.environ, CLAUDE_INVOKED_BY="concept-pages")
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(["claude", "-p", "--model", model, "--tools", "", "--strict-mcp-config",
                            "--no-session-persistence", "--json-schema", json.dumps(RSCHEMA), "--output-format", "json"],
                           input=prompt, capture_output=True, text=True, cwd=tmp, env=env, timeout=1200)
    try:
        out = json.loads(r.stdout)["structured_output"]
    except Exception:
        return f"{nid}: model failed: {(r.stdout or r.stderr)[-300:]}"
    new = out["body"].strip()
    new = new[new.find("## In plain words"):] if "## In plain words" in new else new
    given = re.findall(r"^### \[(W\d+-F\d+)\]", open(bnd).read(), re.M)
    cited, unknown, uncited, missing = verify(new, given)
    meta = yaml.safe_load(head.split("---\n")[1])
    meta["checks"] = {"unknown_card_ids": unknown, "uncited_passages": uncited, "missing_sections": missing}
    meta["revised"] = {"date": datetime.date.today().isoformat(), "after": v["by"],
                       "fixed": sum(d["action"] == "fixed" for d in out["decisions"]),
                       "kept": sum(d["action"] == "kept" for d in out["decisions"])}
    head = (f"---\n{yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, width=110)}---\n\n"
            + head.split("---\n", 2)[2].lstrip("\n"))
    # the Sources table follows what the revised page cites
    cards = {c: yaml.safe_load(open(f"{ec.CARDS}/{c}.md").read().split("---\n")[1]) for c in cited}
    src = ["", "## Sources", "", "| Card | Paper | Design | Confidence | Paid use |", "|---|---|---|---|---|"]
    for x in cited:
        m = cards[x]; p = m.get("paper", {})
        src.append(f"| [{x}]({REL_CARDS}/{x}.md) | {p.get('title', '')} ({p.get('year')}) | "
                   f"{m.get('design')} | {m.get('confidence')} | {'yes' if m.get('commercial_eligible') else 'no'} |")
    open(page, "w").write(head + new + "\n" + "\n".join(src) + "\n")
    json.dump(dict(out, construct=nid, date=meta["revised"]["date"], flags=v["problems"]),
              open(f"{CHECKS}/{nid}-revise.json", "w"), indent=1)
    os.rename(xf, f"{CHECKS}/{nid}-before-revise.json")   # a fresh Codex check is due
    bad = f"  PROBLEMS: unknown {unknown}, uncited {len(uncited)}, missing {missing}" if (unknown or uncited or missing) else ""
    return f"{nid}: {meta['revised']['fixed']} fixed, {meta['revised']['kept']} kept{bad}"


def index(nodes):
    lines = ["# Concept pages", "",
             "One page per construct in the ontology, written for a learner from the evidence cards. Each page's",
             "evidence sentences cite their cards; a script checks the citations, and Codex reads each page against",
             "its cards (verdicts below, never applied automatically). How they're made: "
             "`../../pipelines/05-concepts/CONTEXT.md`.", "",
             "| Construct | Cards cited | Script check | Codex check | Use |", "|---|---|---|---|---|"]
    rows, probs = 0, []
    for nid in nodes:
        f = page_path(nid, nodes)
        if not os.path.exists(f):
            continue
        rows += 1
        m = yaml.safe_load(open(f).read().split("---\n")[1])
        ck = m["checks"]; ok = not (ck["unknown_card_ids"] or ck["uncited_passages"] or ck["missing_sections"])
        xf = f"{CHECKS}/{nid}.json"
        xv = json.load(open(xf)) if os.path.exists(xf) else None
        xtxt = f"{xv['overall']} ({len(xv['problems'])} flagged)" if xv else "not yet"
        lines.append(f"| [{nid} · {m['label']}]({os.path.basename(f)}) | {m['cards_cited']} | "
                     f"{'ok' if ok else 'problems'} | {xtxt} | "
                     f"{'internal' if m['use'] == 'internal_only' else 'paid ok'} |")
        if xv and xv["problems"]:
            probs.append(f"\n### {nid} · {m['label']} ({xv['overall']}, {xv['date']})\n")
            probs += [f"- *{p['verdict']}*: \"{p['sentence_start']}...\" {p['note']}" for p in xv["problems"]]
    if probs:
        lines += ["", "## What Codex flagged", *probs]
    open(f"{OUT}/README.md", "w").write("\n".join(lines) + "\n")
    print(f"README.md: {rows} pages")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("ids", nargs="*"); b.add_argument("--all", action="store_true")
    b.add_argument("--model", default="opus"); b.add_argument("--jobs", type=int, default=3)
    c = sub.add_parser("check"); c.add_argument("ids", nargs="*"); c.add_argument("--all", action="store_true")
    c.add_argument("--model", default="gpt-5.6-terra"); c.add_argument("--jobs", type=int, default=2)
    v = sub.add_parser("revise"); v.add_argument("ids", nargs="*"); v.add_argument("--all", action="store_true")
    v.add_argument("--model", default="opus"); v.add_argument("--jobs", type=int, default=3)
    sub.add_parser("index")
    a = ap.parse_args()
    nodes = facets()
    if a.cmd == "index":
        return index(nodes)
    ids = list(nodes) if a.all else a.ids
    bad = [i for i in ids if i not in nodes]
    if bad or not ids:
        sys.exit(f"Unknown or missing construct IDs: {bad or 'none given'}. Known: {' '.join(nodes)}")
    os.makedirs(OUT, exist_ok=True)
    if a.cmd == "build":
        cards, cov = load_cards(), coverage()
        fn = lambda i: build_one(i, nodes, cards, cov, a.model)
    elif a.cmd == "revise":
        fn = lambda i: revise_one(i, nodes, a.model)
    else:
        fn = lambda i: check_one(i, nodes, a.model)
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:
        for msg in ex.map(fn, ids):
            print(msg, flush=True)
    index(nodes)


if __name__ == "__main__":
    main()
