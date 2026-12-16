"""Add-only retry prompts for two held g3 attack clips (orchestrator request, 2026-12-16).

napalm_brawler_attack and twin_soul_avatar_attack (hab_additions_g3.py) were rejected three times: their close-range
flame and burst reached the bottom and right frame edges. Their entries in clips_g3.json stay unchanged. This script
writes clips_g3_compact.json with a new prompt under the same clip name, so the clip keeps the file name the baker
expects; the Flow driver reads it with CLIPS=<path>. The effect is made small by construction: a short, compact burst
about half the unit's body length right at the weapon, in the middle of the frame, far from every edge, no long jet.

Usage: python3 compact_attacks_g3.py <clip json to read> <compact clip json to write>
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coven_additions_g3 import S  # noqa: E402

SMALL = ("The whole effect stays in the middle of the frame, far from every edge, and fades out completely. "
         "No long flame jet, no beam, no projectiles.")
NEW = {
    "napalm_brawler_attack": (
        "The Pyre Brawler sprays napalm at close range toward the lower right: within the first few frames a short, compact "
        "burst of bright orange-white flame only about half the unit's body length puffs out right at its nozzle, rolls and "
        f"fades, then it sprays another small burst. The small orange-white flame burst is the clearest thing in the clip. {SMALL}"),
    "twin_soul_avatar_attack": (
        "The Twin-Soul Avatar strikes at close range toward the lower right: within the first few frames a short, compact "
        "burst of bright violet psionic lightning only about half the unit's body length flashes right at its front edge, "
        f"then it gathers its energy and strikes again with another small burst. The small violet burst is the clearest thing "
        f"in the clip. {SMALL}"),
}

if __name__ == "__main__":
    old = json.load(open(sys.argv[1]))
    out = {n: {"frame": old[n]["frame"], "faction": old[n]["faction"], "prompt": f"{p} {S['CLIP_END']}"} for n, p in NEW.items()}
    if os.path.exists(sys.argv[2]):
        raise SystemExit(f"{sys.argv[2]} exists; add-only")
    json.dump(out, open(sys.argv[2], "w"), indent=1)
    print(json.dumps(out, indent=1))
