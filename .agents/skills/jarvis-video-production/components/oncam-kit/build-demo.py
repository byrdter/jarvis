#!/usr/bin/env python3
"""build-demo.py: the kit's regression test. One short demo scene per piece, built with the same page
tools/scene.py builds for a real chapter (frame, rail, chapter card, captions, slot).

    python3 build-demo.py                 # write demo/scenes/<piece>/ from examples/<piece>.html
    python3 build-demo.py --render        # ... and render each one, ONE AT A TIME (concurrent renders hang)
    python3 build-demo.py --gate          # run the four scene gates on every demo -> demo/gates.md (exit 1 on a fail)
    python3 build-demo.py --sheet         # demo/contact-sheet.jpg: every piece on one page
    python3 build-demo.py --all [--only flow]

Each examples/<piece>.html is a real cue graphic file (what goes in 05_scene/graphics/<cue id>.html). Its first
line says how to demo it:  <!-- demo: {"layout":"CORNER","title":"...","say":"the words Terry would speak"} -->
The spoken words get made-up timings here, so the captions run and every `on: "spoken words"` has something to
find. There is no footage in a demo: the camera box holds a still stand-in clip.

The gates are the ones the skill's AGENTS.md lists under "Check a scene before Terry sees it".
"""
import argparse, importlib.util, json, os, re, shutil, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent.parent / "tools"
DEMO = HERE / "demo"
ORDER = ["folder-tree", "screen", "screen-recording", "card", "before-after", "list-tracker", "flow", "chips", "strike",
         "timeline", "dot-grid", "ghosts"]

spec = importlib.util.spec_from_file_location("scene", TOOLS / "scene.py")
scene = importlib.util.module_from_spec(spec); spec.loader.exec_module(scene)


def load(piece):
    text = (HERE / "examples" / f"{piece}.html").read_text(encoding="utf-8")
    m = re.match(r"<!-- demo: (\{.*?\}) -->\n", text)
    if not m:
        sys.exit(f"[demo] examples/{piece}.html must start with <!-- demo: {{...}} -->")
    return json.loads(m.group(1)), text[m.end():]


def speak(say, t=2.4):
    """Made-up word times: about 2.7 words a second, a pause after each sentence."""
    words = []
    for w in say.split():
        d = 0.16 + 0.045 * len(re.sub(r"\W", "", w))
        words.append({"w": w, "start": round(t, 2), "end": round(t + d, 2)})
        t += d + 0.05 + (0.55 if re.search(r"[.?!]$", w) else 0.22 if w.endswith(",") else 0)
    return words, round(t + 1.6, 1)


def standin():
    """A still, silent stand-in for Terry's footage (made once; video files are not kept in git). It does not
    move, so it adds nothing to the motion gate: what passes here passes on the piece's own motion and captions."""
    out = DEMO / "assets" / "standin.mp4"
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    text = ("drawtext=fontfile=/System/Library/Fonts/Supplemental/Arial Bold.ttf:text='TERRY ON CAMERA':"
            "fontcolor=0xf3ead8:fontsize=54:x=(w-text_w)/2:y=(h-text_h)/2")
    for vf in (text, "null"):
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x22365a:s=1280x720:r=30",
                            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "30", "-vf", vf,
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(out)])
        if r.returncode == 0:
            return out
    sys.exit("[demo] could not make the stand-in footage")


def test_recording():
    """A moving test pattern with a running clock: stands in for a screen recording (made once, not kept in git)."""
    out = DEMO / "assets" / "test-recording.mp4"
    if not out.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30", "-t", "30",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out)], check=True)
    return out


def capture():
    """The real page the screen demos use. Pictures are not kept in git, so capture it again when it is missing."""
    png = DEMO / "assets" / "arxiv-1706.03762.png"
    if not png.exists():
        subprocess.run([sys.executable, str(TOOLS / "capture-page.py"), "https://arxiv.org/abs/1706.03762", str(png),
                        "--select", "title=h1.title", "--select", "abstract=blockquote.abstract",
                        "--select", "authors=div.authors", "--select", "dateline=div.dateline",
                        "--select", "cite=td.tablecell.arxivid"], check=True)
        print("[demo] captured the page again: if it has changed, copy the new rects from the .json into examples/screen.html")


