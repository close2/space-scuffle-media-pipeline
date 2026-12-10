#!/usr/bin/env python3
"""First-frame mask from BiRefNet's cached frame-0 model alpha (matting_v3 cache, before temporal smoothing).
Usage: make_mask.py <alpha_model.npy> <out.png> [thr]   -> binary PNG (alpha > thr)."""
import sys
import cv2
import numpy as np
a = np.load(sys.argv[1], mmap_mode="r")[0].astype(np.float32)
thr = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
cv2.imwrite(sys.argv[2], ((a > thr) * 255).astype(np.uint8))
print(sys.argv[2], "area", int((a > thr).sum()))
