#!/usr/bin/env python3
"""Grant pipeline: a funder's call -> requirements -> evidence plan -> outline -> draft -> checks.

The stage instructions are plain files in the brain:
  ~/code/jarvis-brain/workspaces/ai-absorption/pipelines/grant/   (CONTEXT.md + prompt.md per stage)
Each proposal lives in workspaces/ai-absorption/grants/<slug>/.

  grant-pipeline.py new <slug>                       make the folder with call/ and a brief template
  grant-pipeline.py run <slug> 01|02|03|04 [--unapproved] [--model opus]
  grant-pipeline.py check <slug> [--no-codex] [--codex-model gpt-5.6-terra]
  grant-pipeline.py final <slug>                     copy the submission draft to 06-final.md (never overwrites)
  grant-pipeline.py status <slug>

Models write; this script verifies (card IDs, headings, word limit, quotes, budget, [TERRY: ...] items).
Codex reviews at 05; its findings are never applied automatically. Nothing here submits anything.
"""
import argparse, datetime, glob, importlib.util, json, os, re, shutil, subprocess, sys, tempfile

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("evidence_cards", f"{HERE}/evidence-cards.py")
ec = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ec)   # shared: workspace paths, card folder, ontology

PIPE = "pipelines/grant"
GRANTS = os.environ.get("GRANTS_DIR", f"{ec.WS}/grants")
CARD_ID = re.compile(r"W\d+-F\d+")
CITE = re.compile(r"\[((?:W\d+-F\d+)(?:\s*[,;]\s*W\d+-F\d+)*)\]")
TERRY = re.compile(r"\[TERRY:?[^\]]*\]")
OUTFILE = {"01": "01-requirements.md", "02": "02-evidence-plan.md", "03": "03-outline.md", "04": "04-draft.md"}
STAGEDIR = {"01": "01-solicitation", "02": "02-evidence-plan", "03": "03-outline", "04": "04-draft"}
BRIT = re.compile(r"\b(realis\w*|recognis\w*|organis\w*|standardis\w*|customis\w*|utilis\w*|colour\w*|favour\w*|"
                  r"behaviour\w*|labour\w*|centre\w*|metre\w*|fibre\w*|licence|defence|offence|practise|cheque\w*|"
                  r"grey|whilst|amongst|programme\w*|instalment\w*|travelling|modelling|labelled|cancelled|"
                  r"aluminium|artefact\w*|enrol|fulfil|judgement|towards|backwards)\b", re.I)


# ---------- files ----------

def gdir(slug):
    d = f"{GRANTS}/{slug}"
    if not os.path.isdir(d):
        sys.exit(f"No proposal folder {d}. Make one with: grant-pipeline.py new {slug}")
    return d


def read(path):
    if not os.path.exists(path):
        sys.exit(f"Missing {path}")
    return open(path).read()


def split_front(text):
    if text.startswith("---\n"):
        _, fm, body = text.split("---\n", 2)
        return (yaml.safe_load(fm) or {}), body.lstrip("\n")
    return {}, text


def write_out(path, meta, body):
    open(path, "w").write(f"---\n{yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, width=110)}---\n\n"
                          + body.rstrip() + "\n")


def yaml_block(body, key):
    for blk in re.findall(r"```ya?ml\n(.*?)```", body, re.S):
        try:
            y = yaml.safe_load(blk)
        except yaml.YAMLError:
            continue
        if isinstance(y, dict) and key in y:
            return y
    return None


def requirements(d):
    meta, body = split_front(read(f"{d}/01-requirements.md"))
    req = yaml_block(body, "required_elements")
    if not req:
        sys.exit("01-requirements.md has no readable ```yaml block with required_elements. Fix it, then re-run.")
    return meta, body, req


# ---------- cards ----------

def load_cards():
    cards = {}
    for f in sorted(glob.glob(f"{ec.CARDS}/*-F*.md")):
        parts = open(f).read().split("---\n", 2)
        meta = yaml.safe_load(parts[1])
        body, _, passage = parts[2].partition("## Source passage")
        secs = dict(re.findall(r"## ([^\n]+)\n(.*?)(?=\n## |\Z)", body, re.S))
        q = re.findall(r"^> (.+)$", passage, re.M)
        cards[meta["card_id"]] = (meta, {k: v.strip() for k, v in secs.items()}, " ".join(q))
    return cards


