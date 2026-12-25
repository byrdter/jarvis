#!/usr/bin/env python3
"""Morning brief: once a day at BRIEF_HOUR local (10:00 by default, right after Terry's
exercise). Gathers overnight changes with plain code, then asks Claude to write the brief.
The timer fires every 15 min; this script sends once per local day, between BRIEF_HOUR and
BRIEF_HOUR+2 (so a reboot at 10:05 still gets the brief out)."""
import subprocess
import sys
from datetime import datetime, timedelta, timezone

from jarvis_jobs import (BRAIN, CFG, ENGINE, GOOGLE_READ, ask_claude, github_activity, log,
                         now_local, read_state, stage_prompt, tg_send, write_state)
from untrusted import RULE, fence, safe_links

JOB = "brief"


def git_log(repo, since: str) -> str:
    subprocess.run(["git", "-C", str(repo), "fetch", "-q"], capture_output=True, timeout=60)
    r = subprocess.run(["git", "-C", str(repo), "log", "origin/HEAD", f"--since={since}",
                        "--format=%h %an: %s"], capture_output=True, text=True, timeout=30)
    return r.stdout.strip() or "(no commits)"


def laptop_code_line() -> str | None:
    """One line when the laptop's copy of the engine is behind GitHub. The laptop never pulls code on its
    own (Terry, 2026-12-23: he decides what runs there); its hourly job writes `<sha> <dirty files>` to
    status/laptop-code.txt in the brain, and the brief compares that with origin/main here."""
    f = BRAIN / "status" / "laptop-code.txt"
    if not f.exists():
        return None
    try:
        sha, dirty = (f.read_text().split() + ["0"])[:2]
        subprocess.run(["git", "-C", str(ENGINE), "fetch", "-q"], capture_output=True, timeout=60)
        known = subprocess.run(["git", "-C", str(ENGINE), "cat-file", "-e", f"{sha}^{{commit}}"],
                               capture_output=True, timeout=10).returncode == 0
        if not known:
            return f"💻 Laptop code is on a commit GitHub doesn't have ({sha[:7]}): push it from the laptop."
        n = int(subprocess.run(["git", "-C", str(ENGINE), "rev-list", "--count", f"{sha}..origin/main"],
                               capture_output=True, text=True, timeout=10).stdout.strip() or 0)
    except Exception as e:
        log(JOB, f"laptop code check failed: {e}")
        return None
    if not n:
        return None
    note = f" (it has {dirty} unsaved file change(s), so check before pulling)" if dirty != "0" else ""
    return f"💻 Laptop code is {n} commit{'s' if n != 1 else ''} behind: run `git pull` in ~/code/jarvis when you're back{note}."


def send_watch_list() -> None:
    """New videos from the channels Terry follows, and research-watch stories, as a second message after the brief."""
    queue = read_state("watch-new", [])
    if not queue:
        return
    lines = [f"{v['id']} · {v['channel']}: {v['title']}\n{v['url']}" for v in queue]
    tg_send("📺 New from your channels and the research watch\n\n" + "\n\n".join(lines) +
            "\n\nReply 'keep 12' (any number above) to save one to the brain. The rest clear out in 7 days.")
    write_state("watch-new", [])


def main(force: bool) -> int:
    local = now_local()
    today = local.date().isoformat()
    state = read_state(JOB, {})
    hour = int(CFG["BRIEF_HOUR"])
    if not force and (state.get("last_sent") == today or not (hour <= local.hour < hour + 2)):
        return 0

    # "Overnight" = since the end of yesterday's active hours.
    since_local = (local - timedelta(days=1)).replace(hour=int(CFG["ACTIVE_END"]), minute=0,
                                                       second=0, microsecond=0)
    since = since_local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    try:
        gh = github_activity(since)
    except Exception as e:
        gh = [f"(GitHub check failed: {e})"]
    queued = read_state("brief-queue", [])
    additions = read_state("brain-additions", [])
    added_txt = "\n".join(f"- {a.get('action', 'updated')} [[{a.get('page')}]]: {a.get('what')} ({a.get('source', '')})"
                           for a in additions) or "(nothing added)"
    daily = sorted((BRAIN / "daily").glob("*.md"))[-2:]
    daily_txt = "\n\n".join(f"## {p.name}\n" + "\n".join(p.read_text().splitlines()[-40:])
                            for p in daily)

    prompt = stage_prompt(
        "04-brief", day=f"{local:%A, %B %-d}", tz=CFG["JARVIS_TZ"],
        mail_after=int(since_local.timestamp()), security_rule=RULE, since=since,
        engine_commits=git_log(ENGINE, since), brain_commits=git_log(BRAIN, since),
        github=fence("github", chr(10).join(gh)), queued=fence("queued", chr(10).join(queued)),
        wiki_additions=fence("wiki-additions", added_txt), daily_logs=daily_txt)
    text = ask_claude(prompt, extra=["--allowedTools", GOOGLE_READ])
    # Links may come only from code-built data (GitHub, curated wiki sources) or a meeting host.
    # A link inside an email or a queued item stays in Gmail: JARVIS never relays it.
    text, removed = safe_links(text, "\n".join([*gh, added_txt]))
    if removed:
        log(JOB, f"LINK GUARD removed {len(removed)} link(s) not in the data: {', '.join(removed)[:300]}")
    if line := laptop_code_line():
        text += "\n\n" + line
    tg_send(text)
    send_watch_list()
    write_state(JOB, {"last_sent": today})
    write_state("brief-queue", [])
    write_state("brain-additions", [])
    log(JOB, f"sent brief for {today} ({len(text)} chars)")
    return 0


if __name__ == "__main__":
    sys.exit(main(force="--force" in sys.argv))
