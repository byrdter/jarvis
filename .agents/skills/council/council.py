#!/usr/bin/env python3
"""council.py: get an independent second opinion from Codex on a question.

Codex is the only active juror (Terry, 2026-12-16: no Gemini, since Google dropped the Gemini
CLI for personal sign-ins and he won't pay for API access). The Gemini runner stays in the
file, off by default, in case that changes. The juror gets a neutral prompt and never learns
what Claude thinks. Answers are saved word for word so Claude's synthesis can be checked
against them.

Usage:
  council.py "question"                       # Codex
  council.py --file brief.md                  # question from a file
  council.py "question" --context a.md b.py   # attach files (pasted into the prompt)
  council.py --check                          # is Codex reachable right now

Output: ~/.local/share/jarvis/council/<stamp>-<slug>/{question.md,codex.md}
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CODEX_MODEL = os.environ.get("COUNCIL_CODEX_MODEL", "gpt-6.1-sol")
GEMINI_MODEL = os.environ.get("COUNCIL_GEMINI_MODEL", "")  # empty = Gemini CLI default
OUT_ROOT = Path.home() / ".local/share/jarvis/council"
MAX_CONTEXT_CHARS = 200_000

FRAME = """You are one member of a small panel giving an INDEPENDENT opinion. Other reviewers answer
the same question separately; you will not see their answers and they will not see yours.
Think for yourself. Do not hedge toward what you guess others will say.

Answer in this shape, plain Markdown, under about 500 words unless the question needs more:
1. **Answer**: your position in one or two sentences.
2. **Confidence**: high / medium / low, and why.
3. **Reasons**: the few that actually carry the answer.
4. **Where I could be wrong**: what would change your mind.
5. **What others might miss**: anything a careful reviewer would likely overlook.

Write in American English.

--- QUESTION ---
{question}
"""

GEMINI_DEAD_SIGNS = (
    "no longer supported",
    "Please set an Auth method",
    "migrate to the Antigravity",
    "GEMINI_API_KEY",
)


def build_prompt(question: str, context_files: list[str]) -> str:
    parts = [FRAME.format(question=question.strip())]
    used = 0
    for f in context_files:
        p = Path(f).expanduser()
        text = p.read_text(errors="replace")
        room = MAX_CONTEXT_CHARS - used
        if room <= 0:
            parts.append(f"\n[context file {p.name} omitted: context limit reached]")
            continue
        if len(text) > room:
            text = text[:room] + "\n[... truncated ...]"
        used += len(text)
        parts.append(f"\n--- CONTEXT FILE: {p.name} ---\n{text}")
    return "\n".join(parts)


def run_codex(prompt: str, workdir: Path, timeout: int) -> tuple[bool, str]:
    if not shutil.which("codex"):
        return False, "codex CLI not found on PATH."
    with tempfile.NamedTemporaryFile("r", suffix=".md", delete=False) as tmp:
        last = tmp.name
    cmd = [
        "codex", "exec", "--skip-git-repo-check", "--ephemeral",
        "-m", CODEX_MODEL, "--sandbox", "read-only",
        "-C", str(workdir), "-o", last, prompt,
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return False, f"Codex timed out after {timeout}s."
    answer = Path(last).read_text(errors="replace").strip() if Path(last).exists() else ""
    Path(last).unlink(missing_ok=True)
    if r.returncode != 0 or not answer:
        tail = (r.stderr or r.stdout).strip().splitlines()[-8:]
        return False, f"Codex failed (exit {r.returncode}):\n" + "\n".join(tail)
    return True, answer


def run_gemini(prompt: str, workdir: Path, timeout: int) -> tuple[bool, str]:
    if not shutil.which("gemini"):
        return False, "gemini CLI not found on PATH."
    cmd = ["gemini", "--skip-trust", "--approval-mode", "plan", "-o", "text", "-p", prompt]
    if GEMINI_MODEL:
        cmd[1:1] = ["-m", GEMINI_MODEL]
    env = {**os.environ, "GEMINI_CLI_TRUST_WORKSPACE": "true", "NO_COLOR": "1"}
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           cwd=workdir, env=env, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return False, f"Gemini timed out after {timeout}s."
    out = (r.stdout or "").strip()
    err = (r.stderr or "").strip()
    blob = out + "\n" + err
    if any(s in blob for s in GEMINI_DEAD_SIGNS):
        return False, (
            "Gemini is not connected. Google no longer serves the Gemini CLI to personal "
            "Google sign-ins (it says to move to Antigravity). The supported headless route is "
            "an API key from Google AI Studio saved as GEMINI_API_KEY in ~/.gemini/.env. "
            "See SKILL.md, 'Connecting Gemini'."
        )
    if r.returncode != 0 or not out:
        tail = (err or out).splitlines()[-8:]
        return False, f"Gemini failed (exit {r.returncode}):\n" + "\n".join(tail)
    return True, out


JURORS = {"codex": run_codex, "gemini": run_gemini}
DEFAULT_JURORS = ["codex"]  # Gemini off: see module docstring


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "question"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("question", nargs="?")
    ap.add_argument("--file", help="read the question from this file")
    ap.add_argument("--context", nargs="*", default=[], help="files to paste in as context")
    ap.add_argument("--only", choices=sorted(JURORS), action="append", help="run only this juror (repeatable)")
    ap.add_argument("--timeout", type=int, default=600, help="seconds per juror (default 600)")
    ap.add_argument("--check", action="store_true", help="ping each juror and report who is reachable")
    args = ap.parse_args()

    if args.check:
        question = "Reply with exactly one word: ready"
        prompt = question
    else:
        if args.file:
            question = Path(args.file).expanduser().read_text()
        elif args.question:
            question = args.question
        else:
            ap.error("give a question or --file")
        prompt = build_prompt(question, args.context)

    names = args.only or DEFAULT_JURORS
    stamp = dt.datetime.now().strftime("%Y-%m-%d-%H%M%S")
    outdir = OUT_ROOT / f"{stamp}-{'check' if args.check else slugify(question)}"
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "question.md").write_text(prompt)
    workdir = Path(tempfile.mkdtemp(prefix="council-"))  # empty dir: jurors judge the prompt, not the repo

    with cf.ThreadPoolExecutor(max_workers=len(names)) as pool:
        futs = {n: pool.submit(JURORS[n], prompt, workdir, args.timeout) for n in names}
        results = {n: f.result() for n, f in futs.items()}

    shutil.rmtree(workdir, ignore_errors=True)
    model = {"codex": CODEX_MODEL, "gemini": GEMINI_MODEL or "gemini-cli default"}
    for n, (ok, text) in results.items():
        (outdir / f"{n}.md").write_text(f"<!-- {n} ({model[n]}) ok={ok} -->\n{text}\n")
        status = "OK" if ok else "UNAVAILABLE"
        print(f"\n===== {n.upper()} ({model[n]}): {status} =====\n{text}")
    print(f"\n[saved: {outdir}]")
    return 0 if any(ok for ok, _ in results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