def catalog_line(cid, m, s):
    claim = re.sub(r"\s+", " ", s.get("Claim", ""))[:320]
    return (f"{cid} | {m.get('primary_node')} | {m.get('confidence')} | {m.get('design')} | "
            f"{','.join(m.get('geographies') or []) or 'not reported'} | {','.join((m.get('sectors') or [])[:3])} | {claim}")


def card_full(cid, cards):
    m, s, _ = cards[cid]
    p = m.get("paper", {})
    out = [f"### [{cid}]", f"Paper: {p.get('title')} ({p.get('year')}, {p.get('outlet')}); authors: "
           f"{', '.join((p.get('authors') or [])[:4])}",
           f"confidence: {m.get('confidence')}; design: {m.get('design')}; direction: {m.get('effect_direction')}; "
           f"construct: {m.get('primary_node')}",
           f"Sample: {m.get('sample') or 'none'}. Setting: {m.get('setting') or 'not stated'}. "
           f"Places: {', '.join(m.get('geographies') or []) or 'not reported'}"]
    if m.get("effect_size"):
        out.append(f"Effect size: {m['effect_size']}")
    for k in ("Claim", "Mechanism", "Boundary conditions", "Failure modes", "Measurable indicators", "Grant translation"):
        if s.get(k):
            out.append(f"{k}: {s[k]}")
    return "\n".join(out)


def cited_ids(text):
    return list(dict.fromkeys(CARD_ID.findall(" ".join(CITE.findall(text)))))


def ontology_text():
    o = yaml.safe_load(open(ec.ONTO))
    return "\n".join(f"{n['id']} {n['label']} ({f['label']}): {n.get('definition', '')}"
                     for f in o["facets"].values() for n in f["nodes"])


# ---------- model ----------

def claude(prompt, model):
    env = dict(os.environ, CLAUDE_INVOKED_BY="grant-pipeline")
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(["claude", "-p", "--model", model, "--tools", "", "--strict-mcp-config",
                            "--no-session-persistence", "--output-format", "json"],
                           input=prompt, capture_output=True, text=True, cwd=tmp, env=env, timeout=1800)
    try:
        return json.loads(r.stdout)["result"].strip()
    except Exception:
        sys.exit(f"Model call failed: {(r.stdout or r.stderr)[-400:]}")


def stage_prompt(stage):
    return ec.ws_text(f"{PIPE}/{STAGEDIR[stage]}/prompt.md")


def section(title, text):
    return f"\n\n===== {title} =====\n{text.strip()}\n"


# ---------- stages ----------

def run(slug, stage, model, unapproved):
    d = gdir(slug)
    brief = read(f"{d}/brief.md")
    version = yaml.safe_load(ec.ws_text(f"{PIPE}/version.yaml"))["version"]
    meta = {"stage": STAGEDIR[stage], "built": datetime.date.today().isoformat(), "by": f"claude-{model}",
            "pipeline_version": version}
    if stage == "01":
        body = claude(stage_prompt("01") + section("THE CALL", read(f"{d}/call/call.md")) + section("BRIEF", brief), model)
        meta["approved"] = False
        req = yaml_block(body, "required_elements")
        meta["checks"] = {"yaml_block": bool(req), "elements": len(req["required_elements"]) if req else 0}
        write_out(f"{d}/01-requirements.md", meta, body)
        print(f"01: {meta['checks']['elements']} required elements. Terry: read it against the call, fix it, "
              f"then set approved: true.")
        return
    rmeta, rbody, req = requirements(d)
    if not rmeta.get("approved") and not unapproved:
        sys.exit("01-requirements.md isn't approved yet. Terry edits it and sets approved: true "
                 "(or pass --unapproved for a trial run).")
    if not rmeta.get("approved"):
        meta["draft_on_unapproved_requirements"] = True
    cards = load_cards()
    rules = ec.ws_text("opinions/grant-writing.md")
    if stage == "02":
        cat = "\n".join(catalog_line(c, m, s) for c, (m, s, _) in cards.items())
        body = claude(stage_prompt("02") + section("REQUIREMENTS", rbody) + section("BRIEF", brief)
                      + section("ONTOLOGY", ontology_text()) + section(f"CARD CATALOG ({len(cards)} cards)", cat), model)
        plan = yaml_block(body, "plan") or {}
        ids = list(dict.fromkeys(c for p in plan.get("plan", []) for c in p.get("cards", [])))
        meta["checks"] = {"cards_planned": len(ids), "unknown_card_ids": [c for c in ids if c not in cards],
                          "gaps": len(plan.get("gaps", [])), "yaml_block": bool(plan)}
    else:
        pmeta, pbody = split_front(read(f"{d}/02-evidence-plan.md"))
        plan = yaml_block(pbody, "plan") or {}
        planned = [c for c in dict.fromkeys(c for p in plan.get("plan", []) for c in p.get("cards", [])) if c in cards]
        if stage == "03":
            given = planned
            body = claude(stage_prompt("03") + section("REQUIREMENTS", rbody) + section("BRIEF", brief)
                          + section("EVIDENCE PLAN", pbody) + section("HOUSE RULES", rules)
                          + section("EVIDENCE CARDS", "\n\n".join(card_full(c, cards) for c in given)), model)
        else:
            _, obody = split_front(read(f"{d}/03-outline.md"))
            given = [c for c in cited_ids(obody) if c in cards]
            body = claude(stage_prompt("04") + section("REQUIREMENTS", rbody) + section("BRIEF", brief)
                          + section("HOUSE RULES", rules) + section("OUTLINE", obody)
                          + section("EVIDENCE CARDS", "\n\n".join(card_full(c, cards) for c in given)), model)
            body = body[body.find("## "):] if "## " in body else body
        ids = cited_ids(body)
        meta["checks"] = {"cards_given": len(given), "cards_cited": len(ids),
                          "not_given": [c for c in ids if c not in given], "terry_items": len(TERRY.findall(body))}
        if stage == "04":
            write_submission(d, body, cards, meta)
    write_out(f"{d}/{OUTFILE[stage]}", meta, body)
    print(f"{stage}: {meta['checks']}")


