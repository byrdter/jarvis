# Research fetchers: EBSCO, publishers, Tier 3

> Moved here from the engine's CLAUDE.md on 2026-12-16, word for word. The judgment rules (prompts, design tiers,
> publisher link patterns) live in the brain's research workspace: `~/code/jarvis-brain/workspaces/ai-absorption/START-HERE.md`.
> This file is the operating manual for the scripts in this folder.

## Library journals via EBSCO (2026-12-14)

Full-text PDFs of top journals come from Terry's university library access, fetched by
`infra/laptop/ebsco-fetch.py` through a dedicated, script-driven Chrome window (port 9333, profile
`~/.local/share/jarvis/ebsco-chrome`; Terry's own Chrome is never touched). Terry signs in there by hand;
everything else is automatic: `hourly.sh` runs `run-queue`, which works through the journal queue in
`~/.config/jarvis/ebsco.json` at human pace (12-30 s apart, 150 PDFs/day cap, the library license bans
bulk downloading), puts PDFs in `~/JARVIS-Research/licensed-pdfs/<CODE>/` and text in
`jarvis-brain/raw/research/journals/<CODE>/`. When the window is closed it reopens it (2026-12-23); when the sign-in has expired it clicks "Sign in to your institution" once; if either fails it messages
Terry on Telegram once a day. **When Terry says "open EBSCO":** run `python3 -P infra/laptop/ebsco-fetch.py open`
and tell him to click "Sign in to your institution" in that window. It stops on any challenge page; never
try to get around one. EBSCO names some journals differently (e.g. "Information Systems Research (INFORMS)"); search by ISSN
(`IS 10477047`) when a name finds nothing. Business Source Premier has PDFs for AMR, ISR, OS, MISQ, AMJ, ASQ,
AM Annals, HBR and Management Science (the last two queued for AI papers only). SMJ, JMS, JMIS, JAIS, EJIS,
Research Policy, SMR and CMR only link out to publisher sites; JSIS and MISQE aren't there.

**Picking papers by MISQ section (2026-12-19):** EBSCO doesn't record MISQ's sections. `misq-sections.py 2000 2026` reads each issue page on misq.umn.edu (through the EBSCO window, 15-30 s apart) and writes every article's section to `jarvis-brain/raw/research/journals/MISQ/sections.jsonl`. A queue entry can then take `"only"`, a JSON list of `volume/issue/firstpage` keys, and `"dest"`, a subfolder that gets the PDFs flat. That is how `MISQ/TheoryPapers/` (`~/.config/jarvis/misq-theory.json`, 47 Theory and Review papers plus 25 Research Essays) is filled. EBSCO has MISQ only from 2010 on, so the 24 papers before 2010 are listed in that folder's README to get by hand. One page key differs between the site and EBSCO (35/4: 989 on the site, 980 in EBSCO).

**JSTOR, by hand (2026-12-19):** JSTOR's terms forbid scripted downloads and it puts CAPTCHAs on PDFs, so nothing here downloads from it. `jstor-file.py page` writes a click list (`MISQ/TheoryPapers/jstor-to-download.html`, from `~/.config/jarvis/misq-jstor.json`: the 24 pre-2010 MISQ theory papers and essays, with JSTOR ids from Crossref's 10.2307 DOIs). Terry signs in to JSTOR through the library and clicks Download on each; `jstor-file.py file` finds the PDFs in ~/Downloads by the "Stable URL" on JSTOR's cover page (JSTOR names files Author-Title-Year.pdf), moves them into the folder, adds it to the manifest (`via: JSTOR`) and extracts the text.

**AIS conference papers, by hand (2026-12-30):** ICIS, AMCIS, ECIS and PACIS titles and abstracts come from the AIS eLibrary's public metadata feed (OAI-PMH, `https://aisel.aisnet.org/do/oai/`, sets like `publication:icis2026`; no sign-in, no robot check) and sit in the brain at `raw/research/ai-absorption/icis/*.jsonl`. Nothing here downloads the papers: the site challenges scripted browsers. Terry clicks Download on the papers he wants; `aisel-file.py <folder>` matches each PDF to the catalog by title and writes its text to `raw/research/journals/AISEL/<id>.md` (ids like `icis2026-1317`). `evidence-cards.py extract <id>` then works on those ids; the cards are internal-only. HICSS is not in the feed.

**Other papers by hand (2026-12-20):** `jstor-file.py page --list <name>` and `file --list <name>` do the same for a list in `~/.config/jarvis/<name>.json` whose papers come from several journals and from publisher sites as well as JSTOR (each item carries `code` and `journal`; `jstor_id` is optional). A PDF without a JSTOR id is matched by the paper's title on its first two pages. The click list goes to `licensed-pdfs/by-hand/<name>.html`; PDFs are filed in `<CODE>/<year>/` like the fetchers'. An item's `url` overrides its DOI link; the lens lists use it for a JSTOR title search when Crossref has no JSTOR id (INFORMS and post-2005 Academy of Management papers). First list: `acap-by-hand` (14 absorptive capacity measurement papers that no fetcher reaches).

