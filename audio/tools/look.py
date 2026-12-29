#!/usr/bin/env python3
"""Draw sounds for judging by eye: one row per file with the envelope (dB) and the spectrogram (log frequency).

Usage: audio-venv/bin/python look.py out.png a.wav b.ogg ... [--max seconds]
Prints per file: length, peak dBFS, level 0-5 ms, time to peak, spectral centroid, share of energy per band, and the
number of events (rises of more than 12 dB after a quiet gap).
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import signal

from dsp import SR, load

BANDS = [(0, 150), (150, 600), (600, 2500), (2500, 8000), (8000, 24000)]


def db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-7))


def envelope(x, ms=2):
    n = max(1, int(SR * ms / 1000))
    pad = np.pad(x, (0, -len(x) % n)).reshape(-1, n)
    return np.arange(len(pad)) * n / SR, db(np.sqrt((pad ** 2).mean(1)))


def events(x):
    """Onset times: the 5 ms envelope rises over -40 dB of the peak after 60 ms below it."""
    t, e = envelope(x, 5)
    on = e > e.max() - 40
    out, quiet = [], 99
    for i, o in enumerate(on):
        if o and quiet >= 12:
            out.append(round(float(t[i]), 3))
        quiet = 0 if o else quiet + 1
    return out


def stats(x):
    p = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    share = [int(round(100 * p[(f >= a) & (f < b)].sum() / p.sum())) for a, b in BANDS]
    return dict(len=round(len(x) / SR, 3), peak=round(float(db(np.abs(x).max())), 1),
                first5=round(float(db(np.abs(x[:240]).max())), 1), tpeak=round(int(np.abs(x).argmax()) / SR, 3),
                centroid=int((f * p).sum() / p.sum()), bands=share)


def main():
    args = sys.argv[2:]
    limit = 99.0
    if "--max" in args:
        i = args.index("--max")
        limit = float(args[i + 1])
        del args[i:i + 2]
    fig, ax = plt.subplots(len(args), 2, figsize=(15, 1.9 * len(args) + 0.4), squeeze=False,
                           gridspec_kw=dict(width_ratios=[1, 2]))
    for row, path in zip(ax, args):
        x = load(path)[:int(limit * SR)]
        name = os.path.basename(path)
        print(name, stats(x), "events", events(x)[:8])
        t, e = envelope(x)
        row[0].plot(t, e, lw=0.8)
        row[0].set_ylim(-80, 0)
        row[0].set_xlim(0, len(x) / SR)
        row[0].grid(alpha=0.3)
        row[0].set_title(name, fontsize=8, loc="left")
        f, ts, s = signal.spectrogram(np.pad(x, (512, 512)), SR, nperseg=1024, noverlap=1024 - 96)
        z = 10 * np.log10(s + 1e-14)
        row[1].pcolormesh(ts - 512 / SR, f[1:], z[1:], vmin=z.max() - 75, vmax=z.max(), shading="nearest", cmap="magma")
        row[1].set_yscale("log")
        row[1].set_ylim(50, 22000)
        row[1].set_xlim(0, len(x) / SR)
        row[1].set_yticks([100, 300, 1000, 3000, 10000], ["100", "300", "1k", "3k", "10k"])
    fig.tight_layout()
    fig.savefig(sys.argv[1], dpi=65)


if __name__ == "__main__":
    main()
