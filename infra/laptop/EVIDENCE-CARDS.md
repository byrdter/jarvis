# Evidence cards

Evidence cards record what a paper shows, one card per **finding**, tied to the ontology. Each card is
checked against the paper before it is kept. They are the base for evidence-backed proposals and
tenders. Script: `evidence-cards.py`. Cards: `jarvis-brain/raw/research/evidence-cards/<openalex>-F<n>.md`
(the brain is private). Review sheet: `REVIEW.md` in the same folder.

## Why one card per finding

A paper usually supports several claims, each with its own evidence strength and limits. A proposal
cites a claim, not a paper, so the card is the claim.

## What the script checks (the model is never trusted)

| Check | Rule | If it fails |
|---|---|---|
| Quote | 15–50 words copied from the paper body; whitespace, PDF hyphenation and quote marks are normalized | `near` (≥75% of 5-word runs match): confidence drops one step; `not_found`: card is `unverified` |
| Numbers | every number in the claim, effect size or sample must be in the paper (single digits and years skipped) | card is `unverified` |
| Instruments | each named scale or index must appear in the paper | confidence drops one step |
| Ontology | node IDs must exist in `ontology.yaml` | unknown IDs dropped, flagged |

**Confidence** comes from the design, then the checks:
- `high`: RCT, field experiment, natural or quasi-experiment, or meta-analysis
- `medium`: lab experiment, panel econometrics, survey, mixed methods, qualitative case, or design science
- `exploratory`: conceptual, narrative review, or simulation

The model's own sense of how sure it is plays no part.

## Second-model cross-check (Codex)

The script's checks catch invented quotes and numbers. They can't catch a claim that quotes the paper
correctly but overstates it, a wrong study design, or a poor ontology node. Terry can't check those
from memory across hundreds of papers, so a different model family does: Codex (`gpt-5.6-terra`, free
on Terry's ChatGPT plan) reads the paper in a read-only sandbox and grades each sampled card. It grades
the claim, mechanism and boundaries as supported / partly / not_supported, the effect size, sample and
design as correct / wrong, and the node fit as good / acceptable / poor. It also gives an overall verdict
(agree / minor_issues / disagree) with specific issues.

- Results: `evidence-cards/crosscheck/<card>.json`, summarized in `evidence-cards/CROSSCHECK.md`.
- Never-checked cards go first, spread across papers; then the oldest checks are redone.
- **Weekly:** `com.jarvis.evidence-crosscheck` (Sundays 05:00, 15 cards). It messages Terry on
  Telegram only if Codex disagrees with more than 1 in 5 of that run's cards.
- First run (2026-12-15, 21 cards): no wrong numbers and no invented claims, but 13 of 21 cards upgraded
  the paper's hedges ("can" became "tends to", "some" became "most") and 2 had the wrong design. That
  led to prompt version 2 (keep the paper's strength, don't present cited work as the paper's own finding,
  `expert_elicitation` for DEMATEL/AHP/Delphi panels). Each card records `extraction.prompt_version`.
  Version 2 fixed most hedging but labeled recommendations from empirical papers "conceptual" with an
  invented sample. Version 3 ties design and sample to the study behind the finding. Measured on fresh
  Codex samples of the same 20 papers:

  | prompt | cards audited | Codex agrees | minor issues | disagrees | claim partly/not supported | design wrong | sample wrong |
  |---|---|---|---|---|---|---|---|
  | v1 | 21 | 7 | 13 | 1 | 7 | 2 | 0 |
  | v2 | 20 | 5 | 12 | 3 | 4 | 4 | 4 |
  | v3 | 25 | 13 | 12 | 0 | 4 | 0 | 1 |

  The remaining minor issues are mostly a mechanism or boundary condition worded a bit beyond the paper.
  Codex also catches what the number check can't: one sample said "10 EU countries" (a "10" appears
  elsewhere in the paper) where the table shows 9.
- A "disagree" is not auto-fixed. JARVIS re-reads the paper and decides, then fixes the extraction
  instructions if the error is systematic. Codex can be wrong too.

## Tier 3 papers

`tier3-collect.py` adds openly licensed development evaluations (World Bank working papers, CC BY journal
articles) to `raw/research/tier3/papers.jsonl`; `evidence-cards.py` reads that file too. For these papers the
license comes from the collector's record, not from the text, the card's `tier` is `development_evaluation`,
and a commercial-eligible card has an `attribution` line (authors, year, title, outlet, DOI, license).

First run (2026-12-15/16): 129 candidates, 88 passed the screen, 40 full texts (21 World Bank, 19 CC BY
journals), 228 cards, all commercial-eligible; 141 rated high (mostly RCTs). Codex audited 20, one per paper:
8 agree, 11 minor issues, 1 disagree; effect sizes correct on all 15 that report one. Two of its flags were real
(a "paper" that was only a trial checklist, now dropped, with a 15,000-character minimum; a country-level
entropy-balancing study labeled a survey, now `observational_comparison`). One was Codex's own misreading
("TA 1 711 households" read as 1,711), which is why its verdicts are re-read, not applied.

## License guardrail

| Source | `license_scope` | `commercial_eligible` |
|---|---|---|
| Library-licensed text (EBSCO, Wiley, Taylor & Francis) | `paywalled_internal_only` | false |
| Open access, CC BY / CC BY-SA / CC0 / public domain | as found in the text | true |
| Open access, CC BY-NC or no license found | `cc_by_nc…` / `open_access_license_unverified` | false |

Citing a finding in your own words is always fine; this flag decides whether a card may feed anything
sold or served at scale. The quote is stored for verification only (`quote_use: verification_only`).

## Card fields

These fields are in the YAML front matter:
- **Identity and provenance:** `card_id`, `schema_version`, `paper` (OpenAlex ID, DOI, title, authors, year, outlet, cited_by)
- **License:** `license_scope`, `commercial_eligible`, `quote_use`
- **The finding:** `tier`, `claim_type`, `effect_direction`, `effect_size`, `cause`, `outcome`
- **Study design:** `design`, `sample`, `setting`, `geographies`, `sectors`, `org_types`
- **Mapping:** `primary_node`, `ontology_nodes`, `constructs`, `instruments`, `proposal_sections`
- **Checks:** `confidence`, `checks`, `flags`, `extraction` (who, when, `human_checked`)

The body has these sections: Claim · Mechanism · Boundary conditions · Failure modes · Measurable
indicators · Grant translation · Source passage.

## Running it

```
evidence-cards.py extract W3005778784 ...            # claude -p, needs a valid Claude login
evidence-cards.py prompt <ids> --out DIR             # task files for agents when headless login is down
evidence-cards.py ingest DIR/*.raw.json --by NAME    # check and write cards from agent output
evidence-cards.py review                             # rebuild REVIEW.md
evidence-cards.py crosscheck --sample 20             # Codex audits 20 cards (or name cards)
```
