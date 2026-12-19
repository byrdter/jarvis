#!/usr/bin/env python3
"""capture-page.py: capture a real public web page for Kit.screen, and measure the parts to outline.

    python3 capture-page.py URL out.png [--width 1280] [--scale 2] [--select NAME=CSS ...] [--wait 1.5]

Writes out.png (the whole page, top to bottom) and out.json next to it:
    {"src": "out.png", "url": ..., "captured": "2026-12-19", "size": [w, h], "rects": {"title": [x, y, w, h], ...}}
`size` and `rects` are in the picture's own pixels: paste them into Kit.screen's `size` and a mark's `rect`.
An outline's place always comes from this measurement, never from judging a picture by eye. A selector that
matches nothing is an error (exit 1), not a silent miss.

Uses the Chrome already on this Mac through Playwright. Public pages only: no sign-in, no cookies.
"""
import argparse, datetime, json, sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url"); ap.add_argument("out")
    ap.add_argument("--width", type=int, default=1280, help="browser width in CSS px (default 1280)")
    ap.add_argument("--scale", type=float, default=2, help="pixels per CSS px (default 2: sharp when zoomed in)")
    ap.add_argument("--select", action="append", default=[], metavar="NAME=CSS", help="a part to measure; repeat")
    ap.add_argument("--wait", type=float, default=1.5, help="seconds to let the page settle")
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    out = Path(a.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    rects, missing = {}, []
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        pg = b.new_page(viewport={"width": a.width, "height": 900}, device_scale_factor=a.scale)
        pg.goto(a.url, wait_until="networkidle", timeout=60000)
        pg.wait_for_timeout(int(a.wait * 1000))
        for s in a.select:
            name, _, css = s.partition("=")
            box = pg.locator(css).first.bounding_box() if pg.locator(css).count() else None
            if not box:
                missing.append(s); continue
            sy = pg.evaluate("window.scrollY")
            rects[name] = [round(box["x"] * a.scale), round((box["y"] + sy) * a.scale),
                           round(box["width"] * a.scale), round(box["height"] * a.scale)]
        pg.screenshot(path=str(out), full_page=True)
        h = pg.evaluate("document.documentElement.scrollHeight")
        b.close()
    if missing:
        sys.exit("[capture] nothing on the page matches: " + ", ".join(missing))
    meta = {"src": out.name, "url": a.url, "captured": datetime.date.today().isoformat(),
            "size": [round(a.width * a.scale), round(h * a.scale)], "rects": rects}
    out.with_suffix(".json").write_text(json.dumps(meta, indent=1) + "\n")
    print(f"[capture] {out} {meta['size'][0]}x{meta['size'][1]}; {len(rects)} parts measured -> {out.with_suffix('.json').name}")


if __name__ == "__main__":
    main()
