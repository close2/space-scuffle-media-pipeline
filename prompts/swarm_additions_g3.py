"""Add-only g3 prompts for the Sylvan Swarm's missing media (WP-H4d hand-in, 2026-12-16).

Adds, and never changes:
  A. five missing states of identities that have their other clips: nectar_worker_cast,
     sky_leviathan_attack, burrow_scorpion_attack, amber_ferry_cocoon_walk, brood_lord_cocoon_walk;
  B. the two Swarm structures with no g3 media: moss_seedpod_dome and tunnel_maw_dome (idle, construct).

The states are those main publishes (`asset_baker generate-veo --dry-run`, main 1429c811). A cocoon's
Walk is its slow drift while it morphs (units.ron: "it may move and stop while it morphs", max_speed
0.105 and 0.0787), so the two cocoon walks drift slowly with no wing strokes, like the Coven's flying
shrouds; each gets a walk keyframe from its idle keyframe, as every walk does.

Attack and cast clips start and end on the identity's idle frame and say whether the effect is close
range or a projectile (owner rules, 2026-12-15). The shared texts and helpers come from
coven_additions_g3.py (which reads kf_g3.py and states_g3.py with `ast`). moss_seedpod_dome publishes
no veo_prompts and gets a Swarm-style description built from its display name and lore;
tunnel_maw_dome uses its catalog Idle prompt, cleaned by kf_g3.py's DROP rule.

Usage: python3 swarm_additions_g3.py <idle keyframe json> <state keyframe json> <clip json>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coven_additions_g3 import BUILDING_IDLE, K, NO_STREAKS, S, add, clean  # noqa: E402

FAC = "sylvan_swarm"
GREEN = S["COLOUR"][FAC]
TUNNEL_MAW_IDLE = ("Tunnel Maw Dome: a tall hunched cone of brown root bark rising from the ground with a wide round open "
                   "maw at its top ringed by gnarled roots, glowing amber deep inside, one stationary building centred in "
                   "frame and fully visible with empty space around it, no characters, no vehicles.")
DOMES = {
    "moss_seedpod_dome": ("Moss Seedpod", "Moss Seedpod: a small round living seed bulb of dark green chitin wrapped in moss, "
                          "rooted by thin gnarled roots, a faint glowing green orb inside."),
    "tunnel_maw_dome": ("Tunnel Maw Dome", clean(TUNNEL_MAW_IDLE)),
}
COCOONS = {"amber_ferry_cocoon": "Amber Ferry Balloon Cocoon", "brood_lord_cocoon": "Spore Matriarch Cocoon"}
CONSTRUCT = (f"The unfinished building stays half built and keeps its shape: construction continues slowly but never finishes "
             f"({S['BUILD'][FAC].split(':')[0]}). Construction activity only, nothing is produced or launched.")

MISSING = {
    # Forager Ant: the worker's cast is harvesting and building; weapon max_range 0.2, melee (units.ron). Close
    # range, like welder_drone_cast.
    "nectar_worker_cast": "The Forager Ant gathers and builds at close range toward the lower right: its broad mandibles reach "
        f"forward and work right in front of it, a soft {GREEN} glow flares between its mandibles with a few small specks of "
        f"green light, pulses a few times, then it pulls back and gathers again. It never fires: no projectiles. The soft {GREEN} "
        "glow between its mandibles is the clearest thing in the clip. Every speck of light stays well inside the frame, far "
        "from the frame edges, and fades out completely.",
    # Sky Leviathan: Parasitic Spores, air weapon, max_range 6, projectile_speed 1.05, swarm_flyer_attacks. A
    # projectile; a flyer.
    "sky_leviathan_attack": f"The Sky Leviathan hovers and fires toward the lower right: within the first few frames a bright "
        f"{GREEN} glowing spore shoots from its body and flies off toward the lower right, its wings beat once, then it fires "
        f"again. It fires from range: the projectile leaves the frame cleanly toward the lower right. The bright {GREEN} spore is "
        f"the clearest thing in the clip. Every flash and spark stays well inside the frame or leaves it cleanly toward the "
        f"lower right. {NO_STREAKS}",
    # Subterranean Ambush Scorpion: Subterranean Spines, max_range 8, line splash, swarm_missile_attacks. Ranged: the
    # line of spines runs off the frame.
    "burrow_scorpion_attack": f"The Subterranean Ambush Scorpion strikes from range toward the lower right: within the first "
        f"few frames it raises its tail and a straight row of sharp spines glowing {GREEN} shoots out from it toward the lower "
        f"right, the row of spines runs on and leaves the frame cleanly toward the lower right, then it raises its tail and "
        f"strikes again. The bright {GREEN} row of spines is the clearest thing in the clip. Every flash and spark stays well "
        f"inside the frame or leaves it cleanly toward the lower right.",
}


def build():
    kf, st, clips = {}, {}, {}
    for s, (name, desc) in DOMES.items():
        kf[f"{s}_idle"] = {"faction": FAC, "kind": "structure",
                           "prompt": " ".join([desc, K["FACTION"][FAC], K["POSE"][("structure",)], K["SUFFIX"]])}
        same = S["SAME"].format(name=name)
        st[f"{s}_construct"] = {"ref": f"{s}_idle",
                                "prompt": f"{same} But unfinished and under construction: {S['BUILD'][FAC]}. {S['KF_END']}"}
        clips[f"{s}_idle"] = {"frame": f"{s}_idle", "faction": FAC, "prompt": BUILDING_IDLE + " " + S["CLIP_END"]}
        clips[f"{s}_construct"] = {"frame": f"{s}_construct", "faction": FAC, "prompt": CONSTRUCT + " " + S["CLIP_END"]}
    for s, name in COCOONS.items():
        same = S["SAME"].format(name=name)
        st[f"{s}_walk"] = {"ref": f"{s}_idle",
                           "prompt": f"{same} Now drifting slowly forward toward the lower right: the cocoon tilted slightly forward. {S['KF_END']}"}
        walk = (f"The {name} drifts slowly forward toward the lower right while holding its place in the frame, tilted slightly "
                f"forward, swaying gently with a slow bob. {NO_STREAKS} It never fires: no flashes, no projectiles.")
        clips[f"{s}_walk"] = {"frame": f"{s}_walk", "faction": FAC, "prompt": walk + " " + S["CLIP_END"]}
    for n, p in MISSING.items():
        clips[n] = {"frame": f"{n.rsplit('_', 1)[0]}_idle", "faction": FAC, "prompt": p + " " + S["CLIP_END"]}
    return kf, st, clips


if __name__ == "__main__":
    kf, st, clips = build()
    add(sys.argv[1], kf)
    add(sys.argv[2], st)
    add(sys.argv[3], clips)
