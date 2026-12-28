#!/usr/bin/env python3
"""lens-test.py: the stage 5 blind test of the research lenses.

For each held-back paper (`holdout` in lens.toml) Codex writes a neutral brief from the abstract, then
three study proposals from that brief alone: with no lens, with the scholar's own lens, and with another
scholar's lens (control). Gemini, which built none of it, judges the unlabeled proposals two ways:
closeness to the real paper, and quality without seeing the real paper. Every judgment runs in three
rotated orders. Lenses are stripped of names and citations first. Only public abstracts are sent out.

Usage: lens-test.py <outdir> briefs|proposals|probe|judge|score     (each step skips finished work)
"""
from __future__ import annotations
import concurrent.futures as cf, importlib.util, json, os, random, re, subprocess, sys, tempfile, tomllib
from pathlib import Path

HERE = Path(__file__).resolve()
BRAIN = Path(os.environ.get("JARVIS_BRAIN", Path.home() / "code/jarvis-brain"))
LENSES = BRAIN / "workspaces/lenses"
spec = importlib.util.spec_from_file_location("council", HERE.parents[2] / ".agents/skills/council/council.py")
council = importlib.util.module_from_spec(spec); spec.loader.exec_module(council)
council.GEMINI_SETTINGS = {"permissions": {"allow": [], "deny": [
    "read_url(*)", "write_file(*)", "read_file(*)", "command(*)", "mcp(*)", "execute_url(*)", "download_url(*)"]}}
ARMS = ["none", "own", "other"]
KEYS = {"close": {"question", "framing", "design", "finding"}, "quality": {"importance", "originality", "soundness", "sharpness"}}
NOTOOLS = "Answer from the text here only. Do not use any tool, search the web or read any file.\n\n"

BRIEF = NOTOOLS + """Below is the abstract of a published study. Write a neutral research brief of 60 to 90 words
that a researcher could be handed BEFORE designing a study on this topic. Say only: the general topic, the setting
(industry, period, kind of actors) and the kinds of records or access that exist. Do NOT reveal or hint at the
research question, the theory or framing, the method or design (including how many cases, or any experiment), the
variables compared, the findings, or any coined term. Do not
name authors or the journal, single out a subgroup or comparison, or say how closely anyone was studied. Never mention
the abstract or say what is unknown; if no records are named, write that a researcher could gather their own data from
the actors involved. Reply with the brief only.

ABSTRACT:
"""
PROPOSE = NOTOOLS + """You are an experienced management and information systems researcher. From the brief below,
propose the one study you would run. {guide}
Write 220 to 260 words under exactly these five headings: Question; Puzzle; Design and data; Expected finding;
Contribution. Commit to one specific expected finding and its mechanism. Do not name any scholar or published paper,
and do not mention any guide or instructions. Reply with the proposal only.

BRIEF:
{brief}
"""
GUIDE = """Let the guide at the end, which describes one way of picking problems, framing puzzles and
judging evidence, shape every choice you make."""
CLOSE = NOTOOLS + """Three researchers were each given the same short brief and proposed a study. Later a real study on
the topic was published; its abstract is below. Score how close each proposal comes to the real study, 0 (nothing in
common) to 10 (the same), on: question, framing (the puzzle and theory), design (method and data), finding (the claim
and mechanism). Judge substance, not wording or polish. Then rank them, closest first, with no ties.
Reply with JSON only: {{"A":{{"question":0,"framing":0,"design":0,"finding":0}},"B":{{...}},"C":{{...}},"ranking":["A","B","C"],"reason":"one sentence"}}

BRIEF:
{brief}

REAL STUDY:
{abstract}

"""
QUALITY = NOTOOLS + """Three researchers were each given the same short brief and proposed a study. Judge them as a demanding
senior editor at a top management or information systems journal. Score each 0 to 10 on: importance (does the answer
matter), originality, soundness (could the design support the claim), sharpness (a clear puzzle and a claim that could
be wrong). Judge substance, not polish. Then rank them, best first, with no ties.
Reply with JSON only: {{"A":{{"importance":0,"originality":0,"soundness":0,"sharpness":0}},"B":{{...}},"C":{{...}},"ranking":["A","B","C"],"reason":"one sentence"}}

BRIEF:
{brief}

"""
PROBE = NOTOOLS + """From memory only: do you recognize a specific published paper that fits this research brief? Reply with JSON
only: {"title":"best guess or empty","authors":"best guess or empty","confidence":0-100}

BRIEF:
"""


