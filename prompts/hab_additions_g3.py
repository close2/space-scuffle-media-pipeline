"""Add-only g3 prompts for three units of the hellbat-archon-battlecruiser merge (main e657c39f, 2026-12-16).

napalm_brawler (Pyre Brawler, Automaton Directorate, the Hellbat analogue that unfolds from the Pyre Outrider),
star_dreadnought (Star Dreadnought, Automaton Directorate, the Battlecruiser analogue, an air capital ship) and
twin_soul_avatar (Twin-Soul Avatar, Cosmic Enclave, the Archon analogue). Each publishes idle, walk and attack on main
(`asset_baker generate-veo --dry-run`). None has `veo_prompts`, so each gets a description in its faction's style
from its catalog display name, lore and analogue; napalm_brawler's follows the Pyre Outrider's look
(napalm_wheeler_idle), since it unfolds from it.

Attack clips start and end on the idle frame and say close range or projectile from units.ron:
  - napalm_brawler: max_range 2, Hitscan, flame_line splash: close range, the flame stays inside the frame;
  - star_dreadnought: ground and air weapons, max_range 6, Projectile (plasma_bolt): projectiles leave the frame;
  - twin_soul_avatar: max_range 3, Hitscan, centred splash: close range, the burst stays inside the frame.
The flyer's clips forbid speed lines and air streaks. Shared texts and helpers come from coven_additions_g3.py.

Usage: python3 hab_additions_g3.py <idle keyframe json> <state keyframe json> <clip json>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coven_additions_g3 import IDLE_CALM, K, NO_STREAKS, S, add  # noqa: E402

DIR, ENC = "automaton_directorate", "cosmic_enclave"
UNITS = {
    "napalm_brawler": dict(faction=DIR, name="Pyre Brawler", pose=("unit", "ground", None),
        desc="Pyre Brawler: a squat two-legged walking robot of bold clean armor plates, unfolded from a trike: its two large "
             "cyan-hubbed wheels folded against its sides, two fuel tanks on its back, a short wide flamethrower nozzle held "
             "forward at chest height, seen from above at a three-quarter angle, front toward the lower right, whole.",
        idle="stands calmly in place with slow gentle breathing, the head turning slightly and back",
        walk_kf="Now in mid-stride moving forward toward the lower right: body leaning forward, one leg pushing off, the other reaching forward, weapons not firing.",
        walk="moves forward toward the lower right while walking in place: a clear striding gait, the body leaning forward and "
             "bobbing with each step, legs pushing off, a little dust kicked back at its feet. It never fires: no flashes, no projectiles.",
        attack="The Pyre Brawler sprays napalm at close range toward the lower right: within the first few frames a short cone of "
               "bright orange-white flame bursts from its nozzle right in front of it, the flames roll and fade, then it sprays "
               "again. It never fires projectiles. The bright orange-white flame is the clearest thing in the clip. Every flame, "
               "spark and wisp of smoke stays well inside the frame, far from the frame edges, and fades out completely."),
    "star_dreadnought": dict(faction=DIR, name="Star Dreadnought", pose=("unit", "flying", "mechanical"),
        desc="Star Dreadnought: a huge flying capital warship, a long armoured hull of bold clean plates with a broad flat bow, "
             "rows of small laser turrets along its flanks, one big round cannon barrel in its bow and large engine blocks at "
             "its rear, hovering steady in mid-air, seen from above at a three-quarter angle, bow toward the lower right.",
        idle="hovers calmly in place with a slight slow bob, engines dim, no exhaust flame",
        walk_kf="Now flying forward toward the lower right: body pitched slightly forward, engines with a small soft exhaust glow at the rear (dim, not a flash), weapons not firing.",
        walk=f"flies forward toward the lower right while holding its place in the frame, body pitched slightly forward, a small "
             f"soft steady exhaust glow at the rear (dim, never a flash). {NO_STREAKS} It never fires: no flashes, no projectiles.",
        attack="The Star Dreadnought fires toward the lower right: within the first few frames its flank turrets flash and a rapid "
               "volley of bright electric cyan-white laser bolts flies off toward the lower right, then it fires another volley. "
               "It fires from range: the bolts leave the frame cleanly toward the lower right. The bright electric cyan-white "
               "bolts are the clearest thing in the clip. Every flash and spark stays well inside the frame or leaves it cleanly "
               f"toward the lower right. {NO_STREAKS}"),
    "twin_soul_avatar": dict(faction=ENC, name="Twin-Soul Avatar", pose=("unit", "ground", None),
        desc="Twin-Soul Avatar: a towering floating being of pure blazing violet psionic energy, a glowing humanoid storm shape "
             "with two faint faces merged in its bright core, crackling violet lightning around it and a few chrome and "
             "pearl-white armour shards with violet crystals orbiting it.",
        idle="floats calmly in place with a slight slow bob, its violet energy swirling slowly",
        walk_kf="Now gliding forward toward the lower right: body leaning forward, weapons not firing.",
        walk=f"glides forward toward the lower right while holding its place in the frame, leaning forward, its violet energy "
             f"swirling. {NO_STREAKS} It never fires: no flashes, no projectiles.",
        attack="The Twin-Soul Avatar strikes at close range toward the lower right: within the first few frames a bright violet "
               "burst of psionic lightning flashes right in front of it, then it gathers its energy and strikes again. It never "
               "fires projectiles. The bright violet burst is the clearest thing in the clip. Every flash and spark stays well "
               "inside the frame, far from the frame edges, and fades out completely."),
}


def build():
    kf, st, clips = {}, {}, {}
    for s, u in UNITS.items():
        f = u["faction"]
        kf[f"{s}_idle"] = {"faction": f, "kind": "unit",
                           "prompt": " ".join([u["desc"], K["FACTION"][f], K["POSE"][u["pose"]], K["SUFFIX"]])}
        same = S["SAME"].format(name=u["name"])
        st[f"{s}_walk"] = {"ref": f"{s}_idle", "prompt": f"{same} {u['walk_kf']} {S['KF_END']}"}
        clips[f"{s}_idle"] = {"frame": f"{s}_idle", "faction": f,
                              "prompt": f"The {u['name']} {u['idle']}. {IDLE_CALM} {S['CLIP_END']}"}
        clips[f"{s}_walk"] = {"frame": f"{s}_walk", "faction": f, "prompt": f"The {u['name']} {u['walk']} {S['CLIP_END']}"}
        clips[f"{s}_attack"] = {"frame": f"{s}_idle", "faction": f, "prompt": f"{u['attack']} {S['CLIP_END']}"}
    return kf, st, clips


if __name__ == "__main__":
    kf, st, clips = build()
    add(sys.argv[1], kf)
    add(sys.argv[2], st)
    add(sys.argv[3], clips)
