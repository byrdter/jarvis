#!/usr/bin/env python3
"""Evidence cards: one card per FINDING (not per paper), tied to the ontology and checked against the source.

A model reads a paper's full text and proposes findings. This script never trusts that output: it
checks each card against the source text before writing it.
  - the supporting quote must appear in the paper, word for word (or nearly, if the PDF text is noisy)
  - every number in the claim, effect size and sample must appear in the paper
  - every named instrument must appear in the paper
  - ontology node IDs must exist in ontology.yaml
Confidence is computed from the study design and those checks, never taken from the model.

License guardrail: a card made from a library-licensed text is `paywalled_internal_only` and
`commercial_eligible: false`. Open-access texts get the license found in the text (CC BY etc.); a CC BY-NC
or unknown license is also not commercial-eligible. The quote is kept for verification only.

Usage:
  evidence-cards.py prompt  <openalex_id>...  [--out DIR]   write a self-contained task file per paper
  evidence-cards.py ingest  <raw.json>...                   validate + verify + write cards
  evidence-cards.py extract <openalex_id>... [--model opus] claude -p end to end (needs a valid login)
  evidence-cards.py review                                  rebuild REVIEW.md from the cards on disk
  evidence-cards.py crosscheck [--sample N] [cards...]      a second model (Codex) audits cards against the paper

Cross-check: Codex (a different model family, so it doesn't share Claude's blind spots) reads the paper and
grades each sampled card: claim, effect size, design, sample, mechanism, boundaries, node fit. Results go
to evidence-cards/crosscheck/<card>.json and CROSSCHECK.md. Never-checked cards go first, then the oldest
checks. A card Codex disagrees with is flagged there; disagreements are re-read by Claude, not auto-fixed.
"""
import argparse, datetime, glob, json, os, re, subprocess, sys, unicodedata
from difflib import SequenceMatcher

import yaml

BRAIN = os.path.expanduser("~/code/jarvis-brain")
RES = f"{BRAIN}/raw/research"
ONTO = f"{RES}/ai-absorption/ontology.yaml"
PAPERS = f"{RES}/ai-absorption/papers.jsonl"
OA_DIR = f"{RES}/ai-absorption/fulltext"
LIC_DIR = f"{RES}/journals"
CARDS = f"{RES}/evidence-cards"
T3_PAPERS = f"{RES}/tier3/papers.jsonl"     # openly licensed evaluations (tier3-collect.py)
T3_DIR = f"{RES}/tier3/fulltext"
CONF_CATALOG = f"{RES}/ai-absorption/icis"   # AIS conference papers: titles and abstracts (public metadata feed)
CONF_DIR = f"{LIC_DIR}/AISEL"                # their texts, filed by aisel-file.py from Terry's downloads
WS = f"{BRAIN}/workspaces/ai-absorption"   # the instructions and judgment calls, as plain files (START-HERE.md)
SCHEMA_VERSION = 1
MAX_CHARS = 180_000          # ~45k tokens; longer texts are cut (references usually sit at the end)

DESIGNS = ["rct", "field_experiment", "lab_experiment", "natural_or_quasi_experiment", "panel_econometric",
           "cross_sectional_survey", "qualitative_case", "mixed_methods", "design_science",
           "simulation_or_analytical_model", "expert_elicitation", "observational_comparison", "meta_analysis", "systematic_review_or_meta_analysis", "narrative_review", "conceptual"]


def ws_text(rel):
    """An instruction file from the workspace, exactly as written (it is sent to a model word for word)."""
    path = f"{WS}/{rel}"
    if not os.path.exists(path):
        sys.exit(f"Missing {path}: the research workspace is in the brain repo (pull it).")
    return open(path, encoding="utf-8").read()


