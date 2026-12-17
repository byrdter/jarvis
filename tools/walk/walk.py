#!/usr/bin/env python3
"""walk.py: let ANY model work from a folder, with nothing but three tools.

The idea it teaches: the folder is the agent. The model gets no special harness, only
  list_dir(path)       what's in a folder
  read_file(path)      a file's text
  search(text)         which files mention some words
and one instruction: start at AGENTS.md and read only what the task needs.

It talks to any Ollama server (local, Mac mini, a university box). Standard library only.

  python3 walk.py --folder ~/code/jarvis-brain "Terry said 'keep 3'. Which file says what to do?"
  python3 walk.py --folder ./my-brain --model qwen3.8:27b --host http://localhost:11434 "..."

Read-only by design: the model can look, never write. Writing is a separate, guarded step.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

DEFAULT_HOST = os.environ.get("WALK_HOST", "http://terrys-mac-mini:11434")
DEFAULT_MODEL = os.environ.get("WALK_MODEL", "qwen3.8:27b")
MAX_READ = 8000      # characters per read; small models have small memories
MAX_STEPS = 12       # tool calls before we stop the model

SYSTEM = """You work from the folder you are given. It holds your instructions as plain text.
Always start by reading AGENTS.md: it is the map and says where to go for each kind of task.
Follow its routing. Read only the files the task needs, not everything.
When you answer, name the file(s) the answer came from. If the folder doesn't say, say so."""

TOOLS = [
    {"type": "function", "function": {
        "name": "list_dir", "description": "List the files and folders at a path in the folder.",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "read_file", "description": "Read a text file in the folder.",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "search", "description": "Find which files mention some words (case-insensitive).",
        "parameters": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}}},
]


def inside(root: Path, rel: str) -> Path:
    """Resolve a path and refuse anything outside the folder."""
    p = (root / rel.lstrip("/")).resolve()
    if p != root and root not in p.parents:
        raise ValueError(f"{rel} is outside the folder")
    return p


def run_tool(root: Path, name: str, args: dict) -> str:
    try:
        if name == "list_dir":
            p = inside(root, args.get("path", "."))
            items = sorted(p.iterdir())
            return "\n".join(f"{i.name}/" if i.is_dir() else i.name for i in items if not i.name.startswith("."))
        if name == "read_file":
            text = inside(root, args["path"]).read_text(errors="replace")
            return text if len(text) <= MAX_READ else text[:MAX_READ] + f"\n[... cut at {MAX_READ} characters]"
        if name == "search":
            words = args["text"].lower()
            hits = []
            for f in sorted(root.rglob("*.md")):
                if any(part.startswith(".") for part in f.relative_to(root).parts):
                    continue
                try:
                    for n, line in enumerate(f.read_text(errors="replace").splitlines(), 1):
                        if words in line.lower():
                            hits.append(f"{f.relative_to(root)}:{n}: {line.strip()[:160]}")
                            break
                except OSError:
                    pass
                if len(hits) >= 20:
                    break
            return "\n".join(hits) or "no matches"
        return f"unknown tool {name}"
    except Exception as e:  # the model sees the error and can try again
        return f"error: {e}"


def chat(host: str, model: str, messages: list) -> dict:
    body = json.dumps({"model": model, "messages": messages, "tools": TOOLS,
                       "stream": False, "think": False}).encode()
    req = urllib.request.Request(f"{host}/api/chat", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)


def walk(folder: str, question: str, model: str = DEFAULT_MODEL, host: str = DEFAULT_HOST,
         verbose: bool = False) -> dict:
    """Answer one question from the folder. Returns answer, files read, tokens, seconds."""
    root = Path(folder).expanduser().resolve()
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": f"The folder is open. Task: {question}"}]
    read, tokens, t0 = [], 0, time.time()
    for _ in range(MAX_STEPS):
        reply = chat(host, model, messages)
        tokens += reply.get("prompt_eval_count", 0) + reply.get("eval_count", 0)
        msg = reply["message"]
        messages.append(msg)
        calls = msg.get("tool_calls") or []
        if not calls:
            answer = re.sub(r"<think>.*?</think>", "", msg.get("content", ""), flags=re.S).strip()
            return {"answer": answer, "read": read, "tokens": tokens, "seconds": round(time.time() - t0, 1)}
        for c in calls:
            name, args = c["function"]["name"], c["function"].get("arguments") or {}
            if isinstance(args, str):
                args = json.loads(args or "{}")
            if verbose:
                print(f"  -> {name}({args})", file=sys.stderr)
            if name == "read_file":
                read.append(args.get("path", ""))
            messages.append({"role": "tool", "content": run_tool(root, name, args)})
    return {"answer": "(stopped: too many steps)", "read": read, "tokens": tokens,
            "seconds": round(time.time() - t0, 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("question")
    ap.add_argument("--folder", default=".")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--host", default=DEFAULT_HOST)
    ap.add_argument("-v", "--verbose", action="store_true", help="show each tool call")
    a = ap.parse_args()
    r = walk(a.folder, a.question, a.model, a.host, a.verbose)
    print(r["answer"])
    print(f"\n[read: {', '.join(r['read']) or 'nothing'} | {r['tokens']} tokens | {r['seconds']} s]", file=sys.stderr)


if __name__ == "__main__":
    main()
