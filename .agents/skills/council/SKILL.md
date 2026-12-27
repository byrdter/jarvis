---
name: council
description: Get independent second opinions from Codex (OpenAI) and Gemini (Google) on a question, plan, draft, decision or piece of code, then compare them with Claude's own answer. Use when Terry says "ask the council", "get a second opinion", "what does Codex think", "what does Gemini think", "check this with another model", or wants consensus across models.
---

# Council: Claude, Codex and Gemini, one question, no anchoring

Terry asks once. Claude, Codex and Gemini each answer the **same question independently**, and neither
juror sees what the others think. Claude is a member of the panel *and* the one who writes it up, which is the
weak point: a second opinion that passes through Claude can come back sounding like Claude. Every rule
below exists to stop that.

**Codex and Gemini, both on Terry's subscriptions (2026-12-27).** Gemini runs through Google's
Antigravity CLI (`agy`), signed in with Terry's Google account. The old `gemini` CLI is dead for personal
sign-ins; don't use it. Never add an API key or a pay-per-use model.

## Steps

1. **Write the question neutrally.** State the problem and the facts. Do not include Claude's view,
   a preferred option, or leading words ("isn't it better to..."). If there are options, list them in
   a neutral order. Put long material in files and pass them with `--context`.
   - Context files go to OpenAI and Google (`--only` picks one). Never pass secrets, `.env` files, credentials or anything Terry has
     marked private. Brain and repo content is fine when the question needs it.
2. **Commit Claude's own answer first.** Before running the council, write Claude's answer (same
   five-part shape as the juror's) to `claude.md` in the scratchpad. This is the anti-anchoring step:
   Claude's position is on record before reading the others'.
3. **Run the council:**
   ```bash
   python3 ~/code/jarvis/.agents/skills/council/council.py "question" [--context file ...]
   python3 ~/code/jarvis/.agents/skills/council/council.py --file brief.md --context draft.md
   ```
   Usually 30 s to 3 min (both can search the web). Run it in the background for long
   context. The answer lands in `~/.local/share/jarvis/council/<stamp>-<slug>/`; copy `claude.md`
   there too. Both jurors judge the prompt, not the repo, so attach what they need
   with `--context`. Codex runs read-only in an empty temp folder; Gemini is denied files, shell and
   connectors (probed 2026-12-27) but can search the web.
4. **Report to Terry in this order:**
   - **Verdicts:** a three-row table (Claude, Codex, Gemini): answer in a line, confidence.
   - **Where they agree.**
   - **Where they disagree:** quote each juror's own words (short quotes), do not paraphrase them into
     Claude's framing.
   - **What only one of them raised** (the "what others might miss" section is often the payoff),
     including any fact a juror corrected.
   - **Claude's synthesis**, clearly labeled as Claude's, last. If Claude changed its mind after reading
     the others, say so and why. If Claude still disagrees, say that plainly too.
   - The folder path, so Terry can read the full answer.
5. If a juror is unavailable, say so in one line and report the rest. Never fill in an answer for it.

## Options

- `--check`: ping both jurors and report who is reachable.
- `--only codex` or `--only gemini`: run one juror.
- `COUNCIL_GEMINI_MODEL` (default `gemini-4-neon-high`). List with `agy models`; quota with `agy usage`.
- `--timeout N`: seconds (default 600).
- `COUNCIL_CODEX_MODEL` (default `gpt-6.1-sol`). List live slugs with `codex debug models`;
  `~/.codex/config.toml` pins a retired model, so the script always passes `-m`.

## Good uses

A decision with real trade-offs, a plan before building, a script or claim that needs fact-checking,
code review from a different model family,
a final inspection of finished work by a model that didn't build it (attach the plan and the diff), a title or hook comparison. Not worth it for lookups or
anything one tool call settles.

## Where the words live

The text each panel member receives is `frame.md` in this folder (`{question}` is filled in). Edit it there;
`council.py` only reads it.