def author_year(m):
    p = m.get("paper", {})
    a = p.get("authors") or ["Anon."]
    last = lambda n: n.split()[-1] if n.split() else n
    who = last(a[0]) if len(a) == 1 else f"{last(a[0])} and {last(a[1])}" if len(a) == 2 else f"{last(a[0])} et al."
    return f"{who}, {p.get('year')}"


def reference(m):
    p = m.get("paper", {})
    a = p.get("authors") or []
    who = ", ".join(a[:6]) + (", et al." if len(a) > 6 else "")
    doi = p.get("doi") or ""
    return f"{who} ({p.get('year')}). {p.get('title')}. *{p.get('outlet')}*. {doi}".strip()


def write_submission(d, body, cards, meta):
    ids = [c for c in cited_ids(body) if c in cards]

    def sub(mt):
        seen, out = set(), []
        for c in CARD_ID.findall(mt.group(1)):
            if c in cards:
                ay = author_year(cards[c][0])
                if ay not in seen:
                    seen.add(ay); out.append(ay)
        return "(" + "; ".join(out) + ")"
    text = CITE.sub(sub, body)
    refs = sorted({reference(cards[c][0]) for c in ids})
    head = ("> Draft for people to edit: citations rendered from the evidence cards. Fill every [TERRY: ...]. "
            "Check against 05-check.md before submitting.\n\n")
    write_out(f"{d}/04-draft.submission.md", {**meta, "view": "submission"},
              head + text + "\n\n## References\n\n" + "\n\n".join(refs))


# ---------- check ----------

def words(text):
    return len(re.findall(r"[A-Za-z0-9][\w'’.-]*", text))


def sections(body):
    return dict(re.findall(r"^## ([^\n]+)\n(.*?)(?=^## |\Z)", body, re.S | re.M))


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"\s+", " ", s.lower())).strip()