def build(pieces):
    capture()
    chapters = [{"id": str(i + 1), "title": load(p)[0]["title"]} for i, p in enumerate(ORDER)]
    for p in pieces:
        meta, frag = load(p)
        words, dur = speak(meta["say"])
        d = DEMO / "scenes" / p
        (d / "assets").mkdir(parents=True, exist_ok=True)
        for a in sorted((DEMO / "assets").glob("*.png")):
            scene.link_media(a, d / "assets" / a.name)
        scene.link_media(standin(), d / "assets" / "cut.mp4")
        if "test-recording.mp4" in frag:
            scene.link_media(test_recording(), d / "assets" / "test-recording.mp4")
        F = {"chapters": chapters, "now": ORDER.index(p), "dur": dur,
             "cues": [{"id": "1", "layout": meta["layout"], "start": 0, "end": dur, "desc": meta["title"]}],
             "caps": scene.caption_groups(words, 0, dur)}
        slot = f'<div class="slot" id="slot-1">{scene.fill_times(frag, 0, dur)}</div>'
        cam = scene.FOOTAGE.format(dur=dur, mstart=0)
        (d / "hyperframes.json").write_text(json.dumps({"width": 1920, "height": 1080, "fps": 30, "duration": dur}))
        (d / "index.html").write_text(scene.page(f"oncam-kit demo · {meta['title']}", dur, [slot], F, cam), encoding="utf-8")
        print(f"[demo] {p}: {dur} s, {meta['layout']}")


def mp4(p):
    return DEMO / "scenes" / p / "renders" / f"{p}.mp4"


def render(pieces):
    for p in pieces:                                  # one at a time, never concurrently
        mp4(p).parent.mkdir(exist_ok=True)
        print(f"[demo] rendering {p}", flush=True)
        r = subprocess.run(["hyperframes", "render", str(DEMO / "scenes" / p), "-o", str(mp4(p)), "-q", "draft", "--quiet"])
        if r.returncode:
            sys.exit(f"[demo] render failed: {p}")


def gate(pieces):
    strip = lambda t: re.sub(r"\x1b\[[0-9;]*m", "", t)
    rows, logs, bad = [], [], False
    for p in pieces:
        d = DEMO / "scenes" / p
        res = {}
        # 1 determinism, static holds, white frames
        r = subprocess.run([sys.executable, str(TOOLS / "scene-validator.py"), str(DEMO), "--scenes-glob", f"scenes/{p}",
                            "--render-dir", str(DEMO / "scenes"), "--frames"], capture_output=True, text=True)
        out1 = strip(r.stdout + r.stderr); res["validator"] = r.returncode == 0 and "ALL CLEAN" in out1
        # 2 text overlap and overflow
        r = subprocess.run(["hyperframes", "layout", str(d), "--at-transitions", "--json"], capture_output=True, text=True)
        try:
            J = json.loads(r.stdout[r.stdout.index("{"):])
            issues = J.get("issues", [])
            errs = [i for i in issues if i.get("severity") == "error"]
            out2 = f"{len(errs)} errors, {len(issues) - len(errs)} warnings\n" + "\n".join(
                f"  {i.get('severity')} {i.get('code')} {i.get('selector', '')} @{i.get('time', '')}: {i.get('message', '')}"[:260] for i in issues[:12])
            res["layout"] = not errs
        except ValueError:
            out2, res["layout"] = "could not read the layout report:\n" + strip(r.stdout + r.stderr)[-800:], False
        # 3 motion density, static holds, bed
        r = subprocess.run([sys.executable, str(TOOLS / "motion-scan.py"), str(mp4(p))], capture_output=True, text=True)
        out3 = strip(r.stdout + r.stderr); res["motion"] = "all checks pass" in out3
        # 4 black or blown-out frames
        r = subprocess.run([sys.executable, str(TOOLS / "deadspace-scan.py"), str(mp4(p))], capture_output=True, text=True)
        out4 = strip(r.stdout + r.stderr); res["deadspace"] = r.returncode == 0
        ok = all(res.values()); bad |= not ok
        rows.append(f"| {p} | " + " | ".join("PASS" if res[k] else "**FAIL**" for k in ("validator", "layout", "motion", "deadspace")) + " |")
        logs += [f"## {p}", "", "```", "scene-validator: " + out1.strip()[-700:], "", "layout: " + out2.strip(), "",
                 "motion-scan: " + out3.strip()[-700:], "", "deadspace-scan: " + out4.strip()[-300:], "```", ""]
        print(rows[-1], flush=True)
    head = ["# oncam-kit demo gates", "", f"Run by `build-demo.py --gate`. Result: {'FAILED' if bad else 'all pass'}.", "",
            "| piece | scene-validator --frames | hyperframes layout | motion-scan | deadspace-scan |", "|---|---|---|---|---|"]
    text = "\n".join(head + rows + [""] + logs) + "\n"
    (DEMO / "gates.md").write_text(text.replace(str(HERE) + "/", "").replace(str(Path.home()), "~"), encoding="utf-8")
    print(f"[demo] gates {'FAILED' if bad else 'passed'}: {DEMO / 'gates.md'}")
    return not bad