_strength = yaml.safe_load(ws_text("opinions/evidence-strength.yaml"))   # which designs earn high / medium
STRONG, MIDDLE = set(_strength["high"]), set(_strength["medium"])
PROMPT_VERSION = yaml.safe_load(ws_text("pipelines/03-cards/version.yaml"))["version"]   # history is in that file
SECTIONS = ["problem_statement", "theory_of_change", "implementation_design", "governance_and_ethics",
            "risk_and_mitigation", "monitoring_and_evaluation", "sustainability_and_scaling"]
CLAIM_TYPES = ["empirical_finding", "theoretical_proposition", "review_synthesis", "failure_mode",
               "measurement_instrument", "design_principle"]
DIRECTIONS = ["positive", "negative", "null", "mixed", "conditional", "not_applicable"]

S = {"type": "string"}
LS = {"type": "array", "items": S}
RAW_SCHEMA = {
    "type": "object", "required": ["paper_type", "findings"],
    "properties": {
        "paper_type": {"enum": ["empirical", "conceptual", "review", "design", "methods"]},
        "findings": {"type": "array", "minItems": 1, "maxItems": 6, "items": {
            "type": "object",
            "required": ["claim", "claim_type", "effect_direction", "design", "ontology_nodes", "primary_node",
                         "proposal_sections", "evidence_quote", "quote_location", "grant_translation"],
            "properties": {
                "claim": S, "claim_type": {"enum": CLAIM_TYPES},
                "effect_direction": {"enum": DIRECTIONS}, "effect_size": {"type": ["string", "null"]},
                "cause": S, "outcome": S, "mechanism": S,
                "boundary_conditions": LS, "failure_modes": LS,
                "design": {"enum": DESIGNS}, "sample": S, "setting": S,
                "geographies": LS, "sectors": LS, "org_types": LS,
                "ontology_nodes": LS, "primary_node": S, "constructs": LS, "instruments": LS, "kpis": LS,
                "proposal_sections": {"type": "array", "items": {"enum": SECTIONS}},
                "grant_translation": S, "evidence_quote": S, "quote_location": S,
            }}},
    }}


# ───────────────────────────── sources ─────────────────────────────
def ontology():
    o = yaml.safe_load(open(ONTO))
    nodes = {}
    for f in o["facets"].values():
        for n in f["nodes"]:
            nodes[n["id"]] = n
    return nodes


def paper_index():
    idx = {p["id"]: p for p in map(json.loads, open(PAPERS))}
    if os.path.exists(T3_PAPERS):
        for p in map(json.loads, open(T3_PAPERS)):
            idx[p["id"]] = dict(p, tier3=True)
    for f in glob.glob(f"{CONF_CATALOG}/*.jsonl"):   # conference papers have no OpenAlex id or DOI; id = icis2026-1317
        for r in map(json.loads, open(f, encoding="utf-8")):
            sid = r["id"].split(":")[-1]
            m = re.match(r"([a-z]+)(\d{4})-", sid)
            if m and os.path.exists(f"{CONF_DIR}/{sid}.md"):
                idx[sid] = {"id": sid, "doi": r["url"], "journal": m.group(1).upper(),
                            "year": int(m.group(2)), "title": r["title"].strip(), "conf": True,
                            "authors": [" ".join(reversed([x.strip() for x in a.split(",", 1)])) for a in r["authors"]]}
    return idx


_lic = None
def licensed_by_doi():
    global _lic
    if _lic is None:
        _lic = {}
        for f in glob.glob(f"{LIC_DIR}/*/*.md"):
            m = re.search(r"doi\.org/(\S+)", open(f, errors="ignore").read(1500))
            if m:
                _lic[m.group(1).lower().rstrip(".")] = f
    return _lic


