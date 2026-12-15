"""Add-only g3 prompts for the Nocturne Coven's missing media (WP-H4c hand-in, 2026-12-15).

Adds, and never changes:
  A. three missing states of identities that have every other clip:
     ghoul_thrall_cast, dread_gargoyle_attack, grave_burrower_attack;
  B. the ten Coven identities that became catalog identities on main after roster.json was made:
     soul_ferry, crypt_grub, burial_shroud, blighted_bloater_shroud, necro_mortar_shroud,
     grave_burrower_shroud, dread_nosferatu_shroud, soul_ferry_shroud, grave_cairn, shadow_maw.

Only the states each identity publishes on main are made (`asset_baker generate-veo --dry-run` on
main 1429c811): the shrouds of ground units idle only; crypt_grub, soul_ferry and the two flying
shrouds idle and walk; grave_cairn and shadow_maw idle and construct. `damaged` is not published
and is not made here.

The shared texts (faction look, poses, keyframe and clip endings, construction look) are read from
kf_g3.py and states_g3.py with `ast`, so they are the exact strings every g3 prompt used; those
generators are not run, because they rewrite every prompt. Nine of the ten identities publish no
`veo_prompts` (morph bodies); as for their Sylvan Swarm twins in kf_g3.py (SWARM_EXTRA), each gets a
description in the style of kf_g3.py's COVEN entries, built from its catalog display name and lore.
shadow_maw's description is its catalog Idle prompt, cleaned by kf_g3.py's DROP rule.

Attack and cast clips start and end on the identity's idle frame and say whether the effect is close
range or a projectile (owner rules, 2026-12-15); flying units' clips forbid speed lines and air
streaks, as the regenerated dread_gargoyle_walk does.

Usage: python3 coven_additions_g3.py <idle keyframe json> <state keyframe json> <clip json>
(the media repo's kf_g3.json, kf_states_g3.json and clips_g3.json, or the Flow working copy's
prompts.json, kf_states_g3.json and clips_g3.json). An existing key with other content is an error.
"""
import ast
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def constants(path, names):
    """The module-level string/dict constants `names` of a generator script, without running it."""
    tree = ast.parse(open(path).read())
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in names:
                out[node.targets[0].id] = ast.literal_eval(node.value)
    missing = set(names) - set(out)
    assert not missing, f"{path} lacks {missing}"
    return out


K = constants(os.path.join(HERE, "kf_g3.py"), ["SUFFIX", "FACTION", "POSE"])
S = constants(os.path.join(HERE, "states_g3.py"), ["COLOUR", "BUILD", "SAME", "KF_END", "CLIP_END"])
DROP = re.compile(r",?\s*[^,.]*(frame|no characters|no other|fully visible|empty space|whole and c|backdrop|lit softly|ready stance|no floor|no shadow)[^,.]*", re.I)
FAC = "nocturne_coven"
RED = S["COLOUR"][FAC]
NO_STREAKS = "No speed lines, no air streaks, no motion lines anywhere in the background."
IDLE_CALM = "Calm and slow: any glow pulses at most once, slowly. No firing, no flashes, no muzzle effects, no walking."
SHADOW_MAW_IDLE = ("Shadow Maw: a short gate of dark iron and bone with spikes around its arch, an opaque swirling violet "
                   "darkness filling the opening, rising from cracked earth, one stationary building centred in frame and "
                   "fully visible with empty space around it, no characters, no vehicles.")


def clean(t):
    t = DROP.sub("", t).strip()
    return t if t.endswith(".") else t + "."


