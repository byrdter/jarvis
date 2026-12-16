---
name: council
description: Get independent second opinions from Codex (OpenAI) and Gemini (Google) on a question, plan, draft, decision or piece of code, then compare them with Claude's own answer. Use when Terry says "ask the council", "get a second opinion", "what do Codex and Gemini think", "check this with the other models", or wants consensus across models.
---

# Council: three models, one question, no anchoring

Terry asks once. Codex and Gemini each answer the **same prompt, separately**. Neither sees the other,
and neither sees what Claude thinks. Claude is a member of the panel *and* the one who writes it up,
which is the weak point: a second opinion that passes through Claude can come back sounding like Claude.
Every rule below exists to stop that.

## Steps

1. **Write the question neutrally.** State the problem and the facts. Do not include Claude's view,
   a preferred option, or leading words ("isn't it better to..."). If there are options, list them in
   a neutral order. Put long material in files and pass them with `--context`.
   - Context files go to OpenAI and Google. Never pass secrets, `.env` files, credentials or anything
     Terry has marked private. Brain and repo content is fine when the question needs it.
2. **Commit Claude's own answer first.** Before running the council, write Claude's answer (same
   five-part shape as the jurors) to `claude.md` in the scratchpad. This is the anti-anchoring step:
   Claude's position is on record before reading anyone else's.
3. **Run the council:**
   ```bash
   python3 ~/code/jarvis/.agents/skills/council/council.py "question" [--context file ...]
   python3 ~/code/jarvis/.agents/skills/council/council.py --file brief.md --context draft.md
   ```
   Codex and Gemini run in parallel (usually 30 s to 3 min). Run it in the background for long
   context. Answers land in `~/.local/share/jarvis/council/<stamp>-<slug>/`; copy `claude.md` there too.
   Each juror works in an empty temp folder with read-only / plan mode, so it judges the prompt,
   not the repo, and cannot change files.
4. **Report to Terry in this order:**
   - **Verdicts:** a table, one row per model (Claude, Codex, Gemini): answer in a line, confidence.
   - **Where they agree.**
   - **Where they disagree:** quote each side's own words (short quotes), do not paraphrase them
     into Claude's framing.
   - **What only one of them raised** (the "what others might miss" sections are often the payoff).
   - **Claude's synthesis**, clearly labeled as Claude's, last. If Claude changed its mind after reading
     the others, say so and why. If Claude is outvoted and still disagrees, say that plainly too.
   - The folder path, so Terry can read the full answers.
5. If a juror is unavailable, say so in one line and report the rest. Never fill in an answer for a
   model that did not answer.

## Options

- `--only codex` / `--only gemini`: one juror (repeatable).
- `--check`: ping both and report who is reachable.
- `--timeout N`: seconds per juror (default 600).
- `COUNCIL_CODEX_MODEL` (default `gpt-6.1-sol`) and `COUNCIL_GEMINI_MODEL` (default: the CLI's own).
  List live Codex slugs with `codex debug models`; `~/.codex/config.toml` pins a retired model, so the
  script always passes `-m`.

## Good uses

A decision with real trade-offs, a plan before building, a script or claim that needs fact-checking,
code review from a different model family, a title or hook comparison. Not worth it for lookups or
anything one tool call settles.

## Connecting Gemini (status 2026-12-16)

The Gemini CLI (`/opt/homebrew/bin/gemini`) is installed, but Google no longer serves it to personal
Google sign-ins ("This client is no longer supported for Gemini Code Assist for individuals... migrate
to Antigravity"). Antigravity's own `agentapi` only works from inside the Antigravity app (it needs a
private token the app holds), so it is not a route; do not try to extract that token.

The supported headless route is a **Gemini API key** from Google AI Studio (aistudio.google.com →
Get API key). Terry creates it and saves it himself, one line in `~/.gemini/.env`:
`GEMINI_API_KEY=...`. The CLI reads that file on its own; this script never touches the key. Note the
key bills through AI Studio (free tier with rate limits, where Google may use prompts to improve its
products; paid tier otherwise), **not** through the Gemini app subscription. Then confirm with `--check`.