def source(p):
    """(path, license_scope) for a paper's full text, or (None, None)."""
    if p.get("tier3"):   # license comes from the collector's record (OpenAlex location), never guessed
        t3 = f"{T3_DIR}/{p['id']}.md"
        return (t3, p["license"]) if os.path.exists(t3) else (None, None)
    if p.get("conf"):    # AIS holds the copyright; Terry's own download, so internal use only
        return f"{CONF_DIR}/{p['id']}.md", "paywalled_internal_only"
    oa = f"{OA_DIR}/{p['id']}.md"
    doi = (p.get("doi") or "").lower().replace("https://doi.org/", "")
    if doi in licensed_by_doi():
        return licensed_by_doi()[doi], "paywalled_internal_only"
    if os.path.exists(oa):
        head = open(oa, errors="ignore").read(8000).lower()
        m = re.search(r"creativecommons\.org/licenses/([a-z-]+)", head) or \
            re.search(r"\bcc[ -](by(?:[ -](?:nc|nd|sa))*)\b", head)
        if "publicdomain" in head:
            return oa, "public_domain"
        if m:
            return oa, "cc_" + m.group(1).strip(" -").replace(" ", "_").replace("-", "_")
        return oa, "open_access_license_unverified"
    return None, None


LICENSE_NAMES = {"cc_by": "CC BY", "cc_by_sa": "CC BY-SA", "cc0": "CC0", "public_domain": "public domain",
                 "original_synthesis": "original synthesis"}


def commercial_ok(scope):
    return scope in {"cc_by", "cc_by_sa", "public_domain", "cc0", "original_synthesis"}


# ───────────────────────────── prompt ─────────────────────────────
def ontology_brief(nodes):
    return "\n".join(f"- {k}: {n['label']}. {n.get('definition', '')}" for k, n in nodes.items())


# What a good card is: pipelines/03-cards/prompt.md (raise the number in version.yaml when it changes).
INSTRUCTIONS = ws_text("pipelines/03-cards/prompt.md")


def build_prompt(p, nodes, text_or_path, inline=True):
    meta = (f"Paper: {p['title']}\nAuthors: {', '.join(p.get('authors', [])[:8])}\nYear: {p['year']}  "
            f"Outlet: {p['journal']}  OpenAlex: {p['id']}")
    body = (f"\n\n=== FULL TEXT ===\n{text_or_path[:MAX_CHARS]}" if inline
            else f"\n\nRead the full text from this file (read all of it, in parts if needed): {text_or_path}")
    return (INSTRUCTIONS + json.dumps(RAW_SCHEMA) + "\n\nOntology nodes:\n" + ontology_brief(nodes) +
            "\n\n" + meta + body)


# ───────────────────────────── verification ─────────────────────────────
def norm(s):
    s = unicodedata.normalize("NFKC", s).lower()
    s = s.translate(str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "−": "-", "\u2010": "-", "\u2011": "-",
                                   "­": ""}))
    s = re.sub(r"(\w)- \s*(\w)", r"\1\2", s)          # PDF line-break hyphenation
    s = re.sub(r"(\d),(\d)", r"\1\2", s)                # 1,829 -> 1829
    s = re.sub(r"[^\w%.'\- ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def quote_check(quote, ntext):
    q = norm(quote)
    if len(q.split()) < 8:
        return "too_short"
    if q in ntext:
        return "exact"
    words = q.split()
    shingles = [" ".join(words[i:i + 5]) for i in range(0, max(1, len(words) - 4))]
    hit = sum(s in ntext for s in shingles) / len(shingles)
    return "near" if hit >= 0.75 else "not_found"


NUM = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?%?")


def numbers_missing(card, ntext):
    blob = " ".join(str(card.get(k) or "") for k in ("claim", "effect_size", "sample"))
    miss = []
    for n in NUM.findall(blob):
        raw = n.rstrip("%").replace(",", "")
        if len(raw) <= 1 or re.fullmatch(r"(19|20)\d\d", raw):   # single digits and years are not checked
            continue
        if not re.search(rf"(?<![\d.]){re.escape(raw)}(?![\d])", ntext):
            miss.append(n)
    return miss


def instruments_missing(card, ntext):
    miss = []
    for ins in card.get("instruments") or []:
        key = [w for w in norm(ins).split() if len(w) > 3][:3]
        if not key or not all(w in ntext for w in key):
            miss.append(ins)
    return miss


def confidence(design, quote, nums, ins):
    if quote == "not_found" or nums:
        return "unverified"
    base = "high" if design in STRONG else "medium" if design in MIDDLE else "exploratory"
    if quote == "near" or ins:
        base = {"high": "medium", "medium": "exploratory"}.get(base, base)
    return base


# ───────────────────────────── writing cards ─────────────────────────────
def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60]