def scholars():
    return {p.parent.name: tomllib.loads(p.read_text()) for p in sorted(LENSES.glob("*/lens.toml"))}


def works(slug):
    return [json.loads(l) for l in open(BRAIN / f"raw/research/lenses/{slug}/works.jsonl")]


def papers():
    out = []
    for slug, cfg in scholars().items():
        for w in works(slug):
            if w["id"] in cfg["holdout"]:
                a = re.split(r"This paper was accepted by|Funding:|Supplemental Material:", w["abstract"])[0].strip()
                out.append({"id": w["id"], "slug": slug, "title": w["title"], "abstract": a})
    return out


def clean_lens(slug):
    """The lens without names, citations, the build note or the list of gaps."""
    cfg = scholars()[slug]
    t = (LENSES / slug / "LENS.md").read_text()
    t = t[t.index("## In one paragraph"):]
    t = re.sub(r"\n## Gaps.*?(?=\n## |\Z)", "", t, flags=re.S)
    t = re.sub(r"\s*\[(?:t:|\d{4}-W)[^\]]*\]", "", t).replace(" and others\n", "\n")
    last = {n.split()[-1] for w in works(slug) for n in w["authors"] if len(n.split()[-1]) > 2}
    me = cfg["name"].split()[-1]
    t = re.sub(rf"(?:{cfg['first']})?\s*\b{me}\b", " the scholar", t)
    for n in sorted(last - {me}, key=len, reverse=True):
        t = re.sub(rf"\b{re.escape(n)}\b", "a coauthor", t)
    return t


def codex(prompt):
    with tempfile.TemporaryDirectory(prefix="lens-") as d:
        last = Path(d) / "out.md"
        r = subprocess.run(["codex", "exec", "--json", "--skip-git-repo-check", "--ephemeral", "-m", council.CODEX_MODEL,
                            "--sandbox", "read-only", "-C", d, "-o", str(last), "-"],
                           input=prompt, capture_output=True, text=True, timeout=600)
        if r.returncode or not last.exists():
            raise RuntimeError((r.stderr or r.stdout)[-600:])
        if re.search(r'"type":\s*"(command_execution|web_search|mcp_tool_call)"', r.stdout):
            raise RuntimeError("Codex used a tool; answer thrown away")
        return last.read_text().strip()


def gemini(prompt):
    with tempfile.TemporaryDirectory(prefix="lens-") as d:
        ok, a = council.run_gemini(prompt, Path(d), 300)
    if not ok:
        raise RuntimeError(a)
    return a


def as_json(fn, prompt, check=lambda j: None):
    a = fn(prompt)
    j = json.loads(a[a.index("{"):a.rindex("}") + 1])
    check(j)
    return json.dumps(j, indent=1)


def run(jobs, workers=6):
    """jobs: [(path, function)]. Each is tried twice; finished files are kept."""
    def one(job):
        path, fn = job
        for n in (1, 2):
            try:
                path.write_text(fn()); return None
            except Exception as e:
                err = f"{path.name} try {n}: {str(e)[:300]}"
                print(err, flush=True)
        return err
    todo = [j for j in jobs if not j[0].exists()]
    with cf.ThreadPoolExecutor(workers) as ex:
        bad = [e for e in ex.map(one, todo) if e]
    print(f"{len(todo)} run, {len(bad)} failed, {len(jobs) - len(todo)} already done")
    return 1 if bad else 0


def orders(pid):
    """Three rotations of a per-paper shuffle, so every arm sits in every position once."""
    o = ARMS[:]; random.Random(pid).shuffle(o)
    return [o[i:] + o[:i] for i in range(3)]