# kind: unit or structure; pose: the kf_g3.py POSE key; motion: how idle and walk move.
NEW = {
    "soul_ferry": dict(kind="unit", name="Soul Ferry", pose=("unit", "flying", "biological"), motion="flyer",
        desc="Soul Ferry: a large floating spherical iron cage lantern with skulls and spikes around its rim and a swirling blood-red soul flame burning inside, a big cage of curved bones hanging beneath it on dark iron chains, hovering."),
    "crypt_grub": dict(kind="unit", name="Crypt Grub", pose=("unit", "ground", None), motion="crawler",
        desc="Crypt Grub: a small fat pale grey grave maggot with a wrinkled segmented body, tiny legs, small dark mandibles and faint red eyes."),
    "burial_shroud": dict(kind="unit", name="Burial Shroud", pose=("unit", "ground", None), motion="fixed",
        desc="Burial Shroud: a small oval bundle of grey burial cloth tightly wrapped with dark cord, a curled grub shape and a faint blood-red glow showing through the cloth."),
    "blighted_bloater_shroud": dict(kind="unit", name="Bloater Shroud", pose=("unit", "ground", None), motion="fixed",
        desc="Bloater Shroud: a swollen round bundle of stitched grey burial cloth, bulging and taut, glowing blood-red boils pressing through the cloth, a curled ghoul shape inside."),
    "necro_mortar_shroud": dict(kind="unit", name="Plague Mortar Shroud", pose=("unit", "ground", None), motion="fixed",
        desc="Plague Mortar Shroud: a large upright oval bundle of grey burial cloth bound with dark iron bands, bone spines poking through the cloth, blood-red runes glowing along its seams."),
    "grave_burrower_shroud": dict(kind="unit", name="Grave Wyrm Shroud", pose=("unit", "ground", None), motion="fixed",
        desc="Grave Wyrm Shroud: a large coiled bundle of grey burial cloth bound with dark iron chains, a long curled serpent shape inside, faint blood-red light seeping through the wraps."),
    "dread_nosferatu_shroud": dict(kind="unit", name="Nosferatu Shroud", pose=("unit", "flying", "biological"), motion="flyer_cocoon",
        desc="Nosferatu Shroud: a large hanging cocoon of black leathery bat-wing membrane wrapped tightly around a curled shape, dark red veins and a faint blood-red glow inside, hovering."),
    "soul_ferry_shroud": dict(kind="unit", name="Soul Ferry Shroud", pose=("unit", "flying", "biological"), motion="flyer_cocoon",
        desc="Soul Ferry Shroud: a spherical iron cage lantern wrapped in a cocoon of black leathery bat-wing membrane, a dim blood-red soul flame glowing through it, a half-grown cage of curved bones hanging beneath, hovering."),
    "grave_cairn": dict(kind="structure", name="Grave Cairn", pose=("structure",), motion="building",
        desc="Grave Cairn: a small heap of piled grey stones carved like skulls with a few old bones between them, faint blood-red light glowing in the gaps between the stones."),
    "shadow_maw": dict(kind="structure", name="Shadow Maw", pose=("structure",), motion="building",
        desc=clean(SHADOW_MAW_IDLE)),
}
WALKERS = {"soul_ferry", "crypt_grub", "dread_nosferatu_shroud", "soul_ferry_shroud"}
BUILDINGS = {"grave_cairn", "shadow_maw"}

WALK_KF = {
    "flyer": "Now flying forward toward the lower right: body pitched slightly forward, the hanging bone cage swinging back a little, weapons not firing.",
    "crawler": "Now crawling forward toward the lower right: body stretched forward, its segments bunched behind and its front reaching forward.",
    "flyer_cocoon": "Now drifting forward toward the lower right: the cocoon tilted slightly forward.",
}
WALK_CLIP = {
    "flyer": "flies forward toward the lower right while holding its place in the frame, body pitched slightly forward, the hanging bone cage swaying gently back and forth with a slight bob",
    "crawler": "crawls forward toward the lower right while crawling in place: its segmented body bunching up and stretching forward in a steady wave, the head bobbing with each push, tiny legs paddling",
    "flyer_cocoon": "drifts forward toward the lower right while holding its place in the frame, tilted slightly forward, swaying gently with a slow bob",
}
IDLE_MOVE = {
    "flyer": "hovers calmly in place with a slight slow bob, the hanging bone cage swaying very gently",
    "crawler": "rests calmly in place with slow gentle breathing, the head turning slightly and back",
    "fixed": "rests still, pulsing very slowly and softly",
    "flyer_cocoon": "hovers calmly in place with a slight slow bob, pulsing very slowly and softly",
}
BUILDING_IDLE = ("The complete building stands still. Only slow, quiet ambient life: a soft slow glow pulse in its windows, "
                 "lights or crystals, a thin wisp of smoke from a chimney if it has one. Nothing is being built: no sparks, no "
                 "scaffolding, no flashes.")
CONSTRUCT = (f"The unfinished building stays half built and keeps its shape: construction continues slowly but never finishes "
             f"({S['BUILD'][FAC].split(':')[0]}). Construction activity only, nothing is produced or launched.")

