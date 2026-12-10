#!/usr/bin/env python3
"""Seam of the SOURCE clip: mean |luma(95)-luma(0)| over pixels that differ from the backdrop, divided by the median
consecutive-frame change over the same kind of pixels. A value well above 1 means the generator's loop itself jumps."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pipeline_alpha as P
for c in sys.argv[1:]:
    f = P.decode(Path(__file__).resolve().parents[2] / "pilot_v3_grey" / "videos" / f"{c}.mp4")
    y = f @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    bg = np.median(y[:, :40, :])
    fg = np.abs(y - bg).max(0) > 0.03
    cons = [float(np.abs(y[t] - y[t - 1])[fg].mean()) for t in range(1, len(y))]
    seam = float(np.abs(y[0] - y[-1])[fg].mean())
    print(f"{c} source_seam_ratio {seam / np.median(cons):.2f}")
