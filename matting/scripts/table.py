#!/usr/bin/env python3
"""Print the metrics of sheets/*/metrics_<variants>.json as a table (markdown with --md)."""
import glob, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
tag = "A_B_C_B2_C2"
md = "--md" in sys.argv
keys = [("flicker_edge_static", "edge flicker", 4), ("flicker_all_static", "all flicker", 4), ("effect_survival_vs_A", "effect surv.", 2),
        ("loop_seam_ratio", "seam ratio", 2), ("edge_fringe_backdroplike", "fringe", 3), ("holes_inside", "holes", 3),
        ("lost_vs_A_core", "lost vs A", 4), ("edge_softness_px", "soft px", 1), ("veil_px_f0_5", "veil f0-5", 0), ("veil_px_f6_end", "veil f6+", 0)]
for f in sorted(glob.glob(str(ROOT / f"sheets/*/metrics_{tag}.json"))):
    d = json.load(open(f))
    if md:
        print(f"\n**{d['clip']}** (static pixel-pairs {d['static_pair_frac']:.0%}, effect region {int(d['effect_region_px_per_frame'])} px/frame)\n")
        print("| variant | " + " | ".join(k[1] for k in keys) + " |"); print("|---" * (len(keys) + 1) + "|")
        for v, m in d["metrics"].items():
            print(f"| {v} | " + " | ".join(f"{m[k[0]]:.{k[2]}f}" for k in keys) + " |")
    else:
        print(d["clip"]); print("    " + " ".join(k[1].rjust(12) for k in keys))
        for v, m in d["metrics"].items():
            print(f"  {v:2s}" + " ".join(f"{m[k[0]]:12.{k[2]}f}" for k in keys))
