"""Add-only g3 damaged prompts for every catalog identity without a damaged clip (owner request, 2026-12-16).

The original g3 run made `<slug>_damaged` for every identity (states_g3.py): a damaged keyframe from the idle
keyframe, and a clip that starts and ends on it. The identities added since then lack it. On main e657c39f they are
the 15 below (every unit and structure slug, derived Coven rows included, without raw/videos_g3/<slug>_damaged.mp4).
`damaged` is no published state; the clips are raw material for the later damaged look (grey-matting plan O-2, D-11)
and are not matted now.

Both prompts are states_g3.py's damaged prompts word for word: the faction's DAMAGE look in the keyframe, and the clip
text with " hovering" for a flyer, where a flyer is states_g3.py's flyer(): tagged flying, or drawn hovering (its
idle description says hover, float, levitat, drifting, saucer or balloon). Names and descriptions come from the
addition scripts that made each identity's idle keyframe.

Usage: python3 damaged_additions_g3.py <state keyframe json> <clip json>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coven_additions_g3 as coven  # noqa: E402
import hab_additions_g3 as hab  # noqa: E402
import swarm_additions_g3 as swarm  # noqa: E402
from coven_additions_g3 import S, add, constants  # noqa: E402

DAMAGE = constants(os.path.join(os.path.dirname(os.path.abspath(__file__)), "states_g3.py"), ["DAMAGE"])["DAMAGE"]
HOVER_WORDS = ("hover", "float", "levitat", "drifting", "saucer", "balloon")

# slug -> (faction, display name, idle description, tagged flying in the catalog (mover_type Air))
IDS = {}
for s, e in coven.NEW.items():
    IDS[s] = (coven.FAC, e["name"], e["desc"], e["pose"][1:2] == ("flying",))
for s, (name, desc) in swarm.DOMES.items():
    IDS[s] = (swarm.FAC, name, desc, False)
for s, u in hab.UNITS.items():
    IDS[s] = (u["faction"], u["name"], u["desc"], u["pose"][1:2] == ("flying",))


def flyer(desc, flying):
    return flying or any(w in desc.lower() for w in HOVER_WORDS)


def build():
    st, clips = {}, {}
    for s, (fac, name, desc, flying) in IDS.items():
        same = S["SAME"].format(name=name)
        st[f"{s}_damaged"] = {"ref": f"{s}_idle",
                              "prompt": f"{same} But battle-damaged: {DAMAGE[fac]}. Same pose as the reference. {S['KF_END']}"}
        text = (f"The damaged {name} stays in place{' hovering' if flyer(desc, flying) else ''}. Small flickering fires burn, "
                f"dark grey smoke rises, sparks and embers drift. It does not fire.")
        clips[f"{s}_damaged"] = {"frame": f"{s}_damaged", "faction": fac, "prompt": text + " " + S["CLIP_END"]}
    return st, clips


if __name__ == "__main__":
    st, clips = build()
    assert len(st) == 15, len(st)
    add(sys.argv[1], st)
    add(sys.argv[2], clips)
