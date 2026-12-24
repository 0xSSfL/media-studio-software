#!/usr/bin/env python3
"""Generate per-line temporary voice stems with existing built-in TTS.
Skips existing stems; delete a stem to regenerate it. ElevenLabs later:
replace voice/<id>-<speaker>.mp3 files, keep names."""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from lines import LINES, VOICES
HERE = Path(__file__).resolve().parent
OUT = HERE / "voice"; OUT.mkdir(exist_ok=True)

def one(line):
    lid, spk, text, *_ = line
    dst = OUT / f"{lid}-{spk}.mp3"
    if dst.exists() and dst.stat().st_size > 2000:
        return f"skip {dst.name}"
    vid, speed, _ = VOICES[spk]
    r = subprocess.run([os.environ.get("HOUMA_TTS_BIN", "/opt/hatch/bin/tts"), "speak", "--voice", vid,
                        "--language", "ar", "--speed", str(speed),
                        "--text", text, "--output", str(dst)],
                       capture_output=True, text=True, timeout=180)
    if r.returncode or not dst.exists():
        return f"FAIL {dst.name}: {r.stderr[-200:]}"
    return f"ok {dst.name} {dst.stat().st_size}"

if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex:
        for msg in ex.map(one, LINES):
            print(msg, flush=True)
