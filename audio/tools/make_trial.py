#!/usr/bin/env python3
"""Build audio/trial/ and audio/manifest.json from the Flow clips (flowcuts.py) and the studio recipes (studio.py).

Usage: audio-venv/bin/python make_trial.py
Take 01 is the Flow take, take 02 the studio take, for every sound. The result is the same on every run.
"""
import json
import os
import zlib

import numpy as np

import flowcuts
import studio
from dsp import SR, finish, lay, loudness, norm, write
from sources import Clip

AUDIO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
MADE = "2026-12-29"
STUDIO_TOOL = "audio/tools/studio.py + synth.py (own synthesis and layering; Python 3.12, NumPy 2.6.0, SciPy 1.18.1)"

# recipe name: (file stem, seconds, loudest 100 ms in LUFS, fade-out seconds)
SOUNDS = {
    "gauss_tracer": ("gauss_tracer", 0.26, -21, 0.06),
    "railgun_siege": ("railgun_siege", 1.35, -14, 0.45),
    "plasma_bolt": ("plasma_bolt", 0.42, -20, 0.10),
    "acid_spit": ("acid_spit", 0.40, -21, 0.10),
    "claw_rake": ("claw_rake", 0.21, -24, 0.05),
    "rocket_hit": ("rocket_hit", 0.70, -17, 0.25),
    "glass_shatter": ("glass_shatter", 0.72, -19, 0.20),
    "alert_base_attack": ("alert_base_attack", 1.05, -18, 0.25),
    "ui_click": ("ui_click", 0.06, -30, 0.02),
    "select_pulse_bot": ("select_pulse_bot", 0.66, -21, 0.08),
    "select_razor_mantis": ("select_razor_mantis", 0.62, -22, 0.12),
    "select_crypt_stalker": ("select_crypt_stalker", 0.64, -20, 0.15),
}

# The small fight of mix.wav: (seconds, sound, take, dB below its own level)
FIGHT = [
    (0.00, "ui_click", 1, 0), (0.30, "select_pulse_bot", 1, 0), (1.55, "ui_click", 2, 0), (1.80, "select_pulse_bot", 2, 0),
    (2.90, "select_razor_mantis", 1, 0), (3.85, "select_crypt_stalker", 1, 0),
    (4.90, "alert_base_attack", 1, 0),
    (6.05, "gauss_tracer", 1, 0), (6.40, "gauss_tracer", 1, -2), (6.62, "acid_spit", 1, 0), (6.95, "gauss_tracer", 2, 0),
    (7.15, "claw_rake", 1, 0), (7.32, "gauss_tracer", 1, -1), (7.45, "claw_rake", 2, -1), (7.80, "plasma_bolt", 1, 0),
    (7.98, "gauss_tracer", 2, -2), (8.10, "claw_rake", 1, -2), (8.35, "glass_shatter", 1, 0), (8.75, "plasma_bolt", 2, 0),
    (8.95, "gauss_tracer", 1, 0), (9.15, "acid_spit", 2, 0), (9.40, "claw_rake", 2, 0), (9.62, "plasma_bolt", 1, -2),
    (9.80, "glass_shatter", 2, 0), (10.10, "gauss_tracer", 2, 0), (10.55, "railgun_siege", 1, 0),
    (11.35, "rocket_hit", 1, 0), (11.55, "glass_shatter", 1, -1), (11.68, "glass_shatter", 2, -4),
    (12.05, "claw_rake", 1, 0), (12.22, "claw_rake", 2, -1), (12.35, "gauss_tracer", 1, -1), (12.60, "acid_spit", 1, -1),
    (12.85, "plasma_bolt", 2, 0), (13.05, "gauss_tracer", 2, 0), (13.30, "rocket_hit", 2, 0),
    (13.75, "alert_base_attack", 2, 0), (14.20, "claw_rake", 1, -2), (14.60, "gauss_tracer", 1, 0),
    (14.90, "plasma_bolt", 1, 0), (15.30, "railgun_siege", 2, 0), (16.10, "glass_shatter", 1, 0),
    (16.45, "gauss_tracer", 2, 0), (16.75, "acid_spit", 2, 0), (17.05, "claw_rake", 2, 0), (17.40, "rocket_hit", 1, -2),
    (17.65, "glass_shatter", 2, 0), (18.60, "select_razor_mantis", 2, 0), (19.40, "select_crypt_stalker", 2, 0),
]


def entry(file, tool, clip, edits):
    """One manifest row; every layer keeps its own origin under `layers`."""
    flows = [o for o in clip.origins if "prompt" in o]
    found = [o for o in clip.origins if "prompt" not in o]
    return dict(file=file, tool=tool, prompt=flows[0]["prompt"] if flows else "", made=MADE,
                source="; ".join(o["source"] for o in clip.origins) or "own synthesis",
                licence="; ".join(dict.fromkeys(o["licence"] for o in flows + found)) or "own work, no third-party material",
                edits=edits, layers=clip.origins)


def build(module, name, take, rows):
    recipe = getattr(module, name, None)
    if recipe is None:
        return None
    stem, seconds, lufs, fade_out = SOUNDS[name]
    clip = Clip()
    x = finish(recipe(clip, np.random.default_rng(zlib.crc32(name.encode()))), lufs, seconds, fade_out)
    file = f"audio/trial/{stem}_{take:02}.wav"
    write(AUDIO + file[6:], x)
    tool = clip.origins[0]["tool"] if module is flowcuts else STUDIO_TOOL
    done = " ".join(recipe.__doc__.split())
    rows.append(entry(file, tool, clip, f"{done} Cut to {seconds} s, {fade_out} s fade-out, loudest 100 ms at "
                                        f"{loudness(x):.1f} LUFS, peak {20 * np.log10(np.abs(x).max()):.1f} dBFS"))
    return x


def main():
    os.makedirs(AUDIO + "trial", exist_ok=True)
    rows, made = [], {}
    for name in SOUNDS:
        for take, module in ((1, flowcuts), (2, studio)):
            made[name, take] = build(module, name, take, rows)
    present = [(made[n, k] if made[n, k] is not None else made[n, 3 - k], at, g) for at, n, k, g in FIGHT
               if made[n, k] is not None or made[n, 3 - k] is not None]
    mix = lay(20.4, *present)
    peak = np.abs(mix).max()
    if peak > 10 ** (-3.5 / 20):
        mix = norm(mix, -3.5)
    write(AUDIO + "trial/mix.wav", mix)
    rows.append(dict(file="audio/trial/mix.wav", tool="audio/tools/make_trial.py", prompt="", made=MADE,
                     source="the 24 files of audio/trial/, both takes in turn", licence="as the files it is made of",
                     edits=f"sum of {len(present)} events at their own levels, lowered by "
                           f"{max(0, 20 * np.log10(peak) + 3.5):.1f} dB to stay under -3 dBFS; no effects"))
    with open(AUDIO + "manifest.json", "w") as f:
        json.dump(rows, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main()
