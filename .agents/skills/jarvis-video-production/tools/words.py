#!/usr/bin/env python3
"""words.py: stage 03 of the video workspace. Time every spoken word.

    python3 words.py <video-folder>          # e.g. ~/code/jarvis-brain/workspaces/video/videos/first-job
    python3 words.py --media cut.mp4 --script script.md --out DIR

Reads  02_take/cut.mp4 and 01_script/script.md
Writes 03_words/words.json      [{"w": "Anthropic", "start": 12.34, "end": 12.91}, ...]
       03_words/transcript.md   one sentence per line, each with its start time
       03_words/flags.md        where the recording differs from the script, and speaking rate per chapter

HOW THE TIMES ARE MADE (measured 2026-12-16, see the workspace's _tools/README.md)
  whisper.cpp's per-word times (-ml 1) are 0.5 to 2 s off and put words inside the silence before
  them. Its DTW token times (-dtw, needs flash attention off) are far better. Two corrections:
    1. the first word after a pause starts exactly where speech resumes (measured from the audio);
    2. every other word gets a fixed shift (--shift, default -0.15 s).
  Measured: words after a pause exact; other words median error about 0.15 s.
"""
import argparse, difflib, json, os, platform, re, shutil, statistics, struct, subprocess, sys, wave
from pathlib import Path

MODEL = os.path.expanduser("~/.whisper-models/ggml-large-v3-turbo.bin")


def die(msg):
    sys.exit(f"[words] {msg}")


# ---------- audio ----------
def extract_wav(media, wav):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(media), "-vn", "-ar", "16000", "-ac", "1",
                    str(wav)], check=True)


def rms_frames(wav, hop=0.01):
    w = wave.open(str(wav)); sr = w.getframerate(); raw = w.readframes(w.getnframes())
    a = struct.unpack(f"<{len(raw) // 2}h", raw); n = int(sr * hop)
    return [(sum(v * v for v in a[i:i + n]) / max(1, len(a[i:i + n]))) ** .5 for i in range(0, len(a), n)]


def find_pauses(rms, hop=0.01, min_pause=0.25):
    s = sorted(rms); floor = s[len(s) // 10]; peak = s[int(len(s) * .95)]
    thr = max(floor * 4, peak * 0.04, 50)
    out, i = [], 0
    while i < len(rms):
        if rms[i] < thr:
            j = i
            while j < len(rms) and rms[j] < thr:
                j += 1
            if (j - i) * hop >= min_pause:
                out.append((round(i * hop, 2), round(j * hop, 2)))
            i = j
        else:
            i += 1
    return out


# ---------- whisper ----------
def transcribe(wav, model, outbase):
    if not shutil.which("whisper-cli"):
        die("whisper-cli is not installed (brew install whisper-cpp)")
    if not os.path.exists(model):
        die(f"model missing: {model} (see the workspace's _tools/README.md)")
    # The Metal GPU path decodes garbage on the Intel MacBook; on Apple silicon it's correct and 16x faster.
    gpu_off = ["-ng"] if platform.machine() == "x86_64" else []
    cmd = ["whisper-cli", "-m", model, "-f", str(wav), "-l", "en", "-ojf", "-of", str(outbase),
           "-dtw", "large.v3.turbo", "-nfa", "-t", str(os.cpu_count() or 4), *gpu_off]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        die("whisper-cli failed:\n" + r.stderr[-2000:])
    return json.load(open(str(outbase) + ".json"))


def tokens_to_words(data):
    """Join whisper tokens into words. A token that doesn't start with a space continues the word."""
    words = []
    for seg in data["transcription"]:
        for t in seg.get("tokens", []):
            x = t["text"]
            if x.startswith("[_") or not x.strip():
                continue
            td = t.get("t_dtw", -1)
            if td is None or td < 0:
                die("whisper returned no DTW times (is flash attention on?)")
            if x.startswith(" ") or not words:
                words.append({"w": x.strip(), "t": td / 100})
            else:
                words[-1]["w"] += x
    return words


def time_words(words, pauses, shift, total):
    """Turn DTW times into start/end: snap post-pause words to the speech onset, shift the rest."""
    out = []
    for i, w in enumerate(words):
        t = w["t"]
        start = t + shift
        for a, b in pauses:
            if t < a - 0.15 or t > b + 0.6:
                continue
            ends_sentence = re.search(r"[.?!,;:]$", w["w"])
            if t < (a + b) / 2 or ends_sentence:
                # its time drifted to (or into) the pause, but it is spoken before it
                start = min(start, a - 0.25)
            elif i == 0 or words[i - 1]["t"] < (a + b) / 2:
                # the first word after the pause: it starts exactly where speech resumes
                start = b
            break
        if out and start < out[-1]["start"] + 0.04:
            start = out[-1]["start"] + 0.04
        out.append({"w": w["w"], "start": round(max(0.0, start), 2)})
    for i, w in enumerate(out):
        nxt = out[i + 1]["start"] if i + 1 < len(out) else min(total, w["start"] + 0.6)
        end = nxt
        for a, b in pauses:  # a word ends where the following pause begins
            if w["start"] < a < nxt:
                end = a
                break
        w["end"] = round(max(end, w["start"] + 0.05), 2)
    return out


# ---------- script comparison ----------
NUMWORDS = {"zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6",
            "seven": "7", "eight": "8", "nine": "9", "ten": "10", "percent": "%"}


def norm(tok):
    t = tok.lower().replace("%", " percent")
    t = re.sub(r"(?<=\d)\.(?=\d)", "point", t); t = re.sub(r"[^a-z0-9 ]", "", t)
    return t.strip()


def script_words(script_path):
    """Spoken words of script.md, with the chapter each belongs to."""
    words, chapters, ch = [], [], None
    for line in open(script_path, encoding="utf-8"):
        s = line.strip()
        if s.startswith("## "):
            ch = s[3:].strip(); chapters.append(ch); continue
        if not s or s.startswith("#") or s.startswith(">") or s.startswith("<!--"):
            continue
        s = re.sub(r"\*\*\[\d+\]\*\*", "", s)           # line numbers from a record sheet
        s = re.sub(r"[*_`]", "", s)
        for tok in s.split():
            for part in norm(tok).split():
                words.append((part, ch))
    return words, chapters


def fmt(t):
    m, s = divmod(t, 60)
    return f"{int(m)}:{s:04.1f}"


def write_transcript(words, path):
    lines, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.?!]$", w["w"]) or len(cur) >= 40:
            lines.append(f"[{fmt(cur[0]['start'])}] " + " ".join(x["w"] for x in cur)); cur = []
    if cur:
        lines.append(f"[{fmt(cur[0]['start'])}] " + " ".join(x["w"] for x in cur))
    Path(path).write_text("# Transcript\n\nTimes are minutes:seconds into `02_take/cut.mp4`. Copy cue quotes "
                          "from here, exactly.\n\n" + "\n".join(lines) + "\n", encoding="utf-8")