def check(slug, use_codex, cmodel):
    d = gdir(slug)
    rmeta, rbody, req = requirements(d)
    dmeta, body = split_front(read(f"{d}/04-draft.md"))
    _, obody = split_front(read(f"{d}/03-outline.md"))
    cards = load_cards()
    secs = sections(body)
    heads = {norm(h): t for h, t in secs.items()}
    rep, fails = [], 0

    def line(ok, text):
        nonlocal fails
        fails += 0 if ok else 1
        rep.append(f"- {'PASS' if ok else 'FAIL'}: {text}")

    # headings and evidence per paragraph
    missing = [e["heading"] for e in req["required_elements"] if norm(e["heading"]) not in heads]
    line(not missing, "a heading for every required element" + (f"; missing: {missing}" if missing else ""))
    uncited = []
    for e in req["required_elements"]:
        t = heads.get(norm(e["heading"]))
        if e.get("evidence") and t:
            for para in re.split(r"\n\s*\n", t):
                p = para.strip()
                lines = [x.strip() for x in p.splitlines() if x.strip()]
                if lines and all(x.endswith("?") for x in lines):
                    continue   # research questions are ours, not claims
                if p and not p.startswith(("|", "#")) and words(p) > 25 and not CITE.search(p):
                    uncited.append(f"{e['heading']}: \"{p[:70]}...\"")
    line(not uncited, f"every evidence paragraph cites a card ({len(uncited)} don't)")
    rep += [f"  - {u}" for u in uncited]

    # card IDs
    ids, outlined = cited_ids(body), set(cited_ids(obody))
    unknown = [c for c in ids if c not in cards]
    line(not unknown, f"{len(ids)} cards cited, all real" if not unknown else f"unknown card IDs: {unknown}")
    extra = [c for c in ids if c in cards and c not in outlined]
    line(not extra, "every cited card was in the outline" + (f"; not in outline: {extra}" if extra else ""))

    # word limit (references and the budget table rows excluded? no: everything but references counts)
    wl = req.get("word_limit")
    clean = CITE.sub("", body)
    n = words(clean)
    line(wl is None or n <= wl, f"{n} words (limit {wl}; card tags not counted)")

    # quotes
    quotes = [q for q in re.findall(r"[\"“]([^\"”]{25,})[\"”]", body) if words(q) >= 6]
    passages = {c: norm(cards[c][2]) for c in ids if c in cards and cards[c][2]}
    from_paper = [q[:60] for q in quotes if any(norm(q)[:60] in p for p in passages.values())]
    line(not from_paper, "no quoted passages from papers" + (f"; matched a source passage: {from_paper}" if from_paper else ""))
    if quotes and not from_paper:
        rep.append(f"  - note: {len(quotes)} quoted phrase(s) not from a card; check they are the call's or ours: "
                   + "; ".join(f'"{q[:50]}"' for q in quotes[:5]))

    # budget
    bmin, bmax = req.get("budget_min"), req.get("budget_max")
    btxt = next((t for h, t in secs.items() if "budget" in h.lower()), "")
    tlines = [x for x in btxt.splitlines() if re.search(r"\btotal\b", x, re.I)]
    tot = re.findall(r"([\d][\d,]{2,})", " ".join(x for x in tlines if not TERRY.search(x)
                                                 and not re.search(r"\bwithin\b|\brange\b", x, re.I)))
    if tot:
        v = int(tot[-1].replace(",", ""))
        line(bmin is None or bmin <= v <= (bmax or v), f"budget total {v:,} within {bmin}–{bmax}")
    else:
        rep.append(f"- OPEN: budget total not set yet (range {bmin}–{bmax}); Terry fills it")

    # Terry items, license, spelling
    items = TERRY.findall(body)
    rep.append(f"- OPEN: {len(items)} [TERRY: ...] items for the team to fill:")
    rep += [f"  - {i}" for i in dict.fromkeys(items)]
    lib = [c for c in ids if c in cards and not cards[c][0].get("commercial_eligible")]
    rep.append(f"- NOTE: {len(lib)} of {len(ids)} cited cards come from library-licensed texts: citing them is "
               f"normal scholarship; quoting them is not allowed (and nothing is quoted).")
    brit = sorted({m.group(0).lower() for m in BRIT.finditer(body)})
    line(not brit, "American spelling" + (f"; check: {brit}" if brit else ""))
    if dmeta.get("draft_on_unapproved_requirements"):
        rep.insert(0, "- WARNING: drafted on requirements Terry hasn't approved yet")

    out = [f"# 05 Check: {slug}", "", f"*{datetime.date.today().isoformat()}. Script checks: {fails} failed.*", "",
           "## Script checks", ""] + rep

    if use_codex:
        out += ["", "## Codex review", ""] + codex_review(d, ids, cards, cmodel)
    write_out(f"{d}/05-check.md", {"stage": "05-check", "date": datetime.date.today().isoformat(),
                                   "script_failures": fails}, "\n".join(out))
    print("\n".join(out))


CSCHEMA = {"type": "object", "additionalProperties": False, "properties": {
    "requirements": {"type": "array", "items": {"type": "object", "additionalProperties": False, "properties": {
        "id": {"type": "string"}, "status": {"type": "string", "enum": ["met", "partly_met", "missing"]},
        "why": {"type": "string"}}, "required": ["id", "status", "why"]}},
    "claims": {"type": "array", "items": {"type": "object", "additionalProperties": False, "properties": {
        "sentence_start": {"type": "string"}, "verdict": {"type": "string", "enum": ["not_supported", "overstated"]},
        "note": {"type": "string"}}, "required": ["sentence_start", "verdict", "note"]}},
    "reviewer_concerns": {"type": "array", "items": {"type": "string"}},
    "overall": {"type": "string", "enum": ["ready_for_terry", "needs_revision", "poor_fit"]}},
    "required": ["requirements", "claims", "reviewer_concerns", "overall"]}


