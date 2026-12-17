"""Shared helpers for JARVIS's scheduled jobs on the server.

Timers fire on UTC; each job decides for itself whether it's time to act, using Terry's
local time zone (JARVIS_TZ in ~/.config/jarvis/jobs.env, default Europe/Madrid). Traveling
means changing that one line, not every timer.
"""
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

HOME = Path.home()
STATE = HOME / ".local/state/jarvis"
STATE.mkdir(parents=True, exist_ok=True)
TG_DIR = HOME / ".claude/channels/telegram"
BRAIN = Path(os.environ.get("JARVIS_BRAIN", HOME / "code/jarvis-brain"))
ENGINE = HOME / "code/jarvis"
CLAUDE = str(HOME / ".local/bin/claude")
# Collected items, one folder per day; outside git, expired after INBOX_DAYS. See collect.py.
INBOX = Path(os.environ.get("JARVIS_INBOX", HOME / ".local/share/jarvis/inbox"))
# New videos from channels Terry follows (the brain's 01-collect/sources.toml, group "watch"). Listed after the brief, never
# curated automatically; Terry replies "keep N" to save one. Expired after WATCH_DAYS.
WATCH = Path(os.environ.get("JARVIS_WATCH", HOME / ".local/share/jarvis/watch"))
# What each job tells the model lives in the brain as plain files Terry can read and edit:
# workspaces/daily-brain/stages/<stage>/. Guardrails (the security rule, which paths a job may
# change, link filtering) stay here in code.
STAGES = BRAIN / "workspaces/daily-brain/stages"


def stage_prompt(stage: str, file: str = "prompt.md", **slots) -> str:
    """The text of STAGES/<stage>/<file>, minus its final newline, with each {slot} filled in.
    The file's slots and the job's must match exactly, so a renamed or missing slot fails loudly
    instead of sending the model a half-filled prompt. Filled in one pass: a value that itself
    contains {braces} (an email, a log) is never filled again."""
    path = STAGES / stage / file
    text = path.read_text()
    text = text[:-1] if text.endswith("\n") else text
    found = set(re.findall(r"\{(\w+)\}", text))
    if found != set(slots):
        raise ValueError(f"{path}: the file has slots {sorted(found)}, the job fills {sorted(slots)}")
    return re.sub(r"\{(\w+)\}", lambda m: str(slots[m.group(1)]), text)


def load_config() -> dict:
    cfg = {"JARVIS_TZ": "Europe/Madrid", "ACTIVE_START": "10", "ACTIVE_END": "19",
           "BRIEF_HOUR": "10", "PREFLIGHT_HOUR": "9", "GITHUB_USER": "byrdter",
           "COLLECT_HOUR": "7", "INBOX_DAYS": "30", "REFLECT_HOUR": "3",
           "WATCH_DAYS": "7"}
    f = HOME / ".config/jarvis/jobs.env"
    if f.exists():
        for line in f.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                cfg[k.strip()] = v.strip()
    return cfg


CFG = load_config()


def now_local() -> datetime:
    return datetime.now(ZoneInfo(CFG["JARVIS_TZ"]))


DRY = os.environ.get("JARVIS_DRY") == "1"  # test runs: print instead of sending, keep state as is


def log(job: str, msg: str) -> None:
    line = f"{datetime.now().isoformat(timespec='seconds')} [{job}]{' [dry]' if DRY else ''} {msg}"
    print(line, file=sys.stderr)
    with open(STATE / "jobs.log", "a") as fh:
        fh.write(line + "\n")


def read_state(name: str, default=None):
    p = STATE / f"{name}.json"
    return json.loads(p.read_text()) if p.exists() else default


def write_state(name: str, value) -> None:
    if DRY:
        print(f"[dry] would save state {name}: {json.dumps(value)[:300]}")
        return
    (STATE / f"{name}.json").write_text(json.dumps(value, indent=2))


def tg_send(text: str) -> None:
    """Send a message to Terry through the bot API. Sending doesn't conflict with the chat poller."""
    if DRY:
        print(f"[dry] would send to Telegram:\n{text}\n")
        return
    token = ""
    for line in (TG_DIR / ".env").read_text().splitlines():
        if line.startswith("TELEGRAM_BOT_TOKEN="):
            token = line.split("=", 1)[1].strip()
    chat = json.loads((TG_DIR / "access.json").read_text())["allowFrom"][0]
    for i in range(0, len(text), 4000):
        data = urllib.parse.urlencode({"chat_id": chat, "text": text[i:i + 4000],
                                       "disable_web_page_preview": "true"}).encode()
        urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data, timeout=30).read()