# A. Missing states of existing identities: idle frame start and end (owner rule).
MISSING = {
    # Ghoul Thrall: the worker's cast is harvesting and raising buildings; weapon max_range 0.2, melee (units.ron,
    # nectar_worker twin). Close range, like welder_drone_cast.
    "ghoul_thrall_cast": "The Ghoul Thrall gathers and builds at close range toward the lower right: its long clawed hands reach forward "
        "and rake together right in front of it, a soft blood-red glow flares between its claws with a few small specks of red light, "
        "pulses a few times, then it pulls back and gathers again. It never fires: no projectiles. The soft blood-red glow between its "
        "claws is the clearest thing in the clip. Every speck of light stays well inside the frame, far from the frame edges, and fades out completely.",
    # Dread Gargoyle: Petrifying Spit, air weapon, max_range 6, projectile_speed 1.05, coven_flyer_attacks (sky_leviathan
    # twin). A projectile; a flyer.
    "dread_gargoyle_attack": f"The Dread Gargoyle hovers and spits toward the lower right: within the first few frames a bright {RED} "
        f"glowing glob of spit shoots from its jaws and flies off toward the lower right, its wings beat once, then it spits again. "
        f"It fires from range: the projectile leaves the frame cleanly toward the lower right. The bright {RED} spit is the clearest "
        f"thing in the clip. Every flash and spark stays well inside the frame or leaves it cleanly toward the lower right. {NO_STREAKS}",
    # Grave Wyrm: Ossuary Spines, max_range 8, line splash, coven_missile_attacks (burrow_scorpion twin). Ranged: the
    # line of spines runs off the frame.
    "grave_burrower_attack": f"The Grave Wyrm strikes from range toward the lower right: within the first few frames it rears its horned "
        f"skull head and a straight row of sharp bone spines glowing {RED} shoots out from it toward the lower right, the row of spines "
        f"runs on and leaves the frame cleanly toward the lower right, then it rears and strikes again. The bright {RED} row of spines is "
        f"the clearest thing in the clip. Every flash and spark stays well inside the frame or leaves it cleanly toward the lower right.",
}


def build():
    kf, st, clips = {}, {}, {}
    for s, e in NEW.items():
        kf[f"{s}_idle"] = {"faction": FAC, "kind": e["kind"],
                           "prompt": " ".join([e["desc"], K["FACTION"][FAC], K["POSE"][e["pose"]], K["SUFFIX"]])}
        same = S["SAME"].format(name=e["name"])
        ref = f"{s}_idle"
        if e["motion"] == "building":
            idle = BUILDING_IDLE
        else:
            idle = f"The {e['name']} {IDLE_MOVE[e['motion']]}. {IDLE_CALM}"
        clips[f"{s}_idle"] = {"frame": f"{s}_idle", "faction": FAC, "prompt": idle + " " + S["CLIP_END"]}
        if s in WALKERS:
            st[f"{s}_walk"] = {"ref": ref, "prompt": f"{same} {WALK_KF[e['motion']]} {S['KF_END']}"}
            extra = f" {NO_STREAKS}" if e["motion"] != "crawler" else ""
            walk = f"The {e['name']} {WALK_CLIP[e['motion']]}.{extra} It never fires: no flashes, no projectiles."
            clips[f"{s}_walk"] = {"frame": f"{s}_walk", "faction": FAC, "prompt": walk + " " + S["CLIP_END"]}
        if s in BUILDINGS:
            st[f"{s}_construct"] = {"ref": ref, "prompt": f"{same} But unfinished and under construction: {S['BUILD'][FAC]}. {S['KF_END']}"}
            clips[f"{s}_construct"] = {"frame": f"{s}_construct", "faction": FAC, "prompt": CONSTRUCT + " " + S["CLIP_END"]}
    for n, p in MISSING.items():
        slug = n.rsplit("_", 1)[0]
        clips[n] = {"frame": f"{slug}_idle", "faction": FAC, "prompt": p + " " + S["CLIP_END"]}
    return kf, st, clips


def add(path, new):
    cur = json.load(open(path))
    added = 0
    for k, v in new.items():
        if k in cur:
            assert cur[k] == v, f"{path}: {k} exists with other content; existing prompts are never changed"
            continue
        cur[k] = v
        added += 1
    json.dump(cur, open(path, "w"), indent=1)
    print(f"{path}: {added} added, {len(cur)} entries")


if __name__ == "__main__":
    kf, st, clips = build()
    for p in (kf, st, clips):
        for k, v in p.items():
            assert len(v["prompt"]) < 2000, k
    add(sys.argv[1], kf)
    add(sys.argv[2], st)
    add(sys.argv[3], clips)