def card_md(meta, f):
    fm = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, width=110)

    def bl(xs):
        return "\n".join(f"- {x}" for x in xs) if xs else "- (none reported)"
    return (f"---\n{fm}---\n\n## Claim\n{f['claim']}\n\n## Mechanism\n{f.get('mechanism') or '(not stated)'}\n\n"
            f"## Boundary conditions\n{bl(f.get('boundary_conditions'))}\n\n"
            f"## Failure modes\n{bl(f.get('failure_modes'))}\n\n"
            f"## Measurable indicators\n{bl(f.get('kpis'))}\n\n"
            f"## Grant translation\n{f['grant_translation']}\n\n"
            f"## Source passage (verification only, do not reuse)\n> {f['evidence_quote']}\n\n"
            f"Location: {f.get('quote_location', '')}\n")


def ingest(raw_path, papers, nodes, extracted_by):
    pid = os.path.basename(raw_path).split(".")[0]
    p = papers[pid]
    src, scope = source(p)
    ntext = norm(open(src, errors="ignore").read())
    data = json.load(open(raw_path))
    for old in glob.glob(f"{CARDS}/{pid}-F*.md") + glob.glob(f"{CARDS}/crosscheck/{pid}-F*.json"):
        os.remove(old)   # new cards reuse the IDs, so old cross-checks no longer apply
    out = []
    for i, f in enumerate(data["findings"], 1):
        bad_nodes = [n for n in f["ontology_nodes"] if n not in nodes]
        f["ontology_nodes"] = [n for n in f["ontology_nodes"] if n in nodes]
        q = quote_check(f["evidence_quote"], ntext)
        nm = numbers_missing(f, ntext)
        im = instruments_missing(f, ntext)
        flags = ([f"quote {q}"] if q != "exact" else []) + [f"number not in source: {n}" for n in nm] + \
                [f"instrument not in source: {x}" for x in im] + [f"unknown node: {n}" for n in bad_nodes]
        meta = {
            "card_id": f"{pid}-F{i}", "schema_version": SCHEMA_VERSION,
            "paper": {"openalex": pid, "doi": p.get("doi"), "title": p["title"],
                      "authors": p.get("authors", [])[:10], "year": p["year"], "outlet": p["journal"],
                      "cited_by": p.get("cited_by")},
            "license_scope": scope, "commercial_eligible": commercial_ok(scope),
            "quote_use": "verification_only",
            "attribution": (f"{', '.join(p.get('authors', [])[:3])}{' et al.' if len(p.get('authors', [])) > 3 else ''} "
                            f"({p['year']}). {p['title']}. {p['journal']}. {p.get('doi') or ''} "
                            f"License: {LICENSE_NAMES.get(scope, scope)}.").strip()
                           if commercial_ok(scope) else None,
            "tier": "development_evaluation" if p.get("tier3") else "canon" if p["year"] < 2018 else "frontier",
            "claim_type": f["claim_type"], "effect_direction": f["effect_direction"],
            "effect_size": f.get("effect_size"), "cause": f.get("cause"), "outcome": f.get("outcome"),
            "design": f["design"], "sample": f.get("sample"), "setting": f.get("setting"),
            "geographies": f.get("geographies", []), "sectors": f.get("sectors", []),
            "org_types": f.get("org_types", []),
            "primary_node": f["primary_node"] if f["primary_node"] in nodes else (f["ontology_nodes"] or [None])[0],
            "ontology_nodes": f["ontology_nodes"], "constructs": f.get("constructs", []),
            "instruments": f.get("instruments", []), "proposal_sections": f["proposal_sections"],
            "confidence": confidence(f["design"], q, nm, im),
            "checks": {"quote": q, "numbers_missing": nm, "instruments_missing": im},
            "flags": flags,
            "extraction": {"by": extracted_by, "prompt_version": PROMPT_VERSION, "date": datetime.date.today().isoformat(), "human_checked": False},
        }
        path = f"{CARDS}/{pid}-F{i}.md"
        open(path, "w").write(card_md(meta, f))
        out.append(meta)
    return out


