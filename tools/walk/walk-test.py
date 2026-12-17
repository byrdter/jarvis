#!/usr/bin/env python3
"""walk-test.py: the walk test, run for real against several models.

Can a model that has never seen this folder answer everyday questions just by following AGENTS.md?
Each question has expected patterns (a path, a fact). An answer passes only if it matches all of them.

  python3 walk-test.py brain-questions.json                    # local model (via walk.py)
  python3 walk-test.py brain-questions.json --models local,claude,codex
  python3 walk-test.py questions.json --folder ./some-other-brain --models local

Models:
  local   any Ollama model through walk.py (three tools, read-only); --model / --host to change
  claude  claude -p, read-only tools
  codex   codex exec, read-only sandbox
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from walk import SYSTEM, DEFAULT_HOST, DEFAULT_MODEL, walk  # noqa: E402


def ask_cli(kind: str, folder: Path, q: str) -> dict:
    prompt = f"{SYSTEM}\n\nTask: {q}\nAnswer in a few sentences. Don't change any files."
    if kind == "claude":
        cmd = ["claude", "-p", prompt, "--allowedTools", "Read,Glob,Grep", "--output-format", "json"]
    else:
        cmd = ["codex", "exec", "-s", "read-only", "--skip-git-repo-check", prompt]
    t0 = time.time()
    p = subprocess.run(cmd, cwd=folder, capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL,
                       env={**__import__("os").environ, "CLAUDE_INVOKED_BY": "walk-test"})
    out, tokens = p.stdout, 0
    if kind == "claude":
        try:
            d = json.loads(out)
            out = d.get("result", "")
            u = d.get("usage", {})
            # fresh work only; Claude Code re-reads its own large cached system prompt every turn
            tokens = sum(u.get(k, 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens"))
        except json.JSONDecodeError:
            pass
    else:
        m = re.search(r"tokens used\s*\n?\s*([\d,]+)", p.stderr + out)
        tokens = int(m.group(1).replace(",", "")) if m else 0
    if not out.strip():
        err = [l for l in (p.stderr or "").splitlines() if "ERROR" in l or "rror" in l]
        out = f"(error: {err[-1] if err else 'no answer, exit ' + str(p.returncode)})"
    return {"answer": out.strip(), "tokens": tokens, "seconds": round(time.time() - t0, 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("questions")
    ap.add_argument("--folder")
    ap.add_argument("--models", default="local")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--host", default=DEFAULT_HOST)
    ap.add_argument("--only", help="comma list of question numbers, e.g. 1,4")
    a = ap.parse_args()

    spec = json.loads(Path(a.questions).read_text())
    folder = Path(a.folder or spec["folder"]).expanduser()
    if not a.folder and not folder.is_absolute():
        folder = Path(a.questions).parent / folder  # relative to the questions file
    folder = folder.resolve()
    qs = list(enumerate(spec["questions"], 1))
    if a.only:
        keep = {int(x) for x in a.only.split(",")}
        qs = [(n, q) for n, q in qs if n in keep]

    summary = []
    for kind in a.models.split(","):
        label = f"local ({a.model})" if kind == "local" else kind
        passed, tokens, secs = 0, 0, 0.0
        print(f"\n=== {label} on {folder.name} ===")
        for n, item in qs:
            try:
                r = (walk(folder, item["q"], a.model, a.host) if kind == "local"
                     else ask_cli(kind, folder, item["q"]))
            except Exception as e:
                r = {"answer": f"(error: {e})", "tokens": 0, "seconds": 0}
            ok = all(re.search(p, r["answer"]) for p in item["expect"])
            passed += ok
            tokens += r["tokens"]
            secs += r["seconds"]
            first = " ".join(r["answer"].split())[:150]
            print(f"{'PASS' if ok else 'FAIL'} {n}. {item['q'][:60]}\n      {first}")
        summary.append((label, passed, len(qs), tokens, secs))

    print("\n| Model | Passed | Tokens (all questions) | Time |\n|---|---|---|---|")
    for label, p, t, tok, s in summary:
        print(f"| {label} | {p}/{t} | {tok:,} | {s:.0f} s |")


if __name__ == "__main__":
    main()
