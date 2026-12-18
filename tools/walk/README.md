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
| video skill (`.agents/skills/jarvis-video-production`), no map | Mac mini qwen3.8:27b | 7/8 (ran out of steps on the determinism gate) | 276,122 | 1,279 s |
| video skill, no map | Claude | 8/8 (noted the missing `AGENTS.md`) | 411,186 | 126 s |
| video skill, with `AGENTS.md` (2026-12-18) | Mac mini qwen3.8:27b | 7/8, then question 2 passed 3 of 3 after one more map row | 129,309 | 656 s |
| video skill, with `AGENTS.md` | Claude | 8/8 | 348,651 | 72 s |

Video skill lesson: about 4,000 files and no map. Adding a one-page `AGENTS.md` (task → file) halved the
local model's tokens and time. One question stayed flaky (failed, passed, failed on the same map) until the
determinism gate got a row of its own; small models need the exact phrase the task uses. Questions:
`video-skill-questions.json`.

**The lesson, for teaching:** the first template run failed one question ("the admissions page has the
wrong fee; where do you note that?"). The local model searched until it ran out of steps. The fix was
one row in `AGENTS.md` ("a wiki page is wrong → a note in `notebooks/`"), not a bigger model. After it:
30 seconds, 2,934 tokens. When a question fails, fix the folder.

Codex can't drive the Mac mini's model directly (`codex exec --oss`): its own instructions overflow the
model's 16k context and it hangs. That's why `walk.py` exists.