def review():
    cards = []
    for f in sorted(glob.glob(f"{CARDS}/*-F*.md")):
        fm = open(f).read().split("---\n")[1]
        meta = yaml.safe_load(fm)
        claim = open(f).read().split("## Claim\n")[1].split("\n")[0]
        cards.append((meta, claim, os.path.basename(f)))
    by = {}
    for m, c, fn in cards:
        by.setdefault(m["paper"]["openalex"], []).append((m, c, fn))
    conf = {}
    for m, _, _ in cards:
        conf[m["confidence"]] = conf.get(m["confidence"], 0) + 1
    lines = [f"# Evidence cards: review sheet", "",
             f"{len(cards)} cards from {len(by)} papers. Confidence: " +
             ", ".join(f"{k} {v}" for k, v in sorted(conf.items())) + ".",
             "Mark a card checked by setting `human_checked: true` in its file (or tell JARVIS which to fix).", ""]
    for pid, cs in by.items():
        p = cs[0][0]["paper"]
        lines += [f"## {p['title']}", f"{p['outlet']} {p['year']} · {cs[0][0]['license_scope']} · "
                  f"commercial: {'yes' if cs[0][0]['commercial_eligible'] else 'no'}", ""]
        for m, c, fn in cs:
            fl = f" ⚠ {'; '.join(m['flags'])}" if m["flags"] else ""
            lines.append(f"- **{m['card_id'].split('-')[-1]}** [{m['confidence']}, {m['design']}, "
                         f"{m['primary_node']}] {c} ([card]({fn})){fl}")
        lines.append("")
    open(f"{CARDS}/REVIEW.md", "w").write("\n".join(lines))
    print(f"REVIEW.md: {len(cards)} cards, {len(by)} papers, {conf}")


# ───────────────────────────── crosscheck ─────────────────────────────
XDIR = f"{CARDS}/crosscheck"
V3 = {"type": "string", "enum": ["supported", "partly", "not_supported"]}
VNA = {"type": "string", "enum": ["correct", "wrong", "not_applicable"]}
XSCHEMA = {"type": "object", "additionalProperties": False, "properties": {
    "claim": V3, "effect_size": VNA, "design": {"type": "string", "enum": ["correct", "wrong"]},
    "design_should_be": {"type": "string"}, "sample": VNA, "mechanism": V3, "boundary_conditions": V3,
    "primary_node_fit": {"type": "string", "enum": ["good", "acceptable", "poor"]},
    "better_node": {"type": "string"}, "overall": {"type": "string", "enum": ["agree", "minor_issues", "disagree"]},
    "issues": {"type": "array", "items": {"type": "string"}}},
    "required": ["claim", "effect_size", "design", "design_should_be", "sample", "mechanism",
                 "boundary_conditions", "primary_node_fit", "better_node", "overall", "issues"]}

# What the second reviewer checks: pipelines/04-check/prompt.md, a template with {src} {designs} {node} {card}.
XPROMPT = ws_text("pipelines/04-check/prompt.md")


