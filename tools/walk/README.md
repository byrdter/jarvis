# The walk test

Can a model that has never seen a folder answer everyday questions just by following its `AGENTS.md`?

- `walk.py`: lets **any Ollama model** work from a folder with three read-only tools (list, read, search).
  About 150 lines, standard library only. This is the whole "harness".
- `walk-test.py`: asks a set of questions and grades each answer against expected words or paths.
  Models: `local` (via walk.py), `claude`, `codex`.
- `brain-questions.json`: 8 questions for `~/code/jarvis-brain`. The template has its own: `templates/second-brain/evals/walk-test.json`.

```bash
python3 walk-test.py brain-questions.json --models local,claude,codex
```

## Results (2026-12-17)

| Folder | Model | Passed | Tokens | Time |
|---|---|---|---|---|
| jarvis-brain | Mac mini qwen3.8:27b (local, free) | 8/8 | 72,765 (≈9k a question) | 523 s |
| jarvis-brain | Claude (Claude Code) | 8/8 | n/a (first run counted cache) | 78 s |
| jarvis-brain | Codex | not run: ChatGPT plan usage limit (it passed the 5-question router test on 2026-12-16) | | |
| second-brain template | Mac mini qwen3.8:27b | 5/6, then 6/6 after one fix | 54,624 (+2,934 for the rerun) | 262 s (+30 s) |
| second-brain template | Claude | 6/6 | 280,958 excluding cached reads (Claude Code's own instructions dominate) | 74 s |

**The lesson, for teaching:** the first template run failed one question ("the admissions page has the
wrong fee; where do you note that?"). The local model searched until it ran out of steps. The fix was
one row in `AGENTS.md` ("a wiki page is wrong → a note in `notebooks/`"), not a bigger model. After it:
30 seconds, 2,934 tokens. When a question fails, fix the folder.

Codex can't drive the Mac mini's model directly (`codex exec --oss`): its own instructions overflow the
model's 16k context and it hangs. That's why `walk.py` exists.