def font(size, bold=False):
    for f in (["/System/Library/Fonts/Supplemental/Arial Bold.ttf"] if bold else []) + ["/System/Library/Fonts/Supplemental/Arial.ttf"]:
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def sheet(pieces):
    """Two frames per piece (midway, and near the end), all on one page."""
    TW, TH, PAD, LAB = 800, 450, 20, 64
    cells = []
    tmp = DEMO / ".sheet"; tmp.mkdir(exist_ok=True)
    for p in pieces:
        meta, _ = load(p)
        dur = json.loads((DEMO / "scenes" / p / "hyperframes.json").read_text())["duration"]
        for k, t in enumerate((2.4 + (dur - 4.0) * 0.5, dur - 1.2)):
            f = tmp / f"{p}-{k}.png"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(mp4(p)), "-frames:v", "1",
                            "-vf", f"scale={TW}:{TH}", str(f)], check=True)
            cells.append((f, f"{meta['title']}  ·  {meta['layout']}", "partway" if k == 0 else "finished"))
    cols = 4
    rows = (len(cells) + cols - 1) // cols
    W, H = cols * (TW + PAD) + PAD, 90 + rows * (TH + LAB + PAD)
    img = Image.new("RGB", (W, H), (15, 26, 43)); d = ImageDraw.Draw(img)
    d.text((PAD, 24), "oncam-kit: every piece, partway and finished (draft look: navy, cream, gold)", font=font(40, True), fill=(243, 234, 216))
    for i, (f, name, state) in enumerate(cells):
        x, y = PAD + (i % cols) * (TW + PAD), 90 + (i // cols) * (TH + LAB + PAD)
        img.paste(Image.open(f).convert("RGB"), (x, y))
        d.text((x, y + TH + 10), name, font=font(28, True), fill=(224, 164, 58))
        d.text((x + TW - 130, y + TH + 12), state, font=font(24), fill=(243, 234, 216))
    out = DEMO / "contact-sheet.jpg"
    img.save(out, quality=88); shutil.rmtree(tmp)
    print(f"[demo] {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("render", "gate", "sheet", "all"):
        ap.add_argument("--" + f, action="store_true")
    ap.add_argument("--only", action="append", help="one piece (repeatable)")
    a = ap.parse_args()
    pieces = a.only or ORDER
    build(pieces)
    if a.render or a.all:
        render(pieces)
    ok = gate(pieces) if (a.gate or a.all) else True
    if a.sheet or a.all:
        sheet(pieces)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