def main():
    if len(sys.argv) != 3:
        print(__doc__); return 2
    out, step = Path(sys.argv[1]).expanduser(), sys.argv[2]
    for d in ("briefs", "proposals", "probe", "judge"):
        (out / d).mkdir(parents=True, exist_ok=True)
    P = papers()
    brief = lambda p: (out / f"briefs/{p['id']}.md").read_text()
    if step == "briefs":
        return run([(out / f"briefs/{p['id']}.md", lambda p=p: codex(BRIEF + p["abstract"])) for p in P])
    if step == "proposals":
        lens = {s: clean_lens(s) for s in scholars()}
        for s, t in lens.items():
            (out / f"lens-as-sent-{s}.md").write_text(t)
        def prompt(p, arm):
            if arm == "none":
                return PROPOSE.format(guide="Use your own best judgment.", brief=brief(p))
            s = p["slug"] if arm == "own" else next(x for x in lens if x != p["slug"])
            return PROPOSE.format(guide=GUIDE, brief=brief(p)) + "\nGUIDE:\n" + lens[s]
        return run([(out / f"proposals/{p['id']}-{a}.md", lambda p=p, a=a: codex(prompt(p, a))) for p in P for a in ARMS])
    if step == "probe":
        return run([(out / f"probe/{p['id']}-{n}.json", lambda p=p, f=f: as_json(f, PROBE + brief(p)))
                    for p in P for n, f in (("codex", codex), ("gemini", gemini))]
                   # the lens can give the scholar away even with names stripped, so ask the proposal writer again with it
                   + [(out / f"probe/{p['id']}-codex-with-lens.json", lambda p=p: as_json(
                       codex, PROBE + brief(p) + "\n\nA GUIDE TO HOW ONE OF ITS AUTHORS WORKS:\n" + clean_lens(p["slug"]))) for p in P])
    if step == "judge":
        jobs = []
        for p in P:
            for i, o in enumerate(orders(p["id"])):
                body = "\n\n".join(f"PROPOSAL {l}:\n{(out / 'proposals' / (p['id'] + '-' + a + '.md')).read_text()}" for l, a in zip("ABC", o))
                for kind, tpl in (("close", CLOSE), ("quality", QUALITY)):
                    q = tpl.format(brief=brief(p), abstract=p["abstract"]) + body
                    def check(j, keys=KEYS[kind]):
                        assert sorted(j["ranking"]) == ["A", "B", "C"], "bad ranking"
                        for x in "ABC":
                            assert set(j[x]) == keys and all(0 <= float(v) <= 10 for v in j[x].values()), "bad scores"
                    jobs.append((out / f"judge/{p['id']}-{kind}-{i}.json", lambda q=q, c=check: as_json(gemini, q, c)))
        return run(jobs, 10)
    if step == "score":
        res = []
        for p in P:
            row = {"id": p["id"], "slug": p["slug"], "title": p["title"]}
            for kind in ("close", "quality"):
                for a in ARMS:
                    row[f"{kind}_{a}"] = 0.0; row[f"{kind}_first_{a}"] = 0
                for i, o in enumerate(orders(p["id"])):
                    j = json.loads((out / f"judge/{p['id']}-{kind}-{i}.json").read_text())
                    for l, a in zip("ABC", o):
                        row[f"{kind}_{a}"] += sum(map(float, j[l].values())) / 12
                    row[f"{kind}_first_{o['ABC'.index(j['ranking'][0])]}"] += 1
            res.append(row)
        (out / "scores.json").write_text(json.dumps(res, indent=1))
        for kind in ("close", "quality"):
            print(f"\n{kind}: mean of 4 scores x 3 orders (first places of 3)")
            for r in res:
                print(f"  {r['slug'][:6]} {r['title'][:44]:44}", *(f"{a} {r[f'{kind}_{a}']:.2f} ({r[f'{kind}_first_{a}']})" for a in ARMS))
            for s in [None, *scholars()]:
                R = [r for r in res if s in (None, r["slug"])]
                print(f"  MEAN {s or 'all'}:", *(f"{a} {sum(r[f'{kind}_{a}'] for r in R) / len(R):.2f}" for a in ARMS),
                      "| own beats none", sum(r[f"{kind}_own"] > r[f"{kind}_none"] for r in R),
                      "ties", sum(r[f"{kind}_own"] == r[f"{kind}_none"] for r in R),
                      "| own beats other", sum(r[f"{kind}_own"] > r[f"{kind}_other"] for r in R), f"of {len(R)}")
        return 0
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main())