**Publisher journals (2026-12-14):** `infra/laptop/publisher-fetch.py` gets journals straight from the publisher in
the same window: Wiley (SMJ, JMS, ISJ, SEJ, JPIM) and Taylor & Francis (JMIS, EJIS). The library's OpenAthens
sign-in carries over, so there's no second sign-in. Crossref lists the articles; the publisher serves only each article
page and its PDF, 20-40 s apart, at most 100 a day per publisher (counted apart from EBSCO's 150). `hourly.sh` runs
EBSCO and each publisher side by side. Queues are in `~/.config/jarvis/publishers.json` under `queues.<publisher>`:
add a journal by ISSN. Another publisher is one folder with a `source.toml` (its article-page and PDF URL patterns) under
`jarvis-brain/workspaces/ai-absorption/pipelines/01-collect/sources/`. It stops
on any challenge page, exactly like the EBSCO fetcher. Not yet covered: Research Policy (Elsevier), JAIS (AIS), SMR, CMR.

**Where the PDFs live (2026-12-15):** downloads land in `~/JARVIS-Research/licensed-pdfs/` only briefly. Each hour
`hourly.sh` copies them to Google Drive (`gdrive:JARVIS-Research/licensed-pdfs`, rclone remote on the byrddynasty.com
Workspace account, 5 TB). At :40 `com.jarvis.papers-to-orico` moves PDFs older than 3 h to
`/Volumes/ORICO/JARVIS-Research/licensed-pdfs/`, and at :55 `com.jarvis.papers-to-drive` mirrors ORICO to Drive.
Manifests and ledgers stay on the laptop (the downloaders read them to skip what they have). Both jobs run a pinned
rclone (`~/.local/share/jarvis/bin/rclone`) directly, because macOS blocks launchd jobs from external drives: that one
binary has Full Disk Access, nothing else. If ORICO is unplugged, PDFs wait on the laptop. To re-extract text from a
moved PDF, read it from ORICO. The rclone remote uses rclone's shared Google client ID, which Google is retiring;
if uploads start failing, the fix is Terry's own OAuth client ID (rclone.org/drive/#making-your-own-client-id).

## Tier 3: openly licensed development evaluations (2026-12-15)

Cards from library journal texts are internal-only. `infra/laptop/tier3-collect.py` gathers evaluations of
digital and AI programs in developing countries whose license allows commercial use, so their cards can go
into paid proposal work with attribution. Sources: the World Bank Documents & Reports API (Policy Research
Working Papers, text from the Bank's own .txt) and CC BY / CC0 studies found through OpenAlex. The license
is always read from OpenAlex's location record (the World Bank's Open Knowledge Repository lists PRWPs as
cc-by), never assumed; no commercial license means not collected. **Not used:** 3ie's portal (its terms bar
commercial use of 3ie material), J-PAL (no license stated), IEG's site (Cloudflare challenge). Steps:
`discover` (keyword rules: method + digital/AI + developing country) → `screen` (Claude scores each abstract
for relevance, rigor, venue) → `fetch --top N` → `evidence-cards.py extract <ids>`. Data in
`jarvis-brain/raw/research/tier3/`. Commercial-eligible cards carry an `attribution` line for the CC BY credit.

## Research workspace (2026-12-16)

The research pipeline's instructions and judgment calls live as plain files in
`jarvis-brain/workspaces/ai-absorption/` (read its `START-HERE.md`), not in Python. `evidence-cards.py`,
`tier3-collect.py` and `publisher-fetch.py` read their prompts, the design-strength tiers and each
publisher's link patterns from there. Change *how* the research is judged by editing those files; license
rules and download limits stay in code (`opinions/licensing.md` lists them). A new publisher is a new folder
under `pipelines/01-collect/sources/` with a `source.toml`.

Concept pages for learners (one per ontology construct) come from `concept-pages.py`: `build`, then
`check` (Codex), then `revise` (Claude fixes or answers each flag), then `check` again. They land in the
workspace's `library/concepts/`; how they're made is in `pipelines/05-concepts/CONTEXT.md`.


Grant proposals come from `grant-pipeline.py` (`new`, `run <slug> 01..04`, `check`, `final`, `status`). The stage
contracts are in the workspace's `pipelines/grant/`; each proposal's folder is `grants/<slug>/`. Stage 02 won't
run until Terry sets `approved: true` in `01-requirements.md` (`--unapproved` for trials). Nothing is submitted
by the script; Terry submits through the funder's portal.

## Research lenses: one scholar's papers (2026-12-20)

