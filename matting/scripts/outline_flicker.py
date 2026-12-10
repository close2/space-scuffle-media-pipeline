#!/usr/bin/env python3
"""Subject-OUTLINE flicker, A vs C2, so haze areas (sparks, smoke) do not dominate the band.
Band: pixels within 2 px of the alpha=0.5 contour of A's subject alpha or of MatAnyone 2's (2-pass) alpha, in
frame t or t-1, where the source is static (same gate as compare_abc.py). Reports mean |dα| of
  final alpha (A rgba vs C2 rgba) and of the raw subject alpha (BiRefNet smoothed vs MatAnyone 2).
Usage: python -I outline_flicker.py <clip> ..."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import cv2
import numpy as np
import pipeline_alpha as P
VQ = ROOT.parent
k3 = np.ones((3, 3), np.uint8); k5 = np.ones((5, 5), np.uint8)
res = {}
for c in sys.argv[1:]:
    fr = P.decode(VQ / "pilot_v3_grey" / "videos" / f"{c}.mp4"); n = len(fr)
    luma = fr @ np.array([0.2126, 0.7152, 0.0722], np.float32); del fr
    a_dir = VQ / "matting_v3" / "out_grey" / c
    crop = json.loads((a_dir / "cache" / "crop.json").read_text())
    sA = P.temporal_smooth(P.feather_crop(np.load(a_dir / "cache" / "alpha_model.npy").astype(np.float32), crop))
    sM = np.load(ROOT / "work" / c / "ma2_alpha_L2.npy").astype(np.float32)
    fA = np.load(a_dir / "cache" / "rgba.npy", mmap_mode="r")
    fC = np.load(ROOT / "out" / c / "C2" / "cache" / "rgba.npy", mmap_mode="r")
    def contour(a):
        b = (a > 0.5).astype(np.uint8)
        return cv2.dilate(cv2.morphologyEx(b, cv2.MORPH_GRADIENT, k3), k3) > 0
    out = {"final_A": [], "final_C2": [], "subj_A": [], "subj_MA2": []}
    gb = [cv2.GaussianBlur(luma[t], (0, 0), 1.0) for t in range(n)]
    for t in range(1, n):
        st = cv2.erode((np.abs(gb[t] - gb[t - 1]) < 1.5 / 255).astype(np.uint8), k5) > 0
        band = (contour(sA[t]) | contour(sA[t - 1]) | contour(sM[t]) | contour(sM[t - 1])) & st
        if not band.any():
            continue
        out["final_A"].append(np.abs(fA[t][..., 3].astype(np.float32) - fA[t - 1][..., 3])[band].mean() / 255)
        out["final_C2"].append(np.abs(fC[t][..., 3].astype(np.float32) - fC[t - 1][..., 3])[band].mean() / 255)
        out["subj_A"].append(np.abs(sA[t] - sA[t - 1])[band].mean())
        out["subj_MA2"].append(np.abs(sM[t] - sM[t - 1])[band].mean())
    res[c] = {k: float(np.mean(v)) for k, v in out.items()}
    print(c, json.dumps(res[c]), flush=True)
p = ROOT / "sheets" / "outline_flicker.json"
old = json.loads(p.read_text()) if p.exists() else {}
old.update(res); p.write_text(json.dumps(old, indent=1))