def ask_claude(prompt: str, timeout: int = 600, extra: list[str] | None = None) -> str:
    """Run Claude headless in the engine repo, so the brain loads via the SessionStart hook.
    `extra` adds CLI flags (e.g. edit permissions for the curator)."""
    # CLAUDE_INVOKED_BY: the memory hooks skip JARVIS's own job sessions (recursion guard), and
    # --no-session-persistence keeps them out of the transcripts the nightly flush sweeps.
    env = dict(os.environ, PATH=f"{HOME}/.local/bin:{HOME}/.bun/bin:{os.environ.get('PATH', '')}",
               CLAUDE_INVOKED_BY=os.environ.get("CLAUDE_INVOKED_BY", "jarvis-job"))
    # NEVER load the Telegram plugin here: a new plugin instance SIGTERMs the running poller
    # (bot.pid), which silently deafens the chat session. Learned 2026-11-15.
    no_tg = json.dumps({"enabledPlugins": {"telegram@claude-plugins-official": False}})
    r = subprocess.run([CLAUDE, "-p", prompt, "--settings", no_tg, "--no-session-persistence",
                        *(extra or [])], cwd=ENGINE,
                       capture_output=True, text=True,
                       timeout=timeout, env=env)
    if r.returncode != 0:
        raise RuntimeError(f"claude -p failed ({r.returncode}): {r.stderr[-500:]}")
    return r.stdout.strip()


# Read-only Google tools for job sessions (claude.ai connectors on Terry's account). Sending,
# replying, deleting and calendar writes are also hard-blocked by .claude/hooks/guard.py.
GOOGLE_READ = ",".join([
    "mcp__claude_ai_Gmail__search_threads", "mcp__claude_ai_Gmail__get_thread",
    "mcp__claude_ai_Gmail__get_message", "mcp__claude_ai_Gmail__list_labels",
    "mcp__claude_ai_Google_Calendar__list_events", "mcp__claude_ai_Google_Calendar__list_calendars",
    "mcp__claude_ai_Google_Calendar__get_event",
])


def mail_and_calendar(since_utc: datetime, hours_ahead: int = 2) -> list[str]:
    """New person-to-Terry email since `since_utc` and events starting in the next few hours,
    one line each, keyed "mail:<thread>" / "cal:<event>@<start>" before the first " | " so the
    caller can de-duplicate. Raises on connector trouble so the caller can report it."""
    local = now_local()
    from untrusted import RULE  # local import: untrusted.py stays free of jarvis_jobs
    prompt = stage_prompt("05-heartbeat", "mail-check.md", security_rule=RULE,
                          now=f"{local:%Y-%m-%d %H:%M}", tz=CFG["JARVIS_TZ"],
                          mail_after=int(since_utc.timestamp()), hours_ahead=hours_ahead)
    raw = ask_claude(prompt, timeout=300, extra=["--allowedTools", GOOGLE_READ])
    data = json.loads(raw[raw.index("{"): raw.rindex("}") + 1])
    if data.get("error"):
        raise RuntimeError(data["error"])
    return [str(i) for i in data.get("items", [])]


def github_token() -> str:
    """Terry's `gh auth login` token on the server, if signed in (sees private repos)."""
    try:
        r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=15)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def github_activity(since_iso: str) -> list[str]:
    """Open issues/PRs on Terry's repos, updated since `since_iso`, by someone else.
    Private repos included when gh is signed in; otherwise public repos only."""
    user = CFG["GITHUB_USER"]
    q = f"user:{user} is:open updated:>{since_iso} -author:{user}"
    url = "https://api.github.com/search/issues?" + urllib.parse.urlencode({"q": q, "per_page": 20})
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "jarvis-heartbeat"}
    token = github_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        items = json.load(resp).get("items", [])
    out = []
    for it in items:
        kind = "PR" if "pull_request" in it else "Issue"
        repo = it["repository_url"].rsplit("/", 1)[-1]
        out.append(f"{kind} {repo}#{it['number']}: {it['title']} (by {it['user']['login']}, "
                   f"updated {it['updated_at']}) {it['html_url']}")
    return out