def tg(msg):
    """Telegram via the server's bot (its token lives only there)."""
    py = ("import sys; sys.path.insert(0, __import__('os').path.expanduser('~/bin/jarvis-jobs')); "
          "import jarvis_jobs; jarvis_jobs.tg_send(sys.stdin.read())")
    subprocess.run(["ssh", "-o", "ConnectTimeout=10", "jarvis-server", f'python3 -c "{py}"'],
                   input=msg, text=True, timeout=60, capture_output=True)


def crosscheck(names, sample, model, alert=False):
    os.makedirs(XDIR, exist_ok=True)
    nodes, papers = ontology(), paper_index()
    allc = sorted(os.path.basename(f)[:-3] for f in glob.glob(f"{CARDS}/*-F*.md"))
    if not names:
        def last(c):
            f = f"{XDIR}/{c}.json"
            return json.load(open(f))["date"] if os.path.exists(f) else ""
        # never-checked first; spread the sample across papers
        allc.sort(key=lambda c: (last(c), hash(c) % 97))
        seen, names = set(), []
        for c in allc:
            pid = c.split("-F")[0]
            if pid not in seen or len(seen) >= len({x.split("-F")[0] for x in allc}):
                names.append(c); seen.add(pid)
            if len(names) >= sample:
                break
        names += [c for c in allc if c not in names][:sample - len(names)]
    schema = f"{XDIR}/.schema.json"; json.dump(XSCHEMA, open(schema, "w"))
    run = []
    for c in names:
        txt = open(f"{CARDS}/{c}.md").read()
        meta = yaml.safe_load(txt.split("---\n")[1])
        src, _ = source(papers[meta["paper"]["openalex"]])
        n = meta.get("primary_node"); nd = nodes.get(n, {})
        prompt = XPROMPT.format(src=src, designs=", ".join(DESIGNS), card=txt,
                                node=f"{n}: {nd.get('label', '')}. {nd.get('definition', '')}")
        out = f"{XDIR}/.last-{c}.json"
        r = subprocess.run(["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--ephemeral",
                            "-m", model, "--output-schema", schema, "-o", out, "-"],
                           input=prompt, capture_output=True, text=True, timeout=1200,
                           cwd=os.path.dirname(src))
        try:
            v = json.load(open(out)); os.remove(out)
        except Exception:
            print(f"{c}: codex failed: {(r.stderr or r.stdout)[-300:]}"); continue
        v.update(card=c, by=f"codex-{model}", date=datetime.date.today().isoformat())
        json.dump(v, open(f"{XDIR}/{c}.json", "w"), indent=1)
        run.append(v["overall"])
        print(f"{c}: {v['overall']}" + (f" ({'; '.join(v['issues'])[:160]})" if v["issues"] else ""))
    crosscheck_report()
    d = run.count("disagree")
    if alert and run and d / len(run) > 0.2:
        tg(f"Evidence cards: Codex disagreed with {d} of {len(run)} cards in this week's cross-check, more than "
           "usual. Ask JARVIS to look at CROSSCHECK.md before making more cards.")


def crosscheck_report():
    vs = [json.load(open(f)) for f in sorted(glob.glob(f"{XDIR}/*.json"))]
    total = len(glob.glob(f"{CARDS}/*-F*.md"))
    cnt = {}
    for v in vs:
        cnt[v["overall"]] = cnt.get(v["overall"], 0) + 1
    fields = ["claim", "effect_size", "design", "sample", "mechanism", "boundary_conditions", "primary_node_fit"]
    bad = {"not_supported", "wrong", "poor"}
    lines = ["# Evidence cards: cross-check by a second model", "",
             f"{len(vs)} of {total} cards audited by Codex against the paper. Overall: " +
             ", ".join(f"{k} {v}" for k, v in sorted(cnt.items())) + ".", "",
             "Field problems (count of cards where Codex graded the field not_supported / wrong / poor):", ""]
    for fl in fields:
        lines.append(f"- {fl}: {sum(1 for v in vs if v[fl] in bad)}")
    lines += ["", "## Cards with issues (disagree first)", ""]
    for v in sorted(vs, key=lambda v: {"disagree": 0, "minor_issues": 1, "agree": 2}[v["overall"]]):
        if v["overall"] == "agree":
            continue
        lines.append(f"- **{v['card']}** [{v['overall']}, {v['date']}] ([card](../{v['card']}.md))")
        lines += [f"  - {i}" for i in v["issues"]]
    open(f"{CARDS}/CROSSCHECK.md", "w").write("\n".join(lines) + "\n")
    print(f"CROSSCHECK.md: {len(vs)}/{total} audited, {cnt}")