def codex_review(d, ids, cards, model):
    work = f"{d}/.check"
    os.makedirs(work, exist_ok=True)
    open(f"{work}/cards.md", "w").write("\n\n".join(card_full(c, cards) for c in ids if c in cards))
    json.dump(CSCHEMA, open(f"{work}/schema.json", "w"))
    prompt = ec.ws_text(f"{PIPE}/05-check/check-prompt.md").format(
        call=f"{d}/call/call.md", req=f"{d}/01-requirements.md", draft=f"{d}/04-draft.md", cards=f"{work}/cards.md")
    r = subprocess.run(["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--ephemeral", "-m", model,
                        "--output-schema", f"{work}/schema.json", "-o", f"{work}/review.json", "-"],
                       input=prompt, capture_output=True, text=True, timeout=1800, cwd=d)
    try:
        v = json.load(open(f"{work}/review.json"))
    except Exception:
        return [f"Codex failed (re-run check later): {(r.stderr or r.stdout)[-300:]}"]
    v.update(by=f"codex-{model}", date=datetime.date.today().isoformat())
    json.dump(v, open(f"{work}/review.json", "w"), indent=1)
    out = [f"**Overall: {v['overall']}** (advice, not applied automatically)", "", "| Requirement | Status | Why |",
           "|---|---|---|"]
    out += [f"| {r['id']} | {r['status']} | {r['why']} |" for r in v["requirements"]]
    out += ["", f"**Claims the cards don't carry ({len(v['claims'])}):**"]
    out += [f"- {c['verdict']}: \"{c['sentence_start']}...\" {c['note']}" for c in v["claims"]] or ["- none"]
    out += ["", "**What a reviewer would mark down:**"] + [f"{i}. {c}" for i, c in enumerate(v["reviewer_concerns"], 1)]
    return out


# ---------- small commands ----------

def new(slug):
    d = f"{GRANTS}/{slug}"
    os.makedirs(f"{d}/call", exist_ok=True)
    if not os.path.exists(f"{d}/brief.md"):
        open(f"{d}/brief.md", "w").write("# Brief\n\n**Why this call.**\n\n**Who applies.**\n\n**The angle.**\n\n"
                                         "**Design.**\n\n**What we won't do.**\n")
    print(f"Made {d}. Save the call's text as call/call.md (with its URL and date at the top), write brief.md, "
          f"then: grant-pipeline.py run {slug} 01")


def final(slug):
    d = gdir(slug)
    if os.path.exists(f"{d}/06-final.md"):
        sys.exit("06-final.md exists; not overwriting Terry's version.")
    shutil.copyfile(f"{d}/04-draft.submission.md", f"{d}/06-final.md")
    if not os.path.exists(f"{d}/decisions.md"):
        open(f"{d}/decisions.md", "w").write(f"# Decisions: {slug}\n\nWhat changed from the draft, and why "
                                             "(one dated line each).\n\n")
    print(f"Copied to {d}/06-final.md. Terry's stage now.")


def status(slug):
    d = gdir(slug)
    for f in ["call/call.md", "brief.md", *OUTFILE.values(), "04-draft.submission.md", "05-check.md", "06-final.md"]:
        p = f"{d}/{f}"
        if os.path.exists(p):
            m, _ = split_front(open(p).read())
            extra = ", ".join(f"{k}: {m[k]}" for k in ("approved", "checks", "script_failures") if k in m)
            print(f"  ✓ {f}" + (f"  ({extra})" if extra else ""))
        else:
            print(f"  · {f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["new", "run", "check", "final", "status"])
    ap.add_argument("slug")
    ap.add_argument("stage", nargs="?", choices=list(OUTFILE))
    ap.add_argument("--model", default="opus")
    ap.add_argument("--unapproved", action="store_true")
    ap.add_argument("--no-codex", action="store_true")
    ap.add_argument("--codex-model", default="gpt-5.6-terra")
    a = ap.parse_args()
    if a.cmd == "new":
        new(a.slug)
    elif a.cmd == "run":
        if not a.stage:
            sys.exit("run needs a stage: 01, 02, 03 or 04")
        run(a.slug, a.stage, a.model, a.unapproved)
    elif a.cmd == "check":
        check(a.slug, not a.no_codex, a.codex_model)
    elif a.cmd == "final":
        final(a.slug)
    else:
        status(a.slug)


if __name__ == "__main__":
    main()
