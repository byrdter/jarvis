#!/usr/bin/env python3
"""Curate: read today's inbox and write what matters into the brain wiki, following
jarvis-brain/wiki/CURATION.md. Claude does the reading and writing (edit tools on the brain and
inbox only); this script guards the result and commits it.

Guards: anything changed outside wiki/ (or CURATION.md itself) is reverted, so the curator can never
touch SOUL/USER/MEMORY or the daily logs. The change list feeds the morning brief's "Added to the
brain" section.

Usage: curate.py [--day YYYY-MM-DD] [--no-commit]"""
import sys

from brain_edit import guarded_edit
from jarvis_jobs import BRAIN, INBOX, log, now_local, read_state, stage_prompt, write_state
from untrusted import RULE

JOB = "curate"


def main(argv) -> int:
    day = argv[argv.index("--day") + 1] if "--day" in argv else now_local().date().isoformat()
    day_dir = INBOX / day
    index = day_dir / "INDEX.md"
    # Transcripts the laptop added after their day was curated (see infra/laptop/yt-transcribe.py).
    # Claimed by renaming, so lines the laptop appends during this run wait for the next one.
    late_file, late_claim = INBOX / "late.md", INBOX / "late.processing.md"
    if late_file.exists() and not late_claim.exists():
        late_file.rename(late_claim)
    late = [l[2:].strip() for l in late_claim.read_text().splitlines()
            if l.startswith("- ")] if late_claim.exists() else []
    late = [l for l in dict.fromkeys(late) if not l.startswith(day + "/")]  # today's are in the index
    has_today = index.exists() and index.read_text().count("\n- ") > 0
    # Documents Terry dropped in ~/JARVIS-Library (see infra/laptop/ingest-library.py).
    library_list = BRAIN / "raw/sources/PENDING.md"
    library = [l[2:].strip() for l in library_list.read_text().splitlines()
               if l.startswith("- ")] if library_list.exists() else []
    if not has_today and not late and not library:
        log(JOB, f"nothing in the inbox for {day}")
        write_state(JOB, {"last_run": day, "changes": []})
        return 0

    rc = curate(argv, day, day_dir, index, late, library)
    if rc == 0:
        late_claim.unlink(missing_ok=True)
        if library:  # done with these; anything the laptop added meanwhile stays for next time
            rest = [l for l in library_list.read_text().splitlines()
                    if not (l.startswith("- ") and l[2:].strip() in library)]
            library_list.write_text("\n".join(rest).rstrip() + "\n")
    return rc


def curate(argv, day, day_dir, index, late, library) -> int:
    late_txt = ("\n   " + stage_prompt("02-curate", "late-transcripts.md") + "\n" +
                "\n".join(f"   - {INBOX / l}" for l in late)) if late else ""
    lib_txt = ("\n\n" + stage_prompt("02-curate", "library-documents.md") + "\n" +
               "\n".join(f"   - {BRAIN / l}" for l in library)) if library else ""
    prompt = stage_prompt("02-curate", security_rule=RULE, brain=BRAIN, index=index, day_dir=day_dir,
                          late_transcripts=late_txt, library_documents=lib_txt)

    result = guarded_edit(
        JOB, prompt, marker="CURATED", extra_dirs=[INBOX], commit="--no-commit" not in argv,
        allowed=lambda p: p.startswith("wiki/") and p != "wiki/CURATION.md",
        commit_msg=f"curate: {day}, wiki changes")
    ours, reverted = result["kept"], result["reverted"]

    # Queue for the brief (accumulates until the brief sends and clears it).
    pending = read_state("brain-additions", [])
    pending += [dict(c, day=day) for c in result.get("changes", [])]
    write_state("brain-additions", pending)
    write_state(JOB, {"last_run": day, "changes": result.get("changes", []),
                      "considered": result.get("considered"), "skipped_reason": result.get("skipped_reason"),
                      "error": result.get("error"),
                      "reverted": reverted})
    log(JOB, f"{day}: {len(result.get('changes', []))} wiki changes from "
             f"{result.get('considered', '?')} items read; files: {', '.join(ours) or 'none'}"
             + (f"; ERROR {result['error']}" if result.get("error") else ""))
    return 1 if result.get("error") else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
