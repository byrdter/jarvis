---
name: council
description: Get an independent second opinion from Codex (OpenAI) on a question, plan, draft, decision or piece of code, then compare it with Claude's own answer. Use when Terry says "ask the council", "get a second opinion", "what does Codex think", "check this with another model", or wants consensus across models.
---

# Council: Claude and Codex, one question, no anchoring

Terry asks once. Claude and Codex each answer the **same question independently**, and Codex never
sees what Claude thinks. Claude is a member of the panel *and* the one who writes it up, which is the
weak point: a second opinion that passes through Claude can come back sounding like Claude. Every rule
below exists to stop that.

**Codex only (Terry, 2026-12-16).** No Gemini: Google dropped the Gemini CLI for personal sign-ins,
and Terry won't pay for API access. Do not suggest adding Gemini or an API key. The Gemini runner is
still in `council.py`, off by default, only in case that changes.

## Steps

1. **Write the question neutrally.** State the problem and the facts. Do not include Claude's view,
   a preferred option, or leading words ("isn't it better to..."). If there are options, list them in
   a neutral order. Put long material in files and pass them with `--context`.
   - Context files go to OpenAI. Never pass secrets, `.env` files, credentials or anything Terry has
     marked private. Brain and repo content is fine when the question needs it.
2. **Commit Claude's own answer first.** Before running the council, write Claude's answer (same
   five-part shape as the juror's) to `claude.md` in the scratchpad. This is the anti-anchoring step:
   Claude's position is on record before reading Codex's.
3. **Run the council:**
   ```bash
   python3 ~/code/jarvis/.agents/skills/council/council.py "question" [--context file ...]
   python3 ~/code/jarvis/.agents/skills/council/council.py --file brief.md --context draft.md
   ```
   Usually 30 s to 3 min (Codex can search the web on its own). Run it in the background for long
   context. The answer lands in `~/.local/share/jarvis/council/<stamp>-<slug>/`; copy `claude.md`
   there too. Codex works in an empty temp folder in read-only mode, so it judges the prompt, not the
   repo, and cannot change files.
4. **Report to Terry in this order:**
   - **Verdicts:** a two-row table (Claude, Codex): answer in a line, confidence.
   - **Where they agree.**
   - **Where they disagree:** quote Codex's own words (short quotes), do not paraphrase them into
     Claude's framing.
   - **What only one of them raised** (the "what others might miss" section is often the payoff),
     including any fact Codex corrected.
   - **Claude's synthesis**, clearly labeled as Claude's, last. If Claude changed its mind after reading
     Codex, say so and why. If Claude still disagrees, say that plainly too.
   - The folder path, so Terry can read the full answer.
5. If Codex is unavailable, say so in one line. Never fill in an answer for it.

## Options

- `--check`: ping Codex and report whether it is reachable.
- `--timeout N`: seconds (default 600).
- `COUNCIL_CODEX_MODEL` (default `gpt-6.1-sol`). List live slugs with `codex debug models`;
  `~/.codex/config.toml` pins a retired model, so the script always passes `-m`.

## Good uses

A decision with real trade-offs, a plan before building, a script or claim that needs fact-checking,
code review from a different model family, a title or hook comparison. Not worth it for lookups or
anything one tool call settles.

## Where the words live

The text each panel member receives is `frame.md` in this folder (`{question}` is filled in). Edit it there;
`council.py` only reads it.