def write_flags(words, script_path, path):
    out = ["# Flags: where the recording differs from the script", ""]
    if not script_path or not Path(script_path).exists():
        out.append("No script.md found, so nothing was compared.")
        Path(path).write_text("\n".join(out) + "\n", encoding="utf-8"); return 0
    sw, chapters = script_words(script_path)
    # spoken tokens, each remembering which word (and time) it came from
    spoken = []
    for i, w in enumerate(words):
        for part in norm(w["w"]).split():
            spoken.append((part, i))
    a = [NUMWORDS.get(t, t) for t, _ in sw]
    b = [NUMWORDS.get(t, t) for t, _ in spoken]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    meaning, numbers = [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        said = " ".join(t for t, _ in spoken[j1:j2]) or "(nothing)"
        wrote = " ".join(t for t, _ in sw[i1:i2]) or "(nothing)"
        k = spoken[min(j1, len(spoken) - 1)][1] if spoken else 0
        when = fmt(words[k]["start"]) if words else "?"
        line = f"- [{when}] script: \"{wrote}\" | said: \"{said}\""
        has_num = any(ch.isdigit() for ch in said + wrote)
        (numbers if has_num else meaning).append(line)
    out += [f"Matched {sum(n for *_, n in sm.get_matching_blocks())} of {len(a)} script words.", ""]
    out += ["## Changes in wording (read each; a change to a fact goes back to 01_script/facts.md)", ""]
    out += meaning or ["None."]
    out += ["", "## Numbers written differently (usually just digits vs words; check each)", ""]
    out += numbers or ["None."]
    # speaking rate per chapter: words whose script word belongs to the chapter
    rate = {}
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            ch = sw[blk.a + k][1]; wi = spoken[blk.b + k][1]
            rate.setdefault(ch, []).append(words[wi]["start"])
    out += ["", "## Speaking rate", "", "| Chapter | Starts | Words | Words a minute |", "|---|---|---|---|"]
    for ch in chapters or [None]:
        ts = rate.get(ch, [])
        if len(ts) > 10:
            mins = (max(ts) - min(ts)) / 60
            out.append(f"| {ch or '(whole video)'} | {fmt(min(ts))} | {len(ts)} | {len(ts) / mins:.0f} |")
    Path(path).write_text("\n".join(out) + "\n", encoding="utf-8")
    return len(meaning)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", nargs="?", help="the video's folder (videos/<slug>)")
    ap.add_argument("--media"); ap.add_argument("--script"); ap.add_argument("--out")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--shift", type=float, default=-0.15, help="seconds added to every word not after a pause")
    a = ap.parse_args()
    if a.video:
        v = Path(a.video).expanduser().resolve()
        media = Path(a.media) if a.media else v / "02_take" / "cut.mp4"
        script = Path(a.script) if a.script else v / "01_script" / "script.md"
        out = Path(a.out) if a.out else v / "03_words"
    else:
        if not (a.media and a.out):
            die("give a video folder, or --media and --out")
        media, script, out = Path(a.media), Path(a.script) if a.script else None, Path(a.out)
    if not media.exists():
        die(f"no recording at {media} (stage 02 makes it)")
    out.mkdir(parents=True, exist_ok=True)
    wav = out / "audio.wav"
    print(f"[words] audio from {media.name}"); extract_wav(media, wav)
    print("[words] transcribing (whisper large-v3-turbo, DTW word times)")
    data = transcribe(wav, a.model, out / "whisper")
    raw = tokens_to_words(data)
    rms = rms_frames(wav); total = len(rms) * 0.01
    pauses = find_pauses(rms)
    words = time_words(raw, pauses, a.shift, total)
    (out / "words.json").write_text(json.dumps(words, indent=0), encoding="utf-8")
    write_transcript(words, out / "transcript.md")
    n = write_flags(words, script, out / "flags.md")
    os.remove(wav)
    print(f"[words] {len(words)} words, {fmt(total)} long, {len(pauses)} pauses; {n} wording changes in flags.md")
    print(f"[words] wrote {out}/words.json, transcript.md, flags.md")


if __name__ == "__main__":
    main()