A lens is built from one scholar's published work (`jarvis-brain/workspaces/lenses/START-HERE.md`; the scholars
are named only in the brain). `lens-works.py <slug>` lists every work from OpenAlex and marks what we hold and
how each missing one can be fetched. `lens-works.py <slug> queue` puts the library papers at the front of the
queues, tagged `"lens": "<slug>"`. For EBSCO it is one entry, `{"author": "<surname>", "first": "<regex>",
"code": "LENS/<slug>", "skip_sources": "<regex>"}`: a single author search across every journal EBSCO carries
(`ebsco-fetch.py author <surname> --code LENS/<slug> --dry-run` shows what it would get), skipping namesakes,
conference abstracts, journals a publisher queue covers, and any DOI another manifest already has. PDFs land flat
in `licensed-pdfs/LENS/<slug>/`, text in `raw/research/journals/LENS/<slug>/`. For a publisher it is one entry per
journal with the exact years (`"years": "1989,1991,2001-2003"`; both fetchers take lists now) and
`"author": "<regex>"`. EBSCO has no PDF for AMR and AMJ before about 2005, nor for most of Management Science
before 2005, QJE, REStat or CACM: it only links out, so those are JSTOR-by-hand candidates. The hourly job fetches them at its usual pace and caps; rerunning
`queue` replaces that lens's entries. `lens-works.py <slug> open` downloads the free legal copies, one at a time,
to `~/JARVIS-Research/open-pdfs/lenses/<slug>/` and writes text to `jarvis-brain/raw/research/lenses/<slug>/fulltext/`.
Many sites refuse a script for their free copies, so `lens-works.py <slug> browser` gets the rest through the
dedicated Chrome window: it opens the paper's page, takes the PDF the page itself offers (its `citation_pdf_url`
tag), and has the page fetch it, 8-15 s between papers. A site that shows a challenge page (SSRN and SAGE do) is
left alone for the rest of the run. Run `lens-works.py <slug>` again afterwards to refresh the held/missing marks. OpenAlex needs a key for cursor
paging, so the script pages by number.

**Lens papers by hand (2026-12-21):** for the core papers no fetcher reaches, each lens has a click list `~/.config/jarvis/lens-<slug>.json` (items filed under code `LENS/<slug>`, most cited first). `jstor-file.py page --list lens-<slug>` writes `licensed-pdfs/by-hand/lens-<slug>.html`; after Terry downloads, `jstor-file.py file --list lens-<slug>` files them and `lens-works.py <slug>` then counts them as held (matched by DOI).

**Sign-in check (2026-12-22):** `ebsco-fetch.py status` and the hourly run now count the window as signed in only if a one-result search works. Before, an expired session still showed the library's name, searches came back 401, the run exited without a message and skipped text extraction. A refused search now sends the usual "sign-in has expired" alert, and the alert can repeat if the session expires twice in a day.

**One-click re-sign-in (2026-12-22, Terry's OK):** when the hourly run finds the EBSCO window signed out, it clicks "Sign in to your institution" once before alerting. The library's single sign-on is usually still good, so the click alone signs back in. It never types: if a password or code field appears it stops and sends the usual alert. Each attempt is logged as `sign-in: ...` in `ebsco.log`. Not yet seen working on a real expiry.

**Lens talks and interviews (2026-12-22):** `lens-talks.py <slug|all> find` searches YouTube for the scholar's name (and any `aka` in lens.toml) with eleven terms such as interview, lecture and keynote, keeps videos of 8 minutes to 3 hours that name them, and writes `raw/research/lenses/<slug>/talks.jsonl` plus `workspaces/lenses/<slug>/TALKS.md`. Named in the title = use; named only in the description = maybe. `talks_skip` and `talks_add` in lens.toml record the picks (commentary by others, namesakes and recuts out; untitled appearances in). `fetch` transcribes the picks with local whisper (same path as `yt-transcribe.py`) into `raw/research/lenses/<slug>/talks/<video id>.md`, 15 to 30 seconds apart, and stops if YouTube refuses.

## Lens move cards (stage 3)

`lens-moves.py <slug> todo [--top N]` lists the held works that still need a move card, most cited first,
with the text file to read and the card file to write. `status` gives the counts; `check` flags cards that
miss a heading or carry too few page pointers. The template and rules are in the brain
(`workspaces/lenses/MOVE-CARD.md`). Works under `holdout` in lens.toml are never listed: they stay unseen
for the stage 5 test. Texts under 6,000 characters are left out (usually a scanned PDF with no text layer).

Talks get a shorter note, not a card: `lens-moves.py <slug> talk-todo` lists the transcripts without a note,
`talk-status` counts them, and `talk-check` flags notes that miss a heading or whose anchors (five to ten
words copied from the transcript, written `("exact words")`) are not in the transcript. Template:
`workspaces/lenses/TALK-NOTE.md`; notes land in `workspaces/lenses/<slug>/talk-notes/<video id>.md`.

Stage 4: `lens-moves.py <slug> lens-check` checks `<slug>/LENS.md`: every bullet cites a real move card
(`[1989-W123]`) or talk note (`[t:<video id>]`), no held-back work is cited, all headings are present.
Format: `workspaces/lenses/LENS-FORMAT.md`.
