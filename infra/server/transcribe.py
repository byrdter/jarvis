#!/home/jarvis/.local/share/jarvis/whisper-venv/bin/python
"""Transcribe a Telegram voice note (or any audio file) on the server, locally. Nothing leaves the machine.

    transcribe.py <audio file> [more files...]      # prints the text of each

Model: faster-whisper "small" (multilingual, so Spanish works too), int8 on the CPU. First run downloads it
(~480 MB) into ~/.cache/huggingface. Setup: infra/server/setup-whisper.sh. Override with WHISPER_MODEL.
"""
import os
import sys
import time

import av
import numpy as np
from faster_whisper import WhisperModel

MODEL = os.environ.get("WHISPER_MODEL", "small")


def decode(path: str) -> np.ndarray:
    """16 kHz mono float32. Our own decoder because faster-whisper 1.2.1 calls av.open(metadata_errors=...),
    which PyAV 15+ removed, and Python 3.14 has no wheels for the older PyAV (2026-12-27)."""
    resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
    chunks = []
    with av.open(path) as c:
        for frame in c.decode(audio=0):
            for f in resampler.resample(frame):
                chunks.append(f.to_ndarray().reshape(-1))
        for f in resampler.resample(None):
            chunks.append(f.to_ndarray().reshape(-1))
    return np.concatenate(chunks).astype(np.float32) / 32768.0 if chunks else np.zeros(0, np.float32)


def main(paths: list[str]) -> int:
    if not paths:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    model = WhisperModel(MODEL, device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 2)
    for p in paths:
        t = time.time()
        segments, info = model.transcribe(decode(p), beam_size=1, vad_filter=True)
        text = " ".join(s.text.strip() for s in segments).strip()
        if len(paths) > 1:
            print(f"== {os.path.basename(p)}")
        print(text or "(no speech found)")
        print(f"[{info.language}, {info.duration:.0f}s audio, {time.time() - t:.0f}s to transcribe]", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
