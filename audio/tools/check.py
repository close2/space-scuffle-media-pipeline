#!/usr/bin/env python3
"""Check every sound file of audio/ against the rules of docs/media/missing-audio.md of the game repository.

Usage: audio-venv/bin/python check.py      (exit status 1 when a file breaks a rule)
Rules: WAV 48 kHz 24 bit mono; peak at most -3 dBFS; the sound starts within 5 ms (some sample there within 40 dB of the
peak) and does not swell (within 16 dB; 26 dB for voices and for the click before the siege gun); ends in silence (last 5 ms at least 45 dB under the peak, last sample zero); no gap of silence before the end
longer than 0.12 s; length in the table's range; one manifest entry per file with all its fields.
"""
import json
import os
import re
import sys

import numpy as np
import soundfile as sf

from dsp import SR, loudness

AUDIO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
FIELDS = ("file", "tool", "prompt", "made", "source", "licence", "edits")
LENGTH = {"gauss_tracer": (0.15, 0.3), "railgun_siege": (0.9, 1.4), "plasma_bolt": (0.25, 0.5), "acid_spit": (0.25, 0.5),
          "claw_rake": (0.15, 0.35), "rocket_hit": (0.4, 0.8), "glass_shatter": (0.4, 0.8),
          "alert_base_attack": (0.8, 1.2), "ui_click": (0.03, 0.08), "select": (0.3, 0.8), "mix": (15, 25)}


def db(v):
    return 20 * np.log10(max(float(v), 1e-7))


def check(path):
    info = sf.info(path)
    x, _ = sf.read(path, always_2d=True)
    x = x[:, 0]
    name = os.path.basename(path)
    base = re.sub(r"_\d\d$", "", name[:-4])
    base = "select" if base.startswith("select") else base
    peak, sec = db(np.abs(x).max()), len(x) / SR
    n = int(0.005 * SR)
    start, end = db(np.abs(x[:n]).max()), db(np.abs(x[-n:]).max())
    loud = np.flatnonzero(np.abs(x) > 10 ** ((peak - 55) / 20))
    bad = []
    if (info.format, info.samplerate, info.subtype, info.channels) != ("WAV", SR, "PCM_24", 1):
        bad.append(f"format {info.format} {info.samplerate} {info.subtype} {info.channels} ch")
    if peak > -3:
        bad.append("peak")
    if start < peak - 40:
        bad.append("starts late")
    if base != "mix" and start < peak - (26 if base in ("select", "railgun_siege") else 16):
        bad.append("swells")
    if end > peak - 45 or x[-1] != 0:
        bad.append("end not silent")
    if base != "mix" and np.diff(loud).max() > 0.12 * SR:
        bad.append("gap")
    low, high = LENGTH.get(base, (0, 0))
    if not low <= sec <= high:
        bad.append("length")
    print(f"{name:32} {sec:6.3f} s ({low}-{high})  peak {peak:6.1f}  first 5 ms {start:6.1f}  last 5 ms {end:6.1f}  "
          f"loudness {loudness(x):6.1f}  peak at {np.abs(x).argmax() / SR * 1000:5.0f} ms  {', '.join(bad) or 'ok'}")
    return not bad


def main():
    files = sorted(os.path.join(d, f) for d, _, names in os.walk(AUDIO) for f in names if f.endswith(".wav"))
    good = [check(f) for f in files]
    entries = json.load(open(AUDIO + "manifest.json"))
    listed = {e["file"] for e in entries}
    present = {os.path.relpath(f, os.path.dirname(AUDIO[:-1])) for f in files}
    problems = [f"not in manifest: {f}" for f in present - listed] + [f"no such file: {f}" for f in listed - present]
    problems += [f"{e['file']}: field {k} missing" for e in entries for k in FIELDS if k not in e]
    print("\n".join(problems) or f"manifest: {len(entries)} entries, complete")
    print(f"{sum(good)} of {len(good)} files pass")
    sys.exit(0 if all(good) and not problems else 1)


if __name__ == "__main__":
    main()
