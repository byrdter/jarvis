#!/usr/bin/env python3
"""List every MIS Quarterly article with the section it was published in (Research Articles, Theory and
Review Articles, Research Notes, ...), read from the issue pages on misq.umn.edu through the EBSCO Chrome
window (port 9333). EBSCO doesn't record MISQ's sections, so this is how "only the theory papers" is decided.
Reads one issue page every 15-30 s and stops on any challenge page.

    python3 -P misq-sections.py 2000 2026      # writes jarvis-brain/raw/research/journals/MISQ/sections.jsonl
"""
import json, random, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path.home() / "code/jarvis-brain/raw/research/journals/MISQ/sections.jsonl"
JS = """() => {
  const rows = []; let sec = null;
  document.querySelectorAll('#ContentColumn h2.act-header, #ContentColumn h3.item-title').forEach(el => {
    if (el.tagName === 'H2') { sec = el.innerText.trim(); return; }
    const a = el.querySelector('a'); const wrap = el.closest('.al-article-items');
    const au = wrap ? [...wrap.querySelectorAll('.al-authors-list .wi-fullname')].map(x => x.innerText.trim()) : [];
    rows.push({section: sec, title: a.innerText.replace(/\\s+/g,' ').trim(), url: a.href, authors: au});
  });
  return rows;
}"""

def main(y0, y1):
    done = set()
    if OUT.exists():
        done = {(r["volume"], r["issue"]) for r in map(json.loads, open(OUT))}
    with sync_playwright() as p:
        pg = p.chromium.connect_over_cdp("http://127.0.0.1:9333").contexts[0].new_page()
        for year in range(y0, y1 + 1):
            vol = year - 1976
            for iss in range(1, 5):
                if (vol, iss) in done:
                    continue
                pg.goto(f"https://misq.umn.edu/misq/issue/{vol}/{iss}", wait_until="domcontentloaded", timeout=90000)
                pg.wait_for_timeout(3000)
                if "Volume" not in pg.title():
                    sys.exit(f"Stopped at {vol}/{iss}: page title {pg.title()!r} (challenge page or missing issue)")
                rows = pg.evaluate(JS)
                with open(OUT, "a") as f:
                    for r in rows:
                        parts = r["url"].split("/misq/article/")[1].split("/")
                        r.update(year=year, volume=vol, issue=iss, page=parts[2])
                        f.write(json.dumps(r) + "\n")
                secs = {}
                for r in rows:
                    secs[r["section"]] = secs.get(r["section"], 0) + 1
                print(f"{year} {vol}/{iss}: {len(rows)} articles {secs}", flush=True)
                time.sleep(random.uniform(15, 30))
        pg.close()

if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
