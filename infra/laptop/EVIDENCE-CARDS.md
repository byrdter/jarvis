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
```