# ───────────────────────────── main ─────────────────────────────
def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("prompt"); a.add_argument("ids", nargs="+"); a.add_argument("--out", required=True)
    b = sub.add_parser("ingest"); b.add_argument("raw", nargs="+"); b.add_argument("--by", default="claude")
    c = sub.add_parser("extract"); c.add_argument("ids", nargs="+"); c.add_argument("--model", default="opus")
    sub.add_parser("review")
    x = sub.add_parser("crosscheck"); x.add_argument("cards", nargs="*"); x.add_argument("--sample", type=int, default=10)
    x.add_argument("--model", default="gpt-6.1-terra"); x.add_argument("--alert", action="store_true")
    a_ = ap.parse_args()
    os.makedirs(CARDS, exist_ok=True)
    nodes, papers = ontology(), paper_index()

    if a_.cmd == "prompt":
        os.makedirs(a_.out, exist_ok=True)
        for pid in a_.ids:
            src, scope = source(papers[pid])
            if not src:
                print(f"{pid}: no full text"); continue
            open(f"{a_.out}/{pid}.task.md", "w").write(
                build_prompt(papers[pid], nodes, src, inline=False) +
                f"\n\nWrite the JSON object (and nothing else) to: {a_.out}/{pid}.raw.json")
            print(f"{pid}: {scope} -> {a_.out}/{pid}.task.md")

    elif a_.cmd == "ingest":
        for r in a_.raw:
            ms = ingest(r, papers, nodes, a_.by)
            print(f"{os.path.basename(r)}: {len(ms)} cards; " +
                  ", ".join(f"F{i+1}:{m['confidence']}" for i, m in enumerate(ms)))
        review()

    elif a_.cmd == "extract":
        env = dict(os.environ, CLAUDE_INVOKED_BY="evidence-cards")
        tmp = os.path.expanduser("~/.local/state/jarvis/evidence-raw"); os.makedirs(tmp, exist_ok=True)
        for pid in a_.ids:
            src, _ = source(papers[pid])
            if not src:
                print(f"{pid}: no full text"); continue
            prompt = build_prompt(papers[pid], nodes, open(src, errors="ignore").read())
            r = subprocess.run(["claude", "-p", "--model", a_.model, "--tools", "", "--strict-mcp-config",
                                "--no-session-persistence", "--json-schema", json.dumps(RAW_SCHEMA),
                                "--output-format", "json"], input=prompt, capture_output=True, text=True,
                               cwd=tmp, env=env, timeout=900)
            d = json.loads(r.stdout or "{}")
            if d.get("is_error") or "structured_output" not in d:
                print(f"{pid}: failed: {str(d.get('result', r.stderr))[:200]}"); continue
            raw = f"{tmp}/{pid}.raw.json"
            json.dump(d["structured_output"], open(raw, "w"), indent=1)
            ms = ingest(raw, papers, nodes, f"claude-{a_.model}")
            print(f"{pid}: {len(ms)} cards")
        review()

    elif a_.cmd == "review":
        review()

    elif a_.cmd == "crosscheck":
        crosscheck(a_.cards, a_.sample, a_.model, a_.alert)


if __name__ == "__main__":
    main()
